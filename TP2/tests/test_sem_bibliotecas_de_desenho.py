"""Garante que nenhum modulo de rasterizador/ usa bibliotecas de desenho de
primitivas (restricao do enunciado). O pacote pode usar pygame apenas para
arrays e gravacao de arquivo."""
import glob
import os

PROIBIDOS = ("pygame.draw", "pygame.gfxdraw", "gfxdraw", "ImageDraw", "cv2.")


def test_rasterizador_nao_usa_bibliotecas_de_desenho():
    base = os.path.join(os.path.dirname(__file__), "..", "rasterizador")
    arquivos = glob.glob(os.path.join(base, "*.py"))
    assert arquivos
    for caminho in arquivos:
        with open(caminho, encoding="utf-8") as f:
            fonte = f.read()
        for termo in PROIBIDOS:
            assert termo not in fonte, f"{termo} encontrado em {caminho}"
