# Documento técnico — Rasterizador 2D com antialiasing

Computação Gráfica · PUC Minas · Trabalho Prático 2

## 1. Objetivo

O trabalho implementa um rasterizador 2D capaz de compor uma cena com retas,
circunferências e polígonos (vazados ou preenchidos) e de gerar a mesma imagem
de três maneiras: sem antialiasing, com superamostragem e com amostragem por
área. O fundo é branco e a tinta é preta. A comparação entre as três saídas
discute qualidade visual, custo e o efeito da resolução.

As bibliotecas são usadas só para a janela, para guardar os arrays e para
gravar PNG. Nenhum módulo em `rasterizador/` chama uma função de desenho de
primitiva.

## 2. Modelo adotado

A origem fica no canto superior esquerdo. O eixo x cresce para a direita e o
eixo y para baixo. As primitivas são descritas com coordenadas contínuas, em
pixels da imagem final.

O pixel da coluna `i` e da linha `j` cobre o quadrado `[i, i+1) × [j, j+1)` e
tem centro em `(i + 0,5, j + 0,5)`. O framebuffer não guarda cor: guarda uma
cobertura `c ∈ [0, 1]`. Na saída,

```text
cinza = round(255 · (1 − c))
```

então `c = 0` é branco, `c = 1` é preto e os valores intermediários são o
cinza da borda suavizada.

Quando uma primitiva deposita cobertura `a` sobre um pixel que já tem `c`, a
composição é a de tinta preta por cima (“over”):

```text
c ← c + a · (1 − c)
```

Isso mantém `c` em `[0, 1]` e trata sobreposição do mesmo jeito nas três
técnicas.

A espessura do traço é sempre medida em pixels da imagem final. Ao mudar a
resolução, as coordenadas e os raios são escalados por

```text
s = min(W / largura_ref, H / altura_ref)
```

e a cena é centralizada se a proporção mudar. A espessura não entra nessa
escala: uma reta de 1 px continua tendo 1 px na imagem nova, e o aliasing
aparece ou diminui por causa da resolução, não porque o traço engrossou.

## 3. Algoritmos

### 3.1 Reta sem antialiasing — Bresenham

Os extremos são levados ao pixel que os contém, `i = floor(x)`, `j = floor(y)`.
O segmento entre os dois pixels inteiros usa o Bresenham clássico nos oito
octantes, com erro inteiro e sem ponto flutuante no laço. O conjunto de pixels
de A até B é o mesmo de B até A.

```text
err ← |Δi| − |Δj|
repita
    acende (i, j)
    se chegou ao extremo: para
    se 2·err > −|Δj|: err ← err − |Δj|; i ← i ± 1
    se 2·err <  |Δi|: err ← err + |Δi|; j ← j ± 1
```

Espessura maior que 1 px: em cada pixel do eixo, um pincel perpendicular ao
eixo dominante pinta `round(largura)` pixels centrados nele. Complexidade
`O(max(|Δi|, |Δj|) · largura)`.

### 3.2 Circunferência sem antialiasing — ponto médio

O centro é `floor` e o raio é arredondado. A variável de decisão começa em
`d = 1 − r`. Enquanto `x ≤ y`, os oito simétricos são acesos e `d` é atualizado
com aritmética inteira (`2x + 3` quando se permanece no mesmo `y`, `2(x − y) + 5`
quando `y` desce).

O disco preenchido usa, em cada linha, o maior deslocamento horizontal gerado
pelo contorno e preenche o intervalo. O anel de espessura `w > 1` preenche a
faixa entre o raio externo e o interno, linha a linha, o que evita os buracos
que apareceriam se só os anéis inteiros fossem desenhados. Complexidade do
contorno `O(r)`; do disco `O(r²)`.

### 3.3 Polígono — contorno e scanline par-ímpar

O contorno é um Bresenham por aresta, com fechamento implícito.

O preenchimento usa tabela de arestas ativas. Arestas horizontais são
ignoradas. Cada aresta restante entra com a convenção semiaberta `[ymin, ymax)`,
para um vértice não ser contado duas vezes. Em cada linha de pixel `j` a
amostra é a reta `y = j + 0,5`. As interseções ativas são ordenadas em x e os
pixels com centro dentro de um par `(xa, xb)` — isto é, `xa ≤ i + 0,5 < xb` —
recebem cobertura 1. A abscissa da aresta avança `1/m` por linha.

```text
montar arestas (ymin, ymax, x, 1/m), ordenar por ymin
para cada linha j com y = j + 0,5:
    inserir arestas com ymin ≤ y
    remover arestas com ymax ≤ y
    ordenar as ativas por x
    preencher entre pares (par-ímpar)
    avançar x ← x + 1/m em cada aresta ativa
```

A regra par-ímpar preenche um polígono côncavo simples, como a estrela de 10
vértices da cena de estresse (o centro fica pintado porque o contorno não se
cruza). Um pentagrama dado na ordem em que as arestas se cruzam deixa o
pentágono central vazio: cada raio que atravessa a região central entra e sai
um número par de vezes. Esse caso está coberto por teste. Com `preenchido`,
o scanline é desenhado e depois o contorno. Complexidade `O(n log n + H · a)`,
em que `a` é o número de arestas ativas na linha.

### 3.4 Técnica 1 — superamostragem (SSAA)

Cada pixel recebe `N = s²` amostras dentro do quadrado `[i, i+1) × [j, j+1)`.
Para cada amostra pergunta-se se o ponto está na região pintada. A cobertura é
a média das respostas (filtro caixa). `s` pertence a `{1, 2, 3, 4, 6, 8}`.

A região de cada primitiva:

| Primitiva | Ponto está dentro se |
| --- | --- |
| Reta de espessura `w` | distância ao segmento `≤ w/2` (cápsula) |
| Circunferência (traço) | `\|‖p − c‖ − r\| ≤ w/2` (anel) |
| Circunferência preenchida | `‖p − c‖ ≤ r + w/2` (disco) |
| Polígono preenchido | ray casting par-ímpar |
| Contorno do polígono | união das cápsulas das arestas |

Três padrões de amostragem, todos com deslocamentos estritamente dentro de
`(0, 1)`:

- **Regular:** grade `s × s` nos centros das subcélulas, `((k + 0,5) / s)`.
- **Jitter:** a mesma grade, com um deslocamento aleatório uniforme dentro de
  cada subcélula. A semente é fixa (`numpy.random.default_rng`), então a mesma
  semente reproduz a mesma imagem.
- **RGSS:** a grade regular rotacionada por `atan(1/2) ≈ 26,6°` e trazida de
  volta ao pixel por módulo 1. Com o mesmo `N`, as retas quase horizontais e
  quase verticais encontram amostras em fases diferentes, e a escadinha fica
  menos regular do que na grade alinhada aos eixos.

A caixa envolvente é processada em faixas de 64 linhas. Pixels inteiramente
dentro ou inteiramente fora não são amostrados: a distância com sinal `d` no
centro do pixel decide. Se `d < −√2/2`, o quadrado inteiro está dentro
(cobertura 1). Se `d > √2/2`, está fora (cobertura 0). `√2/2` é a metade da
diagonal do pixel. Só a borda, `|d| ≤ √2/2`, recebe as `N` amostras. Como
nenhuma amostra sai do quadrado, o atalho é exato: a imagem coincide com a
versão que amostra todos os pixels (tolerância `1e−6` no teste). A versão
ingênua permanece no código só para essa verificação e para a medida de custo.

No pior caso (tudo é borda) o custo é `O(B · s²)` avaliações geométricas, `B`
o número de pixels da caixa. Na prática a fração de borda cai quando a
resolução sobe.

### 3.5 Técnica 2 — amostragem por área

Em vez de `N` testes booleanos, cada pixel é avaliado uma vez. Calcula-se a
distância com sinal `d` do centro do pixel até a borda da região (negativa
dentro, positiva fora) e aplica-se um filtro de reconstrução.

- **Caixa** (área não ponderada, borda localmente reta):
  `cobertura = clamp(0,5 − d, 0, 1)`.
- **Cônico** (área ponderada, no estilo Gupta–Sproull): cone circular de raio
  `R = 1` centrado no pixel, peso `(1 − ρ/R)` com o volume normalizado para 1
  pela constante `3 / (π R²)`. A integral do cone sobre o semiplano
  `{x < −d}` é pré-calculada numa tabela de 1024 entradas, por integração
  numérica numa grade cartesiana de 240×240 escrita no projeto. Em tempo de
  render a cobertura é `np.interp` nessa tabela: `d ≤ −R` vale 1 e `d ≥ R`
  vale 0. A tabela é monótona, com `F(−R) = 1`, `F(0) = 0,5` e `F(R) = 0`.

Um traço mais fino que o suporte do filtro (`w < 2R`) não é bem um semiplano.
Ele é tratado como faixa:

```text
cobertura = F(distância_ao_eixo − w/2) − F(distância_ao_eixo + w/2)
```

A mesma fórmula vale para o anel (a “distância ao eixo” é `\|‖p − c‖ − r\|`) e
para o contorno do polígono (a união das faixas das arestas, pelo máximo das
coberturas). O polígono preenchido usa a distância com sinal ao contorno, com
o sinal dado pelo teste par-ímpar, e em seguida deposita o contorno. Custo
`O(B)` por primitiva, uma avaliação por pixel da caixa, independentemente de
um fator de amostragem.

O algoritmo de Xiaolin Wu, previsto como opcional só para retas, não foi
implementado. Retas, círculos e polígonos compartilham as duas técnicas
obrigatórias.

## 4. Cenas e imagens

Duas cenas de referência, ambas descritas em 400×300 e gravadas em
`cenas/demo.json` e `cenas/estresse.json`.

A **demonstração** é uma casa: chão, corpo em contorno, telhado e porta
preenchidos, janela circular e um sol com raios. O corpo da casa não é
preenchido de propósito, para a porta e a janela continuarem visíveis com
tinta preta.

A **estresse** foi desenhada para o aliasing aparecer: 24 retas saindo do
mesmo ponto, retas de 1°, 3° e 5° com a horizontal e com a vertical, cinco
circunferências concêntricas (raios 3, 8, 20, 50 e 120), um triângulo
preenchido muito fino, a estrela côncava e um quadrilátero de vértices não
inteiros.

As imagens usadas nesta análise estão em `saida/final/`. O comando `comparar`
também produz, para cada resolução, todas as variantes, três recortes
ampliados 8× (centro do leque, círculo pequeno e ponta do triângulo fino), um
painel e o CSV de tempos. Cada tempo é a **mediana de 3 execuções**, medida
só na rasterização, sem a gravação do arquivo.

![Painel da cena de estresse em 800×600](saida/final/estresse_800x600/painel.png)

![Casa de demonstração em 800×600](saida/final/demo_800x600/painel.png)

## 5. Análise comparativa

### 5.1 Qualidade visual

Sem antialiasing a imagem é binária. No recorte do leque os pixels são só
pretos ou brancos, e as retas diagonais formam degraus de um pixel. Retas
quase horizontais “pulam” de uma linha para a outra. Círculos pequenos
quebram (o de raio 3 px chega a ser um punhado de pixels). A ponta do
triângulo fino aparece ou some conforme o centro do pixel cai dentro ou fora
do polígono.

![Leque sem antialiasing, ampliado 8×](saida/final/estresse_800x600/zoom_leque_sem_aa.png)

A SSAA 4× com grade rotacionada substitui o degrau por uma rampa de cinza. A
reta continua no lugar geométrico certo, mas a transição ocupa um ou dois
pixels e o olho lê a borda como contínua.

![Leque com SSAA 4× RGSS, ampliado 8×](saida/final/estresse_800x600/zoom_leque_ssaa_rgss_4x.png)

Com o mesmo número de amostras, o RGSS distribui as amostras em diagonal. Nas
retas quase horizontais e quase verticais a escadinha fica menos periódica do
que na grade regular, que amostra sempre nas mesmas fases do pixel. O ganho é
visível justamente nessas inclinações; em diagonais de 45° as duas grades já
se comportam bem. Subir o fator de 2× para 4× e para 8× encurta os degraus
restantes. O custo, abaixo, sobe com o quadrado desse fator.

A amostragem por área chega a uma suavização parecida com uma única avaliação
por pixel. O filtro caixa produz uma borda mais curta e mais nítida: a
cobertura cai de 1 a 0 em cerca de um pixel. O filtro cônico espalha um pouco
mais a energia, e a borda fica mais macia. No centro do leque, onde muitas
cápsulas se sobrepõem, o cônico deixa um halo cinza um pouco maior. Para
traço fino isso é o efeito desejado do filtro; para um desenho técnico que
precise de canto duro, o caixa é a escolha melhor.

![Leque com filtro cônico, ampliado 8×](saida/final/estresse_800x600/zoom_leque_area_conico.png)

Há uma diferença de modelo que convém declarar. Sem antialiasing, a reta de
1 px é o risco de pixels do Bresenham. Com SSAA e com área, a mesma reta é uma
cápsula de largura 1 em torno do segmento contínuo. Por isso as linhas
suavizadas parecem um pouco mais “cheias” e cinzas no miolo: um pixel cujo
centro está na borda da cápsula não fica 100% coberto. As três técnicas
continuam comparáveis, porque as duas com antialiasing usam a mesma região
geométrica.

### 5.2 Custo

Tempos da cena de estresse, mediana de 3 execuções, em milissegundos. A tabela
completa está em `saida/final/tempos_estresse.csv`.

| Resolução | Sem AA | SSAA 4× regular | SSAA 4× RGSS | SSAA 8× RGSS | Área caixa | Área cônico |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 200×150 | 9,6 | 68,5 | 48,8 | 149,5 | 15,0 | 14,0 |
| 400×300 | 32,4 | 352,8 | 363,1 | 1015,3 | 106,6 | 112,3 |
| 800×600 | 262,6 | 1056,8 | 460,8 | 1254,8 | 120,6 | 157,9 |

![Tempo por técnica e resolução](saida/final/grafico_tempos.png)

Em 200×150 e em 400×300 a ordem é a esperada. O Sem AA é o mais barato. A
área custa poucas vezes o Sem AA (cerca de 1,5× em 200×150 e 3,5× em
400×300), porque faz uma avaliação analítica por pixel em vez de percorrer
pixels com Bresenham e, no polígono, ainda calcula distância a todas as
arestas. A SSAA cresce com `s²`: em 400×300 o fator 4 (16 amostras) fica em
torno de 11× o Sem AA, e o fator 8 (64 amostras) em torno de 31×. Não chega a
64× porque a classificação por distância pula o interior e o exterior; só a
borda paga as `N` amostras.

A medição separada da versão ingênua contra a otimizada
(`saida/final/tempos_ingenuo_vs_otimizado.csv`) isola esse efeito. Em 800×600,
SSAA 8× regular, a versão que amostra todo pixel leva 7,82 s e a versão que
só amostra a borda leva 1,16 s (cerca de 6,8× mais rápida). A fração de pixels
de borda nessa cena cai de 15% em 200×150 para 4,6% em 800×600, então o ganho
do atalho aumenta com a resolução. As duas versões produzem a mesma imagem.

A linha de 800×600 do Sem AA (263 ms) não segue a tendência. De 200×150 para
400×300 o Sem AA cresce 3,4×, compatível com 4× mais pixels. De 400×300 para
800×600 o número de pixels também quadruplica, mas o tempo medido octuplica, e
nessa mesma leva a SSAA 2× RGSS (227 ms) aparece mais rápida que o Sem AA.
Essa inversão é carga da máquina no momento da medida, não uma propriedade do
algoritmo. As razões usadas na discussão são as de 200×150 e 400×300. O
gráfico está em escala logarítmica justamente para as três resoluções
caberem; a barra azul de 800×600 deve ser lida com essa ressalva.

### 5.3 Resolução

O mesmo leque em 200×150 mostra degraus grandes; em 800×600 os degraus
encolhem porque cada pixel cobre menos mundo, mas não desaparecem. Sem
antialiasing a borda continua um passo duro de 0 ou 1, só que o passo é
menor. Com SSAA ou com área, a rampa de cinza ocupa aproximadamente a mesma
largura em pixels, então em resolução alta a suavização fica mais discreta e
a imagem mais nítida. É por isso que o antialiasing se percebe mais na
resolução baixa: ali a escadinha é uma fração grande do objeto.

O custo das três técnicas cresce com `W · H`. Dobrar cada lado multiplica o
número de pixels por quatro. A SSAA multiplica de novo por `s²` na borda. A
área não tem esse segundo fator, e por isso é a técnica que melhor equilibra
a suavidade vista no recorte do leque com o tempo da tabela.

## 6. Limitações

- O filtro de área aproxima a borda por um semiplano (ou por uma faixa, no
  traço). Cantos agudos e cruzamentos ficam bons de perto, mas não são a
  integral exata do filtro sobre o polígono.
- Sem antialiasing, a espessura vira um pincel inteiro de pixels, não a
  cápsula contínua usada pelas outras duas técnicas. A comparação visual é
  justa na posição da primitiva e injusta, de propósito, na cobertura
  fracionária, que só existe com antialiasing.
- O disco sem antialiasing usa o raio arredondado e não soma a meia espessura;
  SSAA e área incluem `w/2` no disco preenchido.
- Jitter reduz o padrão repetido da grade, ao preço de um ruído que muda com
  a semente. A semente padrão torna o resultado reproduzível.
- Wu para retas ficou de fora. As duas técnicas exigidas pelo enunciado cobrem
  retas, circunferências e polígonos.

## 7. Atendimento ao enunciado

| Requisito | Onde |
| --- | --- |
| a) Pelo menos três primitivas | Reta (Bresenham), circunferência (ponto médio), polígono |
| b) Preenchimento de polígonos | Scanline com arestas ativas, regra par-ímpar |
| c) Superamostragem | `rasterizador/supersampling.py`, fatores e três padrões |
| d) Segunda técnica | Amostragem por área, filtros caixa e cônico |
| e) A mesma cena com e sem antialiasing | Modo Comparar e o comando `comparar` |
| f) Resolução e parâmetros da SSAA | Chips da interface e argumentos da linha de comando |
| g) Exportar PNG | Botão Exportar PNG e `renderizar --saida` |
| Análise de qualidade, custo e resolução | Seção 5 e `saida/final/` |
| Algoritmos próprios, não de biblioteca | `tests/test_sem_bibliotecas_de_desenho.py` |

## 8. Declaração de uso de IA

Um assistente de código (Cursor, modelo de linguagem) foi usado como apoio na
organização do projeto, na escrita de parte dos testes, na revisão da
implementação e na redação deste documento, do manual e do roteiro da
apresentação. Os algoritmos descritos nas seções 3.1 a 3.5 — Bresenham, ponto
médio, scanline par-ímpar, superamostragem com os três padrões e amostragem
por área com a tabela do filtro cônico — estão implementados no pacote
`rasterizador` deste repositório. Nenhuma biblioteca desenha as primitivas nem
calcula o antialiasing.
