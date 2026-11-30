"""Aplicacao Pygame do TP2.

Permite montar a cena com o mouse (retas, circulos e poligonos), escolher a
tecnica de rasterizacao, a resolucao e os parametros de antialiasing, comparar
Sem AA, SSAA e amostragem por area, usar a lupa e exportar PNG.
"""
import math
import os

import numpy as np
import pygame

from rasterizador.cena import Cena, cena_demo, cena_estresse
from rasterizador.primitivas import Circunferencia, Poligono, Reta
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
RAIO_FECHAR = 12  # distancia em tela para fechar o poligono no primeiro vertice
LUPA_TAM = 224    # lado da lupa em pixels de tela (modo unico)
LUPA_CMP = 144    # lado da lupa no modo comparacao
LUPA_ZOOM = 8

TECNICAS = ("Sem AA", "SSAA", "Área")
MODOS_DESENHO = ("Reta", "Círculo", "Polígono")
FATORES = ("2×", "3×", "4×", "6×", "8×")
PADROES = ("Regular", "Jitter", "RGSS")
FILTROS = ("Caixa", "Cônico")
RESOLUCOES = ("200×150", "400×300", "800×600", "1600×1200")
_RES_VALOR = ((200, 150), (400, 300), (800, 600), (1600, 1200))

CAMINHO_CENA_UI = os.path.join("cenas", "cena_ui.json")


class App:
    def __init__(self):
        pygame.init()
        self.tela = pygame.display.set_mode((LARGURA_JANELA, ALTURA_JANELA))
        pygame.display.set_caption("Rasterizador 2D · TP2 Computação Gráfica")
        self.relogio = pygame.time.Clock()
        self.fontes = criar_fontes()
        self.rodando = True

        self.res_sel = 0  # 200×150
        self.cena = cena_demo()
        self.nome_cena = "demo"
        self.construcao = []  # vertices em coordenadas de cena da primitiva atual
        self.toast = None
        self.renders = 0
        self._versao_cena = 0
        self._mostrar_renderizando = False
        self.lupa_ativa = False
        self.lupa_pos = (0, 0)
        self._cmp = None            # resultados do modo comparacao
        self._cmp_assin = None
        self._cards_geo = []

        self._montar_widgets()
        self._renderizar_cena()
        self._calcular_geometria_imagem()
        self._estado_render = (self._versao_cena, self._assinatura_config())

    # ------------------------------------------------------------------ setup
    def _montar_widgets(self):
        x = MARGEM_PAINEL
        larg = LARG_PAINEL - 2 * MARGEM_PAINEL

        self.seg_desenho = SegmentedControl((x, 104, larg, 40), MODOS_DESENHO, 0)
        self.chk_preenchido = Checkbox(x, 152, "Preenchido", False)
        self.slider_espessura = Slider(x, 204, larg, 1, 5, 2, "Espessura", " px")
        self.btn_fechar = Botao((x, 222, larg, 36), "Fechar polígono", habilitado=False)

        self.seg_tecnica = SegmentedControl((x, 294, larg, 40), TECNICAS, 0)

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

    def _config_atual(self):
        largura, altura = _RES_VALOR[self.chips_resolucao.selecionado]
        tecnica = ("sem_aa", "ssaa", "area")[self.seg_tecnica.selecionado]
        fator = int(FATORES[self.chips_fator.selecionado][:-1])
        padrao = ("regular", "jitter", "rgss")[self.chips_padrao.selecionado]
        filtro = ("caixa", "conico")[self.chips_filtro.selecionado]
        return ConfigRender(largura, altura, tecnica=tecnica, fator=fator,
                            padrao=padrao, filtro=filtro)

    def _assinatura_config(self):
        c = self._config_atual()
        base = (c.largura, c.altura, c.tecnica)
        if c.tecnica == "ssaa":
            return base + (c.fator, c.padrao)
        if c.tecnica == "area":
            return base + (c.filtro,)
        return base

    def _renderizar_cena(self):
        config = self._config_atual()
        self.fb, self.tempo_render = renderizar(self.cena, config)
        self.res_render = (config.largura, config.altura)
        self.superficie_cena = self._superficie_de_fb(self.fb)
        self.renders += 1

    def _calcular_geometria_imagem(self):
        area = self._area_trabalho()
        w, h = self.res_render
        disp_w = area.width - 2 * FOLGA_IMAGEM
        disp_h = area.height - 2 * FOLGA_IMAGEM
        if w <= disp_w and h <= disp_h:
            # cabe: amplia por fator inteiro (vizinho mais proximo)
            escala = max(1, min(disp_w // w, disp_h // h))
            self.reduzida = False
        else:
            # nem 1x cabe: reduz por amostragem simples apenas para exibicao
            escala = min(disp_w / w, disp_h / h)
            self.reduzida = True
        img_w, img_h = int(w * escala), int(h * escala)
        ix = area.x + (area.width - img_w) // 2
        iy = area.y + (area.height - 24 - img_h) // 2
        self._geo = (escala, ix, iy, img_w, img_h)

    @staticmethod
    def _area_trabalho():
        return pygame.Rect(LARG_PAINEL, ALTURA_TOPO,
                           LARGURA_JANELA - LARG_PAINEL,
                           ALTURA_JANELA - ALTURA_TOPO - ALTURA_STATUS)

    @staticmethod
    def _superficie_de_fb(fb):
        cinza = fb.para_cinza()
        rgb = np.repeat(cinza[:, :, np.newaxis], 3, axis=2)
        return pygame.surfarray.make_surface(np.transpose(rgb, (1, 0, 2)))

    # --------------------------------------------------------- conversoes
    def _escala_cena(self):
        """Fator e deslocamento de Cena.escalar para a resolucao atual."""
        W, H = self.res_render
        lw, lh = self.cena.largura_ref, self.cena.altura_ref
        s = min(W / lw, H / lh)
        return s, (W - lw * s) / 2.0, (H - lh * s) / 2.0

    def _tela_para_cena(self, pos):
        """Converte pixel da tela para coordenada de cena (float), ou None se
        o clique estiver fora da imagem exibida."""
        escala, ix, iy, img_w, img_h = self._geo
        sx, sy = pos
        if not (ix <= sx < ix + img_w and iy <= sy < iy + img_h):
            return None
        rx = (sx - ix) / escala
        ry = (sy - iy) / escala
        s, ox, oy = self._escala_cena()
        return ((rx - ox) / s, (ry - oy) / s)

    def _cena_para_tela(self, pt):
        escala, ix, iy, _, _ = self._geo
        s, ox, oy = self._escala_cena()
        rx = pt[0] * s + ox
        ry = pt[1] * s + oy
        return (rx * escala + ix, ry * escala + iy)

    # ------------------------------------------------------------- estado
    def _tecnica_atual(self):
        return self.seg_tecnica.selecionado

    def _espessura(self):
        return float(self.slider_espessura.valor)

    def _nova_cena_vazia(self):
        w, h = self.res_render
        return Cena(w, h, [])

    def _marcar_mudanca(self):
        self._versao_cena += 1

    def _adicionar(self, primitiva):
        self.cena.primitivas.append(primitiva)
        self.construcao = []
        self.nome_cena = "cena"
        self._marcar_mudanca()

    def _fechar_poligono(self):
        if len(self.construcao) >= 3:
            self._adicionar(Poligono(list(self.construcao), self._espessura(),
                                     self.chk_preenchido.marcada))

    def _desfazer(self):
        if self.construcao:
            self.construcao = []
        elif self.cena.primitivas:
            self.cena.primitivas.pop()
            self._marcar_mudanca()

    def _limpar(self):
        self.cena = self._nova_cena_vazia()
        self.nome_cena = "cena"
        self.construcao = []
        self._marcar_mudanca()

    def _carregar(self, cena, nome):
        self.cena = cena
        self.nome_cena = nome
        self.construcao = []
        self._marcar_mudanca()

    def _abrir(self):
        if os.path.exists(CAMINHO_CENA_UI):
            self._carregar(Cena.carregar_json(CAMINHO_CENA_UI), "cena_ui")
            self.toast = Toast(f"Cena aberta de {CAMINHO_CENA_UI}", "sucesso")
        else:
            self.toast = Toast(f"Nenhuma cena em {CAMINHO_CENA_UI}", "erro")

    def _salvar(self):
        self.cena.salvar_json(CAMINHO_CENA_UI)
        self.toast = Toast(f"Cena salva em {CAMINHO_CENA_UI}", "sucesso")

    def _acao_topo(self, texto):
        acoes = {
            "Demo": lambda: self._carregar(cena_demo(), "demo"),
            "Estresse": lambda: self._carregar(cena_estresse(), "estresse"),
            "Abrir": self._abrir,
            "Salvar": self._salvar,
            "Desfazer": self._desfazer,
            "Limpar": self._limpar,
        }
        acoes[texto]()

    # --------------------------------------------------------- render e export
    def _modo_comparacao(self):
        return self.seg_modo.selecionado == 1

    def _talvez_renderizar(self):
        if self._modo_comparacao():
            return self._talvez_render_comparacao()
        estado = (self._versao_cena, self._assinatura_config())
        if estado == self._estado_render:
            return False
        # desenha "Renderizando…" antes de iniciar o render (secao 13)
        self._mostrar_renderizando = True
        self.desenhar()
        pygame.display.flip()
        self._mostrar_renderizando = False
        self._renderizar_cena()
        self._calcular_geometria_imagem()
        self._estado_render = estado
        return True

    def _nome_parametros(self):
        c = self._config_atual()
        if c.tecnica == "ssaa":
            return f"{c.fator}x_{c.padrao}"
        if c.tecnica == "area":
            return c.filtro
        return ""

    def _caminho_export(self):
        c = self._config_atual()
        partes = [self.nome_cena, c.tecnica]
        param = self._nome_parametros()
        if param:
            partes.append(param)
        partes.append(f"{c.largura}x{c.altura}")
        base = "_".join(partes)
        caminho = os.path.join("saida", base + ".png")
        i = 1
        while os.path.exists(caminho):
            caminho = os.path.join("saida", f"{base}_{i}.png")
            i += 1
        return caminho

    def _exportar_png(self):
        try:
            caminho = self._caminho_export()
            self.fb.salvar_png(caminho)
            self.toast = Toast(f"PNG salvo em {caminho}", "sucesso")
        except Exception as erro:  # pragma: no cover - caminho de erro raro
            self.toast = Toast(f"Falha ao exportar: {erro}", "erro")

    def _exportar_comparacao(self):
        from rasterizador.comparacao import comparar
        self._mostrar_renderizando = True
        self.desenhar()
        pygame.display.flip()
        self._mostrar_renderizando = False
        try:
            w, h = self.res_render
            saida = os.path.join("saida", f"comparacao_{self.nome_cena}")
            comparar(self.cena, [(w, h)], fatores=[2, 4, 8],
                     padroes=["regular", "rgss"], filtros=["caixa", "conico"],
                     saida_dir=saida)
            self.toast = Toast(f"Comparação gerada em {saida}", "sucesso")
        except Exception as erro:  # pragma: no cover - caminho de erro raro
            self.toast = Toast(f"Falha na comparação: {erro}", "erro")

    # ------------------------------------------------------- modo comparacao
    def _talvez_render_comparacao(self):
        c = self._config_atual()
        assin = (self._versao_cena, c.largura, c.altura, c.fator, c.padrao, c.filtro)
        if self._cmp is not None and assin == self._cmp_assin:
            return False
        self._mostrar_renderizando = True
        self.desenhar()
        pygame.display.flip()
        self._mostrar_renderizando = False
        self.res_render = (c.largura, c.altura)
        configs = [
            ("Sem AA", "", ConfigRender(c.largura, c.altura, tecnica="sem_aa")),
            ("SSAA", f"{c.fator}× {PADROES[self.chips_padrao.selecionado]}",
             ConfigRender(c.largura, c.altura, tecnica="ssaa", fator=c.fator,
                          padrao=c.padrao)),
            ("Área", FILTROS[self.chips_filtro.selecionado],
             ConfigRender(c.largura, c.altura, tecnica="area", filtro=c.filtro)),
        ]
        resultados = []
        for nome, param, cfg in configs:
            fb, tempo = renderizar(self.cena, cfg)
            self.renders += 1
            resultados.append(dict(nome=nome, param=param, fb=fb, tempo=tempo,
                                   superficie=self._superficie_de_fb(fb)))
        self._cmp = resultados
        self._cmp_assin = assin
        return True

    def _geometria_cards(self):
        area = self._area_trabalho()
        outer, gap, n = 24, 24, 3
        card_w = int((area.width - 2 * outer - (n - 1) * gap) / n)
        card_h = area.height - 2 * outer
        pad, header, footer = 16, 48, 32
        ia_w, ia_h = card_w - 2 * pad, card_h - pad - header - footer
        w, h = self.res_render
        if w <= ia_w and h <= ia_h:
            escala = max(1, min(ia_w // w, ia_h // h))
        else:
            escala = min(ia_w / w, ia_h / h)
        img_w, img_h = int(w * escala), int(h * escala)
        geos = []
        for i in range(n):
            cx = area.x + outer + i * (card_w + gap)
            card_rect = pygame.Rect(cx, area.y + outer, card_w, card_h)
            ix = cx + (card_w - img_w) // 2
            iy = card_rect.y + pad + header
            geos.append((card_rect, pygame.Rect(ix, iy, img_w, img_h), escala))
        return geos

    def _desenhar_comparacao(self, mouse):
        area = self._area_trabalho()
        pygame.draw.rect(self.tela, Paleta.fundo_trabalho, area)
        if self._cmp is None:
            return
        self._cards_geo = []
        t_sem = self._cmp[0]["tempo"] or 1e-9
        for item, (card, img_rect, _esc) in zip(self._cmp, self._geometria_cards()):
            pygame.draw.rect(self.tela, Paleta.superficie, card, border_radius=12)
            pygame.draw.rect(self.tela, Paleta.divisor, card, width=1, border_radius=12)
            self.tela.blit(self.fontes["controle_negrito"].render(
                item["nome"], True, Paleta.texto), (card.x + 16, card.y + 16))
            if item["param"]:
                self.tela.blit(self.fontes["valor"].render(
                    item["param"], True, Paleta.texto_secundario),
                    (card.x + 16, card.y + 38))
            img = pygame.transform.scale(item["superficie"],
                                         (img_rect.width, img_rect.height))
            self.tela.blit(img, img_rect.topleft)
            pygame.draw.rect(self.tela, Paleta.divisor, img_rect.inflate(2, 2), width=1)
            ms = self.fontes["controle_negrito"].render(
                f"{item['tempo'] * 1000:.0f} ms", True, Paleta.destaque)
            self.tela.blit(ms, (card.x + 16, card.bottom - 30))
            razao = item["tempo"] / t_sem
            self.tela.blit(self.fontes["valor"].render(
                f"· {razao:.0f}× o Sem AA", True, Paleta.texto_secundario),
                (card.x + 16 + ms.get_width() + 8, card.bottom - 28))
            self._cards_geo.append(dict(img=img_rect, fb=item["fb"],
                                        superficie=item["superficie"]))

    # ------------------------------------------------------------------ lupa
    @staticmethod
    def _regiao_fonte(fw, fh, cx, cy, lado):
        """Canto superior esquerdo da regiao de origem da lupa, recortada para
        nunca sair da imagem (fw x fh)."""
        lado = max(1, min(lado, fw, fh))
        i0 = max(0, min(int(cx) - lado // 2, fw - lado))
        j0 = max(0, min(int(cy) - lado // 2, fh - lado))
        return i0, j0, lado

    def _blit_lupa(self, fb, superficie_fb, centro_px, ancora, tam):
        i0, j0, lado = self._regiao_fonte(fb.largura, fb.altura,
                                          centro_px[0], centro_px[1], tam // LUPA_ZOOM)
        tam_real = lado * LUPA_ZOOM
        recorte = superficie_fb.subsurface(pygame.Rect(i0, j0, lado, lado))
        amp = pygame.transform.scale(recorte, (tam_real, tam_real))
        grade = pygame.Surface((tam_real, tam_real), pygame.SRCALPHA)
        for k in range(lado + 1):
            p = k * LUPA_ZOOM
            pygame.draw.line(grade, (255, 255, 255, 40), (p, 0), (p, tam_real))
            pygame.draw.line(grade, (255, 255, 255, 40), (0, p), (tam_real, p))
        amp.blit(grade, (0, 0))

        area = self._area_trabalho()
        lx = ancora[0] + 16
        ly = ancora[1] - tam_real - 16
        if lx + tam_real > area.right:
            lx = ancora[0] - tam_real - 16
        if ly < area.top:
            ly = ancora[1] + 16
        lx = max(area.left, min(lx, area.right - tam_real))
        ly = max(area.top, min(ly, area.bottom - tam_real))
        for desloc, alfa in ((6, 18), (10, 10), (14, 5)):
            sombra = pygame.Surface((tam_real, tam_real), pygame.SRCALPHA)
            sombra.fill((0, 0, 0, alfa))
            self.tela.blit(sombra, (lx, ly + desloc))
        self.tela.blit(amp, (lx, ly))
        pygame.draw.rect(self.tela, Paleta.destaque,
                         pygame.Rect(lx, ly, tam_real, tam_real), width=2,
                         border_radius=12)

    def _desenhar_lupa(self, mouse):
        if self._modo_comparacao():
            self._lupa_comparacao(mouse)
            return
        escala, ix, iy, img_w, img_h = self._geo
        if not (ix <= mouse[0] < ix + img_w and iy <= mouse[1] < iy + img_h):
            return
        centro = ((mouse[0] - ix) / escala, (mouse[1] - iy) / escala)
        self._blit_lupa(self.fb, self.superficie_cena, centro, mouse, LUPA_TAM)

    def _lupa_comparacao(self, mouse):
        alvo = next((c for c in self._cards_geo if c["img"].collidepoint(mouse)), None)
        if alvo is None:
            return
        u = (mouse[0] - alvo["img"].x) / alvo["img"].width
        v = (mouse[1] - alvo["img"].y) / alvo["img"].height
        for c in self._cards_geo:
            centro = (c["fb"].largura * u, c["fb"].altura * v)
            ancora = (c["img"].x + u * c["img"].width,
                      c["img"].y + v * c["img"].height)
            self._blit_lupa(c["fb"], c["superficie"], centro, ancora, LUPA_CMP)

    # ------------------------------------------------------------- loop
    def executar(self):
        while self.rodando:
            dt = self.relogio.tick(60) / 1000.0
            for evento in pygame.event.get():
                self._tratar_evento(evento)
            self._atualizar(dt)
            self._talvez_renderizar()
            self.desenhar()
            pygame.display.flip()
        pygame.quit()

    def _tratar_evento(self, evento):
        if evento.type == pygame.QUIT:
            self.rodando = False
        elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            self._clique(evento.pos)
        elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 3:
            self.lupa_ativa = True
            self.lupa_pos = evento.pos
        elif evento.type == pygame.MOUSEBUTTONUP and evento.button == 3:
            self.lupa_ativa = False
        elif evento.type == pygame.MOUSEBUTTONUP and evento.button == 1:
            self.slider_espessura.arrastando = False
            for b in self.botoes_topo:
                b.pressionado = False
        elif evento.type == pygame.MOUSEMOTION:
            self.slider_espessura.arrastar(evento.pos)
            if self.lupa_ativa:
                self.lupa_pos = evento.pos
            dentro = (not self._modo_comparacao() and
                      self._tela_para_cena(evento.pos) is not None)
            pygame.mouse.set_cursor(
                pygame.SYSTEM_CURSOR_CROSSHAIR if dentro else pygame.SYSTEM_CURSOR_ARROW)

    def _clique(self, pos):
        if self.seg_modo.clicou(pos):
            return
        comparacao = self._modo_comparacao()
        if not comparacao and self.seg_desenho.clicou(pos):
            return
        if self.seg_tecnica.clicou(pos):
            return
        modo = self.seg_desenho.selecionado
        if not comparacao and modo in (1, 2) and \
                self.chk_preenchido.clicou(pos, self.fontes):
            return
        if not comparacao and self.slider_espessura.clicou(pos):
            return
        if self.chips_resolucao.clicou(pos):
            return
        tecnica = self._tecnica_atual()
        if tecnica == 1 and (self.chips_fator.clicou(pos) or
                             self.chips_padrao.clicou(pos)):
            return
        if tecnica == 2 and self.chips_filtro.clicou(pos):
            return
        if not comparacao and modo == 2 and self.btn_fechar.habilitado and \
                self.btn_fechar.clicou(pos):
            self._fechar_poligono()
            return
        if self.btn_exportar.clicou(pos):
            self._exportar_comparacao() if comparacao else self._exportar_png()
            return
        for b in self.botoes_topo:
            if b.clicou(pos):
                b.pressionado = True
                self._acao_topo(b.texto)
                return
        if not comparacao:
            self._clique_imagem(pos)

    def _clique_imagem(self, pos):
        pt = self._tela_para_cena(pos)
        if pt is None:
            return
        modo = self.seg_desenho.selecionado
        if modo == 0:  # reta
            self.construcao.append(pt)
            if len(self.construcao) == 2:
                (x1, y1), (x2, y2) = self.construcao
                self._adicionar(Reta(x1, y1, x2, y2, self._espessura()))
        elif modo == 1:  # circulo
            self.construcao.append(pt)
            if len(self.construcao) == 2:
                (cx, cy), (bx, by) = self.construcao
                raio = math.hypot(bx - cx, by - cy)
                if raio > 0:
                    self._adicionar(Circunferencia(cx, cy, raio, self._espessura(),
                                                   self.chk_preenchido.marcada))
                else:
                    self.construcao = []
        else:  # poligono
            if len(self.construcao) >= 3 and self._perto_do_primeiro(pos):
                self._fechar_poligono()
            else:
                self.construcao.append(pt)

    def _perto_do_primeiro(self, pos):
        if not self.construcao:
            return False
        p0 = self._cena_para_tela(self.construcao[0])
        return math.hypot(pos[0] - p0[0], pos[1] - p0[1]) <= RAIO_FECHAR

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
        if self._modo_comparacao():
            self._desenhar_comparacao(mouse)
        else:
            self._desenhar_area_trabalho()
            self._desenhar_previa(mouse)
        self._desenhar_painel(mouse)
        self._desenhar_barra_topo(mouse)
        self._desenhar_barra_status()
        if self.lupa_ativa:
            self._desenhar_lupa(mouse)
        if self.toast is not None:
            self.toast.desenhar(self.tela, self.fontes,
                                LARGURA_JANELA - 16, ALTURA_JANELA - ALTURA_STATUS - 16)

    def _desenhar_painel(self, mouse):
        painel = pygame.Rect(0, 0, LARG_PAINEL, ALTURA_JANELA)
        pygame.draw.rect(self.tela, Paleta.superficie, painel)
        pygame.draw.line(self.tela, Paleta.divisor,
                         (LARG_PAINEL, 0), (LARG_PAINEL, ALTURA_JANELA))
        x = MARGEM_PAINEL

        self.tela.blit(self.fontes["titulo"].render("Rasterizador 2D", True,
                                                    Paleta.texto), (x, 24))
        self.tela.blit(self.fontes["subtitulo"].render(
            "TP2 · Computação Gráfica", True, Paleta.texto_secundario), (x, 50))

        self._rotulo("DESENHAR", x, 84)
        self.seg_desenho.desenhar(self.tela, self.fontes, mouse)
        modo = self.seg_desenho.selecionado
        if modo in (1, 2):
            self.chk_preenchido.desenhar(self.tela, self.fontes, mouse)
        self.slider_espessura.desenhar(self.tela, self.fontes, mouse)
        self.btn_fechar.habilitado = (modo == 2 and len(self.construcao) >= 3)
        if modo == 2:
            self.btn_fechar.desenhar(self.tela, self.fontes, mouse)
        if self._modo_comparacao():
            # desenho desabilitado: esmaece a secao DESENHAR
            veu = pygame.Surface((LARG_PAINEL - 2 * MARGEM_PAINEL, 180),
                                 pygame.SRCALPHA)
            veu.fill((*Paleta.superficie, 170))
            self.tela.blit(veu, (x, 78))

        self._rotulo("TÉCNICA", x, 274)
        self.seg_tecnica.desenhar(self.tela, self.fontes, mouse)

        self._rotulo("PARÂMETROS", x, 350)
        self._desenhar_parametros(x, mouse)

        self._rotulo("RESOLUÇÃO", x, 516)
        self.chips_resolucao.desenhar(self.tela, self.fontes, mouse)

        self.btn_exportar.texto = (
            "Exportar comparação" if self._modo_comparacao() else "Exportar PNG")
        self.btn_exportar.desenhar(self.tela, self.fontes, mouse)

    def _desenhar_parametros(self, x, mouse):
        tecnica = self._tecnica_atual()
        if tecnica == 0:
            self.tela.blit(self.fontes["valor"].render(
                "Rasterização direta, sem", True, Paleta.texto_secundario), (x, 376))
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
        if self._mostrar_renderizando:
            texto = "Renderizando…"
        elif self._modo_comparacao() and self._cmp:
            w, h = self.res_render
            tempos = " · ".join(
                f"{item['nome']} {item['tempo'] * 1000:.0f} ms" for item in self._cmp)
            texto = (f"Comparar · {w} × {h} · "
                     f"{len(self.cena.primitivas)} primitivas · {tempos}")
        else:
            w, h = self.res_render
            param = self._param_status()
            texto = (f"{TECNICAS[self._tecnica_atual()]}{param} · {w} × {h} · "
                     f"{len(self.cena.primitivas)} primitivas · "
                     f"render {self.tempo_render * 1000:.0f} ms")
        img = self.fontes["status"].render(texto, True, Paleta.texto_secundario)
        self.tela.blit(img, (LARG_PAINEL + 16, y + ALTURA_STATUS // 2 -
                             img.get_height() // 2))
        img_d = self.fontes["status"].render(self._dica(), True, Paleta.texto_secundario)
        self.tela.blit(img_d, img_d.get_rect(
            midright=(LARGURA_JANELA - 16, y + ALTURA_STATUS // 2)))

    def _param_status(self):
        t = self.seg_tecnica.selecionado
        if t == 1:
            return f" {FATORES[self.chips_fator.selecionado]} {PADROES[self.chips_padrao.selecionado]}"
        if t == 2:
            return f" {FILTROS[self.chips_filtro.selecionado]}"
        return ""

    def _dica(self):
        if self._modo_comparacao():
            return "Segure o botão direito para a lupa"
        modo = self.seg_desenho.selecionado
        n = len(self.construcao)
        if modo == 0:
            return "Clique no segundo ponto da reta" if n == 1 \
                else "Clique no primeiro ponto da reta"
        if modo == 1:
            return "Clique na borda do círculo" if n == 1 \
                else "Clique no centro do círculo"
        if n >= 3:
            return "Clique no primeiro vértice para fechar"
        if n >= 1:
            return "Clique para adicionar vértices"
        return "Clique para o primeiro vértice"

    def _desenhar_area_trabalho(self):
        area = self._area_trabalho()
        pygame.draw.rect(self.tela, Paleta.fundo_trabalho, area)
        escala, ix, iy, img_w, img_h = self._geo
        img = pygame.transform.scale(self.superficie_cena, (img_w, img_h))
        for desloc, alfa in ((6, 18), (10, 10), (14, 5)):
            sombra = pygame.Surface((img_w, img_h), pygame.SRCALPHA)
            sombra.fill((0, 0, 0, alfa))
            self.tela.blit(sombra, (ix, iy + desloc))
        self.tela.blit(img, (ix, iy))
        pygame.draw.rect(self.tela, Paleta.divisor,
                         pygame.Rect(ix - 1, iy - 1, img_w + 2, img_h + 2), width=1)
        w, h = self.res_render
        if self.reduzida:
            legenda = f"{w} × {h} · reduzida para exibição ({escala:.2f}×)"
        else:
            legenda = f"{w} × {h} · exibida a {escala}×"
        img_leg = self.fontes["valor"].render(legenda, True, Paleta.texto_secundario)
        self.tela.blit(img_leg, img_leg.get_rect(
            center=(area.centerx, iy + img_h + 12 + img_leg.get_height() // 2)))

    def _desenhar_previa(self, mouse):
        if not self.construcao:
            return
        cor = Paleta.destaque
        pts = [self._cena_para_tela(p) for p in self.construcao]
        modo = self.seg_desenho.selecionado
        if modo == 0 and len(pts) == 1:
            pygame.draw.line(self.tela, cor, pts[0], mouse, 2)
        elif modo == 1 and len(pts) == 1:
            raio = int(math.hypot(mouse[0] - pts[0][0], mouse[1] - pts[0][1]))
            if raio > 0:
                pygame.draw.circle(self.tela, cor, (int(pts[0][0]), int(pts[0][1])),
                                   raio, 2)
        elif modo == 2 and pts:
            if len(pts) >= 2:
                pygame.draw.lines(self.tela, cor, False, pts, 2)
            pygame.draw.line(self.tela, cor, pts[-1], mouse, 2)
            if len(pts) >= 3 and self._perto_do_primeiro(mouse):
                pygame.draw.circle(self.tela, cor, (int(pts[0][0]), int(pts[0][1])),
                                   RAIO_FECHAR + 2, 2)
        for p in pts:
            c = (int(p[0]), int(p[1]))
            pygame.draw.circle(self.tela, Paleta.superficie, c, 5)
            pygame.draw.circle(self.tela, cor, c, 5, 2)


def main():
    App().executar()


if __name__ == "__main__":
    main()
