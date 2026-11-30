"""Widgets de interface controlados exclusivamente por mouse: Botao e Slider."""

import pygame

from constants import (
    CINZA, CINZA_CLARO, CINZA_ESCURO, AZUL, AZUL_CLARO, BRANCO, PRETO, COR_FUNDO_TOOLBAR,
    FONTE_NOME, FONTE_TAMANHO,
)

_fonte = None


def _obter_fonte():
    global _fonte
    if _fonte is None:
        _fonte = pygame.font.SysFont(FONTE_NOME, FONTE_TAMANHO)
    return _fonte


class Secao:
    """Caixa com borda arredondada e rótulo de cabeçalho, usada pra agrupar
    visualmente botões relacionados na toolbar (ex.: "Desenho", "Ações")."""

    def __init__(self, rect, titulo):
        self.rect = pygame.Rect(rect)
        self.titulo = titulo

    def desenhar(self, tela):
        pygame.draw.rect(tela, CINZA_CLARO, self.rect, width=1, border_radius=6)

        fonte = _obter_fonte()
        superficie_titulo = fonte.render(self.titulo, True, AZUL_CLARO)

        # "recorta" um pedaço da borda superior por trás do rótulo, pra
        # parecer que o texto está encaixado na linha da caixa (efeito
        # comum de <fieldset>/<legend>).
        fundo_rotulo = pygame.Rect(self.rect.x + 10, self.rect.y - 8,
                                    superficie_titulo.get_width() + 8, 14)
        pygame.draw.rect(tela, COR_FUNDO_TOOLBAR, fundo_rotulo)
        tela.blit(superficie_titulo, (self.rect.x + 14, self.rect.y - 8))


class Botao:
    def __init__(self, rect, texto, ativo=False, habilitado=True):
        self.rect = pygame.Rect(rect)
        self.texto = texto
        self.ativo = ativo  # destaque visual (ex.: modo atualmente selecionado)
        self.habilitado = habilitado  # False = esmaecido e ignora clique

    def clicado(self, evento):
        return (
            self.habilitado
            and evento.type == pygame.MOUSEBUTTONDOWN
            and evento.button == 1
            and self.rect.collidepoint(evento.pos)
        )

    def desenhar(self, tela):
        em_hover = self.habilitado and self.rect.collidepoint(pygame.mouse.get_pos())
        if not self.habilitado:
            cor_fundo = CINZA_ESCURO
        elif self.ativo:
            cor_fundo = AZUL
        elif em_hover:
            cor_fundo = CINZA_CLARO
        else:
            cor_fundo = CINZA
        cor_borda = AZUL_CLARO if self.ativo else CINZA_CLARO
        pygame.draw.rect(tela, cor_fundo, self.rect, border_radius=4)
        pygame.draw.rect(tela, cor_borda, self.rect, width=1, border_radius=4)

        fonte = _obter_fonte()
        cor_texto = CINZA_CLARO if not self.habilitado else BRANCO
        superficie_texto = fonte.render(self.texto, True, cor_texto)
        pos_texto = superficie_texto.get_rect(center=self.rect.center)
        tela.blit(superficie_texto, pos_texto)


class Slider:
    """Slider horizontal de arraste do mouse — única via de entrada numérica
    do app (nunca teclado)."""

    def __init__(self, rect, valor_min, valor_max, valor_inicial, rotulo, casas_decimais=0, unidade=''):
        self.rect = pygame.Rect(rect)
        self.valor_min = valor_min
        self.valor_max = valor_max
        self.valor = valor_inicial
        self.rotulo = rotulo
        self.casas_decimais = casas_decimais
        self.unidade = unidade
        self._arrastando = False

    def _valor_para_x(self, valor):
        proporcao = (valor - self.valor_min) / (self.valor_max - self.valor_min)
        return self.rect.x + proporcao * self.rect.width

    def _x_para_valor(self, x):
        proporcao = (x - self.rect.x) / self.rect.width
        proporcao = max(0.0, min(1.0, proporcao))
        return self.valor_min + proporcao * (self.valor_max - self.valor_min)

    def cuidar_evento(self, evento):
        """Retorna True se o valor mudou neste evento."""
        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            area_interacao = self.rect.inflate(0, 12)
            if area_interacao.collidepoint(evento.pos):
                self._arrastando = True
                self.valor = round(self._x_para_valor(evento.pos[0]), self.casas_decimais)
                return True
        elif evento.type == pygame.MOUSEBUTTONUP and evento.button == 1:
            self._arrastando = False
        elif evento.type == pygame.MOUSEMOTION and self._arrastando:
            self.valor = round(self._x_para_valor(evento.pos[0]), self.casas_decimais)
            return True
        return False

    def desenhar(self, tela):
        fonte = _obter_fonte()

        superficie_rotulo = fonte.render(self.rotulo, True, BRANCO)
        tela.blit(superficie_rotulo, (self.rect.x, self.rect.y - 18))

        texto_valor = f'{self.valor:g}{self.unidade}'
        superficie_valor = fonte.render(texto_valor, True, PRETO)
        largura_chip = superficie_valor.get_width() + 10
        altura_chip = superficie_valor.get_height() + 2
        rect_chip = pygame.Rect(
            self.rect.x + self.rect.width - largura_chip,
            self.rect.y - 20,
            largura_chip, altura_chip,
        )
        pygame.draw.rect(tela, AZUL_CLARO, rect_chip, border_radius=4)
        tela.blit(superficie_valor, (rect_chip.x + 5, rect_chip.y + 1))

        pygame.draw.line(
            tela, CINZA_CLARO,
            (self.rect.x, self.rect.centery),
            (self.rect.x + self.rect.width, self.rect.centery),
            3,
        )

        x_alca = self._valor_para_x(self.valor)
        pygame.draw.circle(tela, AZUL_CLARO, (int(x_alca), self.rect.centery), 7)
        pygame.draw.circle(tela, PRETO, (int(x_alca), self.rect.centery), 7, width=1)
