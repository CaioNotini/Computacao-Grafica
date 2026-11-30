# Adendos ao plano do TP2

Papel: registra decisoes e otimizacoes que complementam o [plano.md](../../plano.md).
Cada adendo aponta a fase do plano a que se refere.

## Fase 4 (adendo) - Otimizacao da superamostragem por distancia com sinal

A superamostragem ingenua avalia o teste de pertinencia em todas as N amostras
de todos os pixels da bbox. A maioria dos pixels, porem, esta inteiramente
dentro ou inteiramente fora da regiao da primitiva, e para eles a cobertura e
sempre 1 ou 0.

A otimizacao classifica cada pixel antes de amostrar, usando a distancia com
sinal d entre o centro do pixel e a borda da regiao (as mesmas funcoes de
geometria da Fase 5, negativa dentro e positiva fora):

1. d menor que -sqrt(2)/2 significa que o quadrado inteiro do pixel esta dentro
   da regiao, entao a cobertura e 1 sem amostrar.
2. d maior que sqrt(2)/2 significa que o quadrado inteiro esta fora, entao a
   cobertura e 0 sem amostrar.
3. So os pixels de borda, com modulo de d menor ou igual a sqrt(2)/2, recebem
   as N amostras do padrao escolhido. As faixas de linhas continuam limitando o
   uso de memoria.

O valor sqrt(2)/2 e a metade da diagonal do pixel, ou seja, o raio do menor
circulo que contem o quadrado do pixel. Como todos os padroes de amostragem
geram deslocamentos estritamente dentro de (0, 1), nenhuma amostra sai do
quadrado do pixel e o atalho e exato. O resultado e identico ao da versao
ingenua, o que e verificado por um teste de equivalencia com tolerancia 1e-6.

A versao ingenua e mantida em `renderizar_ssaa_ingenuo` apenas para esse teste
e para a medicao de custo no relatorio.
