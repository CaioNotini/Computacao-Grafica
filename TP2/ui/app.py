"""Aplicacao Pygame do TP2 (estrutura visual, etapa 8a).

Monta a janela 1280x720 com painel lateral, barra superior, area de trabalho e
barra de status, com todos os componentes da secao 7 do docs/INTERFACE.md. A
cena demo e renderizada uma vez (Sem AA) e exibida com escala inteira, borda,
sombra e legenda. Nesta etapa os controles reagem visualmente (hover, selecao e
parametros contextuais), mas ainda nao alteram a cena nem o render.
"""
import numpy as np
import pygame

from rasterizador.cena import cena_demo
from rasterizador.renderizador import ConfigRender, renderizar
from .widgets import (
    Botao,
    BotaoPrincipal,
    Checkbox,
    GrupoChips,
    Paleta,
    SegmentedControl,
    Slider,
    Toast,
    criar_fontes,
    render_rotulo_secao,
)

LARGURA_JANELA = 1280
ALTURA_JANELA = 720
LARG_PAINEL = 288
ALTURA_TOPO = 48
ALTURA_STATUS = 32
MARGEM_PAINEL = 24
FOLGA_IMAGEM = 48

TECNICAS = ("Sem AA", "SSAA", "Área")
MODOS_DESENHO = ("Reta", "Círculo", "Polígono")
FATORES = ("2×", "3×", "4×", "6×", "8×")
PADROES = ("Regular", "Jitter", "RGSS")
FILTROS = ("Caixa", "Cônico")
RESOLUCOES = ("200×150", "400×300", "800×600", "1600×1200")
_RES_VALOR = ((200, 150), (400, 300), (800, 600), (1600, 1200))


class App:
    def __init__(self):
        pygame.init()
        self.tela = pygame.display.set_mode((LARGURA_JANELA, ALTURA_JANELA))
        pygame.display.set_caption("Rasterizador 2D · TP2 Computação Gráfica")
        self.relogio = pygame.time.Clock()
        self.fontes = criar_fontes()
        self.rodando = True

        self.cena = cena_demo()
        self.res_sel = 1  # 400×300
        self.toast = None

        self._montar_widgets()
        self._renderizar_cena()

    # ------------------------------------------------------------------ setup
    def _montar_widgets(self):
        x = MARGEM_PAINEL
        larg = LARG_PAINEL - 2 * MARGEM_PAINEL

        self.seg_desenho = SegmentedControl((x, 104, larg, 40), MODOS_DESENHO, 0)
        self.chk_preenchido = Checkbox(x, 152, "Preenchido", False)
        self.slider_espessura = Slider(x, 204, larg, 1, 5, 2, "Espessura", " px")
        self.btn_fechar = Botao((x, 222, larg, 36), "Fechar polígono", habilitado=False)

        self.seg_tecnica = SegmentedControl((x, 294, larg, 40), TECNICAS, 0)

        # parametros contextuais (posicionados em _desenhar_parametros)
        fonte = self.fontes["controle"]
        self.chips_fator = GrupoChips(x, 390, larg, FATORES, fonte, 2,
                                      altura=32, pad=10)
        self.chips_padrao = GrupoChips(x, 450, larg, PADROES, fonte, 0,
                                       altura=32, pad=10)
        self.chips_filtro = GrupoChips(x, 390, larg, FILTROS, fonte, 1,
                                       altura=32, pad=10)

        self.chips_resolucao = GrupoChips(x, 536, larg, RESOLUCOES, fonte,
                                          self.res_sel, altura=32, pad=10)

        self.btn_exportar = BotaoPrincipal(
            (x, ALTURA_JANELA - MARGEM_PAINEL - 44, larg, 44), "Exportar PNG")

        # barra superior
        bx = LARG_PAINEL + 16
        self.botoes_topo = []
        for rot in ("Demo", "Estresse", "Abrir", "Salvar"):
            b = Botao((bx, 6, self._larg_botao(rot), 36), rot)
            self.botoes_topo.append(b)
            bx += b.rect.width + 8
        bx += 8
        for rot in ("Desfazer", "Limpar"):
            b = Botao((bx, 6, self._larg_botao(rot), 36), rot)
            self.botoes_topo.append(b)
            bx += b.rect.width + 8
        self.seg_modo = SegmentedControl(
            (LARGURA_JANELA - 16 - 180, 6, 180, 36), ("Única", "Comparar"), 0)

    def _larg_botao(self, texto):
        return self.fontes["controle"].size(texto)[0] + 28

    def _renderizar_cena(self):
        largura, altura = _RES_VALOR[self.res_sel]
        config = ConfigRender(largura, altura, tecnica="sem_aa")
        fb, self.tempo_render = renderizar(self.cena, config)
        self.res_render = (largura, altura)
        self.superficie_cena = self._superficie_de_fb(fb)

    @staticmethod
    def _superficie_de_fb(fb):
        cinza = fb.para_cinza()
        rgb = np.repeat(cinza[:, :, np.newaxis], 3, axis=2)
        return pygame.surfarray.make_surface(np.transpose(rgb, (1, 0, 2)))

    # ------------------------------------------------------------------ estado
    def _tecnica_atual(self):
        return self.seg_tecnica.selecionado

    # ------------------------------------------------------------------ loop
    def executar(self):
        while self.rodando:
            dt = self.relogio.tick(60) / 1000.0
            for evento in pygame.event.get():
                self._tratar_evento(evento)
            self._atualizar(dt)
            self.desenhar()
            pygame.display.flip()
        pygame.quit()

    def _tratar_evento(self, evento):
        if evento.type == pygame.QUIT:
            self.rodando = False
        elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            self._clique(evento.pos)
        elif evento.type == pygame.MOUSEBUTTONUP and evento.button == 1:
            self.slider_espessura.arrastando = False
            for b in self.botoes_topo:
                b.pressionado = False
        elif evento.type == pygame.MOUSEMOTION:
            self.slider_espessura.arrastar(evento.pos)

    def _clique(self, pos):
        # Nesta etapa a selecao so muda o visual e os parametros contextuais.
        self.seg_desenho.clicou(pos)
        self.seg_tecnica.clicou(pos)
        self.seg_modo.clicou(pos)
        self.chk_preenchido.clicou(pos, self.fontes)
        self.slider_espessura.clicou(pos)
        self.chips_resolucao.clicou(pos)
        tecnica = self._tecnica_atual()
        if tecnica == 1:
            self.chips_fator.clicou(pos)
            self.chips_padrao.clicou(pos)
        elif tecnica == 2:
            self.chips_filtro.clicou(pos)
        for b in self.botoes_topo:
            if b.clicou(pos):
                b.pressionado = True

    def _atualizar(self, dt):
        self.seg_desenho.atualizar(dt)
        self.seg_tecnica.atualizar(dt)
        self.seg_modo.atualizar(dt)
        if self.toast is not None:
            self.toast.atualizar(dt)
            if self.toast.expirado():
                self.toast = None

    # --------------------------------------------------------------- desenho
    def desenhar(self, mouse=None):
        if mouse is None:
            mouse = pygame.mouse.get_pos()
        self.tela.fill(Paleta.superficie)
        self._desenhar_area_trabalho(mouse)
        self._desenhar_painel(mouse)
        self._desenhar_barra_topo(mouse)
        self._desenhar_barra_status()
        if self.toast is not None:
            self.toast.desenhar(self.tela, self.fontes,
                                LARGURA_JANELA - 16, ALTURA_JANELA - ALTURA_STATUS - 16)

    def _desenhar_painel(self, mouse):
        painel = pygame.Rect(0, 0, LARG_PAINEL, ALTURA_JANELA)
        pygame.draw.rect(self.tela, Paleta.superficie, painel)
        pygame.draw.line(self.tela, Paleta.divisor,
                         (LARG_PAINEL, 0), (LARG_PAINEL, ALTURA_JANELA))
        x = MARGEM_PAINEL

        # cabecalho
        self.tela.blit(self.fontes["titulo"].render("Rasterizador 2D", True,
                                                    Paleta.texto), (x, 24))
        self.tela.blit(self.fontes["subtitulo"].render(
            "TP2 · Computação Gráfica", True, Paleta.texto_secundario), (x, 50))

        self._rotulo("DESENHAR", x, 84)
        self.seg_desenho.desenhar(self.tela, self.fontes, mouse)
        modo = self.seg_desenho.selecionado
        if modo in (1, 2):  # circulo ou poligono
            self.chk_preenchido.desenhar(self.tela, self.fontes, mouse)
        self.slider_espessura.desenhar(self.tela, self.fontes, mouse)
        self.btn_fechar.habilitado = (modo == 2)
        if modo == 2:
            self.btn_fechar.desenhar(self.tela, self.fontes, mouse)

        self._rotulo("TÉCNICA", x, 274)
        self.seg_tecnica.desenhar(self.tela, self.fontes, mouse)

        self._rotulo("PARÂMETROS", x, 350)
        self._desenhar_parametros(x, mouse)

        self._rotulo("RESOLUÇÃO", x, 516)
        self.chips_resolucao.desenhar(self.tela, self.fontes, mouse)

        self.btn_exportar.desenhar(self.tela, self.fontes, mouse)

    def _desenhar_parametros(self, x, mouse):
        tecnica = self._tecnica_atual()
        if tecnica == 0:
            self.tela.blit(self.fontes["valor"].render(
                "Rasterização direta, sem", True, Paleta.texto_secundario),
                (x, 376))
            self.tela.blit(self.fontes["valor"].render(
                "suavização.", True, Paleta.texto_secundario), (x, 396))
        elif tecnica == 1:
            self.tela.blit(self.fontes["valor"].render(
                "Fator", True, Paleta.texto_secundario), (x, 370))
            self.chips_fator.desenhar(self.tela, self.fontes, mouse)
            self.tela.blit(self.fontes["valor"].render(
                "Padrão", True, Paleta.texto_secundario), (x, 430))
            self.chips_padrao.desenhar(self.tela, self.fontes, mouse)
            fator = int(FATORES[self.chips_fator.selecionado][:-1])
            self.tela.blit(self.fontes["valor"].render(
                f"{fator * fator} amostras por pixel", True,
                Paleta.texto_secundario), (x, 490))
        else:
            self.tela.blit(self.fontes["valor"].render(
                "Filtro", True, Paleta.texto_secundario), (x, 370))
            self.chips_filtro.desenhar(self.tela, self.fontes, mouse)

    def _rotulo(self, texto, x, y):
        sup = render_rotulo_secao(self.fontes["rotulo"], texto, Paleta.rotulo_secao)
        self.tela.blit(sup, (x, y))

    def _desenhar_barra_topo(self, mouse):
        barra = pygame.Rect(LARG_PAINEL, 0, LARGURA_JANELA - LARG_PAINEL, ALTURA_TOPO)
        pygame.draw.rect(self.tela, Paleta.superficie, barra)
        pygame.draw.line(self.tela, Paleta.divisor,
                         (LARG_PAINEL, ALTURA_TOPO), (LARGURA_JANELA, ALTURA_TOPO))
        for b in self.botoes_topo:
            b.desenhar(self.tela, self.fontes, mouse)
        self.seg_modo.desenhar(self.tela, self.fontes, mouse)

    def _desenhar_barra_status(self):
        y = ALTURA_JANELA - ALTURA_STATUS
        barra = pygame.Rect(LARG_PAINEL, y, LARGURA_JANELA - LARG_PAINEL, ALTURA_STATUS)
        pygame.draw.rect(self.tela, Paleta.superficie, barra)
        pygame.draw.line(self.tela, Paleta.divisor, (LARG_PAINEL, y), (LARGURA_JANELA, y))
        w, h = self.res_render
        texto = (f"{TECNICAS[self._tecnica_atual()]} · {w} × {h} · "
                 f"{len(self.cena.primitivas)} primitivas · "
                 f"render {self.tempo_render * 1000:.0f} ms")
        img = self.fontes["status"].render(texto, True, Paleta.texto_secundario)
        self.tela.blit(img, (LARG_PAINEL + 16, y + ALTURA_STATUS // 2 -
                             img.get_height() // 2))
        dica = "Segure o botão direito para usar a lupa"
        img_d = self.fontes["status"].render(dica, True, Paleta.texto_secundario)
        self.tela.blit(img_d, img_d.get_rect(
            midright=(LARGURA_JANELA - 16, y + ALTURA_STATUS // 2)))

    def _desenhar_area_trabalho(self, mouse):
        area = pygame.Rect(LARG_PAINEL, ALTURA_TOPO,
                           LARGURA_JANELA - LARG_PAINEL,
                           ALTURA_JANELA - ALTURA_TOPO - ALTURA_STATUS)
        pygame.draw.rect(self.tela, Paleta.fundo_trabalho, area)

        w, h = self.res_render
        disp_w = area.width - 2 * FOLGA_IMAGEM
        disp_h = area.height - 2 * FOLGA_IMAGEM
        escala = max(1, min(disp_w // w, disp_h // h))
        img_w, img_h = w * escala, h * escala
        img = pygame.transform.scale(self.superficie_cena, (img_w, img_h))
        ix = area.x + (area.width - img_w) // 2
        iy = ALTURA_TOPO + (area.height - 24 - img_h) // 2

        # sombra: 3 retangulos deslocados com transparencia decrescente
        for desloc, alfa in ((6, 18), (10, 10), (14, 5)):
            sombra = pygame.Surface((img_w, img_h), pygame.SRCALPHA)
            sombra.fill((0, 0, 0, alfa))
            self.tela.blit(sombra, (ix, iy + desloc))
        self.tela.blit(img, (ix, iy))
        pygame.draw.rect(self.tela, Paleta.divisor,
                         pygame.Rect(ix - 1, iy - 1, img_w + 2, img_h + 2), width=1)

        legenda = f"{w} × {h} · exibida a {escala}×"
        img_leg = self.fontes["valor"].render(legenda, True, Paleta.texto_secundario)
        self.tela.blit(img_leg, img_leg.get_rect(
            center=(area.centerx, iy + img_h + 12 + img_leg.get_height() // 2)))


def main():
    App().executar()


if __name__ == "__main__":
    main()
