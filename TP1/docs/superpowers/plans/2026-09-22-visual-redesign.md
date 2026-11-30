# Redesign visual da toolbar e do canvas — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deixar o canvas mais legível (fundo branco + grade de referência) e a
toolbar lateral mais fácil de entender (seções rotuladas, novas ações,
sliders com valor em destaque), sem mudar nenhum algoritmo de
rasterização/preenchimento/transformação/recorte já implementado.

**Architecture:** Mudança incremental em 5 tarefas sequenciais sobre o app
Pygame existente (`constants.py`, `ui.py`, `app.py`). Cada tarefa termina
com uma verificação de regressão (o que já funcionava continua batendo com
`README.md`/`roteiro-projeto-cg2d.md`) e uma verificação visual (screenshot
da cena renderizada, sem sobreposição/corte/baixo contraste).

**Tech Stack:** Python 3.10+, Pygame. Sem framework de testes automatizados
no projeto — a verificação é feita com scripts Python ad-hoc (asserts +
`pygame.image.save` para inspecionar visualmente) e execução manual do
`main.py`.

## Global Constraints

- Não é um repositório git — **não há passos de `git commit`** neste plano;
  cada tarefa termina quando a verificação descrita nela passa.
- Nenhum algoritmo em `rasterization.py`, `fill.py`, `transformations.py`
  ou `clipping.py` pode ser alterado — só a apresentação visual.
- Entrada continua 100% por mouse (nenhuma tarefa introduz captura de
  teclado).
- Toda tarefa preserva os fluxos documentados em `roteiro-projeto-cg2d.md`
  (é o roteiro de narração do vídeo de entrega) — nomes de botão podem
  mudar (ex. "Limpar Tudo" → "Limpar cena"), mas nenhum passo do roteiro
  pode deixar de funcionar.
- Scripts de verificação vão em
  `C:\Users\caion\AppData\Local\Temp\claude\C--Estudos-Faculdade-Trabalhos-CG-TP1\e18a1c9f-f668-4b25-b890-3febb45d1766\scratchpad`
  (nunca no repositório do projeto) e começam com
  `sys.path.insert(0, r'C:\Estudos\Faculdade\Trabalhos\CG\TP1')` para poder
  importar `app`, `geometry` etc.

---

## Task 1: Canvas — fundo branco, grade de referência, cor padrão preta

**Files:**
- Modify: `constants.py`
- Modify: `app.py` (`App._desenhar_frame`, `App._preencher_no_ponto`,
  `App._amostrar_cor_borda`; novo método `App._desenhar_grade` e
  `App._cor_e_fundo`)
- Test: script ad-hoc no scratchpad (ver Step 4)

**Interfaces:**
- Produces: `constants.COR_GRADE_MENOR`, `constants.COR_GRADE_MAIOR`,
  `constants.TAMANHO_GRADE_MENOR`, `constants.TAMANHO_GRADE_MAIOR` (usados
  só dentro de `app.py` nesta tarefa); `App._cor_e_fundo(cor) -> bool` e
  `App._desenhar_grade()` (sem parâmetros, desenha em `self.canvas`).
- Consumes: nada de tarefas anteriores (é a primeira).

**Risco identificado (documentar antes de implementar):** `flood_fill` e
`boundary_fill` (`fill.py`) leem os pixels **do mesmo `self.canvas`** onde os
objetos são desenhados, comparando cor exata. Se a grade for pintada nesse
canvas sem tratamento especial, uma linha de grade dentro de uma área a
preencher vira uma "parede" de cor diferente para o Flood Fill (que só anda
por pixels **iguais** à cor clicada) — o preenchimento vazaria ou pararia
numa célula minúscula da grade em vez de preencher a forma inteira. O
Boundary Fill tem um risco parecido: `_amostrar_cor_borda` pega o pixel
não-fundo mais próximo do clique, e uma linha de grade perto da borda real
poderia ser amostrada por engano como se fosse a cor do contorno. A correção
(Step 3) trata pixels de grade como fundo nesses dois pontos específicos,
sem tocar no `fill.py` em si.

- [ ] **Step 1: Atualizar cores e constantes de grade em `constants.py`**

Em `constants.py`, trocar:

```python
COR_FUNDO_CANVAS = PRETO
```
por:
```python
COR_FUNDO_CANVAS = BRANCO
```

E trocar:
```python
COR_OBJETO_PADRAO = BRANCO
```
por:
```python
COR_OBJETO_PADRAO = PRETO
```

Logo abaixo do bloco de cores (após a linha de `COR_PREENCHIMENTO`),
adicionar:

```python
# Grade de referência do canvas — puramente visual (não faz parte de
# nenhum algoritmo de rasterização). Linha "maior" a cada 50px ajuda a
# julgar escala/distância; linha "menor" a cada 10px dá granularidade.
COR_GRADE_MENOR = (225, 225, 225)
COR_GRADE_MAIOR = (195, 195, 195)
TAMANHO_GRADE_MENOR = 10
TAMANHO_GRADE_MAIOR = 50
```

- [ ] **Step 2: Desenhar a grade no canvas, antes dos objetos**

Em `app.py`, adicionar o import das novas constantes (no bloco `from
constants import (...)` já existente, junto das demais):

```python
    COR_GRADE_MENOR, COR_GRADE_MAIOR, TAMANHO_GRADE_MENOR, TAMANHO_GRADE_MAIOR,
```

Adicionar o método (perto de `_desenhar_frame`, antes dele):

```python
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
```

E chamar logo após limpar o canvas em `_desenhar_frame`:

```python
    def _desenhar_frame(self):
        self.canvas.fill(COR_FUNDO_CANVAS)
        self._desenhar_grade()
        self._desenhar_objetos()
        self._desenhar_auxiliares_canvas()
```

No `App.__init__`, adicionar (antes de `self._montar_toolbar()`):

```python
        self.grade_visivel = True
```

- [ ] **Step 3: Blindar Flood Fill / Boundary Fill contra a grade**

Em `app.py`, adicionar este método (perto de `_amostrar_cor_borda`):

```python
    def _cor_e_fundo(self, cor):
        """Pra Flood/Boundary Fill: trata os pixels da grade como se fossem
        fundo, senão a linha de grade vira uma 'parede' de cor diferente e
        interrompe o preenchimento — a grade é só um guia visual, nunca faz
        parte do desenho de verdade."""
        return cor == tuple(COR_FUNDO_CANVAS) or cor in (COR_GRADE_MENOR, COR_GRADE_MAIOR)
```

Em `_preencher_no_ponto`, trocar a função local `obter_pixel`:

```python
        def obter_pixel(px, py):
            return tuple(self.canvas.get_at((px, py))[:3])
```
por:
```python
        def obter_pixel(px, py):
            cor = tuple(self.canvas.get_at((px, py))[:3])
            return tuple(COR_FUNDO_CANVAS) if self._cor_e_fundo(cor) else cor
```

Em `_amostrar_cor_borda`, trocar:
```python
        largura, altura = self.canvas.get_size()
        fundo = tuple(COR_FUNDO_CANVAS)
        melhor, melhor_dist = None, None
        for dy in range(-raio_busca, raio_busca + 1):
            for dx in range(-raio_busca, raio_busca + 1):
                px, py = x + dx, y + dy
                if not (0 <= px < largura and 0 <= py < altura):
                    continue
                cor = tuple(self.canvas.get_at((px, py))[:3])
                if cor == fundo:
                    continue
                dist = dx * dx + dy * dy
                if melhor is None or dist < melhor_dist:
                    melhor, melhor_dist = cor, dist
        return melhor if melhor is not None else fundo
```
por:
```python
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
```

- [ ] **Step 4: Script de verificação — regressão funcional (Flood/Boundary Fill através da grade)**

Criar `verify_task1_fill.py` no scratchpad:

```python
import sys
sys.path.insert(0, r'C:\Estudos\Faculdade\Trabalhos\CG\TP1')
import pygame
from app import App, Circulo
from geometry import Ponto, Poligono

SCRATCH = r'C:\Users\caion\AppData\Local\Temp\claude\C--Estudos-Faculdade-Trabalhos-CG-TP1\e18a1c9f-f668-4b25-b890-3febb45d1766\scratchpad'

# --- Flood Fill: quadrado grande o bastante pra várias linhas de grade cruzarem o interior ---
app = App()
quadrado = Poligono([Ponto(100, 100), Ponto(300, 100), Ponto(300, 300), Ponto(100, 300)],
                     cor=(0, 0, 0), espessura=1)
app.objetos.append(quadrado)
app.modo = 'PREENCHER'
app.algoritmo_preenchimento_atual = 'flood'
app._desenhar_frame()

app._preencher_no_ponto((200, 200))
app._desenhar_frame()
pygame.image.save(app.tela, SCRATCH + r'\task1_flood_fill.png')

assert len(app.preenchimentos) == 1, 'Flood fill não gerou nenhum preenchimento'
superficie = app.preenchimentos[0]['superficie']
area = superficie.get_width() * superficie.get_height()
print('Área da caixa delimitadora do preenchimento:', area)
assert area > 150 * 150, (
    f'Preenchimento vazou só numa célula da grade (área {area}px, esperado > 22500) '
    '— a grade está bloqueando o Flood Fill.'
)
print('OK: Flood Fill preencheu o quadrado inteiro, ignorando a grade.')
pygame.quit()

# --- Boundary Fill: círculo vermelho, clique perto da borda não pode amostrar a cor da grade ---
app2 = App()
circ = Circulo(Ponto(400, 400), Ponto(450, 400), cor=(220, 70, 70), espessura=1)
app2.circulos.append(circ)
app2.modo = 'PREENCHER'
app2.algoritmo_preenchimento_atual = 'boundary'
app2._desenhar_frame()

app2._preencher_no_ponto((448, 400))
assert app2.cor_borda_boundary_pendente == (220, 70, 70), (
    f'Boundary Fill amostrou {app2.cor_borda_boundary_pendente} em vez da cor do círculo '
    '(220, 70, 70) — provavelmente pegou uma linha de grade por engano.'
)
print('OK: Boundary Fill amostrou a cor da borda do círculo, não da grade.')

app2._preencher_no_ponto((400, 400))
app2._desenhar_frame()
pygame.image.save(app2.tela, SCRATCH + r'\task1_boundary_fill.png')
assert len(app2.preenchimentos) == 1, 'Boundary fill não gerou nenhum preenchimento'
print('OK: Boundary Fill completou o preenchimento.')
pygame.quit()

print('TASK 1 - VERIFICAÇÃO FUNCIONAL: PASSOU')
```

Rodar: `python "<scratchpad>\verify_task1_fill.py"`
Esperado: as três linhas `OK:` impressas e `TASK 1 - VERIFICAÇÃO FUNCIONAL: PASSOU`, sem `AssertionError`.

- [ ] **Step 5: Script de verificação — harmonia visual**

Criar `verify_task1_visual.py` no scratchpad:

```python
import sys
sys.path.insert(0, r'C:\Estudos\Faculdade\Trabalhos\CG\TP1')
import pygame
from app import App, Circulo
from geometry import Ponto, Reta, Poligono

SCRATCH = r'C:\Users\caion\AppData\Local\Temp\claude\C--Estudos-Faculdade-Trabalhos-CG-TP1\e18a1c9f-f668-4b25-b890-3febb45d1766\scratchpad'

app = App()
app.objetos.append(Ponto(60, 60, cor=(0, 0, 0), espessura=3))
app.objetos.append(Reta(Ponto(50, 150), Ponto(250, 200), cor=(220, 70, 70), algoritmo='bresenham', espessura=2))
app.objetos.append(Poligono([Ponto(300, 80), Ponto(400, 80), Ponto(400, 180), Ponto(300, 180)],
                             cor=(60, 140, 230), espessura=1))
app.circulos.append(Circulo(Ponto(500, 300), Ponto(560, 300), cor=(80, 200, 120), espessura=1))
app._desenhar_frame()
pygame.image.save(app.tela, SCRATCH + r'\task1_visual_geral.png')
pygame.quit()
print('Screenshot salvo em task1_visual_geral.png')
```

Rodar: `python "<scratchpad>\verify_task1_visual.py"`, depois abrir
`task1_visual_geral.png` (ler a imagem) e conferir visualmente:
- Fundo branco, grade fina visível e por baixo dos objetos (não por cima).
- Ponto preto, reta vermelha, polígono azul e círculo verde todos com bom
  contraste sobre o fundo branco+grade.
- Nenhuma linha de grade "vazando" por cima de um objeto.

Expected: imagem consistente com a descrição acima, sem elementos cortados.

---

## Task 2: Toolbar reorganizada em seções fixas (Desenho / Edição / Recorte / Ações)

**Files:**
- Modify: `constants.py` (dimensões da janela/toolbar)
- Modify: `ui.py` (nova classe `Secao`)
- Modify: `app.py` (`App._montar_toolbar`, `App._montar_painel_estilo`,
  remove `App._y_sub_toolbar`, reescreve `App._botoes_ativos`,
  `App._processar_evento`, `App._desenhar_toolbar`, `App._acionar_botao_sub`,
  `App._iniciar_sub_transformacao`; novo método `App._layout_toolbar`)

**Interfaces:**
- Consumes: `App.grade_visivel` (Task 1, só leitura — o toggle real é Task 3).
- Produces: `App._layout_toolbar() -> dict` com chaves `'secoes'` (lista de
  `(pygame.Rect, str)`), `'botoes_modo'` (dict `modo -> Botao`, 9 chaves:
  `PONTO`, `RETA_DDA`, `RETA_BRESENHAM`, `CIRCULO`, `POLIGONO`, `SELECAO`,
  `TRANSFORMAR`, `PREENCHER`, `RECORTAR`), `'botoes_recorte_sub'` (dict com
  `'cohen_sutherland'`/`'liang_barsky'`, só quando `self.modo == 'RECORTAR'`),
  `'botoes_acoes'` (dict com `'limpar_cena'`/`'remover_recorte'` nesta
  tarefa — `'excluir_selecionado'`/`'alternar_grade'` são adicionados na
  Task 3), `'y_contextual'` (int, y onde a área contextual — paleta de
  cor/espessura, Fechar Polígono, sub-menu de Transformar, Flood/Boundary —
  deve começar). `ui.Secao(rect, titulo)` com `.desenhar(tela)`.

- [ ] **Step 1: Crescer a janela e a toolbar em `constants.py`**

Trocar:
```python
LARGURA_JANELA = 1100
ALTURA_JANELA = 750

LARGURA_TOOLBAR = 220
```
por:
```python
LARGURA_JANELA = 1110
ALTURA_JANELA = 960

LARGURA_TOOLBAR = 230
```

(O aumento de `LARGURA_JANELA` de 1100→1110 compensa exatamente o aumento
de `LARGURA_TOOLBAR` de 220→230, mantendo o canvas do mesmo tamanho de
antes. `ALTURA_JANELA` = 960 é o valor calculado pra caber as 4 seções
fixas + a área contextual no pior caso (modo Preencher, com paleta de cor +
slider + dica de texto) sem sobrepor a caixa "Ações" ancorada no rodapé —
ajustar pra cima em passos de ~40px no Step 5 se a verificação visual
mostrar qualquer corte/sobreposição.)

- [ ] **Step 2: Criar o componente `Secao` em `ui.py`**

Adicionar `COR_FUNDO_TOOLBAR` ao import de `constants` no topo de `ui.py`:
```python
from constants import (
    CINZA, CINZA_CLARO, AZUL, AZUL_CLARO, BRANCO, PRETO, COR_FUNDO_TOOLBAR,
    FONTE_NOME, FONTE_TAMANHO,
)
```

Adicionar a classe (após `_obter_fonte`, antes de `Botao`):

```python
class Secao:
    """Caixa com borda arredondada e rótulo de cabeçalho, usada pra agrupar
    visualmente botões relacionados na toolbar (ex.: "Desenho", "Ações")."""

    def __init__(self, rect, titulo):
        self.rect = pygame.Rect(rect)
        self.titulo = titulo

    def desenhar(self, tela):
        pygame.draw.rect(tela, CINZA_CLARO, self.rect, width=1, border_radius=6)

        fonte = _obter_fonte()
        superficie_titulo = fonte.render(self.titulo, True, AZUL_CLARO)

        # "recorta" um pedaço da borda superior por trás do rótulo, pra
        # parecer que o texto está encaixado na linha da caixa (efeito
        # comum de <fieldset>/<legend>).
        fundo_rotulo = pygame.Rect(self.rect.x + 10, self.rect.y - 8,
                                    superficie_titulo.get_width() + 8, 14)
        pygame.draw.rect(tela, COR_FUNDO_TOOLBAR, fundo_rotulo)
        tela.blit(superficie_titulo, (self.rect.x + 14, self.rect.y - 8))
```

- [ ] **Step 3: Reescrever o layout da toolbar em `app.py` — `_layout_toolbar`**

Adicionar o import de `Secao` (linha `from ui import Botao, Slider` vira):
```python
from ui import Botao, Slider, Secao
```

Remover inteiramente os métodos `_montar_toolbar` (versão antiga),
`_montar_painel_estilo` (será recriada com nova assinatura no Step 4) e
`_y_sub_toolbar`. No lugar de `_montar_toolbar`, adicionar:

```python
    def _layout_toolbar(self):
        """Recalcula a posição de cada botão/seção da toolbar a cada frame
        — barato (poucos botões) e evita duplicar layout entre clique e
        desenho. Devolve as caixas de seção (só visual), os botões de modo,
        os de Cohen-Sutherland/Liang-Barsky (só quando Recortar está
        ativo), os de Ações, e o y onde a área contextual (estilo/sub-modo)
        começa."""
        x, largura = 10, TOOLBAR_RECT.width - 20
        altura_botao, espaco_botao = 32, 6
        pad_topo, pad_base, gap_secoes = 14, 10, 14

        secoes = []
        botoes_modo = {}
        y = 10

        # --- Desenho ---------------------------------------------------
        y_inicio = y
        y_botao = y + pad_topo
        for chave, rotulo in [
            ('PONTO', 'Ponto'),
            ('RETA_DDA', 'Reta DDA'),
            ('RETA_BRESENHAM', 'Reta Bresenham'),
            ('CIRCULO', 'Círculo (Bresenham)'),
            ('POLIGONO', 'Polígono'),
        ]:
            botoes_modo[chave] = Botao((x, y_botao, largura, altura_botao), rotulo)
            y_botao += altura_botao + espaco_botao
        altura_caixa = y_botao - espaco_botao - y_inicio + pad_base
        secoes.append((pygame.Rect(x - 4, y_inicio, largura + 8, altura_caixa), 'Desenho'))
        y = y_inicio + altura_caixa + gap_secoes

        # --- Edição ------------------------------------------------------
        y_inicio = y
        y_botao = y + pad_topo
        for chave, rotulo in [
            ('SELECAO', 'Selecionar'),
            ('TRANSFORMAR', 'Transformar'),
            ('PREENCHER', 'Preencher'),
        ]:
            botoes_modo[chave] = Botao((x, y_botao, largura, altura_botao), rotulo)
            y_botao += altura_botao + espaco_botao
        altura_caixa = y_botao - espaco_botao - y_inicio + pad_base
        secoes.append((pygame.Rect(x - 4, y_inicio, largura + 8, altura_caixa), 'Edição'))
        y = y_inicio + altura_caixa + gap_secoes

        # --- Recorte (cresce quando o modo Recortar está ativo) ----------
        y_inicio = y
        y_botao = y + pad_topo
        botoes_modo['RECORTAR'] = Botao((x, y_botao, largura, altura_botao), 'Recortar')
        y_botao += altura_botao + espaco_botao
        botoes_recorte_sub = {}
        if self.modo == 'RECORTAR':
            botoes_recorte_sub['cohen_sutherland'] = Botao((x, y_botao, largura, altura_botao), 'Cohen-Sutherland')
            y_botao += altura_botao + espaco_botao
            botoes_recorte_sub['liang_barsky'] = Botao((x, y_botao, largura, altura_botao), 'Liang-Barsky')
            y_botao += altura_botao + espaco_botao
        altura_caixa = y_botao - espaco_botao - y_inicio + pad_base
        secoes.append((pygame.Rect(x - 4, y_inicio, largura + 8, altura_caixa), 'Recorte'))
        y = y_inicio + altura_caixa + gap_secoes

        y_contextual = y

        # --- Ações (ancorada perto do rodapé, tamanho fixo) ---------------
        itens_acoes = [
            ('limpar_cena', 'Limpar cena'),
            ('remover_recorte', 'Remover recorte'),
        ]
        altura_caixa_acoes = (
            pad_topo + len(itens_acoes) * altura_botao
            + (len(itens_acoes) - 1) * espaco_botao + pad_base
        )
        y_inicio_acoes = ALTURA_JANELA - 10 - altura_caixa_acoes
        y_botao = y_inicio_acoes + pad_topo
        botoes_acoes = {}
        for chave, rotulo in itens_acoes:
            botoes_acoes[chave] = Botao((x, y_botao, largura, altura_botao), rotulo)
            y_botao += altura_botao + espaco_botao
        secoes.append((pygame.Rect(x - 4, y_inicio_acoes, largura + 8, altura_caixa_acoes), 'Ações'))

        return {
            'secoes': secoes,
            'botoes_modo': botoes_modo,
            'botoes_recorte_sub': botoes_recorte_sub,
            'botoes_acoes': botoes_acoes,
            'y_contextual': y_contextual,
        }

    def _montar_toolbar(self):
        """Só inicializa o que precisa de estado persistente entre frames —
        o slider de espessura guarda valor e estado de arraste, então não
        pode ser recriado a cada frame como os botões (isso resetaria o
        arraste em andamento)."""
        self._montar_painel_estilo(self._layout_toolbar()['y_contextual'])
```

- [ ] **Step 4: Atualizar `_montar_painel_estilo` pra receber `y_contextual`**

Adicionar de volta (agora com parâmetro):

```python
    def _montar_painel_estilo(self, y_contextual):
        """Paleta de cores + slider de espessura, mostrados só nos modos de
        criação de geometria (MODOS_DESENHO) — reaproveita o mesmo espaço
        da área contextual usado por Transformar/Preencher/Recortar nos
        outros modos."""
        x, largura = 10, TOOLBAR_RECT.width - 20
        y = y_contextual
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

        n_linhas = -(-len(PALETA_CORES) // por_linha)
        y_slider = y + 20 + n_linhas * (tamanho_swatch + espaco_swatch) + 22
        self.slider_espessura = Slider((x, y_slider, largura, 6), 1, 6, 1, 'Espessura')
```

- [ ] **Step 5: Reescrever `_botoes_ativos` (remove Cohen-Sutherland/Liang-Barsky/Limpar Recorte, que saíram daqui)**

```python
    def _botoes_ativos(self, y_contextual):
        x, largura = 10, TOOLBAR_RECT.width - 20
        y = y_contextual + (ALTURA_PAINEL_ESTILO if self.modo in MODOS_PAINEL_ESTILO else 0)
        altura_botao, espaco = 32, 6
        botoes = {}

        if self.modo == 'POLIGONO' and len(self.vertices_poligono_atual) >= 3:
            botoes['fechar_poligono'] = Botao((x, y, largura, altura_botao), 'Fechar Polígono')
            y += altura_botao + espaco

        elif self.modo == 'TRANSFORMAR' and self.objeto_selecionado is not None:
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
```

- [ ] **Step 6: Atualizar `_acionar_botao_sub` (remove o case `limpar_recorte`, que virou ação global)**

Remover só este bloco de dentro de `_acionar_botao_sub`:
```python
        elif chave == 'limpar_recorte':
            self._limpar_recorte()
```
(As chaves `cohen_sutherland`/`liang_barsky` continuam tratadas pela mesma
função — só passam a chegar nela vindas de `layout['botoes_recorte_sub']`
em vez de `_botoes_ativos`.)

- [ ] **Step 7: Atualizar `_iniciar_sub_transformacao` pra usar `y_contextual`**

Trocar:
```python
        x, largura = 10, TOOLBAR_RECT.width - 20
        y = self._y_sub_toolbar() + 20
```
por:
```python
        x, largura = 10, TOOLBAR_RECT.width - 20
        y = self._layout_toolbar()['y_contextual'] + 20
```

- [ ] **Step 8: Reescrever `_processar_evento` usando o novo layout**

Trocar o corpo do método (do início até o passo "4) sliders da sub-toolbar
de transformação", que fica igual) por:

```python
    def _processar_evento(self, evento):
        if evento.type == pygame.QUIT:
            self.rodando = False
            return

        layout = self._layout_toolbar()
        botoes_sub = self._botoes_ativos(layout['y_contextual'])

        # 1) botões de modo (Desenho / Edição / Recorte)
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

        # 4) paleta de cores e slider de espessura
        if self.modo in MODOS_PAINEL_ESTILO:
            if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                for cor, rect in self.paleta_cores:
                    if rect.collidepoint(evento.pos):
                        self.cor_atual = cor
                        return
            if self.modo in MODOS_DESENHO and self.slider_espessura.cuidar_evento(evento):
                self.espessura_atual = int(round(self.slider_espessura.valor))
                return

        # 5) botões da área contextual (Fechar Polígono, Transformar, Preencher)
        for chave, botao in botoes_sub.items():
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
            self._finalizar_arraste_fora_do_canvas(evento)
```

Adicionar o método novo `_acionar_acao` (com só as 2 ações desta tarefa —
`excluir_selecionado`/`alternar_grade` entram na Task 3):

```python
    def _acionar_acao(self, chave):
        if chave == 'limpar_cena':
            self._limpar_tudo()
        elif chave == 'remover_recorte':
            self._limpar_recorte()
```

- [ ] **Step 9: Reescrever `_desenhar_toolbar`**

```python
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

        botoes_sub = self._botoes_ativos(layout['y_contextual'])
        for botao in botoes_sub.values():
            botao.desenhar(self.tela)

        for slider in self.sliders_transformacao.values():
            slider.desenhar(self.tela)

        self._desenhar_dica_toolbar()
```

(`_desenhar_painel_estilo` e `_desenhar_dica_toolbar` não mudam nesta
tarefa.)

- [ ] **Step 10: Script de verificação — regressão funcional (todo o roteiro do vídeo, ponta a ponta)**

Criar `verify_task2_regressao.py` no scratchpad — simula, sem interface,
cada bloco do `roteiro-projeto-cg2d.md` usando os métodos internos do
`App` (o mesmo que os cliques chamariam):

```python
import sys
sys.path.insert(0, r'C:\Estudos\Faculdade\Trabalhos\CG\TP1')
from app import App
from geometry import Ponto

app = App()

# Bloco 1: desenhar Ponto, Reta, Polígono e selecionar por retângulo
app.modo = 'PONTO'
app._clique_desenho((50, 50))
app.modo = 'RETA_DDA'
app._clique_desenho((80, 80))
app._clique_desenho((150, 120))
app.modo = 'POLIGONO'
for p in [(200, 200), (260, 200), (260, 260), (200, 260)]:
    app._clique_desenho(p)
app._fechar_poligono()
assert len(app.objetos) == 3, f'esperado 3 objetos (ponto+reta+polígono), veio {len(app.objetos)}'

app.modo = 'SELECAO'
app._selecionar_por_retangulo((190, 190), (270, 270))
assert app.objeto_selecionado is not None, 'seleção por retângulo não achou o polígono'
print('OK bloco 1: estrutura de dados + seleção por retângulo')

# Bloco 2/3: DDA, Bresenham, Círculo
app.modo = 'RETA_BRESENHAM'
app._clique_desenho((10, 300))
app._clique_desenho((100, 340))
app.modo = 'CIRCULO'
app._clique_desenho((400, 400))
app._clique_desenho((450, 400))
assert len(app.circulos) == 1, 'círculo não foi criado'
print('OK bloco 2/3: DDA, Bresenham e Círculo')

# Bloco 6: Transformar (translação) com slider e confirmação
app.modo = 'TRANSFORMAR'
reta = next(o for o in app.objetos if o.__class__.__name__ == 'Reta')
app.objeto_selecionado = reta
app._iniciar_sub_transformacao('translacao')
app.sliders_transformacao['dx'].valor = 30
app.sliders_transformacao['dy'].valor = -10
app._recalcular_preview_transformacao()
x_antes = reta.p1.x
app._confirmar_transformacao()
assert reta.p1.x == x_antes + 30, 'translação não foi aplicada ao confirmar'
print('OK bloco 6: transformação (translação) com slider')

# Bloco 7: Recorte
app.modo = 'RECORTAR'
from clipping import cohen_sutherland
app.janela_recorte_inicio = (0, 0)
app._definir_janela_recorte_se_valida((0, 0), (120, 400))
assert app.janela_recorte is not None, 'janela de recorte não foi criada'
app._aplicar_recorte(cohen_sutherland)
retas = [o for o in app.objetos if o.__class__.__name__ == 'Reta']
assert any(r.recorte_ativo for r in retas), 'recorte não foi aplicado a nenhuma reta'
app._acionar_acao('remover_recorte')
assert app.janela_recorte is None, "'Remover recorte' (ação global) não limpou a janela"
print('OK bloco 7: recorte + Remover recorte movido pra Ações')

# "Limpar Tudo" renomeado -> ação global 'limpar_cena'
app._acionar_acao('limpar_cena')
assert app.objetos == [] and app.circulos == [], "'Limpar cena' não limpou tudo"
print('OK: Limpar cena (ação global)')

print('TASK 2 - VERIFICAÇÃO FUNCIONAL: PASSOU')
```

Rodar: `python "<scratchpad>\verify_task2_regressao.py"`
Esperado: todas as linhas `OK ...` e `TASK 2 - VERIFICAÇÃO FUNCIONAL:
PASSOU`, sem `AssertionError`/traceback.

- [ ] **Step 11: Script de verificação — harmonia visual (pior caso de layout)**

Criar `verify_task2_visual.py` no scratchpad — gera screenshots dos casos
que mais ocupam espaço vertical, pra checar sobreposição com a caixa
"Ações":

```python
import sys
sys.path.insert(0, r'C:\Estudos\Faculdade\Trabalhos\CG\TP1')
import pygame
from app import App
from geometry import Ponto, Reta

SCRATCH = r'C:\Users\caion\AppData\Local\Temp\claude\C--Estudos-Faculdade-Trabalhos-CG-TP1\e18a1c9f-f668-4b25-b890-3febb45d1766\scratchpad'

def salvar(app, nome):
    app._desenhar_frame()
    pygame.image.save(app.tela, f'{SCRATCH}\\{nome}.png')

# Caso 1: modo Preencher (paleta + slider + Flood/Boundary + dica de texto)
app = App()
app.modo = 'PREENCHER'
salvar(app, 'task2_preencher')

# Caso 2: Transformar com o sub-menu completo de 6 botões visível
app2 = App()
app2.objetos.append(Reta(Ponto(10, 10), Ponto(50, 50)))
app2.modo = 'TRANSFORMAR'
app2.objeto_selecionado = app2.objetos[0]
salvar(app2, 'task2_transformar_menu')

# Caso 3: Transformar em sub-modo Translação (2 sliders empilhados + Confirmar/Cancelar)
app2._iniciar_sub_transformacao('translacao')
salvar(app2, 'task2_transformar_translacao')

# Caso 4: Recortar ativo (caixa "Recorte" expandida com Cohen-Sutherland/Liang-Barsky)
app3 = App()
app3.modo = 'RECORTAR'
salvar(app3, 'task2_recortar')

pygame.quit()
print('4 screenshots salvos.')
```

Rodar: `python "<scratchpad>\verify_task2_visual.py"`, depois ler as 4
imagens (`task2_preencher.png`, `task2_transformar_menu.png`,
`task2_transformar_translacao.png`, `task2_recortar.png`) e conferir em
cada uma:
- As 4 caixas de seção (Desenho/Edição/Recorte/Ações) aparecem com borda e
  rótulo legível, sem texto cortado.
- Nada da área contextual (paleta, sliders, botões de sub-modo) invade ou
  fica escondido atrás da caixa "Ações".
- Nenhum botão ultrapassa a borda direita/inferior da janela.

Expected: as 4 imagens sem sobreposição/corte. Se algo estourar o espaço,
voltar ao Step 1 e aumentar `ALTURA_JANELA` em +40px, então re-rodar este
script até ficar limpo.

---

## Task 3: Novas ações — Excluir selecionado, Mostrar/Ocultar grade

**Files:**
- Modify: `ui.py` (`Botao` ganha `habilitado`)
- Modify: `app.py` (`App._layout_toolbar`, `App._acionar_acao`; novo
  método `App._excluir_selecionado`)

**Interfaces:**
- Consumes: `App._layout_toolbar()['botoes_acoes']` (Task 2, agora com 4
  chaves em vez de 2), `App.grade_visivel` (Task 1), `App.objeto_selecionado`
  (já existia).
- Produces: `App._excluir_selecionado() -> None`. `Botao(rect, texto,
  ativo=False, habilitado=True)` — `habilitado=False` desenha o botão
  esmaecido e ignora cliques nele.

- [ ] **Step 1: Adicionar estado "desabilitado" ao `Botao` em `ui.py`**

Adicionar `CINZA_ESCURO` ao import de `constants`:
```python
from constants import (
    CINZA, CINZA_CLARO, CINZA_ESCURO, AZUL, AZUL_CLARO, BRANCO, PRETO,
    COR_FUNDO_TOOLBAR, FONTE_NOME, FONTE_TAMANHO,
)
```

Trocar a classe `Botao` inteira por:

```python
class Botao:
    def __init__(self, rect, texto, ativo=False, habilitado=True):
        self.rect = pygame.Rect(rect)
        self.texto = texto
        self.ativo = ativo  # destaque visual (ex.: modo atualmente selecionado)
        self.habilitado = habilitado  # False = esmaecido e ignora clique

    def clicado(self, evento):
        return (
            self.habilitado
            and evento.type == pygame.MOUSEBUTTONDOWN
            and evento.button == 1
            and self.rect.collidepoint(evento.pos)
        )

    def desenhar(self, tela):
        em_hover = self.habilitado and self.rect.collidepoint(pygame.mouse.get_pos())
        if not self.habilitado:
            cor_fundo = CINZA_ESCURO
        elif self.ativo:
            cor_fundo = AZUL
        elif em_hover:
            cor_fundo = CINZA_CLARO
        else:
            cor_fundo = CINZA
        cor_borda = AZUL_CLARO if self.ativo else CINZA_CLARO
        pygame.draw.rect(tela, cor_fundo, self.rect, border_radius=4)
        pygame.draw.rect(tela, cor_borda, self.rect, width=1, border_radius=4)

        fonte = _obter_fonte()
        cor_texto = CINZA_CLARO if not self.habilitado else BRANCO
        superficie_texto = fonte.render(self.texto, True, cor_texto)
        pos_texto = superficie_texto.get_rect(center=self.rect.center)
        tela.blit(superficie_texto, pos_texto)
```

- [ ] **Step 2: Adicionar `_excluir_selecionado` e ligar as 2 ações novas em `app.py`**

Adicionar o método (perto de `_limpar_tudo`):

```python
    def _excluir_selecionado(self):
        if self.objeto_selecionado is None:
            return
        if self.objeto_selecionado in self.objetos:
            self.objetos.remove(self.objeto_selecionado)
        self.objeto_selecionado = None
        self._cancelar_transformacao()
```

Em `_acionar_acao`, trocar por:

```python
    def _acionar_acao(self, chave):
        if chave == 'limpar_cena':
            self._limpar_tudo()
        elif chave == 'excluir_selecionado':
            self._excluir_selecionado()
        elif chave == 'alternar_grade':
            self.grade_visivel = not self.grade_visivel
        elif chave == 'remover_recorte':
            self._limpar_recorte()
```

- [ ] **Step 3: Estender a seção "Ações" em `_layout_toolbar` pra 4 botões**

Em `_layout_toolbar`, trocar:

```python
        itens_acoes = [
            ('limpar_cena', 'Limpar cena'),
            ('remover_recorte', 'Remover recorte'),
        ]
        altura_caixa_acoes = (
            pad_topo + len(itens_acoes) * altura_botao
            + (len(itens_acoes) - 1) * espaco_botao + pad_base
        )
        y_inicio_acoes = ALTURA_JANELA - 10 - altura_caixa_acoes
        y_botao = y_inicio_acoes + pad_topo
        botoes_acoes = {}
        for chave, rotulo in itens_acoes:
            botoes_acoes[chave] = Botao((x, y_botao, largura, altura_botao), rotulo)
            y_botao += altura_botao + espaco_botao
```
por:
```python
        itens_acoes = [
            ('limpar_cena', 'Limpar cena'),
            ('excluir_selecionado', 'Excluir selecionado'),
            ('alternar_grade', 'Mostrar/Ocultar grade'),
            ('remover_recorte', 'Remover recorte'),
        ]
        altura_caixa_acoes = (
            pad_topo + len(itens_acoes) * altura_botao
            + (len(itens_acoes) - 1) * espaco_botao + pad_base
        )
        y_inicio_acoes = ALTURA_JANELA - 10 - altura_caixa_acoes
        y_botao = y_inicio_acoes + pad_topo
        botoes_acoes = {}
        for chave, rotulo in itens_acoes:
            ativo = self.grade_visivel if chave == 'alternar_grade' else False
            habilitado = self.objeto_selecionado is not None if chave == 'excluir_selecionado' else True
            botoes_acoes[chave] = Botao(
                (x, y_botao, largura, altura_botao), rotulo, ativo=ativo, habilitado=habilitado,
            )
            y_botao += altura_botao + espaco_botao
```

- [ ] **Step 4: Script de verificação — regressão + comportamento novo**

Criar `verify_task3.py` no scratchpad:

```python
import sys
sys.path.insert(0, r'C:\Estudos\Faculdade\Trabalhos\CG\TP1')
import pygame
from app import App
from geometry import Ponto, Reta

SCRATCH = r'C:\Users\caion\AppData\Local\Temp\claude\C--Estudos-Faculdade-Trabalhos-CG-TP1\e18a1c9f-f668-4b25-b890-3febb45d1766\scratchpad'

app = App()

# Excluir selecionado: sem seleção, botão desabilitado e clique não faz nada
layout = app._layout_toolbar()
assert layout['botoes_acoes']['excluir_selecionado'].habilitado is False, \
    'botão deveria estar desabilitado sem seleção'
app._acionar_acao('excluir_selecionado')  # não deve levantar exceção nem mudar nada

app.objetos.append(Reta(Ponto(0, 0), Ponto(10, 10)))
app.objeto_selecionado = app.objetos[0]
layout = app._layout_toolbar()
assert layout['botoes_acoes']['excluir_selecionado'].habilitado is True, \
    'botão deveria estar habilitado com seleção'
app._acionar_acao('excluir_selecionado')
assert app.objetos == [], 'objeto selecionado não foi removido'
assert app.objeto_selecionado is None, 'seleção não foi limpa após excluir'
print('OK: Excluir selecionado remove só o objeto selecionado e desabilita sem seleção')

# Mostrar/Ocultar grade
assert app.grade_visivel is True, 'grade deveria começar visível'
app._acionar_acao('alternar_grade')
assert app.grade_visivel is False
app._desenhar_frame()
pygame.image.save(app.tela, SCRATCH + r'\task3_grade_oculta.png')
app._acionar_acao('alternar_grade')
assert app.grade_visivel is True
app._desenhar_frame()
pygame.image.save(app.tela, SCRATCH + r'\task3_grade_visivel.png')
print('OK: Mostrar/Ocultar grade alterna o estado e o desenho')

pygame.quit()
print('TASK 3 - VERIFICAÇÃO FUNCIONAL: PASSOU')
```

Rodar: `python "<scratchpad>\verify_task3.py"`
Esperado: as linhas `OK:` e `TASK 3 - VERIFICAÇÃO FUNCIONAL: PASSOU`, sem
`AssertionError`.

Depois, ler `task3_grade_oculta.png` e `task3_grade_visivel.png` e
confirmar visualmente que a diferença é só a presença/ausência da grade
(canvas branco liso vs. quadriculado), e que o botão "Excluir selecionado"
aparece visualmente esmaecido/diferente dos outros 3 quando desabilitado
(gerar mais um screenshot com `app._desenhar_frame()` sem seleção, se
quiser conferir isso também).

---

## Task 4: Sliders com valor em destaque (chip + unidade)

**Files:**
- Modify: `ui.py` (`Slider.__init__`, `Slider.desenhar`)
- Modify: `app.py` (chamadas de `Slider(...)` em `_montar_painel_estilo` e
  `_iniciar_sub_transformacao`)

**Interfaces:**
- Produces: `Slider(rect, valor_min, valor_max, valor_inicial, rotulo,
  casas_decimais=0, unidade='')` — `unidade` é só cosmético (sufixo no chip
  de valor), não muda `valor_min`/`valor_max`/comportamento de arraste.

- [ ] **Step 1: Adicionar `unidade` ao `Slider` e desenhar o chip de valor**

Em `ui.py`, trocar o `__init__` de `Slider`:
```python
    def __init__(self, rect, valor_min, valor_max, valor_inicial, rotulo, casas_decimais=0):
        self.rect = pygame.Rect(rect)
        self.valor_min = valor_min
        self.valor_max = valor_max
        self.valor = valor_inicial
        self.rotulo = rotulo
        self.casas_decimais = casas_decimais
        self._arrastando = False
```
por:
```python
    def __init__(self, rect, valor_min, valor_max, valor_inicial, rotulo, casas_decimais=0, unidade=''):
        self.rect = pygame.Rect(rect)
        self.valor_min = valor_min
        self.valor_max = valor_max
        self.valor = valor_inicial
        self.rotulo = rotulo
        self.casas_decimais = casas_decimais
        self.unidade = unidade
        self._arrastando = False
```

Trocar o método `desenhar`:
```python
    def desenhar(self, tela):
        fonte = _obter_fonte()

        rotulo_texto = f"{self.rotulo}: {self.valor:g}"
        superficie_rotulo = fonte.render(rotulo_texto, True, BRANCO)
        tela.blit(superficie_rotulo, (self.rect.x, self.rect.y - 18))

        pygame.draw.line(
            tela, CINZA_CLARO,
            (self.rect.x, self.rect.centery),
            (self.rect.x + self.rect.width, self.rect.centery),
            3,
        )

        x_alca = self._valor_para_x(self.valor)
        pygame.draw.circle(tela, AZUL_CLARO, (int(x_alca), self.rect.centery), 7)
        pygame.draw.circle(tela, PRETO, (int(x_alca), self.rect.centery), 7, width=1)
```
por:
```python
    def desenhar(self, tela):
        fonte = _obter_fonte()

        superficie_rotulo = fonte.render(self.rotulo, True, BRANCO)
        tela.blit(superficie_rotulo, (self.rect.x, self.rect.y - 18))

        texto_valor = f'{self.valor:g}{self.unidade}'
        superficie_valor = fonte.render(texto_valor, True, PRETO)
        largura_chip = superficie_valor.get_width() + 10
        altura_chip = superficie_valor.get_height() + 2
        rect_chip = pygame.Rect(
            self.rect.x + self.rect.width - largura_chip,
            self.rect.y - 20,
            largura_chip, altura_chip,
        )
        pygame.draw.rect(tela, AZUL_CLARO, rect_chip, border_radius=4)
        tela.blit(superficie_valor, (rect_chip.x + 5, rect_chip.y + 1))

        pygame.draw.line(
            tela, CINZA_CLARO,
            (self.rect.x, self.rect.centery),
            (self.rect.x + self.rect.width, self.rect.centery),
            3,
        )

        x_alca = self._valor_para_x(self.valor)
        pygame.draw.circle(tela, AZUL_CLARO, (int(x_alca), self.rect.centery), 7)
        pygame.draw.circle(tela, PRETO, (int(x_alca), self.rect.centery), 7, width=1)
```

(O rótulo agora mostra só o nome — ex. "Espessura" — porque o valor já
aparece destacado no chip à direita; a faixa vertical ocupada é a mesma de
antes, `rect.y - 20` até `rect.y`, então não empurra nenhum outro elemento
da toolbar.)

- [ ] **Step 2: Passar `unidade` nos sliders existentes em `app.py`**

Em `_montar_painel_estilo`, trocar:
```python
        self.slider_espessura = Slider((x, y_slider, largura, 6), 1, 6, 1, 'Espessura')
```
por:
```python
        self.slider_espessura = Slider((x, y_slider, largura, 6), 1, 6, 1, 'Espessura', unidade='px')
```

Em `_iniciar_sub_transformacao`, trocar:
```python
        if chave == 'translacao':
            self.sliders_transformacao['dx'] = Slider((x, y, largura, 6), -300, 300, 0, 'dx')
            self.sliders_transformacao['dy'] = Slider((x, y + 50, largura, 6), -300, 300, 0, 'dy')
        elif chave == 'rotacao':
            self.sliders_transformacao['angulo'] = Slider((x, y, largura, 6), -180, 180, 0, 'Ângulo (°)')
        elif chave == 'escala':
            self.sliders_transformacao['fator'] = Slider((x, y, largura, 6), 0.1, 3.0, 1.0, 'Fator', casas_decimais=2)
```
por:
```python
        if chave == 'translacao':
            self.sliders_transformacao['dx'] = Slider((x, y, largura, 6), -300, 300, 0, 'dx', unidade='px')
            self.sliders_transformacao['dy'] = Slider((x, y + 50, largura, 6), -300, 300, 0, 'dy', unidade='px')
        elif chave == 'rotacao':
            self.sliders_transformacao['angulo'] = Slider((x, y, largura, 6), -180, 180, 0, 'Ângulo', unidade='°')
        elif chave == 'escala':
            self.sliders_transformacao['fator'] = Slider(
                (x, y, largura, 6), 0.1, 3.0, 1.0, 'Fator', casas_decimais=2, unidade='x',
            )
```

- [ ] **Step 3: Script de verificação — regressão (arraste ainda funciona, valores corretos) + visual**

Criar `verify_task4.py` no scratchpad:

```python
import sys
sys.path.insert(0, r'C:\Estudos\Faculdade\Trabalhos\CG\TP1')
import pygame
from app import App
from geometry import Ponto, Reta

SCRATCH = r'C:\Users\caion\AppData\Local\Temp\claude\C--Estudos-Faculdade-Trabalhos-CG-TP1\e18a1c9f-f668-4b25-b890-3febb45d1766\scratchpad'

app = App()

# Espessura: simular arraste via _x_para_valor, igual o mouse faria
app.modo = 'PONTO'
slider = app.slider_espessura
slider.valor = slider._x_para_valor(slider.rect.x + slider.rect.width)  # arrasta pro fim (max)
assert slider.valor == 6, f'esperado 6 (máximo), veio {slider.valor}'
app.espessura_atual = int(round(slider.valor))
assert app.espessura_atual == 6, 'espessura_atual não acompanhou o slider'
print('OK: slider de espessura ainda calcula valor corretamente')

# Ângulo de rotação: simular seleção + arraste do slider de ângulo
app.objetos.append(Reta(Ponto(100, 100), Ponto(150, 100)))
app.modo = 'TRANSFORMAR'
app.objeto_selecionado = app.objetos[0]
app._iniciar_sub_transformacao('rotacao')
app.sliders_transformacao['angulo'].valor = 90
app._recalcular_preview_transformacao()
assert app.pontos_preview_transformacao is not None, 'preview de rotação não foi gerado'
print('OK: slider de ângulo ainda alimenta o preview de transformação')

app._desenhar_frame()
pygame.image.save(app.tela, SCRATCH + r'\task4_slider_angulo.png')

app2 = App()
app2.modo = 'PONTO'
app2._desenhar_frame()
pygame.image.save(app2.tela, SCRATCH + r'\task4_slider_espessura.png')

pygame.quit()
print('TASK 4 - VERIFICAÇÃO FUNCIONAL: PASSOU')
```

Rodar: `python "<scratchpad>\verify_task4.py"`
Esperado: `OK:` x2 e `TASK 4 - VERIFICAÇÃO FUNCIONAL: PASSOU`.

Ler `task4_slider_angulo.png` e `task4_slider_espessura.png` e conferir:
- O chip de valor ("6px", "90°") aparece destacado (fundo azul-claro,
  texto preto) à direita da barra do slider, alinhado com o rótulo.
- O chip não invade nenhum outro elemento acima/abaixo (rótulo da seção,
  próximo slider, botão Confirmar/Cancelar).

---

## Task 5: Verificação final ponta a ponta + atualização do README

**Files:**
- Modify: `README.md` (nomenclatura de botões, seções da toolbar, fundo
  branco+grade, Excluir selecionado, Mostrar/Ocultar grade)
- Test: execução manual completa (`python main.py`)

**Interfaces:**
- Consumes: tudo das Tasks 1–4.

- [ ] **Step 1: Rodar o app manualmente e seguir o roteiro completo do vídeo**

Rodar: `python main.py` (a partir da raiz do projeto) e, manualmente,
seguir cada bloco de `roteiro-projeto-cg2d.md` (blocos 1 a 9) — mas agora
usando a interface nova (seções + Ações). Confirmar em voz alta pra si
mesmo (ou anotando) que cada requisito continua demonstrável:

- Bloco 1: desenhar Ponto/Reta/Polígono nas seções "Desenho", selecionar
  pela seção "Edição" → "Selecionar".
- Bloco 2/3: Reta DDA, Reta Bresenham, Círculo — todos em "Desenho".
- Bloco 4: Polígono + "Fechar Polígono" na área contextual.
- Bloco 5: "Preencher" (seção Edição) com Flood Fill / Boundary Fill.
- Bloco 6: "Transformar" (seção Edição) com os 6 sub-modos + sliders com
  chip de valor.
- Bloco 7: "Recortar" (seção Recorte) com Cohen-Sutherland/Liang-Barsky
  dentro da própria caixa "Recorte", e "Remover recorte" agora em "Ações".
- Testar também as 2 ações novas: selecionar um objeto e clicar "Excluir
  selecionado" (some só ele); clicar "Mostrar/Ocultar grade" (grade
  some/aparece); "Limpar cena" continua limpando tudo.

Expected: nenhum passo do roteiro quebrado; as 2 ações novas funcionam
como descrito na spec.

- [ ] **Step 2: Atualizar `README.md`**

Na tabela "Algoritmos implementados...", nenhuma mudança de conteúdo é
necessária (os nomes de botão de algoritmo não mudaram).

Na seção "Como usar cada modo", no início (antes de "**Cor e espessura**"),
adicionar um parágrafo:

```markdown
- **Canvas**: fundo branco com uma grade fina de referência (10px, com
  linhas um pouco mais fortes a cada 50px) — é só um guia visual pra
  julgar posição/escala; não faz parte de nenhum algoritmo de
  rasterização. Pode ser escondida no botão "Mostrar/Ocultar grade" (seção
  Ações).
```

No trecho sobre "Recortar" (que hoje termina com `"Limpar Recorte" remove
a janela...`), trocar:
```markdown
  "Limpar Recorte" remove a janela e restaura a
  visualização normal das retas.
```
por:
```markdown
  "Remover recorte" (seção Ações, disponível em qualquer modo) remove a
  janela e restaura a visualização normal das retas.
```

Trocar o item final:
```markdown
- **Limpar Tudo**: apaga todos os objetos e reinicia o estado do app.
```
por:
```markdown
- **Toolbar em seções**: os botões ficam agrupados em 4 caixas rotuladas —
  **Desenho** (Ponto, Reta DDA, Reta Bresenham, Círculo, Polígono),
  **Edição** (Selecionar, Transformar, Preencher), **Recorte** (Recortar,
  que mostra Cohen-Sutherland/Liang-Barsky dentro da própria caixa quando
  ativo) e **Ações** — sempre visível, em qualquer modo:
  - **Limpar cena**: apaga todos os objetos e reinicia o estado do app
    (era "Limpar Tudo").
  - **Excluir selecionado**: remove só o objeto atualmente selecionado
    (Selecionar/Transformar); fica desabilitado sem seleção.
  - **Mostrar/Ocultar grade**: alterna a grade de referência do canvas.
  - **Remover recorte**: limpa a janela de recorte ativa (era "Limpar
    Recorte", movido da sub-toolbar de Recortar para cá).
```

- [ ] **Step 3: Verificação visual final**

Criar `verify_task5_final.py` no scratchpad reaproveitando a cena do Step
5 da Task 1 (vários tipos de objeto) mais uma seleção ativa, pra ver a
toolbar completa com tudo habilitado de uma vez:

```python
import sys
sys.path.insert(0, r'C:\Estudos\Faculdade\Trabalhos\CG\TP1')
import pygame
from app import App, Circulo
from geometry import Ponto, Reta, Poligono

SCRATCH = r'C:\Users\caion\AppData\Local\Temp\claude\C--Estudos-Faculdade-Trabalhos-CG-TP1\e18a1c9f-f668-4b25-b890-3febb45d1766\scratchpad'

app = App()
app.objetos.append(Ponto(60, 60, cor=(0, 0, 0), espessura=3))
reta = Reta(Ponto(50, 150), Ponto(250, 200), cor=(220, 70, 70), algoritmo='bresenham', espessura=2)
app.objetos.append(reta)
app.objetos.append(Poligono([Ponto(300, 80), Ponto(400, 80), Ponto(400, 180), Ponto(300, 180)],
                             cor=(60, 140, 230), espessura=1))
app.circulos.append(Circulo(Ponto(500, 300), Ponto(560, 300), cor=(80, 200, 120), espessura=1))
app.modo = 'SELECAO'
app.objeto_selecionado = reta
app._desenhar_frame()
pygame.image.save(app.tela, SCRATCH + r'\task5_final_geral.png')
pygame.quit()
print('Screenshot final salvo.')
```

Rodar e ler `task5_final_geral.png`. Confirmar visualmente (checklist
final de harmonia + adequação pra gravação):
- As 4 caixas de seção, os objetos coloridos sobre fundo branco+grade, e o
  retângulo de seleção amarelo ao redor da reta selecionada — tudo legível
  ao mesmo tempo, sem sobreposição.
- Texto de todos os botões cabe dentro da caixa (nada cortado).
- Contraste suficiente pra gravação em vídeo (nada "sumindo" no fundo
  branco, nada ilegível).

Expected: imagem final consistente com a spec aprovada em
`docs/superpowers/specs/2026-09-22-visual-redesign-design.md`.

---

## Self-Review (preenchido durante a escrita do plano)

**Cobertura da spec:**
- Seção 1 (canvas branco + grade) → Task 1. ✅ (inclui a correção de
  Flood/Boundary Fill não documentada na spec, mas necessária pra não
  quebrar regressão — anotado como risco identificado na Task 1.)
- Seção 2 (cor padrão preta) → Task 1, Step 1. ✅
- Seção 3 (toolbar em seções + janela maior) → Task 2. ✅
- Seção 4 (Excluir selecionado / Mostrar-Ocultar grade / Remover recorte /
  Limpar cena) → Remover recorte + Limpar cena em Task 2 (são só
  relocação/rename de comportamento existente); Excluir selecionado +
  Mostrar/Ocultar grade (comportamento genuinamente novo) em Task 3. ✅
- Seção 5 (sliders com chip de valor) → Task 4. ✅
- Arquivos afetados da spec (constants.py, ui.py, app.py, README.md) →
  todos tocados. ✅

**Placeholders:** nenhum "TBD"/"implementar depois" — todo código é
completo e executável como mostrado.

**Consistência de tipos/nomes:** `_layout_toolbar()` é definida na Task 2
com as chaves `secoes`/`botoes_modo`/`botoes_recorte_sub`/`botoes_acoes`/
`y_contextual`, e as Tasks 3–4 só leem/estendem essas mesmas chaves (Task 3
adiciona 2 itens à lista `itens_acoes`, não muda o formato do dicionário).
`Slider(..., unidade='')` (Task 4) é aditivo (parâmetro novo com default),
não quebra as chamadas já reescritas na Task 2/3. `Botao(..., habilitado=True)`
(Task 3) é aditivo do mesmo jeito.
