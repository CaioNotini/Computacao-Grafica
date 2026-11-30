import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402

from rasterizador.primitivas import Circunferencia, Poligono, Reta  # noqa: E402
from ui.app import App  # noqa: E402


def _nova_app_vazia():
    app = App()
    app._limpar()  # cena vazia com referencia = resolucao atual (s = 1)
    return app


def _clicar_cena(app, x, y):
    app._clique(app._cena_para_tela((x, y)))


def test_app_monta_e_desenha_sem_erro():
    app = App()
    app.desenhar(mouse=(-1, -1))
    assert app.tela.get_size() == (1280, 720)
    # resolucao padrao 200x150
    assert app.superficie_cena.get_size() == (200, 150)
    pygame.quit()


def test_troca_de_tecnica_muda_parametros_contextuais():
    app = App()
    assert app._tecnica_atual() == 0
    r = app.seg_tecnica.rect
    app._clique((r.x + r.width // 2, r.centery))
    assert app._tecnica_atual() == 1
    app.desenhar(mouse=(-1, -1))
    pygame.quit()


def test_conversao_tela_cena_ida_e_volta():
    app = _nova_app_vazia()
    for ponto in [(10.0, 20.0), (100.0, 75.0), (199.0, 149.0)]:
        tela = app._cena_para_tela(ponto)
        volta = app._tela_para_cena(tela)
        assert volta is not None
        assert abs(volta[0] - ponto[0]) < 1e-6
        assert abs(volta[1] - ponto[1]) < 1e-6
    # fora da imagem retorna None (clique no painel)
    assert app._tela_para_cena((10, 10)) is None
    pygame.quit()


def test_criar_reta_por_dois_cliques():
    app = _nova_app_vazia()
    app.seg_desenho.selecionado = 0
    _clicar_cena(app, 10, 20)
    _clicar_cena(app, 50, 60)
    assert len(app.cena.primitivas) == 1
    reta = app.cena.primitivas[0]
    assert isinstance(reta, Reta)
    assert abs(reta.x1 - 10) < 1e-6 and abs(reta.y2 - 60) < 1e-6
    pygame.quit()


def test_criar_circulo_por_centro_e_borda():
    app = _nova_app_vazia()
    app.seg_desenho.selecionado = 1
    app.chk_preenchido.marcada = True
    _clicar_cena(app, 100, 75)
    _clicar_cena(app, 120, 75)
    assert len(app.cena.primitivas) == 1
    circ = app.cena.primitivas[0]
    assert isinstance(circ, Circunferencia)
    assert abs(circ.raio - 20) < 1e-6
    assert circ.preenchida is True
    pygame.quit()


def test_criar_poligono_e_fechar_no_primeiro_vertice():
    app = _nova_app_vazia()
    app.seg_desenho.selecionado = 2
    vertices = [(20, 20), (80, 30), (50, 70)]
    for (x, y) in vertices:
        _clicar_cena(app, x, y)
    assert len(app.cena.primitivas) == 0  # ainda em construcao
    # clicar perto do primeiro vertice fecha
    _clicar_cena(app, 20, 20)
    assert len(app.cena.primitivas) == 1
    pol = app.cena.primitivas[0]
    assert isinstance(pol, Poligono)
    assert len(pol.vertices) == 3
    pygame.quit()


def test_botao_fechar_poligono():
    app = _nova_app_vazia()
    app.seg_desenho.selecionado = 2
    for (x, y) in [(20, 20), (80, 30), (50, 70), (30, 60)]:
        _clicar_cena(app, x, y)
    app._fechar_poligono()
    assert len(app.cena.primitivas) == 1
    assert len(app.cena.primitivas[0].vertices) == 4
    pygame.quit()


def test_desfazer_remove_primitiva_e_cancela_construcao():
    app = _nova_app_vazia()
    app.seg_desenho.selecionado = 0
    _clicar_cena(app, 10, 20)
    _clicar_cena(app, 50, 60)
    assert len(app.cena.primitivas) == 1
    # construcao em andamento: desfazer cancela o ponto, nao remove a primitiva
    app.seg_desenho.selecionado = 2
    _clicar_cena(app, 30, 30)
    assert app.construcao
    app._desfazer()
    assert not app.construcao
    assert len(app.cena.primitivas) == 1
    # sem construcao: desfazer remove a ultima primitiva
    app._desfazer()
    assert len(app.cena.primitivas) == 0
    pygame.quit()


def test_chips_de_fator_cabem_em_uma_linha():
    app = App()
    linhas = {r.y for r in app.chips_fator.rects}
    assert len(linhas) == 1
    pygame.quit()
