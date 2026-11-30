import math

import numpy as np

from rasterizador import area, geometria
from rasterizador.area import (
    _render_centros,
    cobertura_borda,
    renderizar_area,
)
from rasterizador.framebuffer import Framebuffer
from rasterizador.primitivas import Circunferencia, Poligono, Reta


class _Cena:
    def __init__(self, primitivas):
        self.primitivas = primitivas


def test_tabela_conica_pontos_chave_e_monotonica():
    assert math.isclose(cobertura_borda(-1.0, "conico"), 1.0, abs_tol=1e-3)
    assert math.isclose(cobertura_borda(0.0, "conico"), 0.5, abs_tol=1e-3)
    assert math.isclose(cobertura_borda(1.0, "conico"), 0.0, abs_tol=1e-3)
    ds = np.linspace(-1.0, 1.0, 50)
    cov = cobertura_borda(ds, "conico")
    assert np.all(np.diff(cov) <= 1e-9)  # decrescente


def test_filtro_caixa_semiplano_ao_meio():
    assert cobertura_borda(0.0, "caixa") == 0.5


def test_disco_area_proxima_do_esperado_nos_dois_filtros():
    r, w = 20.0, 1.0
    r_efetivo = r + w / 2.0
    esperado = math.pi * r_efetivo * r_efetivo
    for filtro in ("caixa", "conico"):
        cena = _Cena([Circunferencia(30.0, 30.0, r, largura=w, preenchida=True)])
        fb = Framebuffer(60, 60)
        renderizar_area(cena, fb, filtro)
        area_total = fb.cobertura.sum()
        assert abs(area_total - esperado) / esperado < 0.02


def test_quadrado_alinhado_caixa_interior_1_exterior_0():
    # Apenas a regiao de preenchimento (sem contorno), com filtro caixa.
    vertices = [(2, 2), (8, 2), (8, 8), (2, 8)]
    fb = Framebuffer(12, 12)
    _render_centros(
        fb, Poligono(vertices).bbox(area.R_FILTRO),
        lambda c: cobertura_borda(
            geometria.distancia_com_sinal_poligono(c, vertices), "caixa"))
    assert fb.cobertura[5, 5] == 1.0   # interior
    assert fb.cobertura[0, 0] == 0.0   # exterior


def test_reta_horizontal_soma_por_coluna_perto_de_1():
    for filtro in ("caixa", "conico"):
        cena = _Cena([Reta(2.0, 5.0, 40.0, 5.0, largura=1.0)])
        fb = Framebuffer(50, 12)
        renderizar_area(cena, fb, filtro)
        somas = fb.cobertura.sum(axis=0)[5:35]
        assert np.all(somas >= 0.95) and np.all(somas <= 1.05)
