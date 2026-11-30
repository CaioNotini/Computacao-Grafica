import math

import numpy as np

from rasterizador.framebuffer import Framebuffer
from rasterizador.primitivas import Circunferencia, Poligono, Reta
from rasterizador.sem_aa import (
    _preencher_poligono,
    desenhar_circunferencia,
    desenhar_reta,
)


def _pixels_acesos(fb):
    js, is_ = np.nonzero(fb.cobertura >= 1.0)
    return set(zip(is_.tolist(), js.tolist()))


def test_reta_horizontal_acende_11_pixels():
    fb = Framebuffer(20, 5)
    desenhar_reta(fb, Reta(0.0, 0.5, 10.0, 0.5, largura=1.0))
    acesos = _pixels_acesos(fb)
    assert acesos == {(i, 0) for i in range(11)}


def test_reta_diagonal_45_acende_pixels_k_k():
    fb = Framebuffer(20, 20)
    desenhar_reta(fb, Reta(0.5, 0.5, 10.5, 10.5, largura=1.0))
    acesos = _pixels_acesos(fb)
    assert acesos == {(k, k) for k in range(11)}


def test_reta_simetrica_nos_8_octantes():
    # Um destino em cada octante a partir do mesmo centro.
    cx, cy = 12.5, 12.5
    direcoes = [
        (10, 4), (4, 10), (-4, 10), (-10, 4),
        (-10, -4), (-4, -10), (4, -10), (10, -4),
    ]
    for (dx, dy) in direcoes:
        x2, y2 = cx + dx, cy + dy
        fb_ida = Framebuffer(30, 30)
        fb_volta = Framebuffer(30, 30)
        desenhar_reta(fb_ida, Reta(cx, cy, x2, y2, largura=1.0))
        desenhar_reta(fb_volta, Reta(x2, y2, cx, cy, largura=1.0))
        assert _pixels_acesos(fb_ida) == _pixels_acesos(fb_volta)


def test_circunferencia_distancia_r_mais_menos_1():
    fb = Framebuffer(60, 60)
    cx, cy, r = 30, 30, 20
    desenhar_circunferencia(fb, Circunferencia(cx + 0.0, cy + 0.0, r, largura=1.0))
    acesos = _pixels_acesos(fb)
    assert acesos  # nao vazio
    for (i, j) in acesos:
        dist = math.hypot(i - cx, j - cy)
        assert abs(dist - r) <= 1.0


def test_circunferencia_simetrica_8_octantes():
    fb = Framebuffer(60, 60)
    cx, cy, r = 30, 30, 15
    desenhar_circunferencia(fb, Circunferencia(float(cx), float(cy), r, largura=1.0))
    acesos = _pixels_acesos(fb)
    for (i, j) in acesos:
        di, dj = i - cx, j - cy
        for (sx, sy) in ((di, dj), (-di, dj), (di, -dj), (-di, -dj),
                         (dj, di), (-dj, di), (dj, -di), (-dj, -di)):
            assert (cx + sx, cy + sy) in acesos


def test_quadrado_preenchido_acende_36_pixels():
    fb = Framebuffer(12, 12)
    _preencher_poligono(fb, [(2, 2), (8, 2), (8, 8), (2, 8)])
    assert int((fb.cobertura >= 1.0).sum()) == 36


def test_pentagrama_nao_preenche_o_centro():
    # Cinco pontas ligadas na ordem de estrela (poligono auto-intersectante).
    cx, cy, r = 30.0, 30.0, 20.0
    pontos = []
    for k in range(5):
        ang = -math.pi / 2.0 + 2.0 * math.pi * k / 5.0
        pontos.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    ordem_estrela = [pontos[0], pontos[2], pontos[4], pontos[1], pontos[3]]

    fb = Framebuffer(60, 60)
    _preencher_poligono(fb, ordem_estrela)
    # O centro do pentagrama fica vazio pela regra par-impar.
    assert fb.cobertura[30, 30] == 0.0
    # Mas as pontas (regioes triangulares) sao preenchidas: ha pixels acesos.
    assert int((fb.cobertura >= 1.0).sum()) > 0
