import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402

from ui.app import App  # noqa: E402


def test_app_monta_e_desenha_sem_erro():
    app = App()
    app.desenhar(mouse=(-1, -1))
    assert app.tela.get_size() == (1280, 720)
    # a cena demo foi renderizada
    assert app.superficie_cena.get_size() == (400, 300)
    pygame.quit()


def test_troca_de_tecnica_muda_parametros_contextuais():
    app = App()
    assert app._tecnica_atual() == 0  # Sem AA
    # clicar no terco do meio do segmented de tecnica seleciona SSAA
    r = app.seg_tecnica.rect
    app._clique((r.x + r.width // 2, r.centery))
    assert app._tecnica_atual() == 1  # SSAA
    app.desenhar(mouse=(-1, -1))
    pygame.quit()


def test_chips_de_fator_cabem_em_uma_linha():
    app = App()
    linhas = {r.y for r in app.chips_fator.rects}
    assert len(linhas) == 1
    pygame.quit()
