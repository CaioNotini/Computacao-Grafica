# Observacoes dos experimentos (Fase 10)

Papel: registra as observacoes dos experimentos para alimentar o RELATORIO.md.
Imagens finais em `saida/final/`. Grafico em `saida/final/grafico_tempos.png`.
Tempos em `saida/final/tempos_estresse.csv`.

## Imagens versionadas

Para as cenas estresse e demo, nas resolucoes 200x150 e 800x600, foram
selecionadas as variantes Sem AA, SSAA 4x RGSS e Area Conico (imagem cheia),
mais o painel lado a lado. Para a estresse tambem foram versionados os recortes
ampliados 8x do centro do leque de retas nas tres tecnicas.

## Qualidade visual

1. Sem AA deixa escadinhas duras nas retas quase horizontais e quase verticais,
   quebra os circulos pequenos e faz a ponta do triangulo fino aparecer e sumir
   conforme a amostragem cai dentro ou fora do pixel. O recorte do leque mostra
   pixels so pretos ou brancos.
2. SSAA e a amostragem por area suavizam as bordas com tons de cinza. No recorte
   do leque a transicao preto para branco passa a ser gradual.
3. Com o mesmo numero de amostras, o padrao RGSS melhora as retas quase
   horizontais e quase verticais em relacao a grade regular, porque distribui as
   amostras em angulos diferentes.
4. O filtro caixa deixa a borda mais nitida e o filtro conico deixa a borda mais
   suave. Nas sobreposicoes (centro do leque, cantos) o conico espalha um pouco
   mais a cobertura.

## Custo computacional

Medidas na cena de estresse (mediana de 3, em ms):

| Resolucao | Sem AA | SSAA 4x RGSS | SSAA 8x RGSS | Area Conico |
| --------- | ------ | ------------ | ------------ | ----------- |
| 200x150   | 9.6    | 48.8 (5x)    | 149.5 (16x)  | 14.0 (1.5x) |
| 400x300   | 32.4   | 363.1 (11x)  | 1015.3 (31x) | 112.3 (3.5x)|
| 800x600   | 262.6  | 460.8        | 1254.8       | 157.9       |

1. O custo da SSAA cresce com o quadrado do fator. Em 400x300 o fator 4 custa
   cerca de 11x o Sem AA e o fator 8 cerca de 31x, coerente com 16 e 64 amostras
   por pixel.
2. A amostragem por area fica proxima de uma avaliacao por pixel, so um pouco
   acima do Sem AA, e muito mais barata que a SSAA de qualidade parecida.
3. A linha de 800x600 saiu sob carga da maquina e inflou o Sem AA (262 ms), o
   que distorce as razoes dessa linha. A tendencia confiavel aparece em 200x150
   e 400x300. A medicao controlada ingenuo x otimizado esta em
   `tempos_ingenuo_vs_otimizado.csv`.

## Impacto da resolucao

1. Em resolucoes baixas o aliasing e mais visivel e o antialiasing faz mais
   diferenca. O mesmo leque em 200x150 mostra escadinhas bem maiores que em
   800x600.
2. Em resolucoes altas as escadinhas diminuem mas nao desaparecem. As bordas
   continuam duras no Sem AA, so que em pixels menores.
3. O custo cresce com largura vezes altura em todas as tecnicas. Dobrar cada
   lado multiplica o numero de pixels por quatro.
