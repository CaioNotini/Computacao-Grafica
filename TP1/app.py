"""Orquestração central do app: máquina de estados de modo, roteamento de
eventos de mouse, lista de objetos e loop principal de renderização.

Toda a entrada do usuário é via mouse (clique e arraste) sobre a toolbar ou
sobre a área de desenho (canvas) — não há captura de teclado em nenhum modo.
"""

import pygame

from constants import (
    LARGURA_JANELA, ALTURA_JANELA, CANVAS_RECT, TOOLBAR_ESQUERDA_RECT, TOOLBAR_DIREITA_RECT,
    COR_FUNDO_CANVAS, COR_FUNDO_TOOLBAR, COR_OBJETO_PADRAO, COR_SELECAO,
    COR_JANELA_RECORTE, COR_ORIGINAL_APAGADO, COR_RECORTADO,
    COR_GRADE_MENOR, COR_GRADE_MAIOR, TAMANHO_GRADE_MENOR, TAMANHO_GRADE_MAIOR,
    AZUL_CLARO, BRANCO, CINZA_CLARO, VERMELHO, FONTE_NOME, FONTE_TAMANHO, FPS,
    PALETA_CORES, ALTURA_PAINEL_ESTILO,
)
from geometry import Ponto, Reta, Poligono, Circulo, contido_no_retangulo, pontos_do_objeto, distancia
from rasterization import dda, bresenham_reta, bresenham_circulo
from fill import flood_fill, boundary_fill
from transformations import transladar, rotacionar, escalar, refletir_x, refletir_y, refletir_xy
from clipping import cohen_sutherland, liang_barsky
from ui import Botao, Slider, Secao

LIMIAR_FECHAR_POLIGONO = 8  # pixels de distância para fechar o polígono clicando perto do 1º vértice
LARGURA_MINIMA_RECORTE = 5  # px — abaixo disso, a janela de recorte é descartada por ser inútil/perigosa
# Espaço do topo da janela até a 1ª caixa de seção — precisa ser maior que a
# altura do rótulo da seção (que "vaza" 8px acima da borda da caixa), senão
# o texto fica quase cortado pela borda superior da janela.
MARGEM_TOPO_TOOLBAR = 28

# Modos em que o usuário está criando geometria nova — nesses (e só nesses)
# o slider de espessura faz sentido, pois só se aplica ao PRÓXIMO objeto.
MODOS_DESENHO = ('PONTO', 'RETA_DDA', 'RETA_BRESENHAM', 'CIRCULO', 'POLIGONO')
# A paleta de cores também aparece em Preencher, onde define a cor do preenchimento.
MODOS_PAINEL_ESTILO = MODOS_DESENHO + ('PREENCHER',)


class App:
    def __init__(self):
        pygame.init()
        self.tela = pygame.display.set_mode((LARGURA_JANELA, ALTURA_JANELA))
        pygame.display.set_caption("TP1 - Computação Gráfica 2D")
        self.relogio = pygame.time.Clock()
        self.fonte = pygame.font.SysFont(FONTE_NOME, FONTE_TAMANHO)

        self.canvas = pygame.Surface((CANVAS_RECT.width, CANVAS_RECT.height))

        self.rodando = True
        self.modo = 'PONTO'

        self.objetos = []   # Ponto, Reta, Poligono
        self.circulos = []  # Circulo — lista separada, mas também selecionável/transformável

        self.ponto_pendente = None          # aguardando 2º clique (reta/círculo)
        self.vertices_poligono_atual = []   # polígono sendo desenhado

        self.objeto_selecionado = None
        self.retangulo_selecao_inicio = None  # canvas-relativo, durante arraste

        self.sub_modo_transformacao = None
        self.pontos_originais_transformacao = None
        self.pontos_preview_transformacao = None
        self.sliders_transformacao = {}

        self.algoritmo_preenchimento_atual = 'flood'
        self.cor_borda_boundary_pendente = None  # amostrada no 1º clique do Boundary Fill
        # [{'superficie': pygame.Surface, 'pos': (x0, y0)}, ...] — independente
        # dos objetos. Cada preenchimento vira UMA Surface pré-renderizada
        # (custo pago uma vez, no clique) em vez de replotar pixel a pixel a
        # cada frame — importante porque um preenchimento pode cobrir uma
        # fração grande do canvas (~660 mil pixels no pior caso).
        self.preenchimentos = []

        self.janela_recorte = None            # pygame.Rect canvas-relativo
        self.janela_recorte_inicio = None      # durante arraste
        self.recorte_info = None              # dict com o resumo do último recorte aplicado (ver _aplicar_recorte)

        self.cor_atual = COR_OBJETO_PADRAO   # cor usada ao criar o próximo objeto
        self.espessura_atual = 1             # espessura (em pixels) do próximo objeto

        self.grade_visivel = True
        self.tela_cheia = False

        self._montar_toolbar()

    # ------------------------------------------------------------------ #
    # Construção da toolbar (mouse-only)
    # ------------------------------------------------------------------ #
    def _layout_toolbar(self):
        """Recalcula a posição de cada botão/seção da toolbar a cada frame —
        barato (poucos botões) e evita duplicar layout entre clique e
        desenho. A toolbar é dividida em 2 colunas pra caber na tela: a
        **esquerda** tem os algoritmos de desenho e a seleção (uso
        constante); a **direita** tem edição/recorte/ações e é onde a área
        contextual (sub-modos, sliders) é ancorada. Devolve as caixas de
        seção (só visual), os botões de modo (das duas colunas juntos), os
        de Cohen-Sutherland/Liang-Barsky (só quando Recortar está ativo),
        os de Ações, e os y's onde cada área contextual começa."""
        altura_botao, espaco_botao = 32, 6
        pad_topo, pad_base, gap_secoes = 14, 10, 14

        secoes = []
        botoes_modo = {}

        # ============== COLUNA ESQUERDA (algoritmos + seleção) ==============
        x_esq, largura_esq = TOOLBAR_ESQUERDA_RECT.x + 10, TOOLBAR_ESQUERDA_RECT.width - 20
        y = MARGEM_TOPO_TOOLBAR

        # --- Desenho -----------------------------------------------------
        y_inicio = y
        y_botao = y + pad_topo
        for chave, rotulo in [
            ('PONTO', 'Ponto'),
            ('RETA_DDA', 'Reta DDA'),
            ('RETA_BRESENHAM', 'Reta Bresenham'),
            ('CIRCULO', 'Círculo (Bresenham)'),
            ('POLIGONO', 'Polígono'),
        ]:
            botoes_modo[chave] = Botao((x_esq, y_botao, largura_esq, altura_botao), rotulo)
            y_botao += altura_botao + espaco_botao
        altura_caixa = y_botao - espaco_botao - y_inicio + pad_base
        secoes.append((pygame.Rect(x_esq - 4, y_inicio, largura_esq + 8, altura_caixa), 'Desenho'))
        y = y_inicio + altura_caixa + gap_secoes

        # --- Seleção -------------------------------------------------------
        y_inicio = y
        y_botao = y + pad_topo
        botoes_modo['SELECAO'] = Botao((x_esq, y_botao, largura_esq, altura_botao), 'Selecionar')
        y_botao += altura_botao + espaco_botao
        altura_caixa = y_botao - espaco_botao - y_inicio + pad_base
        secoes.append((pygame.Rect(x_esq - 4, y_inicio, largura_esq + 8, altura_caixa), 'Seleção'))
        y = y_inicio + altura_caixa + gap_secoes

        y_contextual_esquerda = y

        # ============== COLUNA DIREITA (edição/recorte/ações) ===============
        x_dir, largura_dir = TOOLBAR_DIREITA_RECT.x + 10, TOOLBAR_DIREITA_RECT.width - 20
        y = MARGEM_TOPO_TOOLBAR

        # --- Edição --------------------------------------------------------
        y_inicio = y
        y_botao = y + pad_topo
        for chave, rotulo in [
            ('TRANSFORMAR', 'Transformar'),
            ('PREENCHER', 'Preencher'),
        ]:
            botoes_modo[chave] = Botao((x_dir, y_botao, largura_dir, altura_botao), rotulo)
            y_botao += altura_botao + espaco_botao
        altura_caixa = y_botao - espaco_botao - y_inicio + pad_base
        secoes.append((pygame.Rect(x_dir - 4, y_inicio, largura_dir + 8, altura_caixa), 'Edição'))
        y = y_inicio + altura_caixa + gap_secoes

        # --- Recorte (cresce quando o modo Recortar está ativo) ------------
        y_inicio = y
        y_botao = y + pad_topo
        botoes_modo['RECORTAR'] = Botao((x_dir, y_botao, largura_dir, altura_botao), 'Recortar')
        y_botao += altura_botao + espaco_botao
        botoes_recorte_sub = {}
        if self.modo == 'RECORTAR':
            botoes_recorte_sub['cohen_sutherland'] = Botao((x_dir, y_botao, largura_dir, altura_botao), 'Cohen-Sutherland')
            y_botao += altura_botao + espaco_botao
            botoes_recorte_sub['liang_barsky'] = Botao((x_dir, y_botao, largura_dir, altura_botao), 'Liang-Barsky')
            y_botao += altura_botao + espaco_botao
        altura_caixa = y_botao - espaco_botao - y_inicio + pad_base
        secoes.append((pygame.Rect(x_dir - 4, y_inicio, largura_dir + 8, altura_caixa), 'Recorte'))
        y = y_inicio + altura_caixa + gap_secoes

        y_contextual_direita = y

        # --- Ações (ancorada perto do rodapé, tamanho fixo) -----------------
        itens_acoes = [
            ('limpar_cena', 'Limpar cena'),
            ('excluir_selecionado', 'Excluir selecionado'),
            ('alternar_grade', 'Mostrar/Ocultar grade'),
            ('remover_recorte', 'Remover recorte'),
            ('alternar_tela_cheia', 'Tela cheia'),
        ]
        altura_caixa_acoes = (
            pad_topo + len(itens_acoes) * altura_botao
            + (len(itens_acoes) - 1) * espaco_botao + pad_base
        )
        y_inicio_acoes = ALTURA_JANELA - 10 - altura_caixa_acoes
        y_botao = y_inicio_acoes + pad_topo
        botoes_acoes = {}
        for chave, rotulo in itens_acoes:
            if chave == 'alternar_grade':
                ativo = self.grade_visivel
            elif chave == 'alternar_tela_cheia':
                ativo = self.tela_cheia
            else:
                ativo = False
            habilitado = self.objeto_selecionado is not None if chave == 'excluir_selecionado' else True
            botoes_acoes[chave] = Botao(
                (x_dir, y_botao, largura_dir, altura_botao), rotulo, ativo=ativo, habilitado=habilitado,
            )
            y_botao += altura_botao + espaco_botao
        secoes.append((pygame.Rect(x_dir - 4, y_inicio_acoes, largura_dir + 8, altura_caixa_acoes), 'Ações'))

        return {
            'secoes': secoes,
            'botoes_modo': botoes_modo,
            'botoes_recorte_sub': botoes_recorte_sub,
            'botoes_acoes': botoes_acoes,
            'y_contextual_esquerda': y_contextual_esquerda,
            'y_contextual_direita': y_contextual_direita,
        }

    def _montar_toolbar(self):
        """Só inicializa o que precisa de estado persistente entre frames —
        o slider de espessura guarda valor e estado de arraste, então não
        pode ser recriado a cada frame como os botões (isso resetaria o
        arraste em andamento)."""
        self._montar_painel_estilo(self._layout_toolbar()['y_contextual_esquerda'])

    def _montar_painel_estilo(self, y_contextual_esquerda):
        """Paleta de cores + slider de espessura, mostrados só nos modos de
        criação de geometria (MODOS_DESENHO) e em Preencher — ficam sempre
        na coluna esquerda, logo abaixo da seção Seleção (mesmo quando o
        modo Preencher, que é um botão da coluna direita, está ativo)."""
        x, largura = TOOLBAR_ESQUERDA_RECT.x + 10, TOOLBAR_ESQUERDA_RECT.width - 20
        y = y_contextual_esquerda
        tamanho_swatch, espaco_swatch, por_linha = 24, 6, 4

        self.paleta_cores = []
        for i, cor in enumerate(PALETA_CORES):
            col, lin = i % por_linha, i // por_linha
            rect = pygame.Rect(
                x + col * (tamanho_swatch + espaco_swatch),
                y + 20 + lin * (tamanho_swatch + espaco_swatch),
                tamanho_swatch, tamanho_swatch,
            )
            self.paleta_cores.append((cor, rect))

        n_linhas = -(-len(PALETA_CORES) // por_linha)  # arredonda pra cima
        y_slider = y + 20 + n_linhas * (tamanho_swatch + espaco_swatch) + 22
        self.slider_espessura = Slider((x, y_slider, largura, 6), 1, 6, 1, 'Espessura', unidade='px')

    def _botoes_contextuais_esquerda(self, y_contextual_esquerda):
        """Só 'Fechar Polígono' mora na coluna esquerda — fica logo abaixo
        do painel de estilo (que também aparece em Polígono, por estar em
        MODOS_DESENHO)."""
        x, largura = TOOLBAR_ESQUERDA_RECT.x + 10, TOOLBAR_ESQUERDA_RECT.width - 20
        y = y_contextual_esquerda + (ALTURA_PAINEL_ESTILO if self.modo in MODOS_PAINEL_ESTILO else 0)
        altura_botao = 32
        botoes = {}

        if self.modo == 'POLIGONO' and len(self.vertices_poligono_atual) >= 3:
            botoes['fechar_poligono'] = Botao((x, y, largura, altura_botao), 'Fechar Polígono')

        return botoes

    def _botoes_contextuais_direita(self, y_contextual_direita):
        """(Re)constrói a área contextual da coluna direita a cada frame —
        é barata (poucos botões) e evita duplicar estado entre modos."""
        x, largura = TOOLBAR_DIREITA_RECT.x + 10, TOOLBAR_DIREITA_RECT.width - 20
        y = y_contextual_direita
        altura_botao = 32
        espaco = 6
        botoes = {}

        if self.modo == 'TRANSFORMAR' and self.objeto_selecionado is not None:
            if self.sub_modo_transformacao is None:
                for chave, rotulo in [
                    ('translacao', 'Translação'),
                    ('rotacao', 'Rotação'),
                    ('escala', 'Escala'),
                    ('reflexao_x', 'Reflexão X'),
                    ('reflexao_y', 'Reflexão Y'),
                    ('reflexao_xy', 'Reflexão XY'),
                ]:
                    botoes[f'transf_{chave}'] = Botao((x, y, largura, altura_botao), rotulo)
                    y += altura_botao + espaco
            else:
                # Translação tem 2 sliders empilhados (dx, dy); as demais
                # transformações têm no máximo 1 slider — por isso o espaço
                # antes de Confirmar/Cancelar é maior no caso da translação.
                y += 110 if self.sub_modo_transformacao == 'translacao' else 55
                botoes['confirmar'] = Botao((x, y, largura, altura_botao), 'Confirmar')
                y += altura_botao + espaco
                botoes['cancelar'] = Botao((x, y, largura, altura_botao), 'Cancelar')
                y += altura_botao + espaco

        elif self.modo == 'PREENCHER':
            botoes['flood_fill'] = Botao(
                (x, y, largura, altura_botao), 'Flood Fill',
                ativo=self.algoritmo_preenchimento_atual == 'flood',
            )
            y += altura_botao + espaco
            botoes['boundary_fill'] = Botao(
                (x, y, largura, altura_botao), 'Boundary Fill',
                ativo=self.algoritmo_preenchimento_atual == 'boundary',
            )
            y += altura_botao + espaco

        return botoes

    # ------------------------------------------------------------------ #
    # Loop principal
    # ------------------------------------------------------------------ #
    def executar(self):
        while self.rodando:
            for evento in pygame.event.get():
                self._processar_evento(evento)
            self._desenhar_frame()
            self.relogio.tick(FPS)
        pygame.quit()

    def _processar_evento(self, evento):
        if evento.type == pygame.QUIT:
            self.rodando = False
            return

        layout = self._layout_toolbar()
        botoes_contextuais_esq = self._botoes_contextuais_esquerda(layout['y_contextual_esquerda'])
        botoes_contextuais_dir = self._botoes_contextuais_direita(layout['y_contextual_direita'])

        # 1) botões de modo (Desenho / Seleção / Edição / Recorte)
        for modo, botao in layout['botoes_modo'].items():
            if botao.clicado(evento):
                self._mudar_modo(modo)
                return

        # 2) botões de Ações (sempre disponíveis, em qualquer modo)
        for chave, botao in layout['botoes_acoes'].items():
            if botao.clicado(evento):
                self._acionar_acao(chave)
                return

        # 3) Cohen-Sutherland / Liang-Barsky (só quando Recortar está ativo)
        for chave, botao in layout['botoes_recorte_sub'].items():
            if botao.clicado(evento):
                self._acionar_botao_sub(chave)
                return

        # 4) paleta de cores e slider de espessura (coluna esquerda)
        if self.modo in MODOS_PAINEL_ESTILO:
            if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                for cor, rect in self.paleta_cores:
                    if rect.collidepoint(evento.pos):
                        self.cor_atual = cor
                        return
            if self.modo in MODOS_DESENHO and self.slider_espessura.cuidar_evento(evento):
                self.espessura_atual = int(round(self.slider_espessura.valor))
                return

        # 5) botões contextuais (Fechar Polígono à esquerda; Transformar/Preencher à direita)
        for chave, botao in {**botoes_contextuais_esq, **botoes_contextuais_dir}.items():
            if botao.clicado(evento):
                self._acionar_botao_sub(chave)
                return

        # 6) sliders da sub-toolbar de transformação
        if self.sub_modo_transformacao is not None:
            mudou = False
            for slider in self.sliders_transformacao.values():
                if slider.cuidar_evento(evento):
                    mudou = True
            if mudou:
                self._recalcular_preview_transformacao()
            if self.sliders_transformacao:
                return

        # 7) eventos sobre o canvas
        if CANVAS_RECT.collidepoint(getattr(evento, 'pos', (-1, -1))):
            self._processar_evento_canvas(evento)
        elif evento.type == pygame.MOUSEBUTTONUP and evento.button == 1:
            # solta o botão fora do canvas (ex.: arrastou em direção à toolbar) —
            # ainda assim conclui o arraste em andamento, com a posição grudada
            # na borda do canvas, para não deixar seleção/janela de recorte presas
            self._finalizar_arraste_fora_do_canvas(evento)

    def _acionar_acao(self, chave):
        if chave == 'limpar_cena':
            self._limpar_tudo()
        elif chave == 'excluir_selecionado':
            self._excluir_selecionado()
        elif chave == 'alternar_grade':
            self.grade_visivel = not self.grade_visivel
        elif chave == 'remover_recorte':
            self._limpar_recorte()
        elif chave == 'alternar_tela_cheia':
            self._alternar_tela_cheia()

    def _alternar_tela_cheia(self):
        """pygame.FULLSCREEN muda o modo de vídeo para LARGURA_JANELA x
        ALTURA_JANELA — como a superfície continua tendo exatamente esse
        tamanho, o mouse já reporta coordenadas nessa mesma resolução, sem
        precisar de conversão extra no resto do app. (`FULLSCREEN | SCALED`
        seria a opção que deixa o SDL escalar pra qualquer resolução de
        monitor, mas exige um renderer acelerado que nem toda máquina tem —
        em testes aqui, `SCALED` falhava com "failed to create renderer"."""
        self.tela_cheia = not self.tela_cheia
        flags = pygame.FULLSCREEN if self.tela_cheia else 0
        self.tela = pygame.display.set_mode((LARGURA_JANELA, ALTURA_JANELA), flags)

    def _pos_canvas_clamped(self, pos_tela):
        largura, altura = self.canvas.get_size()
        x, y = self._pos_canvas(pos_tela)
        return max(0, min(largura - 1, x)), max(0, min(altura - 1, y))

    def _finalizar_arraste_fora_do_canvas(self, evento):
        if self.modo == 'SELECAO' and self.retangulo_selecao_inicio is not None:
            fim = self._pos_canvas_clamped(evento.pos)
            self._selecionar_por_retangulo(self.retangulo_selecao_inicio, fim)
            self.retangulo_selecao_inicio = None
        elif self.modo == 'RECORTAR' and self.janela_recorte_inicio is not None:
            fim = self._pos_canvas_clamped(evento.pos)
            self._definir_janela_recorte_se_valida(self.janela_recorte_inicio, fim)
            self.janela_recorte_inicio = None

    def _mudar_modo(self, novo_modo):
        self.modo = novo_modo
        self.ponto_pendente = None
        self.vertices_poligono_atual = []
        self._cancelar_transformacao()
        self.retangulo_selecao_inicio = None
        self.janela_recorte_inicio = None
        self.cor_borda_boundary_pendente = None
        # A seleção só é relevante em Selecionar e Transformar; nos demais
        # modos o retângulo amarelo de destaque ficaria "preso" na tela sem
        # relação com a ação atual.
        if novo_modo not in ('SELECAO', 'TRANSFORMAR'):
            self.objeto_selecionado = None

    def _acionar_botao_sub(self, chave):
        if chave == 'fechar_poligono':
            self._fechar_poligono()
        elif chave.startswith('transf_'):
            self._iniciar_sub_transformacao(chave[len('transf_'):])
        elif chave == 'confirmar':
            self._confirmar_transformacao()
        elif chave == 'cancelar':
            self._cancelar_transformacao()
        elif chave == 'flood_fill':
            self.algoritmo_preenchimento_atual = 'flood'
            self.cor_borda_boundary_pendente = None
        elif chave == 'boundary_fill':
            self.algoritmo_preenchimento_atual = 'boundary'
            self.cor_borda_boundary_pendente = None
        elif chave == 'cohen_sutherland':
            self._aplicar_recorte(cohen_sutherland, 'Cohen-Sutherland')
        elif chave == 'liang_barsky':
            self._aplicar_recorte(liang_barsky, 'Liang-Barsky')

    # ------------------------------------------------------------------ #
    # Interação no canvas, por modo
    # ------------------------------------------------------------------ #
    def _pos_canvas(self, pos_tela):
        return pos_tela[0] - CANVAS_RECT.x, pos_tela[1] - CANVAS_RECT.y

    def _processar_evento_canvas(self, evento):
        if self.modo in ('PONTO', 'RETA_DDA', 'RETA_BRESENHAM', 'CIRCULO', 'POLIGONO'):
            if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                self._clique_desenho(self._pos_canvas(evento.pos))

        elif self.modo == 'SELECAO':
            if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                self.retangulo_selecao_inicio = self._pos_canvas(evento.pos)
            elif evento.type == pygame.MOUSEBUTTONUP and evento.button == 1 and self.retangulo_selecao_inicio:
                fim = self._pos_canvas(evento.pos)
                self._selecionar_por_retangulo(self.retangulo_selecao_inicio, fim)
                self.retangulo_selecao_inicio = None

        elif self.modo == 'PREENCHER':
            if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                self._preencher_no_ponto(self._pos_canvas(evento.pos))

        elif self.modo == 'RECORTAR':
            if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                self.janela_recorte_inicio = self._pos_canvas(evento.pos)
            elif evento.type == pygame.MOUSEBUTTONUP and evento.button == 1 and self.janela_recorte_inicio:
                fim = self._pos_canvas(evento.pos)
                self._definir_janela_recorte_se_valida(self.janela_recorte_inicio, fim)
                self.janela_recorte_inicio = None

    def _clique_desenho(self, pos):
        x, y = pos
        if self.modo == 'PONTO':
            self.objetos.append(Ponto(x, y, self.cor_atual, self.espessura_atual))
            return

        if self.modo in ('RETA_DDA', 'RETA_BRESENHAM'):
            if self.ponto_pendente is None:
                self.ponto_pendente = Ponto(x, y)
            else:
                algoritmo = 'dda' if self.modo == 'RETA_DDA' else 'bresenham'
                self.objetos.append(Reta(
                    self.ponto_pendente, Ponto(x, y),
                    cor=self.cor_atual, algoritmo=algoritmo, espessura=self.espessura_atual,
                ))
                self.ponto_pendente = None
            return

        if self.modo == 'CIRCULO':
            if self.ponto_pendente is None:
                self.ponto_pendente = Ponto(x, y)
            else:
                self.circulos.append(Circulo(
                    self.ponto_pendente, Ponto(x, y),
                    cor=self.cor_atual, espessura=self.espessura_atual,
                ))
                self.ponto_pendente = None
            return

        if self.modo == 'POLIGONO':
            if self.vertices_poligono_atual:
                primeiro = self.vertices_poligono_atual[0]
                if len(self.vertices_poligono_atual) >= 3 and distancia(primeiro, Ponto(x, y)) <= LIMIAR_FECHAR_POLIGONO:
                    self._fechar_poligono()
                    return
            self.vertices_poligono_atual.append(Ponto(x, y))

    def _fechar_poligono(self):
        if len(self.vertices_poligono_atual) >= 3:
            self.objetos.append(Poligono(
                list(self.vertices_poligono_atual),
                cor=self.cor_atual, espessura=self.espessura_atual,
            ))
        self.vertices_poligono_atual = []

    def _retangulo_normalizado(self, inicio, fim):
        x1, y1 = inicio
        x2, y2 = fim
        return pygame.Rect(min(x1, x2), min(y1, y2), abs(x2 - x1), abs(y2 - y1))

    def _definir_janela_recorte_se_valida(self, inicio, fim):
        """Só substitui self.janela_recorte se o arraste resultou num
        retângulo com tamanho mínimo — um clique sem arrastar (ou um arrasto
        de 1-2px) geraria uma janela de área ~zero que recorta tudo para
        fora, parecendo um bug. Um arrasto degenerado é simplesmente
        ignorado, mantendo a janela válida anterior (se houver)."""
        rect = self._retangulo_normalizado(inicio, fim)
        if rect.width >= LARGURA_MINIMA_RECORTE and rect.height >= LARGURA_MINIMA_RECORTE:
            self.janela_recorte = rect
            # o resumo (contagem mantidos/removidos) do recorte anterior não
            # vale mais pra essa janela nova — só volta quando o algoritmo
            # for aplicado de novo, senão mostraria números errados.
            self.recorte_info = None

    def _selecionar_por_retangulo(self, inicio, fim):
        rect = self._retangulo_normalizado(inicio, fim)
        self.objeto_selecionado = None
        for objeto in self.objetos + self.circulos:
            if contido_no_retangulo(pontos_do_objeto(objeto), rect):
                self.objeto_selecionado = objeto
                break

    def _limpar_tudo(self):
        self.objetos = []
        self.circulos = []
        self.preenchimentos = []
        self.cor_borda_boundary_pendente = None
        self.ponto_pendente = None
        self.vertices_poligono_atual = []
        self.objeto_selecionado = None
        self._cancelar_transformacao()
        self.janela_recorte = None
        self.janela_recorte_inicio = None
        self.recorte_info = None

    def _excluir_selecionado(self):
        if self.objeto_selecionado is None:
            return
        if self.objeto_selecionado in self.objetos:
            self.objetos.remove(self.objeto_selecionado)
        elif self.objeto_selecionado in self.circulos:
            self.circulos.remove(self.objeto_selecionado)
        self.objeto_selecionado = None
        self._cancelar_transformacao()

    # ------------------------------------------------------------------ #
    # Transformações (preview não-destrutivo + confirmação)
    # ------------------------------------------------------------------ #
    def _iniciar_sub_transformacao(self, chave):
        if self.objeto_selecionado is None:
            return
        self.sub_modo_transformacao = chave
        self.pontos_originais_transformacao = [p.copia() for p in pontos_do_objeto(self.objeto_selecionado)]
        self.sliders_transformacao = {}

        x, largura = TOOLBAR_DIREITA_RECT.x + 10, TOOLBAR_DIREITA_RECT.width - 20
        y = self._layout_toolbar()['y_contextual_direita'] + 20

        if chave == 'translacao':
            self.sliders_transformacao['dx'] = Slider((x, y, largura, 6), -300, 300, 0, 'dx', unidade='px')
            self.sliders_transformacao['dy'] = Slider((x, y + 50, largura, 6), -300, 300, 0, 'dy', unidade='px')
        elif chave == 'rotacao':
            self.sliders_transformacao['angulo'] = Slider((x, y, largura, 6), -180, 180, 0, 'Ângulo', unidade='°')
        elif chave == 'escala':
            self.sliders_transformacao['fator'] = Slider(
                (x, y, largura, 6), 0.1, 3.0, 1.0, 'Fator', casas_decimais=2, unidade='x',
            )

        self._recalcular_preview_transformacao()

    def _recalcular_preview_transformacao(self):
        originais = self.pontos_originais_transformacao
        chave = self.sub_modo_transformacao
        # Para Círculo, o pivô de rotação/escala/reflexão deve ser o centro
        # de verdade (não o centroide de [centro, ponto_borda], que fica no
        # meio do raio e deformaria/deslocaria o círculo). Para Reta/Poligono,
        # `centro=None` mantém o padrão de usar o centroide do próprio objeto.
        centro = None
        if isinstance(self.objeto_selecionado, Circulo):
            centro_circulo = self.objeto_selecionado.centro
            centro = (centro_circulo.x, centro_circulo.y)

        if chave == 'translacao':
            dx = self.sliders_transformacao['dx'].valor
            dy = self.sliders_transformacao['dy'].valor
            self.pontos_preview_transformacao = transladar(originais, dx, dy)
        elif chave == 'rotacao':
            angulo = self.sliders_transformacao['angulo'].valor
            self.pontos_preview_transformacao = rotacionar(originais, angulo, centro=centro)
        elif chave == 'escala':
            fator = self.sliders_transformacao['fator'].valor
            self.pontos_preview_transformacao = escalar(originais, fator, centro=centro)
        elif chave == 'reflexao_x':
            self.pontos_preview_transformacao = refletir_x(originais, centro=centro)
        elif chave == 'reflexao_y':
            self.pontos_preview_transformacao = refletir_y(originais, centro=centro)
        elif chave == 'reflexao_xy':
            self.pontos_preview_transformacao = refletir_xy(originais, centro=centro)

    def _confirmar_transformacao(self):
        if self.pontos_preview_transformacao is None:
            return
        alvo = pontos_do_objeto(self.objeto_selecionado)
        for ponto_ref, transformado in zip(alvo, self.pontos_preview_transformacao):
            ponto_ref.x = transformado.x
            ponto_ref.y = transformado.y
        self._cancelar_transformacao()

    def _cancelar_transformacao(self):
        self.sub_modo_transformacao = None
        self.pontos_originais_transformacao = None
        self.pontos_preview_transformacao = None
        self.sliders_transformacao = {}

    # ------------------------------------------------------------------ #
    # Preenchimento — opera direto nos pixels já renderizados no canvas, não
    # em vértices de um objeto específico. Por isso funciona em QUALQUER área
    # fechada visível: um Polígono feito pela ferramenta dedicada, um círculo,
    # ou uma forma "desenhada à mão" com várias Retas soltas.
    # ------------------------------------------------------------------ #
    def _preencher_no_ponto(self, pos):
        x, y = pos
        largura, altura = self.canvas.get_size()
        if not (0 <= x < largura and 0 <= y < altura):
            return

        def obter_pixel(px, py):
            cor = tuple(self.canvas.get_at((px, py))[:3])
            return tuple(COR_FUNDO_CANVAS) if self._cor_e_fundo(cor) else cor

        cor_preenchimento = tuple(self.cor_atual)
        pixels = set()

        def definir_pixel(px, py, cor):
            # não pinta o canvas de verdade (ele é redesenhado do zero a cada
            # frame) — só registra quais pixels o algoritmo alcançou, para
            # serem plotados como uma camada persistente em _desenhar_objetos
            pixels.add((px, py))

        if self.algoritmo_preenchimento_atual == 'boundary':
            if self.cor_borda_boundary_pendente is None:
                # 1º clique do Boundary Fill: tenta amostrar a cor da borda
                # perto do clique. Se não achar nada por perto (só fundo),
                # NÃO avança de estado — o usuário continua vendo a dica
                # "clique perto da borda" e pode tentar de novo, em vez de
                # gastar o 2º clique com uma borda == fundo (que não faria nada).
                cor_amostrada = self._amostrar_cor_borda(x, y)
                if cor_amostrada != tuple(COR_FUNDO_CANVAS):
                    self.cor_borda_boundary_pendente = cor_amostrada
                return
            cor_borda = self.cor_borda_boundary_pendente
            self.cor_borda_boundary_pendente = None
            boundary_fill(obter_pixel, definir_pixel, x, y, (largura, altura),
                          cor_preenchimento, cor_borda)
        else:
            cor_alvo = obter_pixel(x, y)
            flood_fill(obter_pixel, definir_pixel, x, y, (largura, altura),
                       cor_preenchimento, cor_alvo=cor_alvo)

        if pixels:
            self.preenchimentos.append(self._construir_superficie_preenchimento(pixels, cor_preenchimento))

    def _construir_superficie_preenchimento(self, pixels, cor):
        """Constrói, uma única vez, uma Surface com alpha do tamanho da caixa
        delimitadora dos pixels preenchidos — permite desenhar o
        preenchimento inteiro a cada frame com um único blit, em vez de
        milhares de set_at (importante para preenchimentos grandes)."""
        xs = [px for px, _ in pixels]
        ys = [py for _, py in pixels]
        x0, y0 = min(xs), min(ys)
        largura = max(xs) - x0 + 1
        altura = max(ys) - y0 + 1
        superficie = pygame.Surface((largura, altura), pygame.SRCALPHA)
        cor_rgba = (*cor, 255)
        for (px, py) in pixels:
            superficie.set_at((px - x0, py - y0), cor_rgba)
        return {'superficie': superficie, 'pos': (x0, y0)}

    def _cor_e_fundo(self, cor):
        """Pra Flood/Boundary Fill: trata os pixels da grade como se fossem
        fundo, senão a linha de grade vira uma 'parede' de cor diferente e
        interrompe o preenchimento — a grade é só um guia visual, nunca faz
        parte do desenho de verdade."""
        return cor == tuple(COR_FUNDO_CANVAS) or cor in (COR_GRADE_MENOR, COR_GRADE_MAIOR)

    def _amostrar_cor_borda(self, x, y, raio_busca=6):
        """Procura, num raio pequeno ao redor do clique, o pixel não-fundo
        mais próximo — evita exigir precisão de clicar exatamente em cima de
        uma linha de 1px para capturar a cor da borda no Boundary Fill."""
        largura, altura = self.canvas.get_size()
        melhor, melhor_dist = None, None
        for dy in range(-raio_busca, raio_busca + 1):
            for dx in range(-raio_busca, raio_busca + 1):
                px, py = x + dx, y + dy
                if not (0 <= px < largura and 0 <= py < altura):
                    continue
                cor = tuple(self.canvas.get_at((px, py))[:3])
                if self._cor_e_fundo(cor):
                    continue
                dist = dx * dx + dy * dy
                if melhor is None or dist < melhor_dist:
                    melhor, melhor_dist = cor, dist
        return melhor if melhor is not None else tuple(COR_FUNDO_CANVAS)

    # ------------------------------------------------------------------ #
    # Recorte
    # ------------------------------------------------------------------ #
    def _aplicar_recorte(self, funcao_recorte, nome_algoritmo):
        """Recorta contra a janela atual toda Reta solta e toda aresta de
        Poligono — cada aresta de um polígono é, para efeito de recorte, uma
        reta independente, então recebe o mesmo tratamento.

        Cada segmento (Reta solta ou aresta de Poligono) é passado pra
        `funcao_recorte(p1, p2, janela)`, que devolve **ou** uma tupla
        `(x1, y1, x2, y2)` com o trecho do segmento que ficou dentro da
        janela (arredondado pra inteiro), **ou** `None` se o segmento
        inteiro está fora da janela (nada dele é visível). É esse contrato
        de retorno que decide o que `_desenhar_objetos` desenha: tupla vira
        o trecho verde "mantido"; `None` vira o marcador de X vermelho
        "removido por inteiro" (ver `_desenhar_marcador_removido`)."""
        if self.janela_recorte is None:
            return
        r = self.janela_recorte
        janela = (r.left, r.top, r.right, r.bottom)
        total_segmentos = 0
        total_removidos = 0
        for objeto in self.objetos:
            if isinstance(objeto, Reta):
                objeto.recorte_ativo = True
                objeto.pontos_recortados = funcao_recorte(objeto.p1, objeto.p2, janela)
                total_segmentos += 1
                if objeto.pontos_recortados is None:
                    total_removidos += 1
            elif isinstance(objeto, Poligono):
                objeto.recorte_ativo = True
                objeto.recorte_por_aresta = [
                    funcao_recorte(p1, p2, janela) for p1, p2 in objeto.arestas()
                ]
                for resultado in objeto.recorte_por_aresta:
                    total_segmentos += 1
                    if resultado is None:
                        total_removidos += 1

        self.recorte_info = {
            'algoritmo': nome_algoritmo,
            'total': total_segmentos,
            'removidos': total_removidos,
            'mantidos': total_segmentos - total_removidos,
        }

    def _limpar_recorte(self):
        self.janela_recorte = None
        self.recorte_info = None
        for objeto in self.objetos:
            if isinstance(objeto, Reta):
                objeto.recorte_ativo = False
                objeto.pontos_recortados = None
            elif isinstance(objeto, Poligono):
                objeto.recorte_ativo = False
                objeto.recorte_por_aresta = []

    # ------------------------------------------------------------------ #
    # Renderização
    # ------------------------------------------------------------------ #
    def _desenhar_grade(self):
        if not self.grade_visivel:
            return
        largura, altura = self.canvas.get_size()
        for x in range(0, largura, TAMANHO_GRADE_MENOR):
            cor = COR_GRADE_MAIOR if x % TAMANHO_GRADE_MAIOR == 0 else COR_GRADE_MENOR
            pygame.draw.line(self.canvas, cor, (x, 0), (x, altura))
        for y in range(0, altura, TAMANHO_GRADE_MENOR):
            cor = COR_GRADE_MAIOR if y % TAMANHO_GRADE_MAIOR == 0 else COR_GRADE_MENOR
            pygame.draw.line(self.canvas, cor, (0, y), (largura, y))

    def _desenhar_frame(self):
        self.canvas.fill(COR_FUNDO_CANVAS)
        self._desenhar_grade()
        self._desenhar_objetos()
        self._desenhar_auxiliares_canvas()

        self.tela.fill(COR_FUNDO_TOOLBAR)
        self.tela.blit(self.canvas, CANVAS_RECT)
        self._desenhar_toolbar()

        pygame.display.flip()

    def _plotar(self, pixels, cor, espessura=1):
        """Plota cada pixel calculado pelos algoritmos de rasterização. Com
        espessura=1 (padrão), é um set_at pixel-a-pixel exato — a espessura
        maior é só uma ampliação visual (cada pixel vira um bloco NxN) para
        facilitar a demonstração em vídeo, sem alterar os pixels que os
        algoritmos efetivamente calcularam."""
        largura, altura = self.canvas.get_size()
        if espessura <= 1:
            for (x, y) in pixels:
                if 0 <= x < largura and 0 <= y < altura:
                    self.canvas.set_at((x, y), cor)
            return

        raio = espessura // 2
        limite_canvas = pygame.Rect(0, 0, largura, altura)
        for (x, y) in pixels:
            bloco = pygame.Rect(x - raio, y - raio, espessura, espessura).clip(limite_canvas)
            if bloco.width > 0 and bloco.height > 0:
                self.canvas.fill(cor, bloco)

    def _desenhar_marcador_removido(self, p1, p2):
        """Pequeno X vermelho no meio de um segmento totalmente fora da
        janela de recorte (a função de recorte devolveu None) — deixa
        explícito que ele foi removido por inteiro, em vez de só aparecer
        apagado em cinza (cor também usada no trecho descartado de um
        recorte parcial, que ainda tem uma parte verde sobrevivendo)."""
        mx, my = (p1.x + p2.x) / 2, (p1.y + p2.y) / 2
        tam = 6
        pygame.draw.line(self.canvas, VERMELHO, (mx - tam, my - tam), (mx + tam, my + tam), 2)
        pygame.draw.line(self.canvas, VERMELHO, (mx - tam, my + tam), (mx + tam, my - tam), 2)

    def _pontos_para_render(self, objeto):
        """Se o objeto selecionado está em preview de transformação, usa os
        pontos transformados em vez dos originais — sem mutar o objeto."""
        if objeto is self.objeto_selecionado and self.pontos_preview_transformacao is not None:
            return self.pontos_preview_transformacao
        return pontos_do_objeto(objeto)

    def _desenhar_objetos(self):
        for objeto in self.objetos:
            pontos_render = self._pontos_para_render(objeto)

            if isinstance(objeto, Ponto):
                self._plotar([(pontos_render[0].x, pontos_render[0].y)], objeto.cor, objeto.espessura)

            elif isinstance(objeto, Reta):
                p1, p2 = pontos_render
                pixels_reta = dda(p1, p2) if objeto.algoritmo == 'dda' else bresenham_reta(p1, p2)
                if objeto.recorte_ativo:
                    self._plotar(pixels_reta, COR_ORIGINAL_APAGADO, objeto.espessura)
                    if objeto.pontos_recortados is not None:
                        rx1, ry1, rx2, ry2 = objeto.pontos_recortados
                        self._plotar(bresenham_reta(Ponto(rx1, ry1), Ponto(rx2, ry2)), COR_RECORTADO, objeto.espessura)
                    else:
                        self._desenhar_marcador_removido(p1, p2)
                else:
                    self._plotar(pixels_reta, objeto.cor, objeto.espessura)

            elif isinstance(objeto, Poligono):
                n = len(pontos_render)
                for i in range(n):
                    p1, p2 = pontos_render[i], pontos_render[(i + 1) % n]
                    if objeto.recorte_ativo:
                        self._plotar(bresenham_reta(p1, p2), COR_ORIGINAL_APAGADO, objeto.espessura)
                        resultado = objeto.recorte_por_aresta[i] if i < len(objeto.recorte_por_aresta) else None
                        if resultado is not None:
                            rx1, ry1, rx2, ry2 = resultado
                            self._plotar(bresenham_reta(Ponto(rx1, ry1), Ponto(rx2, ry2)), COR_RECORTADO, objeto.espessura)
                        else:
                            self._desenhar_marcador_removido(p1, p2)
                    else:
                        self._plotar(bresenham_reta(p1, p2), objeto.cor, objeto.espessura)

        for circulo in self.circulos:
            centro_render, borda_render = self._pontos_para_render(circulo)
            self._plotar(bresenham_circulo(centro_render, borda_render), circulo.cor, circulo.espessura)

        for preenchimento in self.preenchimentos:
            self.canvas.blit(preenchimento['superficie'], preenchimento['pos'])

        if self.ponto_pendente is not None:
            self._plotar([(self.ponto_pendente.x, self.ponto_pendente.y)], AZUL_CLARO, self.espessura_atual)

        if self.vertices_poligono_atual:
            for i in range(len(self.vertices_poligono_atual) - 1):
                p1, p2 = self.vertices_poligono_atual[i], self.vertices_poligono_atual[i + 1]
                self._plotar(bresenham_reta(p1, p2), AZUL_CLARO, self.espessura_atual)
            for v in self.vertices_poligono_atual:
                self._plotar([(v.x, v.y)], AZUL_CLARO, self.espessura_atual)

    def _desenhar_auxiliares_canvas(self):
        if self.objeto_selecionado is not None:
            pontos = self._pontos_para_render(self.objeto_selecionado)
            margem = 6
            if isinstance(self.objeto_selecionado, Circulo):
                # Caixa delimitadora dos 2 pontos definidores (centro +
                # ponto na borda) não cobre o círculo inteiro — precisa do
                # raio pra desenhar um retângulo de seleção que o envolva.
                centro, ponto_borda = pontos
                raio = distancia(centro, ponto_borda)
                rect = pygame.Rect(
                    centro.x - raio - margem, centro.y - raio - margem,
                    2 * raio + 2 * margem, 2 * raio + 2 * margem,
                )
            else:
                xs = [p.x for p in pontos]
                ys = [p.y for p in pontos]
                rect = pygame.Rect(min(xs) - margem, min(ys) - margem,
                                    max(xs) - min(xs) + 2 * margem, max(ys) - min(ys) + 2 * margem)
            pygame.draw.rect(self.canvas, COR_SELECAO, rect, width=1)

        if self.modo == 'SELECAO' and self.retangulo_selecao_inicio is not None:
            pos_mouse = self._pos_canvas(pygame.mouse.get_pos())
            rect = self._retangulo_normalizado(self.retangulo_selecao_inicio, pos_mouse)
            pygame.draw.rect(self.canvas, COR_SELECAO, rect, width=1)

        if self.modo == 'RECORTAR':
            if self.janela_recorte_inicio is not None:
                pos_mouse = self._pos_canvas(pygame.mouse.get_pos())
                rect = self._retangulo_normalizado(self.janela_recorte_inicio, pos_mouse)
                pygame.draw.rect(self.canvas, COR_JANELA_RECORTE, rect, width=1)
            elif self.janela_recorte is not None:
                pygame.draw.rect(self.canvas, COR_JANELA_RECORTE, self.janela_recorte, width=1)

    def _desenhar_toolbar(self):
        layout = self._layout_toolbar()

        for rect, titulo in layout['secoes']:
            Secao(rect, titulo).desenhar(self.tela)

        for modo, botao in layout['botoes_modo'].items():
            botao.ativo = (modo == self.modo)
            botao.desenhar(self.tela)

        for botao in layout['botoes_recorte_sub'].values():
            botao.desenhar(self.tela)

        for botao in layout['botoes_acoes'].values():
            botao.desenhar(self.tela)

        if self.modo in MODOS_PAINEL_ESTILO:
            self._desenhar_painel_estilo()

        for botao in self._botoes_contextuais_esquerda(layout['y_contextual_esquerda']).values():
            botao.desenhar(self.tela)
        for botao in self._botoes_contextuais_direita(layout['y_contextual_direita']).values():
            botao.desenhar(self.tela)

        for slider in self.sliders_transformacao.values():
            slider.desenhar(self.tela)

        self._desenhar_dica_toolbar()

    def _desenhar_painel_estilo(self):
        texto_rotulo = 'Cor de preenchimento:' if self.modo == 'PREENCHER' else 'Cor do próximo objeto:'
        rotulo = self.fonte.render(texto_rotulo, True, BRANCO)
        self.tela.blit(rotulo, (TOOLBAR_ESQUERDA_RECT.x + 10, self._layout_toolbar()['y_contextual_esquerda']))

        for cor, rect in self.paleta_cores:
            pygame.draw.rect(self.tela, cor, rect)
            selecionada = tuple(cor) == tuple(self.cor_atual)
            cor_borda = BRANCO if selecionada else CINZA_CLARO
            pygame.draw.rect(self.tela, cor_borda, rect, width=3 if selecionada else 1)

        if self.modo in MODOS_DESENHO:
            self.slider_espessura.desenhar(self.tela)

    def _dica_preencher(self):
        if self.algoritmo_preenchimento_atual == 'boundary':
            if self.cor_borda_boundary_pendente is None:
                return 'Boundary Fill: clique perto da borda da forma para capturar a cor dela.'
            return 'Agora clique dentro da área para preencher até essa borda.'
        return 'Flood Fill: clique dentro de uma área fechada (círculo, polígono ou forma feita de retas) para preencher.'

    def _dica_recortar(self):
        if self.recorte_info is None:
            return 'Arraste para definir a janela; depois clique em Cohen-Sutherland ou Liang-Barsky.'
        info = self.recorte_info
        return (
            f"{info['algoritmo']} aplicado: {info['mantidos']} segmento(s) com trecho "
            f"dentro da janela (verde = mantido), {info['removidos']} totalmente fora "
            "(marcado com X vermelho). Cinza = trecho descartado do recorte parcial."
        )

    def _desenhar_dica_toolbar(self):
        dicas = {
            'PONTO': 'Clique no canvas para criar um ponto.',
            'RETA_DDA': 'Clique 2 pontos para a reta (DDA).',
            'RETA_BRESENHAM': 'Clique 2 pontos para a reta (Bresenham).',
            'CIRCULO': 'Clique o centro e depois a borda.',
            'POLIGONO': 'Clique os vértices; feche perto do 1º.',
            'SELECAO': 'Arraste um retângulo sobre o objeto.',
            'TRANSFORMAR': 'Selecione um objeto antes.' if self.objeto_selecionado is None else '',
            'PREENCHER': self._dica_preencher(),
            'RECORTAR': self._dica_recortar(),
        }
        texto = dicas.get(self.modo, '')
        if not texto:
            return
        rect_acoes = self._layout_toolbar()['secoes'][-1][0]  # caixa "Ações" é sempre a última
        linhas = self._quebrar_texto(texto, TOOLBAR_DIREITA_RECT.width - 20)
        y = rect_acoes.y - 14 - len(linhas) * 18
        for linha in linhas:
            superficie = self.fonte.render(linha, True, BRANCO)
            self.tela.blit(superficie, (TOOLBAR_DIREITA_RECT.x + 10, y))
            y += 18

    def _quebrar_texto(self, texto, largura_max):
        palavras = texto.split(' ')
        linhas, linha_atual = [], ''
        for palavra in palavras:
            candidata = f'{linha_atual} {palavra}'.strip()
            if self.fonte.size(candidata)[0] > largura_max and linha_atual:
                linhas.append(linha_atual)
                linha_atual = palavra
            else:
                linha_atual = candidata
        if linha_atual:
            linhas.append(linha_atual)
        return linhas
