"""Algoritmos de rasterização implementados do zero: DDA, Bresenham (reta) e
Bresenham (círculo). Todos retornam uma lista de coordenadas de pixel (x, y)."""


def dda(p1, p2):
    """Digital Differential Analyzer para retas."""
    x1, y1 = p1.x, p1.y
    x2, y2 = p2.x, p2.y

    dx = x2 - x1
    dy = y2 - y1
    passos = max(abs(dx), abs(dy))

    if passos == 0:
        return [(x1, y1)]

    incremento_x = dx / passos
    incremento_y = dy / passos

    pixels = []
    x, y = float(x1), float(y1)
    for _ in range(passos + 1):
        pixels.append((round(x), round(y)))
        x += incremento_x
        y += incremento_y
    return pixels


def bresenham_reta(p1, p2):
    """Algoritmo de Bresenham para retas, generalizado para os 8 octantes."""
    x1, y1 = p1.x, p1.y
    x2, y2 = p2.x, p2.y

    pixels = []

    dx = abs(x2 - x1)
    dy = abs(y2 - y1)
    sx = 1 if x2 >= x1 else -1
    sy = 1 if y2 >= y1 else -1

    x, y = x1, y1

    if dx >= dy:
        erro = dx / 2.0
        while x != x2:
            pixels.append((x, y))
            erro -= dy
            if erro < 0:
                y += sy
                erro += dx
            x += sx
        pixels.append((x2, y2))
    else:
        erro = dy / 2.0
        while y != y2:
            pixels.append((x, y))
            erro -= dx
            if erro < 0:
                x += sx
                erro += dy
            y += sy
        pixels.append((x2, y2))

    return pixels


def bresenham_circulo(centro, ponto_borda):
    """Algoritmo de Bresenham (ponto médio) para circunferências, usando
    simetria de 8 partes. O raio é a distância entre o centro e o ponto de borda."""
    cx, cy = centro.x, centro.y
    raio = round(((ponto_borda.x - cx) ** 2 + (ponto_borda.y - cy) ** 2) ** 0.5)

    if raio <= 0:
        return [(cx, cy)]

    pixels = []
    x = 0
    y = raio
    d = 3 - 2 * raio

    def plotar_octantes(x, y):
        pontos = [
            (cx + x, cy + y), (cx - x, cy + y),
            (cx + x, cy - y), (cx - x, cy - y),
            (cx + y, cy + x), (cx - y, cy + x),
            (cx + y, cy - x), (cx - y, cy - x),
        ]
        pixels.extend(pontos)

    while x <= y:
        plotar_octantes(x, y)
        if d < 0:
            d += 4 * x + 6
        else:
            d += 4 * (x - y) + 10
            y -= 1
        x += 1

    return pixels
