"""Tecnica 1: antialiasing por superamostragem (SSAA).

Cada pixel recebe N amostras dentro do seu quadrado. Para cada amostra
pergunta-se se o ponto esta dentro da regiao pintada pela primitiva; a
cobertura do pixel e a media dos resultados (filtro caixa). Os padroes de
amostragem (regular, jitter, rgss) e o fator s sao configuraveis.

Otimizacao (ver plano, Fase 4): a maioria dos pixels esta inteiramente dentro
ou inteiramente fora da regiao. Classificamos cada pixel pela distancia com
sinal d no seu centro: d < -sqrt(2)/2 -> cobertura 1; d > sqrt(2)/2 ->
cobertura 0; so os pixels de borda (|d| <= sqrt(2)/2) recebem as amostras. Como
nenhuma amostra sai do quadrado do pixel (todos os padroes geram offsets em
(0, 1)), o atalho e exato: o resultado e identico ao da amostragem ingenua.
"""
import math

import numpy as np

from . import geometria
from .primitivas import Circunferencia, Poligono, Reta

PADROES = ("regular", "jitter", "rgss")
FATORES = (1, 2, 3, 4, 6, 8)

# Faixa de linhas processada por vez, para limitar o uso de memoria.
_FAIXA = 64
# Metade da diagonal do pixel: raio que contem todo o quadrado do pixel.
_L = math.sqrt(2.0) / 2.0
# Mantem os offsets estritamente dentro do quadrado (0, 1).
_EPS = 1e-7


def _offsets_base(fator: int, padrao: str) -> np.ndarray:
    """Deslocamentos (N, 2) em (0, 1) iguais para todos os pixels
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
    return np.clip(off, _EPS, 1.0 - _EPS)


def _offsets_jitter(altura: int, largura: int, fator: int,
                    rng: np.random.Generator) -> np.ndarray:
    """Deslocamentos (H, W, N, 2) em (0, 1): grade s x s com deslocamento
    aleatorio dentro de cada sub-celula, diferente por pixel."""
    s = fator
    sub_x = np.repeat(np.arange(s), s)
    sub_y = np.tile(np.arange(s), s)
    base = np.stack([sub_x, sub_y], axis=-1) / s  # (N, 2)
    u = rng.random((altura, largura, s * s, 2)) / s
    return np.clip(base[None, None, :, :] + u, _EPS, 1.0 - _EPS)


def _coords_da_faixa(origem, i0, jj, altura, largura, fator, padrao, off, rng):
    """Coordenadas (H, W, N, 2) das amostras. Consome o rng (no padrao jitter)
    sempre uma vez por faixa, para que a sequencia aleatoria seja a mesma nas
    versoes ingenua e otimizada."""
    if padrao == "jitter":
        desloc = _offsets_jitter(altura, largura, fator, rng)
        return origem[:, :, None, :] + desloc
    return origem[:, :, None, :] + off[None, None, :, :]


def _faixas(fb, bbox):
    """Itera as faixas da bbox recortada a imagem, devolvendo
    (i0, jj, H, W, origem)."""
    xmin, ymin, xmax, ymax = bbox
    i0 = max(0, math.floor(xmin))
    j0 = max(0, math.floor(ymin))
    i1 = min(fb.largura, math.ceil(xmax))
    j1 = min(fb.altura, math.ceil(ymax))
    if i0 >= i1 or j0 >= j1:
        return
    largura = i1 - i0
    for jj in range(j0, j1, _FAIXA):
        jj_fim = min(jj + _FAIXA, j1)
        altura = jj_fim - jj
        ox = i0 + np.arange(largura)
        oy = jj + np.arange(altura)
        gx, gy = np.meshgrid(ox, oy)
        origem = np.stack([gx, gy], axis=-1).astype(float)  # (H, W, 2)
        yield i0, jj, altura, largura, origem


def _render_camada(fb, bbox, predicado, sdf, fator, padrao, rng) -> None:
    """Versao otimizada: classifica pixels por distancia com sinal e so amostra
    os de borda."""
    off = None if padrao == "jitter" else _offsets_base(fator, padrao)
    for i0, jj, altura, largura, origem in _faixas(fb, bbox):
        coords = _coords_da_faixa(origem, i0, jj, altura, largura, fator,
                                  padrao, off, rng)
        d = sdf(origem + 0.5)  # distancia com sinal no centro do pixel
        cobertura = np.zeros((altura, largura), dtype=np.float32)
        cobertura[d < -_L] = 1.0
        borda = np.abs(d) <= _L
        if borda.any():
            dentro = predicado(coords[borda])  # (M, N)
            cobertura[borda] = dentro.mean(axis=1).astype(np.float32)
        fb.depositar_bloco(i0, jj, cobertura)


def _render_camada_ingenua(fb, bbox, predicado, fator, padrao, rng) -> None:
    """Versao ingenua: amostra todos os pixels da bbox (sem o atalho)."""
    off = None if padrao == "jitter" else _offsets_base(fator, padrao)
    for i0, jj, altura, largura, origem in _faixas(fb, bbox):
        coords = _coords_da_faixa(origem, i0, jj, altura, largura, fator,
                                  padrao, off, rng)
        dentro = predicado(coords)  # (H, W, N)
        cobertura = dentro.mean(axis=2).astype(np.float32)
        fb.depositar_bloco(i0, jj, cobertura)


def _sdf_contorno(coords, vertices, largura):
    """Distancia com sinal ao contorno (uniao das capsulas das arestas)."""
    d = None
    n = len(vertices)
    for k in range(n):
        a = vertices[k]
        b = vertices[(k + 1) % n]
        dd = geometria.distancia_ponto_segmento(coords, a, b) - largura / 2.0
        d = dd if d is None else np.minimum(d, dd)
    return d


def _camadas(prim):
    """Camadas (bbox, predicado, sdf) de uma primitiva. O predicado responde a
    pertinencia; o sdf da a distancia com sinal (negativa dentro)."""
    margem = 1.0
    if isinstance(prim, Reta):
        a = (prim.x1, prim.y1)
        b = (prim.x2, prim.y2)
        w = prim.largura
        return [(prim.bbox(margem),
                 lambda c: geometria.regiao_reta(c, a, b, w),
                 lambda c: geometria.distancia_ponto_segmento(c, a, b) - w / 2.0)]
    if isinstance(prim, Circunferencia):
        centro = np.array([prim.cx, prim.cy])
        r, w = prim.raio, prim.largura
        if prim.preenchida:
            return [(prim.bbox(margem),
                     lambda c: geometria.regiao_disco(c, centro, r, w),
                     lambda c: np.linalg.norm(c - centro, axis=-1) - (r + w / 2.0))]
        return [(prim.bbox(margem),
                 lambda c: geometria.regiao_anel(c, centro, r, w),
                 lambda c: np.abs(np.linalg.norm(c - centro, axis=-1) - r) - w / 2.0)]
    if isinstance(prim, Poligono):
        verts, w = prim.vertices, prim.largura
        camadas = []
        if prim.preenchido:
            camadas.append((prim.bbox(margem),
                            lambda c: geometria.ponto_em_poligono(c, verts),
                            lambda c: geometria.distancia_com_sinal_poligono(c, verts)))
        camadas.append((prim.bbox(margem),
                        lambda c: geometria.regiao_contorno_poligono(c, verts, w),
                        lambda c: _sdf_contorno(c, verts, w)))
        return camadas
    raise ValueError(f"primitiva desconhecida: {type(prim).__name__}")


def renderizar_ssaa(cena, fb, fator: int = 4, padrao: str = "regular",
                    semente: int = 0) -> None:
    """Desenha a cena ja escalada no framebuffer usando SSAA otimizada.

    fator: numero de subdivisoes por eixo (N = fator^2 amostras por pixel).
    padrao: 'regular', 'jitter' ou 'rgss'.
    semente: semente do gerador aleatorio (so usada no padrao 'jitter').
    """
    rng = np.random.default_rng(semente)
    for prim in cena.primitivas:
        for bbox, predicado, sdf in _camadas(prim):
            _render_camada(fb, bbox, predicado, sdf, fator, padrao, rng)


def renderizar_ssaa_ingenuo(cena, fb, fator: int = 4, padrao: str = "regular",
                            semente: int = 0) -> None:
    """Versao ingenua (amostra todos os pixels). Mantida apenas para teste de
    equivalencia e medicao de custo."""
    rng = np.random.default_rng(semente)
    for prim in cena.primitivas:
        for bbox, predicado, _sdf in _camadas(prim):
            _render_camada_ingenua(fb, bbox, predicado, fator, padrao, rng)
