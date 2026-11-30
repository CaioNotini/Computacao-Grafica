"""Rasterizacao sem antialiasing.

Algoritmos inteiros: cada pixel recebe cobertura 0 ou 1. As coordenadas
continuas das primitivas sao mapeadas para pixels por floor (o pixel que
contem o ponto). Usa Bresenham para retas, ponto medio para circunferencias e
scanline com tabela de arestas ativas (regra par-impar) para o preenchimento
de poligonos.
"""
import math

from .primitivas import Circunferencia, Poligono, Reta


def _bresenham(i0: int, j0: int, i1: int, j1: int):
    """Pontos inteiros do segmento (i0,j0)-(i1,j1) pelos 8 octantes, com
    aritmetica inteira. Produz o mesmo conjunto nos dois sentidos."""
    pontos = []
    di = abs(i1 - i0)
    dj = abs(j1 - j0)
    si = 1 if i0 < i1 else -1
    sj = 1 if j0 < j1 else -1
    err = di - dj
    i, j = i0, j0
    while True:
        pontos.append((i, j))
        if i == i1 and j == j1:
            break
        e2 = 2 * err
        if e2 > -dj:
            err -= dj
            i += si
        if e2 < di:
            err += di
            j += sj
    return pontos


def _deslocamentos(largura: float):
    """Deslocamentos inteiros centrados para um pincel de `largura` pixels."""
    w = max(1, round(largura))
    metade = w // 2
    return [k - metade for k in range(w)]


def desenhar_reta(fb, reta: Reta) -> None:
    """Rasteriza a reta por Bresenham; se largura > 1, aplica um pincel
    perpendicular ao eixo dominante."""
    i0, j0 = math.floor(reta.x1), math.floor(reta.y1)
    i1, j1 = math.floor(reta.x2), math.floor(reta.y2)
    pontos = _bresenham(i0, j0, i1, j1)

    w = max(1, round(reta.largura))
    if w == 1:
        for (i, j) in pontos:
            fb.depositar(i, j, 1.0)
        return

    # Espessura > 1: pincel perpendicular ao eixo dominante.
    dominante_x = abs(i1 - i0) >= abs(j1 - j0)
    offs = _deslocamentos(reta.largura)
    for (i, j) in pontos:
        for off in offs:
            if dominante_x:
                fb.depositar(i, j + off, 1.0)
            else:
                fb.depositar(i + off, j, 1.0)


def _pontos_circulo(ic: int, jc: int, r: int):
    """Pontos do circulo de raio r pelo algoritmo do ponto medio, com simetria
    de 8 octantes."""
    pontos = []
    x = 0
    y = r
    d = 1 - r
    while x <= y:
        for (sx, sy) in (
            (x, y), (-x, y), (x, -y), (-x, -y),
            (y, x), (-y, x), (y, -x), (-y, -x),
        ):
            pontos.append((ic + sx, jc + sy))
        if d < 0:
            d += 2 * x + 3
        else:
            d += 2 * (x - y) + 5
            y -= 1
        x += 1
    return pontos


def _extremos_por_linha(ic: int, jc: int, r: int):
    """Mapeia cada linha j para o maior deslocamento horizontal do circulo
    de raio r (metade da largura da linha coberta)."""
    ext = {}
    for (i, j) in _pontos_circulo(ic, jc, r):
        dx = abs(i - ic)
        if j not in ext or dx > ext[j]:
            ext[j] = dx
    return ext


def _preencher_disco(fb, ic: int, jc: int, r: int) -> None:
    for j, dx in _extremos_por_linha(ic, jc, r).items():
        for i in range(ic - dx, ic + dx + 1):
            fb.depositar(i, j, 1.0)


def desenhar_circunferencia(fb, circ: Circunferencia) -> None:
    """Rasteriza a circunferencia pelo ponto medio; preenchida vira disco e,
    com largura > 1, preenche a faixa do anel entre os raios externo e interno."""
    ic, jc = math.floor(circ.cx), math.floor(circ.cy)
    r = round(circ.raio)
    if r < 0:
        return
    w = max(1, round(circ.largura))

    if circ.preenchida:
        _preencher_disco(fb, ic, jc, r)
        return

    if w == 1:
        for (i, j) in _pontos_circulo(ic, jc, r):
            fb.depositar(i, j, 1.0)
        return

    # Anel de espessura w: preenche a faixa entre os raios externo e interno.
    r_out = round(circ.raio + w / 2.0)
    r_in = round(circ.raio - w / 2.0)
    ext_out = _extremos_por_linha(ic, jc, r_out)
    ext_in = _extremos_por_linha(ic, jc, r_in) if r_in > 0 else {}
    for j, dxo in ext_out.items():
        dxi = ext_in.get(j)
        if dxi is None:
            # Linha fora do circulo interno: preenche todo o intervalo externo.
            for i in range(ic - dxo, ic + dxo + 1):
                fb.depositar(i, j, 1.0)
        else:
            for i in range(ic - dxo, ic - dxi + 1):
                fb.depositar(i, j, 1.0)
            for i in range(ic + dxi, ic + dxo + 1):
                fb.depositar(i, j, 1.0)


def _preencher_poligono(fb, vertices) -> None:
    """Preenchimento por scanline com tabela de arestas ativas (AET) e regra
    par-impar. Amostra cada linha no centro do pixel (y = j + 0.5) e usa a
    convencao semiaberta [ymin, ymax) nas arestas."""
    n = len(vertices)
    if n < 3:
        return

    # Tabela de arestas: (ymin, ymax, x_em_ymin, inclinacao_inversa).
    arestas = []
    for k in range(n):
        x1, y1 = vertices[k]
        x2, y2 = vertices[(k + 1) % n]
        if y1 == y2:
            continue  # arestas horizontais nao contam
        if y1 < y2:
            arestas.append((y1, y2, x1, (x2 - x1) / (y2 - y1)))
        else:
            arestas.append((y2, y1, x2, (x1 - x2) / (y1 - y2)))
    if not arestas:
        return
    arestas.sort(key=lambda e: e[0])

    j_ini = math.floor(min(e[0] for e in arestas))
    j_fim = math.ceil(max(e[1] for e in arestas))

    idx = 0
    ativas = []  # [ymax, x_atual, inclinacao_inversa]
    for j in range(j_ini, j_fim + 1):
        y = j + 0.5
        while idx < len(arestas) and arestas[idx][0] <= y:
            ymin_e, ymax_e, x0, m = arestas[idx]
            ativas.append([ymax_e, x0 + (y - ymin_e) * m, m])
            idx += 1
        ativas = [e for e in ativas if e[0] > y]
        if not ativas:
            continue
        xs = sorted(e[1] for e in ativas)
        for p in range(0, len(xs) - 1, 2):
            xa, xb = xs[p], xs[p + 1]
            i_ini = math.ceil(xa - 0.5)
            i_fim = math.ceil(xb - 0.5) - 1
            for i in range(i_ini, i_fim + 1):
                fb.depositar(i, j, 1.0)
        for e in ativas:
            e[1] += e[2]


def _desenhar_contorno_poligono(fb, pol: Poligono) -> None:
    n = len(pol.vertices)
    for k in range(n):
        x1, y1 = pol.vertices[k]
        x2, y2 = pol.vertices[(k + 1) % n]
        desenhar_reta(fb, Reta(x1, y1, x2, y2, pol.largura))


def desenhar_poligono(fb, pol: Poligono) -> None:
    """Desenha o poligono: quando preenchido, aplica o scanline par-impar e,
    em seguida, o contorno (Bresenham em cada aresta)."""
    if pol.preenchido:
        _preencher_poligono(fb, pol.vertices)
    _desenhar_contorno_poligono(fb, pol)


def renderizar_sem_aa(cena, fb) -> None:
    """Desenha a cena ja escalada no framebuffer, na ordem das primitivas."""
    for prim in cena.primitivas:
        if isinstance(prim, Reta):
            desenhar_reta(fb, prim)
        elif isinstance(prim, Circunferencia):
            desenhar_circunferencia(fb, prim)
        elif isinstance(prim, Poligono):
            desenhar_poligono(fb, prim)
        else:
            raise ValueError(f"primitiva desconhecida: {type(prim).__name__}")
