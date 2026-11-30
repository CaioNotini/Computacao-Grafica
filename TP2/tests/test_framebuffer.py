import numpy as np
import pygame

from rasterizador.framebuffer import Framebuffer


def test_framebuffer_novo_e_todo_branco():
    fb = Framebuffer(5, 4)
    cinza = fb.para_cinza()
    assert cinza.shape == (4, 5)
    assert np.all(cinza == 255)


def test_depositar_cobertura_total_fica_preto():
    fb = Framebuffer(3, 3)
    fb.depositar(1, 2, 1.0)
    assert fb.para_cinza()[2, 1] == 0


def test_duas_deposicoes_de_meio_dao_cobertura_075():
    fb = Framebuffer(2, 2)
    fb.depositar(0, 0, 0.5)
    fb.depositar(0, 0, 0.5)
    assert fb.cobertura[0, 0] == 0.75


def test_deposicao_fora_dos_limites_nao_lanca():
    fb = Framebuffer(2, 2)
    # Nenhuma destas deve lancar excecao nem alterar a imagem.
    fb.depositar(-1, 0, 1.0)
    fb.depositar(0, -1, 1.0)
    fb.depositar(2, 0, 1.0)
    fb.depositar(0, 2, 1.0)
    assert np.all(fb.cobertura == 0.0)


def test_depositar_bloco_recorta_nas_bordas():
    fb = Framebuffer(3, 3)
    bloco = np.ones((2, 2), dtype=np.float32)
    # Canto inferior direito: so o pixel (2, 2) fica dentro.
    fb.depositar_bloco(2, 2, bloco)
    assert fb.cobertura[2, 2] == 1.0
    # Soma total confirma que apenas um pixel foi afetado.
    assert fb.cobertura.sum() == 1.0


def test_para_cinza_arredonda():
    fb = Framebuffer(1, 1)
    fb.depositar(0, 0, 0.5)
    # 255 * (1 - 0.5) = 127.5 -> 128 (arredondamento para o par mais proximo
    # do numpy; 127.5 arredonda para 128).
    assert fb.para_cinza()[0, 0] == 128


def test_ampliar_vizinho_mais_proximo():
    fb = Framebuffer(2, 1)
    fb.depositar(0, 0, 1.0)
    ampliado = fb.ampliar(3)
    assert ampliado.largura == 6
    assert ampliado.altura == 3
    assert np.all(ampliado.cobertura[:, 0:3] == 1.0)
    assert np.all(ampliado.cobertura[:, 3:6] == 0.0)


def test_salvar_png_gera_arquivo_legivel(tmp_path):
    fb = Framebuffer(4, 3)
    fb.depositar(0, 0, 1.0)
    caminho = tmp_path / "sub" / "img.png"
    fb.salvar_png(str(caminho))
    assert caminho.exists()

    superficie = pygame.image.load(str(caminho))
    assert superficie.get_width() == 4
    assert superficie.get_height() == 3
    # Pixel (0, 0) depositado com cobertura total deve ser preto.
    assert superficie.get_at((0, 0))[:3] == (0, 0, 0)
    # Pixel nao tocado deve ser branco.
    assert superficie.get_at((3, 2))[:3] == (255, 255, 255)
