# TP1 — Computação Gráfica 2D

Trabalho Prático da Unidade 1 de Computação Gráfica (PUC Minas). Aplicação
interativa em **Python + Pygame** que implementa, do zero (sem bibliotecas
prontas de geometria), os algoritmos de rasterização, preenchimento,
transformação geométrica e recorte 2D exigidos pelo enunciado.

Toda a entrada é feita **por mouse** (clique e arraste) sobre a área de
desenho ou sobre a toolbar — não há uso de teclado em nenhum fluxo.

## Como executar

### A partir do código-fonte

Pré-requisito: Python 3.10+.

```
pip install pygame
python main.py
```

### A partir do executável / instalador

- `dist\TP1_CG2D.exe` — executável standalone gerado com PyInstaller (não
  precisa de Python instalado).
- `TP1_CG2D_Setup.exe` — instalador Windows (gerado com Inno Setup a partir
  do executável acima), cria atalho no Menu Iniciar e, opcionalmente, na
  Área de Trabalho.

## Algoritmos implementados e onde encontrá-los na interface

| Botão da toolbar | Algoritmo | Módulo |
|---|---|---|
| Ponto | — | `geometry.py` |
| Reta DDA | Digital Differential Analyzer | `rasterization.py` |
| Reta Bresenham | Bresenham (reta) | `rasterization.py` |
| Círculo (Bresenham) | Bresenham (circunferência, ponto médio) | `rasterization.py` |
| Polígono | vértices ordenados + fechamento por Bresenham | `geometry.py` |
| Selecionar | seleção por contenção total num retângulo de arraste | `geometry.py` |
| Transformar → Translação / Rotação / Escala / Reflexão X / Y / XY | transformações 2D com fator informado pelo usuário via slider | `transformations.py` |
| Preencher → Flood Fill / Boundary Fill | preenchimento de área fechada | `fill.py` |
| Recortar → Cohen-Sutherland / Liang-Barsky | recorte de retas contra uma janela | `clipping.py` |

## Como usar cada modo

- **Canvas**: fundo branco com uma grade fina de referência (10px, com
  linhas um pouco mais fortes a cada 50px) — é só um guia visual pra
  julgar posição/escala; não faz parte de nenhum algoritmo de
  rasterização. Pode ser escondida no botão "Mostrar/Ocultar grade" (seção
  Ações).
- **Cor e espessura**: nos modos de criação de geometria (Ponto, Reta, Círculo,
  Polígono) aparece, abaixo dos botões da toolbar, uma paleta de 9 cores
  (incluindo preto e branco) e um slider de espessura (1 a 6 pixels). Ambos
  definem o estilo do **próximo**
  objeto a ser criado — objetos já desenhados não mudam de estilo depois. Com
  espessura 1, cada pixel calculado pelos algoritmos é plotado exatamente
  como veio (1 pixel real); espessuras maiores só ampliam cada pixel num
  bloco quadrado, para facilitar a visualização/gravação, sem alterar os
  pixels que os algoritmos efetivamente calcularam.
- **Ponto**: clique no canvas.
- **Reta DDA / Reta Bresenham**: clique o ponto inicial, depois o final.
- **Círculo**: clique o centro, depois um ponto na borda (define o raio).
- **Polígono**: clique os vértices em sequência; feche clicando perto do
  primeiro vértice (ou pelo botão "Fechar Polígono", que aparece após o 3º
  vértice).
- **Selecionar**: arraste um retângulo sobre o objeto desejado (funciona mesmo
  se você soltar o botão do mouse fora da área de desenho). A seleção só
  ocorre se **todos** os pontos do objeto (os 2 extremos da reta, todos os
  vértices do polígono, o próprio ponto, ou o centro + o ponto de borda do
  círculo) estiverem dentro do retângulo. Círculos também são selecionáveis e
  transformáveis (ver Decisões de design) — só não participam do Recorte.
- **Transformar**: com um objeto selecionado, escolha Translação, Rotação,
  Escala ou uma Reflexão. Translação/Rotação/Escala usam um slider (arraste
  do mouse) para definir o valor; o resultado é pré-visualizado ao vivo e só
  é gravado ao clicar "Confirmar" ("Cancelar" descarta o preview). Reflexões
  não têm magnitude, então já aparecem em preview ao serem clicadas —
  também exigem "Confirmar". Rotação, escala e reflexões são aplicadas em
  torno do **centroide do próprio objeto** (não da origem do canvas), e a
  escala é um fator único aplicado igualmente aos dois eixos.
- **Preencher**: não precisa selecionar nada antes — o algoritmo opera direto
  nos pixels já desenhados no canvas, então funciona em **qualquer área
  fechada visível**: um Polígono feito pela ferramenta dedicada, um Círculo,
  ou uma forma "desenhada à mão" com várias Retas soltas formando um contorno
  fechado. A cor do preenchimento é a mesma paleta usada para novos objetos
  (aparece no topo do painel enquanto este modo está ativo). Escolha o
  algoritmo (Flood Fill ou Boundary Fill) e depois:
  - **Flood Fill**: um único clique dentro da área — preenche toda a região
    conectada que tinha a mesma cor do pixel clicado.
  - **Boundary Fill**: dois cliques. O primeiro, perto do contorno da forma,
    amostra a cor da borda (não precisa ser exatamente em cima do pixel — o
    app procura a cor não-fundo mais próxima num raio pequeno); o segundo,
    dentro da área, preenche tudo até encontrar essa cor de borda.
- **Recortar**: arraste uma janela retangular no canvas — o arraste é
  concluído mesmo que você solte o botão do mouse fora da área de desenho
  (por cima da toolbar, por exemplo). Depois clique em "Cohen-Sutherland" ou
  "Liang-Barsky" para recortar todas as retas do desenho (e cada aresta de
  cada polígono) contra essa janela. Cada segmento cai num de 3 estados
  visuais: **verde** = trecho que ficou dentro da janela (mantido); **cinza**
  = trecho original descartado de um recorte parcial; **X vermelho** no meio
  do segmento = ele estava **totalmente fora** da janela e foi removido por
  inteiro (nenhum trecho verde pra mostrar). Depois de aplicar um algoritmo,
  a dica no rodapé da coluna direita mostra um resumo explícito — ex. "Cohen-
  Sutherland aplicado: 4 segmento(s) mantido(s), 1 totalmente fora" — contando
  quantos segmentos ficaram em cada estado. "Remover recorte" (seção Ações,
  disponível em qualquer modo) remove a janela e restaura a visualização
  normal das retas.
- **Toolbar em 2 colunas com seções**: pra caber em telas menores, os
  botões ficam divididos numa coluna **esquerda** (algoritmos de desenho +
  seleção, de uso mais constante) e numa coluna **direita** (edição,
  recorte e ações de apoio), cada uma com caixas rotuladas:
  - Esquerda: **Desenho** (Ponto, Reta DDA, Reta Bresenham, Círculo,
    Polígono) e **Seleção** (Selecionar) — a paleta de cores/espessura e o
    botão "Fechar Polígono" também aparecem aqui, logo abaixo.
  - Direita: **Edição** (Transformar, Preencher), **Recorte** (Recortar,
    que mostra Cohen-Sutherland/Liang-Barsky dentro da própria caixa
    quando ativo) e **Ações** — sempre visível, em qualquer modo:
  - **Limpar cena**: apaga todos os objetos e reinicia o estado do app
    (era "Limpar Tudo").
  - **Excluir selecionado**: remove só o objeto atualmente selecionado
    (Selecionar/Transformar); fica desabilitado sem seleção.
  - **Mostrar/Ocultar grade**: alterna a grade de referência do canvas.
  - **Remover recorte**: limpa a janela de recorte ativa (era "Limpar
    Recorte", movido da sub-toolbar de Recortar para cá).
  - **Tela cheia**: alterna entre janela e tela cheia (`pygame.FULLSCREEN`).
    A resolução lógica da interface não muda — o clique continua funcionando
    normalmente nos dois modos.

## Decisões de design

- **Seleção por contenção total**: um objeto só é selecionado se todos os
  seus pontos definidores estiverem dentro do retângulo de seleção — mais
  simples e previsível para demonstrar do que uma seleção por interseção
  parcial.
- **Círculo é selecionável, transformável e preenchível, mas não recortável**:
  o PDF só exige que a estrutura selecionável (Selecionar/Transformar) cubra
  pontos, retas e polígonos — o círculo é uma adição própria do projeto além
  desse mínimo. `Circulo` mora numa lista separada (`App.circulos`, fora de
  `App.objetos`) porque não é uma das 3 estruturas exigidas, mas participa
  normalmente da seleção por retângulo e das transformações: rotação, escala
  e reflexões usam o **centro geométrico de verdade** como pivô (não o
  centroide ingênuo de `[centro, ponto_borda]`, que ficaria no meio do raio e
  deformaria o círculo) — por isso rotacionar ou escalar um círculo nunca
  desloca seu centro. Preencher não depende de seleção — opera nos pixels do
  canvas — então preenche o interior de um círculo normalmente, selecionado
  ou não.
- **Recorte é só para segmentos de reta, por definição dos próprios
  algoritmos**: Cohen-Sutherland e Liang-Barsky recortam **retas** contra uma
  janela retangular; não existe "recorte de círculo" nessas duas técnicas,
  então o Recortar não afeta círculos. Já retas soltas e cada aresta de um
  `Poligono` (mesmo feito pela ferramenta dedicada) são recortadas
  individualmente — cada aresta de um polígono é tratada como uma reta
  independente para esse fim, então o contorno aparece parcialmente apagado
  (fora da janela) e parcialmente em verde (dentro dela), igual a uma reta
  solta.
- **Sem teclado**: todo valor numérico (deslocamento, ângulo, fator de
  escala) é definido por um slider de arraste do mouse — nenhum valor de
  transformação é fixo no código.
- **Preview não-destrutivo de transformação**: ao entrar num sub-modo de
  transformação, os pontos originais do objeto são preservados; a cada frame
  de arraste do slider a transformação é recalculada do zero a partir desses
  pontos originais (nunca a partir do resultado do frame anterior), evitando
  erro de arredondamento acumulado **durante um mesmo preview**. A
  transformação só é gravada ao clicar "Confirmar" — como isso grava
  coordenadas inteiras arredondadas, várias transformações confirmadas em
  momentos diferentes ainda podem acumular arredondamento entre si, como em
  qualquer pipeline de coordenadas inteiras.
- **Preenchimento baseado em pixels do canvas, não em vértices**: Flood Fill e
  Boundary Fill leem diretamente os pixels já renderizados (via
  `canvas.get_at`), não os dados vetoriais de um objeto específico — por isso
  funcionam em qualquer forma fechada (círculo, polígono, ou várias retas
  soltas formando um contorno), fiel ao funcionamento real desses algoritmos
  em livros-texto. O resultado é guardado numa lista independente
  (`App.preenchimentos`) e redesenhado por cima dos objetos a cada frame; se
  a forma por baixo for movida depois, o preenchimento **não** se move junto
  (mesmo comportamento de um balde de tinta num programa de desenho comum).
- **Cor por objeto e por preenchimento, escolhida por mouse**: cada `Ponto`/
  `Reta`/`Poligono`/círculo guarda sua própria cor e espessura, definidas no
  momento da criação pela mesma paleta da toolbar; o preenchimento usa essa
  paleta também. Os realces de seleção e da janela de recorte continuam com
  cores fixas do sistema, para não se confundirem com a cor escolhida pelo
  usuário.
- **Arraste tolerante a soltar fora do canvas**: se o botão do mouse for
  solto sobre a toolbar (ou fora da janela) no meio de um arraste de seleção
  ou de janela de recorte, a posição é "grudada" na borda do canvas e o
  arraste é concluído normalmente, em vez de ficar preso à espera de um
  clique que nunca chega dentro da área de desenho.

## Estrutura do código

```
main.py              # ponto de entrada
app.py               # estado da aplicação, eventos de mouse, loop principal
geometry.py           # Ponto, Reta, Poligono, seleção por retângulo
rasterization.py      # DDA, Bresenham (reta e círculo)
fill.py               # Flood Fill, Boundary Fill
transformations.py    # translação, rotação, escala, reflexões
clipping.py           # Cohen-Sutherland, Liang-Barsky
ui.py                 # Botao e Slider (widgets de mouse)
constants.py          # cores, layout, janela
```
