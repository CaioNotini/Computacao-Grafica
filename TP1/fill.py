"""Preenchimento de polígono: Flood Fill e Boundary Fill, ambos iterativos
(pilha explícita) para não esbarrar no limite de recursão do Python em áreas grandes."""


def flood_fill(obter_pixel, definir_pixel, x, y, limites, cor_preenchimento, cor_alvo=None):
    """Preenche por substituição de cor: todo pixel conectado com a mesma cor
    do pixel semente (cor_alvo) é repintado com cor_preenchimento."""
    largura, altura = limites

    if cor_alvo is None:
        cor_alvo = obter_pixel(x, y)

    if cor_alvo == cor_preenchimento:
        return

    pilha = [(x, y)]
    visitados = set()

    while pilha:
        px, py = pilha.pop()
        if (px, py) in visitados:
            continue
        if px < 0 or py < 0 or px >= largura or py >= altura:
            continue
        if obter_pixel(px, py) != cor_alvo:
            continue

        definir_pixel(px, py, cor_preenchimento)
        visitados.add((px, py))

        pilha.append((px + 1, py))
        pilha.append((px - 1, py))
        pilha.append((px, py + 1))
        pilha.append((px, py - 1))


def boundary_fill(obter_pixel, definir_pixel, x, y, limites, cor_preenchimento, cor_borda):
    """Preenche até encontrar uma borda de cor_borda: qualquer pixel que não
    seja a cor da borda nem já a cor de preenchimento é repintado."""
    largura, altura = limites

    pilha = [(x, y)]
    visitados = set()

    while pilha:
        px, py = pilha.pop()
        if (px, py) in visitados:
            continue
        if px < 0 or py < 0 or px >= largura or py >= altura:
            continue

        cor_atual = obter_pixel(px, py)
        if cor_atual == cor_borda or cor_atual == cor_preenchimento:
            continue

        definir_pixel(px, py, cor_preenchimento)
        visitados.add((px, py))

        pilha.append((px + 1, py))
        pilha.append((px - 1, py))
        pilha.append((px, py + 1))
        pilha.append((px, py - 1))
