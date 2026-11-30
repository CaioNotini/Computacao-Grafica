"""Tecnica 2: amostragem por area ponderada.

A cobertura de cada pixel e calculada analiticamente a partir da distancia com
sinal entre o centro do pixel e a borda da regiao da primitiva, aplicando um
filtro de reconstrucao. Uma unica avaliacao por pixel substitui as N amostras
do SSAA.

Filtros:
- caixa: area nao ponderada, supondo a borda localmente reta
  (cobertura = clamp(0.5 - d, 0, 1)).
- conico: filtro conico circular (estilo Gupta-Sproull) de raio R = 1, cuja
  cobertura sobre um semiplano e pre-calculada numa tabela de consulta.

Tracos (retas e aneis) sao tratados como faixa de largura w: a cobertura e a
diferenca entre a cobertura das duas bordas da faixa, o que tambem funciona
quando a largura e menor que o suporte do filtro.
"""
import math

import numpy as np

from . import geometria
from .primitivas import Circunferencia, Poligono, Reta

FILTROS = ("caixa", "conico")

R_FILTRO = 1.0


def _tabela_conica(raio=R_FILTRO, n_grade=240, n_tabela=1024):
    """Pre-calcula a cobertura do filtro conico sobre um semiplano em funcao
    da distancia com sinal d, integrando numericamente o cone. Retorna
    (ds, cobertura) com ds crescente de -raio a +raio."""
    xs = (np.arange(n_grade) + 0.5) / n_grade * (2 * raio) - raio
    dcel = (2 * raio) / n_grade
    gx, gy = np.meshgrid(xs, xs)
    rho = np.hypot(gx, gy)
    k = 3.0 / (math.pi * raio * raio)  # volume do cone normalizado para 1
    f = np.where(rho <= raio, k * (1.0 - rho / raio), 0.0)
    marginal = f.sum(axis=0) * dcel  # integral em y para cada coluna x
    total = marginal.sum() * dcel

    ds = np.linspace(-raio, raio, n_tabela)
    cobertura = np.empty(n_tabela)
    for i, d in enumerate(ds):
        # cobertura(d) = integral do filtro no semiplano {x < -d}
        cobertura[i] = marginal[xs < -d].sum() * dcel / total
    return ds, cobertura


_DS, _COB = _tabela_conica()


def cobertura_borda(d, filtro: str):
    """Cobertura de um semiplano (borda reta) a distancia com sinal d do centro
    do pixel: negativa dentro, positiva fora."""
    if filtro == "caixa":
        return np.clip(0.5 - d, 0.0, 1.0)
    if filtro == "conico":
        return np.interp(d, _DS, _COB, left=1.0, right=0.0)
    raise ValueError(f"filtro invalido: {filtro!r}")


def _cobertura_faixa(dist_eixo, largura, filtro: str):
    """Cobertura de uma faixa de largura `largura` centrada no eixo, medida
    pela distancia (nao negativa) do pixel ao eixo."""
    externa = cobertura_borda(dist_eixo - largura / 2.0, filtro)
    interna = cobertura_borda(dist_eixo + largura / 2.0, filtro)
    return externa - interna


def _render_centros(fb, bbox, cobertura_fn) -> None:
    xmin, ymin, xmax, ymax = bbox
    i0 = max(0, math.floor(xmin))
    j0 = max(0, math.floor(ymin))
    i1 = min(fb.largura, math.ceil(xmax))
    j1 = min(fb.altura, math.ceil(ymax))
    if i0 >= i1 or j0 >= j1:
        return
    xs = i0 + np.arange(i1 - i0) + 0.5
    ys = j0 + np.arange(j1 - j0) + 0.5
    gx, gy = np.meshgrid(xs, ys)
    coords = np.stack([gx, gy], axis=-1)  # (H, W, 2)
    cob = np.clip(cobertura_fn(coords), 0.0, 1.0).astype(np.float32)
    fb.depositar_bloco(i0, j0, cob)


def _cobertura_contorno(coords, pol: Poligono, filtro: str):
    n = len(pol.vertices)
    cob = None
    for k in range(n):
        a = pol.vertices[k]
        b = pol.vertices[(k + 1) % n]
        dist = geometria.distancia_ponto_segmento(coords, a, b)
        c = _cobertura_faixa(dist, pol.largura, filtro)
        cob = c if cob is None else np.maximum(cob, c)
    return cob


def _depositar_primitiva(fb, prim, filtro: str) -> None:
    margem = R_FILTRO
    if isinstance(prim, Reta):
        a = (prim.x1, prim.y1)
        b = (prim.x2, prim.y2)
        _render_centros(
            fb, prim.bbox(margem),
            lambda c: _cobertura_faixa(
                geometria.distancia_ponto_segmento(c, a, b), prim.largura, filtro))
    elif isinstance(prim, Circunferencia):
        centro = np.array([prim.cx, prim.cy])
        if prim.preenchida:
            _render_centros(
                fb, prim.bbox(margem),
                lambda c: cobertura_borda(
                    np.linalg.norm(c - centro, axis=-1) - (prim.raio + prim.largura / 2.0),
                    filtro))
        else:
            _render_centros(
                fb, prim.bbox(margem),
                lambda c: _cobertura_faixa(
                    np.abs(np.linalg.norm(c - centro, axis=-1) - prim.raio),
                    prim.largura, filtro))
    elif isinstance(prim, Poligono):
        if prim.preenchido:
            _render_centros(
                fb, prim.bbox(margem),
                lambda c: cobertura_borda(
                    geometria.distancia_com_sinal_poligono(c, prim.vertices), filtro))
        _render_centros(fb, prim.bbox(margem),
                        lambda c: _cobertura_contorno(c, prim, filtro))
    else:
        raise ValueError(f"primitiva desconhecida: {type(prim).__name__}")


def renderizar_area(cena, fb, filtro: str = "conico") -> None:
    """Desenha a cena ja escalada no framebuffer usando amostragem por area."""
    for prim in cena.primitivas:
        _depositar_primitiva(fb, prim, filtro)
