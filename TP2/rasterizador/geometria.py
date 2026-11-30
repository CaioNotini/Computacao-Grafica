"""Funcoes geometricas puras usadas pelas tecnicas de antialiasing.

Todas aceitam arrays numpy de pontos (ultimo eixo com tamanho 2) e tambem
pontos escalares (shape (2,)). As funcoes de pertinencia respondem "este ponto
esta dentro da regiao pintada pela primitiva?" e sao usadas pela
superamostragem (Fase 4).
"""
import numpy as np


def distancia_ponto_segmento(p, a, b):
    """Distancia euclidiana de cada ponto p ao segmento a-b (vetorizada)."""
    p = np.asarray(p, dtype=float)
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    ab = b - a
    ap = p - a
    denom = float(ab @ ab)
    if denom == 0.0:
        return np.linalg.norm(p - a, axis=-1)
    t = (ap * ab).sum(axis=-1) / denom
    t = np.clip(t, 0.0, 1.0)
    proj = a + t[..., None] * ab
    return np.linalg.norm(p - proj, axis=-1)


def ponto_em_poligono(p, vertices):
    """Teste de ponto em poligono por ray casting com regra par-impar
    (vetorizado)."""
    p = np.asarray(p, dtype=float)
    x = p[..., 0]
    y = p[..., 1]
    dentro = np.zeros(np.shape(x), dtype=bool)
    n = len(vertices)
    j = n - 1
    with np.errstate(divide="ignore", invalid="ignore"):
        for i in range(n):
            xi, yi = vertices[i]
            xj, yj = vertices[j]
            cruza = (yi > y) != (yj > y)
            x_int = (xj - xi) * (y - yi) / (yj - yi) + xi
            dentro ^= cruza & (x < x_int)
            j = i
    return dentro


def regiao_reta(p, a, b, largura):
    """Capsula: pontos a no maximo largura/2 do segmento a-b."""
    return distancia_ponto_segmento(p, a, b) <= largura / 2.0


def regiao_anel(p, centro, raio, largura):
    """Anel: pontos cuja distancia ao centro esta a largura/2 do raio."""
    p = np.asarray(p, dtype=float)
    centro = np.asarray(centro, dtype=float)
    d = np.linalg.norm(p - centro, axis=-1)
    return np.abs(d - raio) <= largura / 2.0


def regiao_disco(p, centro, raio, largura):
    """Disco: pontos dentro do circulo de raio (raio + largura/2)."""
    p = np.asarray(p, dtype=float)
    centro = np.asarray(centro, dtype=float)
    d = np.linalg.norm(p - centro, axis=-1)
    return d <= raio + largura / 2.0


def distancia_com_sinal_poligono(p, vertices):
    """Distancia com sinal ao contorno do poligono: negativa dentro, positiva
    fora (vetorizada). Usa a menor distancia as arestas e o teste par-impar
    para o sinal."""
    p = np.asarray(p, dtype=float)
    n = len(vertices)
    dmin = None
    for k in range(n):
        a = vertices[k]
        b = vertices[(k + 1) % n]
        d = distancia_ponto_segmento(p, a, b)
        dmin = d if dmin is None else np.minimum(dmin, d)
    dentro = ponto_em_poligono(p, vertices)
    return np.where(dentro, -dmin, dmin)


def regiao_contorno_poligono(p, vertices, largura):
    """Uniao das capsulas de cada aresta do poligono (fechamento implicito)."""
    p = np.asarray(p, dtype=float)
    dentro = np.zeros(p.shape[:-1], dtype=bool)
    n = len(vertices)
    for k in range(n):
        a = vertices[k]
        b = vertices[(k + 1) % n]
        dentro |= regiao_reta(p, a, b, largura)
    return dentro
