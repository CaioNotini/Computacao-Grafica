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


def test_regiao_da_lupa_recortada_nas_bordas():
    fw, fh, lado = 200, 150, 28
    # centro no meio: regiao inteira dentro
    i0, j0, l = App._regiao_fonte(fw, fh, 100, 75, lado)
    assert l == 28 and 0 <= i0 <= fw - l and 0 <= j0 <= fh - l
    # canto superior esquerdo: nao passa de 0
    i0, j0, l = App._regiao_fonte(fw, fh, 0, 0, lado)
    assert i0 == 0 and j0 == 0
    # canto inferior direito: nao passa do limite
    i0, j0, l = App._regiao_fonte(fw, fh, fw, fh, lado)
    assert i0 == fw - l and j0 == fh - l
    pygame.quit()


def test_cards_da_comparacao_usam_a_mesma_escala():
    app = App()
    app.seg_modo.selecionado = 1
    geos = app._geometria_cards()
    escalas = {g[2] for g in geos}
    tamanhos = {(g[1].width, g[1].height) for g in geos}
    assert len(escalas) == 1  # mesma escala nos tres
    assert len(tamanhos) == 1  # mesmas dimensoes de imagem
    pygame.quit()


def test_comparacao_bloqueia_desenho_na_cena():
    app = App()
    app._limpar()
    app.seg_desenho.selecionado = 0
    app.seg_modo.selecionado = 1  # modo comparacao
    n = len(app.cena.primitivas)
    # clique na area da imagem nao deve compor nada
    app._clique((700, 400))
    app._clique((800, 450))
    assert len(app.cena.primitivas) == n
    pygame.quit()


def test_voltar_para_unica_restaura_estado():
    app = App()
    app.seg_tecnica.selecionado = 1
    app.chips_fator.selecionado = 3
    app.chips_padrao.selecionado = 2
    app.seg_desenho.selecionado = 2
    antes = (app.seg_tecnica.selecionado, app.chips_fator.selecionado,
             app.chips_padrao.selecionado, app.seg_desenho.selecionado)
    app.seg_modo.selecionado = 1
    app._talvez_renderizar()  # renderiza a comparacao
    app.seg_modo.selecionado = 0
    depois = (app.seg_tecnica.selecionado, app.chips_fator.selecionado,
              app.chips_padrao.selecionado, app.seg_desenho.selecionado)
    assert antes == depois
    pygame.quit()


def test_exibicao_reduz_quando_nao_cabe():
    app = App()
    app.res_render = (1600, 1200)
    app._calcular_geometria_imagem()
    assert app.reduzida is True
    assert app._geo[0] < 1  # escala fracionaria
    pygame.quit()


def test_config_gerada_pela_ui_por_tecnica():
    app = App()
    # SSAA 4x RGSS
    app.seg_tecnica.selecionado = 1
    app.chips_fator.selecionado = 2   # 4×
    app.chips_padrao.selecionado = 2  # RGSS
    c = app._config_atual()
    assert (c.tecnica, c.fator, c.padrao) == ("ssaa", 4, "rgss")
    # Area conico
    app.seg_tecnica.selecionado = 2
    app.chips_filtro.selecionado = 1
    c = app._config_atual()
    assert (c.tecnica, c.filtro) == ("area", "conico")
    # Sem AA
    app.seg_tecnica.selecionado = 0
    assert app._config_atual().tecnica == "sem_aa"
    # resolucao
    app.chips_resolucao.selecionado = 2  # 800×600
    c = app._config_atual()
    assert (c.largura, c.altura) == (800, 600)
    pygame.quit()


def test_render_so_dispara_quando_config_ou_cena_muda():
    app = App()
    n0 = app.renders
    # mudar tecnica dispara re-render
    app.seg_tecnica.selecionado = 1
    assert app._talvez_renderizar() is True
    assert app.renders == n0 + 1
    # sem mudanca (ex.: so mover o mouse / hover) nao dispara
    app.desenhar(mouse=(600, 400))
    assert app._talvez_renderizar() is False
    assert app.renders == n0 + 1
    pygame.quit()


def test_exportar_png_dimensao_nome_e_sem_sobrescrever(tmp_path, monkeypatch):
    import glob
    monkeypatch.chdir(tmp_path)
    app = App()
    app.seg_tecnica.selecionado = 1
    app.chips_fator.selecionado = 2   # 4×
    app.chips_padrao.selecionado = 2  # RGSS
    app._renderizar_cena()
    app._exportar_png()
    arqs = glob.glob("saida/*.png")
    assert len(arqs) == 1
    assert os.path.basename(arqs[0]) == "demo_ssaa_4x_rgss_200x150.png"
    imagem = pygame.image.load(arqs[0])
    assert imagem.get_size() == (200, 150)
    # exportar de novo nao sobrescreve: cria sufixo numerico
    app._exportar_png()
    assert os.path.exists(os.path.join("saida", "demo_ssaa_4x_rgss_200x150_1.png"))
    pygame.quit()
