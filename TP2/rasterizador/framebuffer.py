"""Framebuffer de cobertura e exportacao para PNG.

Cada pixel guarda uma cobertura em [0, 1] (0 = fundo vazio, 1 = totalmente
coberto pela tinta preta). A cor final e um cinza: round(255 * (1 - cobertura)),
produzindo fundo branco e traco preto. As primitivas sao compostas com o
operador "over" de tinta preta: c <- c + a * (1 - c).
"""
import os

import numpy as np
import pygame


class Framebuffer:
    """Buffer de cobertura em [0, 1] por pixel, com composicao "over" e
    exportacao para PNG em tons de cinza."""

    def __init__(self, largura: int, altura: int):
        if largura <= 0 or altura <= 0:
            raise ValueError("largura e altura devem ser positivas")
        self.largura = largura
        self.altura = altura
        self.cobertura = np.zeros((altura, largura), dtype=np.float32)

    def limpar(self) -> None:
        """Zera a cobertura (volta ao fundo vazio)."""
        self.cobertura.fill(0.0)

    def dentro(self, i: int, j: int) -> bool:
        """Verdadeiro se (coluna i, linha j) esta dentro da imagem."""
        return 0 <= i < self.largura and 0 <= j < self.altura

    def depositar(self, i: int, j: int, a: float) -> None:
        """Compoe a cobertura a no pixel (coluna i, linha j) com o operador
        "over". Ignora pixels fora da imagem."""
        if not self.dentro(i, j):
            return
        c = self.cobertura[j, i]
        self.cobertura[j, i] = c + a * (1.0 - c)

    def depositar_bloco(self, i0: int, j0: int, matriz_a: np.ndarray) -> None:
        """Compoe um recorte retangular comecando no pixel (i0, j0), onde
        matriz_a tem shape (altura_bloco, largura_bloco). Recorta
        automaticamente nas bordas da imagem."""
        altura_bloco, largura_bloco = matriz_a.shape

        # Recorte da regiao do bloco que cai dentro da imagem.
        i_ini = max(0, i0)
        j_ini = max(0, j0)
        i_fim = min(self.largura, i0 + largura_bloco)
        j_fim = min(self.altura, j0 + altura_bloco)
        if i_ini >= i_fim or j_ini >= j_fim:
            return

        # Posicoes correspondentes dentro de matriz_a.
        bi_ini = i_ini - i0
        bj_ini = j_ini - j0
        bi_fim = bi_ini + (i_fim - i_ini)
        bj_fim = bj_ini + (j_fim - j_ini)

        a = matriz_a[bj_ini:bj_fim, bi_ini:bi_fim]
        c = self.cobertura[j_ini:j_fim, i_ini:i_fim]
        self.cobertura[j_ini:j_fim, i_ini:i_fim] = c + a * (1.0 - c)

    def para_cinza(self) -> np.ndarray:
        """Converte a cobertura para um array uint8 (altura, largura) com
        round(255 * (1 - cobertura))."""
        cinza = np.rint(255.0 * (1.0 - self.cobertura)).astype(np.uint8)
        return cinza

    def salvar_png(self, caminho: str) -> None:
        """Grava a imagem em PNG como RGB (3 canais iguais). Cria diretorios
        intermediarios se necessario."""
        diretorio = os.path.dirname(caminho)
        if diretorio:
            os.makedirs(diretorio, exist_ok=True)

        cinza = self.para_cinza()
        # Empilha 3 canais iguais -> (altura, largura, 3).
        rgb = np.repeat(cinza[:, :, np.newaxis], 3, axis=2)
        # make_surface espera (largura, altura, 3), entao transpomos os eixos
        # espaciais mantendo o canal de cor.
        superficie = pygame.surfarray.make_surface(np.transpose(rgb, (1, 0, 2)))
        pygame.image.save(superficie, caminho)

    def ampliar(self, fator: int) -> "Framebuffer":
        """Retorna um novo Framebuffer ampliado por vizinho mais proximo.
        Usado apenas para visualizacao/zoom."""
        if fator <= 0:
            raise ValueError("fator deve ser positivo")
        ampliado = Framebuffer(self.largura * fator, self.altura * fator)
        ampliado.cobertura = np.repeat(
            np.repeat(self.cobertura, fator, axis=0), fator, axis=1
        )
        return ampliado
