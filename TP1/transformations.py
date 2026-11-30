"""Transformações geométricas 2D: translação, rotação, escala e reflexões.

Todas as funções são não-destrutivas: recebem uma lista de Ponto e devolvem
uma NOVA lista de Ponto transformados, preservando a cor original. Isso permite
o fluxo de preview: a cada frame de arraste do slider, a transformação é
recalculada do zero a partir dos pontos ORIGINAIS (snapshot tirado ao entrar no
sub-modo), nunca a partir do resultado do frame anterior — isso evita erro de
arredondamento acumulado DURANTE um único preview em andamento. Uma vez
confirmada, a transformação grava coordenadas inteiras arredondadas no objeto;
uma sequência de várias transformações CONFIRMADAS em momentos diferentes ainda
pode acumular arredondamento entre si, como em qualquer pipeline de coordenadas
inteiras.

Rotação, escala e reflexões são aplicadas em torno do centroide do próprio
objeto selecionado (não da origem do canvas), para que a forma não "voe" para
fora da área visível ao ser transformada.
"""

import math

from geometry import Ponto, centroide_de_pontos


def transladar(pontos, dx, dy):
    return [Ponto(round(p.x + dx), round(p.y + dy), p.cor) for p in pontos]


def rotacionar(pontos, angulo_graus, centro=None):
    if centro is None:
        centro = centroide_de_pontos(pontos)
    cx, cy = centro
    rad = math.radians(angulo_graus)
    cos_a, sin_a = math.cos(rad), math.sin(rad)

    resultado = []
    for p in pontos:
        dx, dy = p.x - cx, p.y - cy
        novo_x = cx + dx * cos_a - dy * sin_a
        novo_y = cy + dx * sin_a + dy * cos_a
        resultado.append(Ponto(round(novo_x), round(novo_y), p.cor))
    return resultado


def escalar(pontos, fator, centro=None):
    if centro is None:
        centro = centroide_de_pontos(pontos)
    cx, cy = centro

    resultado = []
    for p in pontos:
        novo_x = cx + (p.x - cx) * fator
        novo_y = cy + (p.y - cy) * fator
        resultado.append(Ponto(round(novo_x), round(novo_y), p.cor))
    return resultado


def refletir_x(pontos, centro=None):
    """Reflexão em torno do eixo horizontal que passa pelo centroide."""
    if centro is None:
        centro = centroide_de_pontos(pontos)
    _, cy = centro
    return [Ponto(p.x, round(2 * cy - p.y), p.cor) for p in pontos]


def refletir_y(pontos, centro=None):
    """Reflexão em torno do eixo vertical que passa pelo centroide."""
    if centro is None:
        centro = centroide_de_pontos(pontos)
    cx, _ = centro
    return [Ponto(round(2 * cx - p.x), p.y, p.cor) for p in pontos]


def refletir_xy(pontos, centro=None):
    """Reflexão combinada X e Y (equivalente a uma rotação de 180° em torno do centroide)."""
    if centro is None:
        centro = centroide_de_pontos(pontos)
    cx, cy = centro
    return [Ponto(round(2 * cx - p.x), round(2 * cy - p.y), p.cor) for p in pontos]
