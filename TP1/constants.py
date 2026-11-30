"""Constantes de layout, cores e configuração da janela."""

import pygame

# Janela reduzida e toolbar dividida em 2 colunas (esquerda/direita) em vez
# de uma coluna única alta — a versão anterior (960px de altura) estourava
# telas menores (ex. notebooks 1366x768). Duas colunas mais baixas cabem em
# praticamente qualquer tela.
LARGURA_JANELA = 1280
ALTURA_JANELA = 680

LARGURA_TOOLBAR_ESQUERDA = 230
LARGURA_TOOLBAR_DIREITA = 230

CANVAS_RECT = pygame.Rect(
    LARGURA_TOOLBAR_ESQUERDA, 0,
    LARGURA_JANELA - LARGURA_TOOLBAR_ESQUERDA - LARGURA_TOOLBAR_DIREITA, ALTURA_JANELA,
)
TOOLBAR_ESQUERDA_RECT = pygame.Rect(0, 0, LARGURA_TOOLBAR_ESQUERDA, ALTURA_JANELA)
TOOLBAR_DIREITA_RECT = pygame.Rect(
    LARGURA_JANELA - LARGURA_TOOLBAR_DIREITA, 0, LARGURA_TOOLBAR_DIREITA, ALTURA_JANELA,
)

# Cores
PRETO = (0, 0, 0)
BRANCO = (255, 255, 255)
CINZA_ESCURO = (40, 40, 40)
CINZA = (90, 90, 90)
CINZA_CLARO = (150, 150, 150)
AZUL = (60, 140, 230)
AZUL_CLARO = (120, 190, 255)
AMARELO = (240, 210, 60)
LARANJA = (240, 140, 40)
VERDE = (80, 200, 120)
VERMELHO = (220, 70, 70)
MAGENTA = (210, 90, 200)
CIANO = (80, 210, 210)
CINZA_APAGADO = (100, 100, 100)

# Paleta de cores selecionável pelo usuário (mouse) para novos objetos
PALETA_CORES = [BRANCO, PRETO, VERMELHO, VERDE, AZUL, AMARELO, LARANJA, MAGENTA, CIANO]

COR_FUNDO_CANVAS = BRANCO
COR_FUNDO_TOOLBAR = CINZA_ESCURO
COR_OBJETO_PADRAO = PRETO
COR_SELECAO = AMARELO
COR_JANELA_RECORTE = LARANJA
COR_ORIGINAL_APAGADO = CINZA_APAGADO
COR_RECORTADO = VERDE
COR_PREENCHIMENTO = AZUL_CLARO

# Grade de referência do canvas — puramente visual (não faz parte de nenhum
# algoritmo de rasterização). Linha "maior" a cada 50px ajuda a julgar
# escala/distância; linha "menor" a cada 10px dá granularidade.
COR_GRADE_MENOR = (225, 225, 225)
COR_GRADE_MAIOR = (195, 195, 195)
TAMANHO_GRADE_MENOR = 10
TAMANHO_GRADE_MAIOR = 50

FONTE_NOME = None  # pygame.font.SysFont padrão (sem assets externos)
FONTE_TAMANHO = 16

FPS = 60

# Espaço reservado na toolbar para a paleta de cores + slider de espessura.
# Calculado à mão a partir do layout montado em App._montar_painel_estilo
# (linhas de swatches + espaçamento + altura do slider) — se aquele layout
# mudar, este valor precisa ser reajustado junto, senão a área contextual do
# modo atual (Fechar Polígono, Flood/Boundary Fill, etc.) fica desalinhada.
ALTURA_PAINEL_ESTILO = 148
