"""Tecnica 1: antialiasing por superamostragem (SSAA).

Cada pixel recebe N amostras dentro do seu quadrado. Para cada amostra
pergunta-se se o ponto esta dentro da regiao pintada pela primitiva; a
cobertura do pixel e a media dos resultados (filtro caixa). Os padroes de
amostragem (regular, jitter, rgss) e o fator s sao configuraveis.
"""
import math

import numpy as np

from . import geometria
from .primitivas import Circunferencia, Poligono, Reta

PADROES = ("regular", "jitter", "rgss")
FATORES = (1, 2, 3, 4, 6, 8)

# Faixa de linhas processada por vez, para limitar o uso de memoria.
_FAIXA = 64


def _offsets_base(fator: int, padrao: str) -> np.ndarray:
    """Deslocamentos (N, 2) em [0, 1) iguais para todos os pixels
    (padroes regular e rgss)."""
    s = fator
    ks = (np.arange(s) + 0.5) / s
    gx, gy = np.meshgrid(ks, ks)
    off = np.stack([gx.ravel(), gy.ravel()], axis=-1)  # (s*s, 2)
    if padrao == "rgss":
        ang = math.atan(0.5)  # ~26.57 graus
        c, sn = math.cos(ang), math.sin(ang)
        rot = np.array([[c, -sn], [sn, c]])
        off = ((off - 0.5) @ rot.T + 0.5) % 1.0
    return off


def _offsets_jitter(altura: int, largura: int, fator: int,
                    rng: np.random.Generator) -> np.ndarray:
    """Deslocamentos (H, W, N, 2): grade s x s com deslocamento aleatorio
    dentro de cada sub-celula, diferente por pixel."""
    s = fator
    sub_x = np.repeat(np.arange(s), s)
    sub_y = np.tile(np.arange(s), s)
    base = np.stack([sub_x, sub_y], axis=-1) / s  # (N, 2)
    u = rng.random((altura, largura, s * s, 2)) / s
    return base[None, None, :, :] + u


def _render_regiao(fb, bbox, predicado, fator: int, padrao: str,
                   rng: np.random.Generator) -> None:
    """Avalia o predicado de pertinencia na bbox e deposita a cobertura."""
    xmin, ymin, xmax, ymax = bbox
    i0 = max(0, math.floor(xmin))
    j0 = max(0, math.floor(ymin))
    i1 = min(fb.largura, math.ceil(xmax))
    j1 = min(fb.altura, math.ceil(ymax))
    if i0 >= i1 or j0 >= j1:
        return

    largura = i1 - i0
    off = None if padrao == "jitter" else _offsets_base(fator, padrao)

    for jj in range(j0, j1, _FAIXA):
        jj_fim = min(jj + _FAIXA, j1)
        altura = jj_fim - jj
        ox = i0 + np.arange(largura)
        oy = jj + np.arange(altura)
        gx, gy = np.meshgrid(ox, oy)
        origem = np.stack([gx, gy], axis=-1).astype(float)  # (H, W, 2)
        if padrao == "jitter":
            desloc = _offsets_jitter(altura, largura, fator, rng)
            coords = origem[:, :, None, :] + desloc
        else:
            coords = origem[:, :, None, :] + off[None, None, :, :]
        dentro = predicado(coords)  # (H, W, N) booleano
        cobertura = dentro.mean(axis=2).astype(np.float32)
        fb.depositar_bloco(i0, jj, cobertura)


def _depositar_primitiva(fb, prim, fator, padrao, rng) -> None:
    margem = 1.0
    if isinstance(prim, Reta):
        a = (prim.x1, prim.y1)
        b = (prim.x2, prim.y2)
        _render_regiao(fb, prim.bbox(margem),
                       lambda c: geometria.regiao_reta(c, a, b, prim.largura),
                       fator, padrao, rng)
    elif isinstance(prim, Circunferencia):
        centro = (prim.cx, prim.cy)
        if prim.preenchida:
            pred = lambda c: geometria.regiao_disco(c, centro, prim.raio, prim.largura)
        else:
            pred = lambda c: geometria.regiao_anel(c, centro, prim.raio, prim.largura)
        _render_regiao(fb, prim.bbox(margem), pred, fator, padrao, rng)
    elif isinstance(prim, Poligono):
        if prim.preenchido:
            _render_regiao(
                fb, prim.bbox(margem),
                lambda c: geometria.ponto_em_poligono(c, prim.vertices),
                fator, padrao, rng)
        _render_regiao(
            fb, prim.bbox(margem),
            lambda c: geometria.regiao_contorno_poligono(c, prim.vertices, prim.largura),
            fator, padrao, rng)
    else:
        raise ValueError(f"primitiva desconhecida: {type(prim).__name__}")


def renderizar_ssaa(cena, fb, fator: int = 4, padrao: str = "regular",
                    semente: int = 0) -> None:
    """Desenha a cena ja escalada no framebuffer usando SSAA.

    fator: numero de subdivisoes por eixo (N = fator^2 amostras por pixel).
    padrao: 'regular', 'jitter' ou 'rgss'.
    semente: semente do gerador aleatorio (so usada no padrao 'jitter').
    """
    rng = np.random.default_rng(semente)
    for prim in cena.primitivas:
        _depositar_primitiva(fb, prim, fator, padrao, rng)
