"""Modelo de dados geométrico: Ponto, Reta, Poligono, Circulo, e seleção por retângulo."""

import math

from constants import COR_OBJETO_PADRAO


class Ponto:
    def __init__(self, x, y, cor=COR_OBJETO_PADRAO, espessura=1):
        self.x = x
        self.y = y
        self.cor = cor
        self.espessura = espessura  # tamanho do marcador/traço em pixels (>=1)

    def copia(self):
        return Ponto(self.x, self.y, self.cor, self.espessura)

    def como_tupla(self):
        return (self.x, self.y)


class Reta:
    """Segmento de reta definido por dois pontos, rasterizado por DDA ou Bresenham."""

    def __init__(self, p1, p2, cor=COR_OBJETO_PADRAO, algoritmo='bresenham', espessura=1):
        self.p1 = p1
        self.p2 = p2
        self.cor = cor
        self.algoritmo = algoritmo  # 'dda' ou 'bresenham'
        self.espessura = espessura  # tamanho de cada pixel plotado, em pixels (>=1)
        # Estado de recorte (Cohen-Sutherland / Liang-Barsky), no mesmo
        # padrão usado por Poligono (ver recorte_ativo/recorte_por_aresta lá).
        self.recorte_ativo = False
        self.pontos_recortados = None  # None (fora da janela) ou (x1,y1,x2,y2)

    def pontos_extremos(self):
        return [self.p1, self.p2]


class Poligono:
    """Lista ordenada de vértices; o fechamento (última aresta ao primeiro vértice)
    é feito visualmente ao desenhar, não é duplicado na lista de vértices."""

    def __init__(self, vertices, cor=COR_OBJETO_PADRAO, espessura=1):
        self.vertices = vertices
        self.cor = cor
        self.espessura = espessura  # tamanho de cada pixel das arestas, em pixels (>=1)
        # Estado de recorte (Cohen-Sutherland / Liang-Barsky), um resultado
        # por aresta — cada aresta é recortada como uma reta independente.
        self.recorte_ativo = False
        self.recorte_por_aresta = []  # paralelo a arestas(): None ou (x1,y1,x2,y2)

    def arestas(self):
        """Retorna a lista de (p1, p2) incluindo a aresta de fechamento."""
        n = len(self.vertices)
        if n < 2:
            return []
        return [(self.vertices[i], self.vertices[(i + 1) % n]) for i in range(n)]

    def centroide(self):
        n = len(self.vertices)
        cx = sum(v.x for v in self.vertices) / n
        cy = sum(v.y for v in self.vertices) / n
        return cx, cy


class Circulo:
    """Circunferência definida por centro + ponto na borda (o raio é a
    distância entre os dois). Selecionável/transformável como Ponto/Reta/
    Poligono; não participa do recorte por Cohen-Sutherland/Liang-Barsky
    porque essas duas técnicas são, por definição, algoritmos de recorte de
    reta — não existe "recorte de círculo" nelas."""

    def __init__(self, centro, ponto_borda, cor=COR_OBJETO_PADRAO, espessura=1):
        self.centro = centro
        self.ponto_borda = ponto_borda
        self.cor = cor
        self.espessura = espessura


def contido_no_retangulo(pontos, rect):
    """Contenção total: o objeto só é selecionado se TODOS os seus pontos
    definidores estiverem dentro do retângulo de arraste."""
    if not pontos:
        return False
    return all(rect.collidepoint(p.x, p.y) for p in pontos)


def pontos_do_objeto(objeto):
    """Extrai a lista de pontos definidores de Ponto/Reta/Poligono/Circulo,
    para uso uniforme em seleção e transformação."""
    if isinstance(objeto, Ponto):
        return [objeto]
    if isinstance(objeto, Reta):
        return objeto.pontos_extremos()
    if isinstance(objeto, Poligono):
        return objeto.vertices
    if isinstance(objeto, Circulo):
        return [objeto.centro, objeto.ponto_borda]
    return []


def centroide_de_pontos(pontos):
    n = len(pontos)
    cx = sum(p.x for p in pontos) / n
    cy = sum(p.y for p in pontos) / n
    return cx, cy


def distancia(p1, p2):
    return math.hypot(p2.x - p1.x, p2.y - p1.y)
