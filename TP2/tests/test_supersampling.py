import math

import numpy as np

from rasterizador import geometria
from rasterizador.cena import cena_estresse
from rasterizador.framebuffer import Framebuffer
from rasterizador.primitivas import Circunferencia, Poligono, Reta
from rasterizador.supersampling import (
    _offsets_base,
    _offsets_jitter,
    _render_camada_ingenua,
    renderizar_ssaa,
    renderizar_ssaa_ingenuo,
)


class _Cena:
    def __init__(self, primitivas):
        self.primitivas = primitivas


def _preencher(fb, vertices, fator=4, padrao="regular"):
    # Deposita apenas a regiao de preenchimento (sem o contorno), que e o alvo
    # dos testes de borda do plano.
    pol = Poligono(vertices)
    _render_camada_ingenua(fb, pol.bbox(1.0),
                           lambda c: geometria.ponto_em_poligono(c, vertices),
                           fator, padrao, np.random.default_rng(0))


def test_quadrado_alinhado_so_tem_0_ou_1():
    fb = Framebuffer(12, 12)
    _preencher(fb, [(2, 2), (8, 2), (8, 8), (2, 8)])
    vals = np.unique(fb.cobertura)
    assert set(np.round(vals, 6).tolist()).issubset({0.0, 1.0})


def test_semiplano_corta_coluna_ao_meio():
    fb = Framebuffer(12, 12)
    # Borda vertical direita em x = 10.5: a coluna 10 fica meio coberta.
    _preencher(fb, [(0, 0), (10.5, 0), (10.5, 10), (0, 10)])
    # Linhas 0..9, coluna 10: cobertura 0.5.
    assert np.allclose(fb.cobertura[0:10, 10], 0.5)


def test_reta_horizontal_soma_por_coluna_perto_de_1():
    fb = Framebuffer(50, 12)
    cena = _Cena([Reta(2.0, 5.0, 40.0, 5.0, largura=1.0)])
    renderizar_ssaa(cena, fb, fator=4, padrao="regular")
    somas = fb.cobertura.sum(axis=0)[5:35]
    assert np.all(somas >= 0.95) and np.all(somas <= 1.05)


def test_area_do_disco_proxima_de_pi_r2():
    r = 20.0
    fb = Framebuffer(60, 60)
    cena = _Cena([Circunferencia(30.0, 30.0, r, largura=1.0, preenchida=True)])
    renderizar_ssaa(cena, fb, fator=4, padrao="regular")
    area = fb.cobertura.sum()
    r_efetivo = r + 1.0 / 2.0
    esperado = math.pi * r_efetivo * r_efetivo
    assert abs(area - esperado) / esperado < 0.02


def test_jitter_mesma_semente_gera_imagens_identicas():
    cena = _Cena([Circunferencia(30.0, 30.0, 20.0, largura=2.0)])
    fb1 = Framebuffer(60, 60)
    fb2 = Framebuffer(60, 60)
    renderizar_ssaa(cena, fb1, fator=4, padrao="jitter", semente=7)
    renderizar_ssaa(cena, fb2, fator=4, padrao="jitter", semente=7)
    assert np.array_equal(fb1.cobertura, fb2.cobertura)


def test_jitter_sementes_diferentes_mudam_a_imagem():
    cena = _Cena([Circunferencia(30.0, 30.0, 20.0, largura=2.0)])
    fb1 = Framebuffer(60, 60)
    fb2 = Framebuffer(60, 60)
    renderizar_ssaa(cena, fb1, fator=4, padrao="jitter", semente=1)
    renderizar_ssaa(cena, fb2, fator=4, padrao="jitter", semente=2)
    assert not np.array_equal(fb1.cobertura, fb2.cobertura)


def test_amostras_estritamente_dentro_do_pixel():
    for fator in (1, 2, 3, 4, 6, 8):
        for padrao in ("regular", "rgss"):
            off = _offsets_base(fator, padrao)
            assert np.all(off > 0.0) and np.all(off < 1.0)
        jit = _offsets_jitter(5, 7, fator, np.random.default_rng(0))
        assert np.all(jit > 0.0) and np.all(jit < 1.0)


def test_otimizada_identica_a_ingenua():
    cena = cena_estresse().escalar(200, 150)
    for padrao in ("regular", "jitter", "rgss"):
        for fator in (2, 4):
            fb_otim = Framebuffer(200, 150)
            fb_ing = Framebuffer(200, 150)
            renderizar_ssaa(cena, fb_otim, fator, padrao, semente=3)
            renderizar_ssaa_ingenuo(cena, fb_ing, fator, padrao, semente=3)
            assert np.allclose(fb_otim.cobertura, fb_ing.cobertura, atol=1e-6), \
                f"divergiu em padrao={padrao} fator={fator}"
