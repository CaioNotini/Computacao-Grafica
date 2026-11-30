"""Geracao de imagens comparativas, recortes ampliados, paineis e CSV de
tempos para as diferentes tecnicas, resolucoes e parametros.
"""
import csv
import os
import statistics

import numpy as np
import pygame

from .framebuffer import Framebuffer
from .renderizador import ConfigRender, amostras_por_pixel, renderizar

# Regioes de interesse em coordenadas de referencia da cena de estresse
# (nome, x, y, largura, altura). Uteis para evidenciar o aliasing.
_REGIOES = [
    ("leque", 80, 55, 45, 45),
    ("circulo_pequeno", 284, 134, 32, 32),
    ("triangulo_fino", 348, 28, 44, 44),
]

_ZOOM = 8
_REPETICOES = 3


def _variantes(fatores, padroes, filtros):
    """Lista de (nome_arquivo, ConfigRender parcial sem resolucao)."""
    vars = [("sem_aa", dict(tecnica="sem_aa"))]
    for padrao in padroes:
        for s in fatores:
            vars.append((f"ssaa_{padrao}_{s}x",
                         dict(tecnica="ssaa", fator=s, padrao=padrao)))
    for filtro in filtros:
        vars.append((f"area_{filtro}", dict(tecnica="area", filtro=filtro)))
    return vars


def _mapear_regiao(cena, largura, altura, reg):
    """Converte uma regiao de referencia para pixels da imagem final, usando a
    mesma escala e centralizacao de Cena.escalar."""
    _, rx, ry, rw, rh = (reg[0], *reg[1:])
    s = min(largura / cena.largura_ref, altura / cena.altura_ref)
    ox = (largura - cena.largura_ref * s) / 2.0
    oy = (altura - cena.altura_ref * s) / 2.0
    i0 = max(0, int(rx * s + ox))
    j0 = max(0, int(ry * s + oy))
    i1 = min(largura, int((rx + rw) * s + ox))
    j1 = min(altura, int((ry + rh) * s + oy))
    return i0, j0, i1, j1


def _superficie_de_fb(fb):
    cinza = fb.para_cinza()
    rgb = np.repeat(cinza[:, :, np.newaxis], 3, axis=2)
    return pygame.surfarray.make_surface(np.transpose(rgb, (1, 0, 2)))


def _salvar_zoom(fb, regiao_px, caminho):
    i0, j0, i1, j1 = regiao_px
    if i0 >= i1 or j0 >= j1:
        return
    recorte = Framebuffer(i1 - i0, j1 - j0)
    recorte.cobertura = fb.cobertura[j0:j1, i0:i1].copy()
    recorte.ampliar(_ZOOM).salvar_png(caminho)


def _salvar_painel(itens, caminho):
    """Monta um PNG unico com as variantes lado a lado e um rotulo por
    variante. `itens` e uma lista de (rotulo, Framebuffer)."""
    pygame.font.init()
    fonte = pygame.font.SysFont("Segoe UI", 16)

    cel_larg = 280
    rotulo_alt = 24
    margem = 8
    colunas = 3
    linhas = (len(itens) + colunas - 1) // colunas

    # Altura da celula proporcional a primeira imagem.
    fb0 = itens[0][1]
    cel_alt = int(cel_larg * fb0.altura / fb0.largura)
    larg_total = colunas * cel_larg + (colunas + 1) * margem
    alt_total = linhas * (cel_alt + rotulo_alt + margem) + margem

    painel = pygame.Surface((larg_total, alt_total))
    painel.fill((255, 255, 255))

    for idx, (rotulo, fb) in enumerate(itens):
        col = idx % colunas
        lin = idx // colunas
        x = margem + col * (cel_larg + margem)
        y = margem + lin * (cel_alt + rotulo_alt + margem)
        texto = fonte.render(rotulo, True, (31, 41, 55))
        painel.blit(texto, (x, y))
        img = pygame.transform.scale(_superficie_de_fb(fb), (cel_larg, cel_alt))
        painel.blit(img, (x, y + rotulo_alt))

    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    pygame.image.save(painel, caminho)


def comparar(cena, resolucoes, fatores, padroes, filtros, saida_dir,
             repeticoes=_REPETICOES):
    """Gera imagens, recortes ampliados, paineis e tempos.csv para cada
    resolucao. Retorna a lista de linhas do CSV."""
    linhas_csv = []
    for (largura, altura) in resolucoes:
        nome_res = f"{largura}x{altura}"
        dir_res = os.path.join(saida_dir, nome_res)
        os.makedirs(dir_res, exist_ok=True)
        regioes_px = [(r[0], _mapear_regiao(cena, largura, altura, r))
                      for r in _REGIOES]
        itens_painel = []

        for nome, parcial in _variantes(fatores, padroes, filtros):
            config = ConfigRender(largura=largura, altura=altura, **parcial)
            tempos = []
            fb = None
            for _ in range(repeticoes):
                fb, t = renderizar(cena, config)
                tempos.append(t)
            tempo = statistics.median(tempos)

            fb.salvar_png(os.path.join(dir_res, f"{nome}.png"))
            for nome_reg, reg_px in regioes_px:
                _salvar_zoom(fb, reg_px,
                             os.path.join(dir_res, f"zoom_{nome_reg}_{nome}.png"))
            itens_painel.append((nome, fb))

            linhas_csv.append({
                "resolucao": nome_res,
                "tecnica": config.tecnica,
                "fator": config.fator if config.tecnica == "ssaa" else "",
                "padrao": config.padrao if config.tecnica == "ssaa" else "",
                "filtro": config.filtro if config.tecnica == "area" else "",
                "tempo_s": f"{tempo:.6f}",
                "amostras_por_pixel": amostras_por_pixel(config),
            })

        _salvar_painel(itens_painel, os.path.join(dir_res, "painel.png"))

    caminho_csv = os.path.join(saida_dir, "tempos.csv")
    os.makedirs(saida_dir, exist_ok=True)
    with open(caminho_csv, "w", newline="", encoding="utf-8") as f:
        campos = ["resolucao", "tecnica", "fator", "padrao", "filtro",
                  "tempo_s", "amostras_por_pixel"]
        escritor = csv.DictWriter(f, fieldnames=campos)
        escritor.writeheader()
        escritor.writerows(linhas_csv)

    return linhas_csv
