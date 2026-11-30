# Plano de Ação — TP2: Rasterizador 2D com Antialiasing

Disciplina: Computação Gráfica — PUC Minas

Este documento descreve, passo a passo, a implementação do TP2. Cada fase
termina com critérios de aceite que devem ser verificados antes de seguir
para a próxima.

---

## 1. Contexto e decisões gerais

### 1.1 Repositório

O repositório `Computacao-Grafica` contém um diretório por trabalho:

```
Computacao-Grafica/
├── TP1/        # trabalho anterior (Python + Pygame) — NÃO alterar
└── TP2/        # este trabalho
```

- **`TP2/` é autocontido**: não importa nem copia módulos de `TP1/`. Os
  algoritmos do TP1 (DDA, Bresenham de reta e de círculo) podem ser
  consultados como referência, mas são reescritos dentro de `TP2/`, já
  adaptados ao novo modelo (coordenadas contínuas, framebuffer próprio).
- Nada em `TP1/` deve ser modificado, exceto se necessário ao criar o
  `.gitignore` da raiz (ver Fase 0).

### 1.2 Requisitos do enunciado (referência para todo o plano)

| Id  | Requisito                                                                                                           | Onde é atendido                    |
| --- | ------------------------------------------------------------------------------------------------------------------- | ---------------------------------- |
| a   | Rasterizar ≥ 3 tipos de primitivas (retas, circunferências, polígonos)                                              | Fase 3                             |
| b   | Preenchimento de polígonos                                                                                          | Fases 3, 4, 5                      |
| c   | Antialiasing por superamostragem (supersampling)                                                                    | Fase 4                             |
| d   | Segunda técnica: amostragem por área / média ponderada                                                              | Fase 5                             |
| e   | Mesma cena com e sem antialiasing                                                                                   | Fases 6, 7, 8                      |
| f   | Configurar resolução da imagem e parâmetros da superamostragem                                                      | Fases 6, 7, 8                      |
| g   | Exportar PNG                                                                                                        | Fases 1, 7, 8                      |
| —   | Fundo branco, traço preto                                                                                           | Fase 1 (conversão cobertura → cor) |
| —   | Comparação: sem AA × SSAA × técnica 2 (qualidade, custo, resolução)                                                 | Fase 10                            |
| —   | Entregáveis: código, executável, imagens, documento técnico, manual, apresentação de 5 min, declaração de uso de IA | Fases 10–12                        |

**Restrição do enunciado:** os algoritmos centrais de rasterização e
antialiasing devem ser implementados no projeto. Bibliotecas podem ser usadas
apenas para interface, armazenamento de arrays e gravação de arquivo — nunca
para desenhar primitivas (proibido `pygame.draw.*`, `pygame.gfxdraw.*`,
`PIL.ImageDraw`, `cv2.line`, etc. no caminho de renderização).

### 1.3 Stack

- Python 3.10+
- `numpy` — armazenamento do framebuffer e avaliação vetorizada das
  fórmulas implementadas no projeto (as fórmulas são nossas; o numpy só
  executa a aritmética em lote).
- `pygame` — interface gráfica e gravação de PNG (`pygame.image.save`).
- `pytest` — testes.
- `pyinstaller` — executável.

### 1.4 Convenções (valem para todo o código)

- **Sistema de coordenadas**: origem no canto superior esquerdo, x para a
  direita, y para baixo. Coordenadas das primitivas são `float`, em
  **unidades de pixel da imagem final**.
- **Centro do pixel**: o pixel `(i, j)` (coluna `i`, linha `j`) cobre o
  quadrado `[i, i+1) × [j, j+1)` e tem centro em `(i + 0.5, j + 0.5)`.
- **Framebuffer de cobertura**: cada pixel guarda `cobertura ∈ [0, 1]`
  (`0` = fundo vazio, `1` = totalmente coberto pela tinta). A cor final é
  `cinza = round(255 · (1 − cobertura))` → fundo branco, traço preto,
  bordas em tons de cinza.
- **Composição de primitivas**: ao depositar uma cobertura `a` num pixel que
  já tem cobertura `c`, usar o operador "over" com tinta preta:
  `c ← c + a · (1 − c)`. Isso evita estourar 1 e trata sobreposições de forma
  consistente entre as três técnicas.
- **Espessura do traço** (`largura`) é sempre medida em pixels da imagem
  final, independentemente da técnica e do fator de superamostragem.
- Código, nomes de variáveis, comentários e documentação em **português**,
  no mesmo estilo do TP1.

---

## 2. Estrutura de arquivos alvo

```
TP2/
├── main.py                  # ponto de entrada: sem argumentos abre a UI; com argumentos roda a CLI
├── requirements.txt
├── README.md                # manual de utilização
├── RELATORIO.md             # documento técnico (algoritmos + análise comparativa)
├── APRESENTACAO.md          # roteiro da apresentação de 5 minutos
├── docs/
│   └── INTERFACE.md         # especificação visual da interface (seguir na Fase 8)
├── rasterizador/
│   ├── __init__.py
│   ├── framebuffer.py       # Framebuffer de cobertura + exportação PNG
│   ├── primitivas.py        # Reta, Circunferencia, Poligono (dados + bounding box)
│   ├── cena.py              # Cena, cenas de demonstração, leitura/gravação JSON
│   ├── geometria.py         # distâncias, ponto-em-polígono, interseções (funções puras)
│   ├── sem_aa.py            # Bresenham (reta), ponto médio (círculo), scanline (polígono)
│   ├── supersampling.py     # Técnica 1: SSAA com padrões de amostragem configuráveis
│   ├── area.py              # Técnica 2: amostragem por área ponderada (filtros caixa e cônico)
│   ├── wu.py                # (opcional) algoritmo de Xiaolin Wu para retas
│   ├── renderizador.py      # API única: renderizar(cena, config) -> (Framebuffer, tempo)
│   └── comparacao.py        # geração de imagens comparativas, zoom e CSV de tempos
├── ui/
│   ├── __init__.py
│   ├── app.py               # aplicação Pygame
│   └── widgets.py           # botões, sliders, seletores
├── cenas/
│   ├── demo.json
│   └── estresse.json
├── tests/
│   ├── test_framebuffer.py
│   ├── test_geometria.py
│   ├── test_sem_aa.py
│   ├── test_supersampling.py
│   ├── test_area.py
│   └── test_renderizador.py
└── saida/                   # imagens geradas (versionar apenas as finais usadas no relatório)
```

---

## 3. Fases

### Fase 0 — Preparação do repositório

1. Criar `.gitignore` na **raiz** do repositório com, no mínimo:
   ```
   __pycache__/
   *.pyc
   build/
   dist/
   *.spec.bak
   .pytest_cache/
   TP2/saida/tmp/
   ```
   Não remover do histórico arquivos já commitados do TP1; apenas evitar que
   novos artefatos de build sejam versionados.
2. Criar a árvore de diretórios da seção 2 com `__init__.py` vazios.
3. `TP2/requirements.txt`:
   ```
   numpy
   pygame
   pytest
   pyinstaller
   ```
4. `main.py` mínimo que imprime a ajuda da CLI.

**Aceite:** `cd TP2 && pip install -r requirements.txt && python main.py --help`
funciona; `pytest` roda (sem testes ainda) sem erro de coleta.

---

### Fase 1 — Framebuffer e exportação

Arquivo: `rasterizador/framebuffer.py`

Classe `Framebuffer`:

- `__init__(largura: int, altura: int)` → `self.cobertura = np.zeros((altura, largura), dtype=np.float32)`.
- `limpar()`.
- `dentro(i, j) -> bool`.
- `depositar(i, j, a)` → aplica `c ← c + a·(1 − c)` com verificação de
  limites; ignora pixels fora da imagem.
- `depositar_bloco(i0, j0, matriz_a)` → mesma operação vetorizada para um
  recorte retangular (usado pelas técnicas 1 e 2), com recorte automático
  nas bordas da imagem.
- `para_cinza() -> np.ndarray[uint8]` → `round(255·(1 − cobertura))`.
- `salvar_png(caminho)` → converte para RGB (3 canais iguais) e grava com
  `pygame.image.save` via `pygame.surfarray.make_surface` (atenção à
  transposição `(altura, largura)` → `(largura, altura)`). Criar diretórios
  intermediários se não existirem.
- `ampliar(fator: int) -> Framebuffer` → ampliação por vizinho mais próximo
  (`np.repeat` nos dois eixos), usada só para visualização/zoom.

**Testes (`test_framebuffer.py`):**

- framebuffer novo → `para_cinza()` todo 255;
- `depositar(i, j, 1.0)` → pixel 0 (preto);
- duas deposições de 0.5 → cobertura 0.75;
- deposição fora dos limites não lança exceção;
- `salvar_png` gera arquivo legível com as dimensões corretas.

---

### Fase 2 — Primitivas e cena

Arquivo: `rasterizador/primitivas.py`

Dataclasses (coordenadas `float`):

- `Reta(x1, y1, x2, y2, largura=1.0)`
- `Circunferencia(cx, cy, raio, largura=1.0, preenchida=False)`
- `Poligono(vertices: list[tuple[float, float]], largura=1.0, preenchido=False)`
  — fechamento implícito (última aresta liga o último ao primeiro vértice);
  quando `preenchido=True`, desenhar também o contorno.

Cada primitiva expõe:

- `bbox(margem: float) -> (xmin, ymin, xmax, ymax)` já incluindo
  `largura/2 + margem`, usado para limitar a região avaliada pelas técnicas
  de AA;
- `para_dict()` / `de_dict()` para serialização.

Arquivo: `rasterizador/cena.py`

- `Cena(largura_ref, altura_ref, primitivas: list)` — `largura_ref`/`altura_ref`
  definem o espaço de coordenadas em que a cena foi descrita.
- **Mudança de resolução** (requisito f): ao renderizar em `(W, H)` diferente
  de `(largura_ref, altura_ref)`, escalar uniformemente as coordenadas por
  `s = min(W/largura_ref, H/altura_ref)` (centralizando se a proporção
  diferir). A espessura do traço **não** é escalada (continua sendo
  "1 pixel da imagem final"), para que a comparação entre resoluções mostre o
  efeito real da resolução sobre o aliasing.
- `carregar_json(caminho)` / `salvar_json(caminho)`.
- `cena_demo()` — composição "bonita" para a capa do relatório: uma casa ou
  paisagem simples feita de retas, círculos e polígonos preenchidos e
  vazados.
- `cena_estresse()` — cena projetada para evidenciar aliasing:
  - leque de ~24 retas saindo de um mesmo ponto (todos os ângulos);
  - retas quase horizontais e quase verticais (inclinação 1–5°);
  - circunferências concêntricas de raios pequenos a grandes (3 px a 120 px);
  - um triângulo muito fino preenchido;
  - uma estrela de 5 pontas preenchida (polígono côncavo, testa par-ímpar);
  - um polígono com vértices não inteiros.
- Gravar ambas em `cenas/demo.json` e `cenas/estresse.json`.

**Aceite:** ida e volta JSON preserva a cena (teste de igualdade).

---

### Fase 3 — Rasterização sem antialiasing

Arquivo: `rasterizador/sem_aa.py`. Algoritmos inteiros, cada pixel recebe
cobertura `0` ou `1`.

1. **Reta — Bresenham** generalizado para os 8 octantes, com aritmética
   inteira (erro inteiro, sem `float` dentro do laço). Extremos arredondados
   para o pixel mais próximo: `i = floor(x)`, `j = floor(y)`.
   - Espessura > 1: para cada pixel do Bresenham, preencher um segmento
     perpendicular ao eixo dominante com `round(largura)` pixels centrado
     no pixel (estratégia de "pincel de coluna/linha").
2. **Circunferência — ponto médio (Bresenham)** com simetria de 8 octantes
   e variável de decisão inteira. Raio arredondado.
   - Espessura > 1: rasterizar anéis de raio `r − ⌊w/2⌋ … r + ⌊w/2⌋`
     **e** preencher lacunas entre anéis consecutivos (alternativa robusta:
     usar o scanline entre os raios externo e interno por linha).
   - `preenchida=True`: para cada linha `y` gerada pela simetria, preencher
     o intervalo horizontal entre os dois pontos simétricos.
3. **Polígono — contorno**: Bresenham em cada aresta.
4. **Polígono — preenchimento por scanline (regra par-ímpar)**:
   - Para cada linha de pixels `j` dentro da bbox, usar a reta horizontal
     `y = j + 0.5` (centro do pixel).
   - Calcular as interseções com todas as arestas não horizontais, usando a
     convenção semiaberta `[ymin, ymax)` para não contar vértices duas vezes.
   - Ordenar as interseções em x e preencher entre pares
     `(x_a, x_b)`: pixels `i` com `x_a ≤ i + 0.5 < x_b`.
   - Implementar com **tabela de arestas ativas (AET)** — arestas ordenadas
     por `ymin`, x incremental por `1/m` a cada linha — e não por força bruta
     de interseção com todas as arestas a cada linha.
5. Função de entrada: `renderizar_sem_aa(cena_escalada, fb)`.

**Testes (`test_sem_aa.py`):**

- reta horizontal (0,0.5)→(10,0.5) acende exatamente 11 pixels na linha 0;
- reta diagonal 45° acende pixels `(k, k)`;
- os 8 octantes produzem conjuntos simétricos (reta A→B == reta B→A);
- circunferência de raio r: todo pixel aceso está a distância `r ± 1` do centro;
  conjunto é simétrico nos 8 octantes;
- quadrado preenchido (2,2)–(8,8) acende exatamente 36 pixels;
- estrela côncava: o pentágono central **não** é preenchido pela regra
  par-ímpar quando os vértices são dados na ordem de "estrela" (comportamento
  esperado e documentado).

---

### Fase 4 — Técnica 1: Superamostragem (SSAA)

Arquivo: `rasterizador/supersampling.py`

**Princípio:** cada pixel recebe `N` amostras em posições dentro do seu
quadrado; para cada amostra pergunta-se "este ponto está dentro da região
pintada pela primitiva?"; a cobertura do pixel é a média (filtro caixa) dos
resultados.

1. **Regiões das primitivas** (testes de pertinência em `geometria.py`):
   - Reta com largura `w`: `distancia_ponto_segmento(p, a, b) ≤ w/2`
     (região em forma de cápsula).
   - Circunferência (traço): `|‖p − c‖ − r| ≤ w/2` (anel).
   - Circunferência preenchida: `‖p − c‖ ≤ r + w/2`.
   - Polígono preenchido: `ponto_em_poligono(p)` por ray casting par-ímpar.
   - Contorno do polígono: união das cápsulas de cada aresta.
     Todas as funções em `geometria.py` devem aceitar **arrays numpy** de
     pontos (vetorizadas) e também ter versão escalar para os testes.
2. **Padrões de amostragem** (parâmetro configurável):
   - `regular`: grade `s × s`; deslocamentos `((k + 0.5)/s)` para `k = 0..s−1`
     → `N = s²`.
   - `jitter`: grade `s × s` com deslocamento aleatório uniforme dentro de
     cada sub-célula; usar `numpy.random.default_rng(semente)` com semente
     fixa e configurável (resultado reprodutível).
   - `rgss` (rotated grid): grade `s × s` rotacionada (ângulo ≈ 26,6°,
     `atan(1/2)`), com as posições levadas de volta para dentro do pixel. Útil
     para mostrar que, com o mesmo número de amostras, retas quase horizontais
     e verticais ficam melhores que na grade regular.
3. **Parâmetros configuráveis (requisito f):**
   - `fator` `s ∈ {1, 2, 3, 4, 6, 8}` (com `s = 1` e padrão `regular`, o
     resultado equivale a amostragem pontual sem AA, o que serve de controle);
   - `padrao ∈ {regular, jitter, rgss}`;
   - `semente` (só para `jitter`).
4. **Algoritmo por primitiva:**
   - Calcular a bbox em pixels (`floor`/`ceil`, recortada à imagem).
   - Gerar a matriz de coordenadas das amostras para toda a bbox de uma só
     vez: shape `(altura_bbox, largura_bbox, N, 2)`.
   - Avaliar o teste de pertinência vetorizado → matriz booleana.
   - Cobertura = média no eixo das amostras → `depositar_bloco`.
   - Bboxes muito grandes com `s` alto podem estourar memória: processar a
     bbox em **faixas de linhas** (ex.: 64 linhas por vez).
5. **Contorno de polígono preenchido**: compor primeiro o preenchimento e
   depois o contorno, cada um como uma deposição independente.
6. Função de entrada: `renderizar_ssaa(cena_escalada, fb, fator, padrao, semente)`.

**Testes (`test_supersampling.py`):**

- quadrado preenchido alinhado aos pixels → coberturas exatamente 0 ou 1;
- semiplano cortando pixels ao meio (quadrado de (0,0) a (10.5, 10)) →
  coluna 10 com cobertura 0.5 (fator par, padrão regular);
- a cobertura média de uma reta longa e horizontal de largura 1 ≈ 1 pixel por
  coluna (soma por coluna ∈ [0,95; 1,05]);
- a cobertura de um disco preenchido de raio r somada sobre a imagem ≈ π·r²
  (erro relativo < 2% com `s = 4`);
- `jitter` com a mesma semente gera imagens idênticas.

#### Otimizacao implementada: classificacao por distancia com sinal

A superamostragem ingenua avalia o teste de pertinencia em todas as N amostras
de todos os pixels da bbox. A maioria dos pixels, porem, esta inteiramente
dentro ou inteiramente fora da regiao, e para eles a cobertura e sempre 1 ou 0.

A otimizacao classifica cada pixel antes de amostrar, pela distancia com sinal
d entre o centro do pixel e a borda da regiao (as mesmas funcoes de geometria
da Fase 5, negativa dentro e positiva fora):

1. d menor que -sqrt(2)/2: o quadrado inteiro do pixel esta dentro da regiao,
   cobertura 1 sem amostrar.
2. d maior que sqrt(2)/2: o quadrado inteiro esta fora, cobertura 0 sem
   amostrar.
3. modulo de d menor ou igual a sqrt(2)/2 (pixels de borda): recebem as N
   amostras do padrao escolhido, ainda processados em faixas de linhas.

O valor sqrt(2)/2 e a metade da diagonal do pixel, o raio do menor circulo que
contem o quadrado. Como todos os padroes geram deslocamentos estritamente
dentro de (0, 1), nenhuma amostra sai do quadrado do pixel e o atalho e exato.
O resultado e identico ao da versao ingenua, verificado por um teste de
equivalencia com tolerancia 1e-6. A versao ingenua fica em
`renderizar_ssaa_ingenuo`, apenas para esse teste e para a medicao de custo.

---

### Fase 5 — Técnica 2: Amostragem por área ponderada

Arquivo: `rasterizador/area.py`

**Princípio:** em vez de contar amostras, a cobertura de cada pixel é
calculada **analiticamente** a partir da **distância com sinal** `d` entre o
centro do pixel e a borda da região da primitiva, aplicando um filtro de
reconstrução. Uma única avaliação por pixel substitui as `N` amostras do
SSAA.

1. **Funções de distância com sinal** (em `geometria.py`, vetorizadas;
   negativa dentro, positiva fora):
   - Reta (cápsula): `d = distancia_ponto_segmento(p, a, b) − w/2`.
   - Circunferência (anel): `d = |‖p − c‖ − r| − w/2`.
   - Circunferência preenchida (disco): `d = ‖p − c‖ − (r + w/2)`.
   - Polígono preenchido: `d = ±min_arestas(distancia_ponto_segmento)`, com
     sinal negativo quando `ponto_em_poligono(p)`.
2. **Filtros** (parâmetro configurável `filtro`):
   - `caixa` (amostragem por área não ponderada): aproxima a fração do
     quadrado do pixel coberta pela região, supondo a borda localmente reta:
     `cobertura = clamp(0.5 − d, 0, 1)`.
   - `conico` (amostragem por área **ponderada**, estilo Gupta-Sproull):
     filtro cônico circular de raio `R = 1` centrado no pixel, com peso
     `(1 − ρ/R)` normalizado para volume 1. A cobertura é a integral do filtro
     sobre o semiplano `{distância com sinal ≤ −d}`. Implementação:
     - na inicialização do módulo, pré-calcular uma **tabela de consulta**
       `cobertura(d)` para `d ∈ [−R, R]` (ex.: 1024 entradas), integrando
       numericamente o cone sobre o semiplano (somatório numa grade polar ou
       cartesiana fina — integração escrita no projeto);
     - em tempo de render, `cobertura = interp(d, tabela)` com
       `np.interp`; `d ≤ −R → 1`, `d ≥ R → 0`.
   - Para traços com largura menor que o suporte do filtro (`w < 2R`), o
     semiplano não é uma boa aproximação. Tratar o traço como **faixa** de
     largura `w`: `cobertura = F(d_externa) − F(d_interna)`, onde `F` é a
     tabela do semiplano e as distâncias são medidas às duas bordas da faixa
     (`dist_eixo − w/2` e `dist_eixo + w/2`). Documentar essa escolha no
     relatório.
3. **Algoritmo por primitiva:**
   - bbox com margem `R`;
   - matriz dos centros de pixel `(i + 0.5, j + 0.5)` da bbox;
   - distância com sinal vetorizada → filtro → `depositar_bloco`.
4. Função de entrada: `renderizar_area(cena_escalada, fb, filtro)`.

**(Opcional) Algoritmo de Xiaolin Wu** em `rasterizador/wu.py`, como terceira
abordagem só para retas de largura 1: percorrer o eixo dominante com passo
de 1 pixel e distribuir a intensidade entre os dois pixels vizinhos no eixo
secundário, com pesos `1 − frac(y)` e `frac(y)`; tratamento especial dos
extremos. Expor como `tecnica = "wu"` (círculos e polígonos caem na técnica
de área). Implementar apenas se as Fases 0–10 estiverem concluídas.

**Testes (`test_area.py`):**

- tabela cônica: `F(−R) = 1`, `F(0) = 0.5`, `F(R) = 0`, monotônica decrescente;
- filtro caixa: semiplano cortando o pixel ao meio → 0.5;
- a área total do disco preenchido ≈ π·r² (erro relativo < 2%) nos dois filtros;
- quadrado alinhado aos pixels com filtro `caixa` → interior 1, exterior 0;
- reta horizontal de largura 1 alinhada ao centro dos pixels: soma da
  cobertura por coluna ≈ 1.

---

### Fase 6 — Renderizador unificado e medição de custo

Arquivo: `rasterizador/renderizador.py`

```python
@dataclass
class ConfigRender:
    largura: int = 800
    altura: int = 600
    tecnica: str = "sem_aa"      # "sem_aa" | "ssaa" | "area" | "wu"
    fator: int = 4               # SSAA
    padrao: str = "regular"      # SSAA: "regular" | "jitter" | "rgss"
    semente: int = 0             # SSAA jitter
    filtro: str = "conico"       # área: "caixa" | "conico"

def renderizar(cena: Cena, config: ConfigRender) -> tuple[Framebuffer, float]:
    """Escala a cena para (largura, altura), despacha para a técnica e
    retorna o framebuffer e o tempo em segundos (time.perf_counter),
    medindo só a rasterização (sem I/O)."""
```

- Validar a configuração e lançar `ValueError` com mensagem clara para
  valores inválidos.
- Ordem de desenho = ordem das primitivas na cena.

**Aceite (`test_renderizador.py`):** as quatro técnicas renderizam
`cena_demo()` e `cena_estresse()` em 400×300 sem erro; todos os valores do
framebuffer ficam em `[0, 1]`.

---

### Fase 7 — Linha de comando e comparação

Arquivos: `main.py`, `rasterizador/comparacao.py`

**CLI** (`argparse`), executada quando `main.py` recebe argumentos:

```
python main.py renderizar --cena cenas/estresse.json --largura 800 --altura 600 \
    --tecnica ssaa --fator 4 --padrao rgss --saida saida/estresse_ssaa4.png

python main.py comparar --cena cenas/estresse.json \
    --resolucoes 200x150 400x300 800x600 --fatores 2 4 8 \
    --saida saida/comparacao
```

`python main.py` sem argumentos abre a interface gráfica (Fase 8).

**`comparar`** gera, para cada resolução:

1. `sem_aa.png`, `ssaa_{padrao}_{s}x.png` (para cada fator e padrão),
   `area_caixa.png`, `area_conico.png` (e `wu.png` se existir);
2. **recortes ampliados** (zoom 8× por vizinho mais próximo) de 2–3 regiões
   fixas de interesse (centro do leque de retas, círculo pequeno, ponta do
   triângulo fino) para cada técnica;
3. **painel lado a lado** (uma imagem PNG única com as variantes e um
   rótulo de texto por variante — o rótulo pode usar `pygame.font`, pois é
   apresentação);
4. `tempos.csv` com colunas
   `resolucao,tecnica,fator,padrao,filtro,tempo_s,amostras_por_pixel`,
   em que cada tempo é a **mediana de 5 execuções**.

**Aceite:** um único comando `comparar` produz todas as imagens e o CSV em
menos de alguns minutos na resolução 800×600.

---

### Fase 8 — Interface gráfica (Pygame)

Arquivos: `ui/app.py`, `ui/widgets.py`

**A aparência e o layout seguem `TP2/INTERFACE.md`** (cores, tipografia,
componentes, posição de cada controle, lupa e modo comparação). Em caso de
divergência entre esta fase e aquele documento quanto ao visual, vale o
`TP2/INTERFACE.md`. O código da interface é novo e não reaproveita o TP1.

**Composição da cena (requisito "composição de uma imagem com diferentes
primitivas"):**

- Modos: **Reta** (2 cliques), **Circunferência** (centro + ponto na borda),
  **Polígono** (cliques nos vértices; fechar clicando perto do primeiro ou
  no botão "Fechar polígono"), com caixa "Preenchido" para círculo e polígono.
- Slider de **espessura** (1–5 px) para a próxima primitiva.
- Coordenadas dos cliques convertidas de tela → coordenadas da cena
  (`float`, sem arredondar).
- **Desfazer última primitiva**, **Limpar cena**, **Carregar cena
  demonstração / estresse**, **Abrir JSON**, **Salvar JSON**.
- Enquanto uma primitiva está sendo criada, mostrar uma pré-visualização
  provisória (pode usar `pygame.draw`, pois é só guia de interface e **não**
  entra na imagem renderizada nem exportada).

**Renderização (requisitos e, f):**

- Seletor de técnica: **Sem AA / SSAA / Área / (Wu)**.
- Controles da SSAA: fator (2, 3, 4, 6, 8) e padrão (regular, jitter, RGSS).
- Controle da técnica de área: filtro (caixa, cônico).
- Resolução: presets (200×150, 400×300, 800×600, 1600×1200) e campos para
  valor personalizado.
- A imagem exibida é sempre o framebuffer renderizado pela técnica escolhida.
  Quando a resolução for menor que a área de visualização, exibir ampliada
  por vizinho mais próximo (para o aliasing ficar visível); indicar o fator
  de exibição na tela.
- **Lupa**: ao manter o botão direito pressionado sobre a imagem, mostrar
  um recorte ampliado 8× ao redor do cursor.
- **Modo comparação**: botão que divide a área em 3 painéis com a mesma
  cena em Sem AA / SSAA / Área, com o tempo de render de cada um abaixo.
- Barra de status com técnica, parâmetros, resolução e tempo do último
  render.
- Re-renderizar apenas quando a cena ou a configuração mudar (não a cada
  frame).

**Exportação (requisito g):**

- Botão **Exportar PNG**: salva a imagem na resolução configurada (não a
  versão ampliada da tela) em `saida/` com nome contendo técnica,
  parâmetros e resolução; mostrar o caminho na barra de status.
- Botão **Exportar comparação**: chama a mesma rotina da CLI `comparar`
  para a cena atual.

**Aceite:** é possível, só com o mouse, montar uma cena com as três
primitivas (incluindo um polígono preenchido), alternar entre as técnicas,
mudar resolução e fator, e exportar os PNGs.

---

### Fase 9 — Qualidade do código e testes

- Rodar `pytest` com todos os testes das fases anteriores passando.
- Garantir que nenhum arquivo em `rasterizador/` importa `pygame.draw`,
  `pygame.gfxdraw` ou qualquer biblioteca de desenho (adicionar um teste que
  verifica isso lendo o código-fonte dos módulos).
- Docstrings em todas as funções públicas explicando o algoritmo.
- Remover código morto e prints de depuração.

---

### Fase 10 — Experimentos e imagens finais

1. Rodar `comparar` com a cena de estresse e a cena demo nas resoluções
   200×150, 400×300 e 800×600, fatores 2, 4 e 8, padrões regular e RGSS,
   filtros caixa e cônico.
2. Selecionar as imagens finais e copiá-las para `saida/final/` (versionadas).
3. Gerar um gráfico simples de **tempo × técnica × resolução** a partir de
   `tempos.csv` (pode ser gerado com matplotlib ou montado no próprio
   relatório como tabela).
4. Registrar observações para o relatório:
   - **qualidade visual**: escadinhas nas retas quase horizontais, círculos
     pequenos, ponta do triângulo fino (o que some ou "quebra" sem AA),
     diferença regular × RGSS com o mesmo número de amostras, diferença caixa ×
     cônico (nitidez × suavidade);
   - **custo computacional**: crescimento ~`s²` da SSAA; custo da técnica de
     área próximo de uma avaliação por pixel; comparação com o sem AA;
   - **impacto da resolução**: em resoluções baixas o AA é mais perceptível;
     em resoluções altas as escadinhas diminuem, mas não desaparecem; custo
     cresce com `W·H` em todas as técnicas.

---

### Fase 11 — Documentação

1. **`README.md` (manual de utilização):**
   - requisitos e instalação (`pip install -r requirements.txt`);
   - como executar a UI e o executável;
   - cada controle da interface, com o fluxo para montar uma cena, trocar a
     técnica, configurar resolução/parâmetros e exportar;
   - uso da CLI com exemplos;
   - formato do JSON de cena (com exemplo);
   - estrutura de pastas.
2. **`RELATORIO.md` (documento técnico resumido):**
   - introdução e objetivo;
   - modelo adotado (coordenadas contínuas, centro do pixel, framebuffer de
     cobertura, composição "over");
   - algoritmos: Bresenham (reta), ponto médio (círculo), scanline com AET e
     regra par-ímpar, SSAA (padrões e filtro caixa), amostragem por área
     (distância com sinal, filtro caixa e cônico, tabela pré-calculada,
     tratamento de traços finos), Wu (se implementado) — cada um com
     pseudocódigo curto e complexidade;
   - análise comparativa com as imagens de `saida/final/`, recortes
     ampliados, tabela de tempos e discussão nos três eixos (qualidade,
     custo, resolução);
   - limitações e trabalhos futuros;
3. **`APRESENTACAO.md`:** roteiro de 5 minutos:
   - 0:00–0:30 objetivo e visão geral;
   - 0:30–1:30 demonstração da composição de cena na UI;
   - 1:30–3:00 alternância Sem AA → SSAA (2×, 4×, 8×, RGSS) → Área, com lupa;
   - 3:00–4:15 painel comparativo e tabela de tempos;
   - 4:15–5:00 conclusões.
     (não vai para o github)

---

### Fase 12 — Executável e entrega

1. Gerar o executável com PyInstaller a partir de `TP2/`:
   `pyinstaller --onefile --windowed --name TP2_Rasterizador main.py`,
   incluindo `cenas/` como dados (`--add-data`).
2. Testar o `.exe` numa pasta limpa: abrir, carregar a cena demo, renderizar
   com as três técnicas e exportar PNG.
3. Checklist final de entrega:
   - [ ] código-fonte completo em `TP2/`
   - [ ] executável funcional
   - [ ] imagens em `saida/final/`
   - [ ] `RELATORIO.md` com algoritmos, análise e declaração de IA
   - [ ] `README.md` (manual)
   - [ ] `APRESENTACAO.md` (roteiro de 5 min)
   - [ ] todos os testes passando
   - [ ] requisitos a–g conferidos contra a tabela da seção 1.2

---

## 4. Ordem de execução e dependências

```
Fase 0 → 1 → 2 → 3 ─┬─→ 6 → 7 → 8 → 9 → 10 → 11 → 12
                    ├─→ 4 ─┤
                    └─→ 5 ─┘
```

As Fases 3, 4 e 5 dependem apenas de 1 e 2 e podem ser feitas em paralelo
pela dupla. A Fase 6 só começa com as três concluídas. O opcional (Wu) entra
depois da Fase 10, se houver tempo.

## 5. Sugestão de cronograma (7 dias)

| Dia | Fases                  |
| --- | ---------------------- |
| 1   | 0, 1, 2                |
| 2   | 3                      |
| 3   | 4, 5                   |
| 4   | 6, 7                   |
| 5   | 8                      |
| 6   | 9, 10                  |
| 7   | 11, 12 (+ opcional Wu) |
