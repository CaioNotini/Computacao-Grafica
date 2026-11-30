"""Recorte (clipping) de segmentos de reta contra uma janela retangular:
Cohen-Sutherland (códigos de região) e Liang-Barsky (equação paramétrica).

Ambas as funções recebem p1, p2 (Ponto) e uma janela (xmin, ymin, xmax, ymax)
e devolvem uma tupla (x1, y1, x2, y2) com o segmento recortado, ou None se o
segmento estiver inteiramente fora da janela.
"""

DENTRO = 0
ESQUERDA = 1
DIREITA = 2
BAIXO = 4
CIMA = 8


def _codigo_regiao(x, y, janela):
    xmin, ymin, xmax, ymax = janela
    codigo = DENTRO
    if x < xmin:
        codigo |= ESQUERDA
    elif x > xmax:
        codigo |= DIREITA
    if y < ymin:
        codigo |= CIMA
    elif y > ymax:
        codigo |= BAIXO
    return codigo


def cohen_sutherland(p1, p2, janela):
    xmin, ymin, xmax, ymax = janela
    x1, y1 = float(p1.x), float(p1.y)
    x2, y2 = float(p2.x), float(p2.y)

    codigo1 = _codigo_regiao(x1, y1, janela)
    codigo2 = _codigo_regiao(x2, y2, janela)

    while True:
        if codigo1 == 0 and codigo2 == 0:
            return (round(x1), round(y1), round(x2), round(y2))
        if codigo1 & codigo2:
            return None

        codigo_fora = codigo1 if codigo1 != 0 else codigo2

        if codigo_fora & CIMA:
            x = x1 + (x2 - x1) * (ymin - y1) / (y2 - y1)
            y = ymin
        elif codigo_fora & BAIXO:
            x = x1 + (x2 - x1) * (ymax - y1) / (y2 - y1)
            y = ymax
        elif codigo_fora & DIREITA:
            y = y1 + (y2 - y1) * (xmax - x1) / (x2 - x1)
            x = xmax
        else:  # ESQUERDA
            y = y1 + (y2 - y1) * (xmin - x1) / (x2 - x1)
            x = xmin

        if codigo_fora == codigo1:
            x1, y1 = x, y
            codigo1 = _codigo_regiao(x1, y1, janela)
        else:
            x2, y2 = x, y
            codigo2 = _codigo_regiao(x2, y2, janela)


def liang_barsky(p1, p2, janela):
    xmin, ymin, xmax, ymax = janela
    x1, y1 = float(p1.x), float(p1.y)
    x2, y2 = float(p2.x), float(p2.y)

    dx = x2 - x1
    dy = y2 - y1

    t0, t1 = 0.0, 1.0

    p = [-dx, dx, -dy, dy]
    q = [x1 - xmin, xmax - x1, y1 - ymin, ymax - y1]

    for i in range(4):
        if p[i] == 0:
            if q[i] < 0:
                return None  # paralelo à borda e fora da janela
            continue

        r = q[i] / p[i]
        if p[i] < 0:
            if r > t1:
                return None
            if r > t0:
                t0 = r
        else:
            if r < t0:
                return None
            if r < t1:
                t1 = r

    if t0 > t1:
        return None

    novo_x1 = x1 + t0 * dx
    novo_y1 = y1 + t0 * dy
    novo_x2 = x1 + t1 * dx
    novo_y2 = y1 + t1 * dy

    return (round(novo_x1), round(novo_y1), round(novo_x2), round(novo_y2))
