"""Cena: conjunto de primitivas descritas num espaco de referencia.

A cena guarda a largura e a altura de referencia em que as primitivas foram
descritas. Ao renderizar numa resolucao diferente, `escalar` aplica um fator
uniforme `s = min(W/largura_ref, H/altura_ref)` e centraliza o resultado,
preservando a espessura do traco (medida sempre em pixels da imagem final).
"""
import json
import math
import os
from dataclasses import dataclass, field

from .primitivas import Circunferencia, Poligono, Reta, primitiva_de_dict


@dataclass
class Cena:
    """Conjunto de primitivas descritas num espaco de referencia
    (largura_ref x altura_ref)."""
    largura_ref: int
    altura_ref: int
    primitivas: list = field(default_factory=list)

    def escalar(self, largura: int, altura: int) -> "Cena":
        """Retorna uma nova cena com as primitivas escaladas para (largura,
        altura), centralizando quando a proporcao difere. A espessura do traco
        nao e escalada."""
        s = min(largura / self.largura_ref, altura / self.altura_ref)
        ox = (largura - self.largura_ref * s) / 2.0
        oy = (altura - self.altura_ref * s) / 2.0
        escaladas = [p.escalada(s, ox, oy) for p in self.primitivas]
        return Cena(largura, altura, escaladas)

    def para_dict(self) -> dict:
        """Serializa a cena (referencia + primitivas) para dicionario."""
        return {
            "largura_ref": self.largura_ref,
            "altura_ref": self.altura_ref,
            "primitivas": [p.para_dict() for p in self.primitivas],
        }

    @classmethod
    def de_dict(cls, d: dict) -> "Cena":
        """Reconstroi a cena a partir do dicionario de para_dict."""
        primitivas = [primitiva_de_dict(p) for p in d["primitivas"]]
        return cls(d["largura_ref"], d["altura_ref"], primitivas)

    def salvar_json(self, caminho: str) -> None:
        """Grava a cena em JSON, criando diretorios intermediarios."""
        diretorio = os.path.dirname(caminho)
        if diretorio:
            os.makedirs(diretorio, exist_ok=True)
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(self.para_dict(), f, ensure_ascii=False, indent=2)

    @classmethod
    def carregar_json(cls, caminho: str) -> "Cena":
        """Le uma cena de um arquivo JSON."""
        with open(caminho, "r", encoding="utf-8") as f:
            return cls.de_dict(json.load(f))


def cena_demo() -> Cena:
    """Composicao simples (uma casa com sol) feita de retas, circulos e
    poligonos, para a capa do relatorio. Nenhum detalhe fica dentro de uma
    forma preenchida: o corpo da casa e a janela sao so contorno, para que
    porta, janela e os raios do sol continuem visiveis com tinta preta."""
    primitivas = [
        # Chao
        Reta(20, 250, 380, 250, largura=2.0),
        # Corpo da casa (so contorno)
        Poligono([(120, 150), (280, 150), (280, 250), (120, 250)],
                 largura=2.0, preenchido=False),
        # Telhado (triangulo preenchido)
        Poligono([(110, 150), (290, 150), (200, 80)],
                 largura=2.0, preenchido=True),
        # Porta (preenchida)
        Poligono([(185, 190), (215, 190), (215, 250), (185, 250)],
                 largura=2.0, preenchido=True),
        # Janela (circulo so contorno)
        Circunferencia(160, 190, 18, largura=2.0, preenchida=False),
        # Sol (circulo preenchido)
        Circunferencia(330, 60, 24, largura=2.0, preenchida=True),
    ]
    # Raios do sol (retas saindo do disco)
    scx, scy, r_int, r_ext = 330.0, 60.0, 30.0, 44.0
    for k in range(8):
        ang = 2.0 * math.pi * k / 8.0
        primitivas.append(
            Reta(scx + r_int * math.cos(ang), scy + r_int * math.sin(ang),
                 scx + r_ext * math.cos(ang), scy + r_ext * math.sin(ang),
                 largura=2.0)
        )
    return Cena(400, 300, primitivas)


def cena_estresse() -> Cena:
    """Cena projetada para evidenciar aliasing: leque de retas, retas quase
    horizontais e verticais, circulos concentricos, triangulo fino, estrela de
    5 pontas e um poligono com vertices nao inteiros."""
    primitivas = []

    # Leque de 24 retas saindo do centro, cobrindo todos os angulos.
    cx, cy, raio_leque = 100.0, 80.0, 60.0
    for k in range(24):
        ang = 2.0 * math.pi * k / 24.0
        x2 = cx + raio_leque * math.cos(ang)
        y2 = cy + raio_leque * math.sin(ang)
        primitivas.append(Reta(cx, cy, x2, y2, largura=1.0))

    # Retas quase horizontais e quase verticais (1 a 5 graus).
    for i, graus in enumerate((1, 3, 5)):
        rad = math.radians(graus)
        # Quase horizontal
        primitivas.append(
            Reta(20, 180 + i * 10, 180, 180 + i * 10 + 160 * math.tan(rad),
                 largura=1.0)
        )
        # Quase vertical
        primitivas.append(
            Reta(220 + i * 10, 160, 220 + i * 10 + 120 * math.tan(rad), 280,
                 largura=1.0)
        )

    # Circunferencias concentricas de raios pequenos a grandes.
    for raio in (3, 8, 20, 50, 120):
        primitivas.append(Circunferencia(300, 150, raio, largura=1.0))

    # Triangulo muito fino preenchido.
    primitivas.append(
        Poligono([(40, 40), (380, 48), (40, 52)], largura=1.0, preenchido=True)
    )

    # Estrela de 5 pontas preenchida (poligono concavo, regra par-impar).
    ecx, ecy, r_ext, r_int = 120.0, 220.0, 45.0, 18.0
    vertices_estrela = []
    for k in range(10):
        r = r_ext if k % 2 == 0 else r_int
        ang = -math.pi / 2.0 + math.pi * k / 5.0
        vertices_estrela.append((ecx + r * math.cos(ang), ecy + r * math.sin(ang)))
    primitivas.append(Poligono(vertices_estrela, largura=1.0, preenchido=True))

    # Poligono com vertices nao inteiros.
    primitivas.append(
        Poligono([(250.3, 240.7), (330.8, 232.1), (360.5, 285.9), (270.2, 290.4)],
                 largura=1.0, preenchido=False)
    )

    return Cena(400, 300, primitivas)
