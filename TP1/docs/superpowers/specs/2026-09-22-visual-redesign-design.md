# Redesign visual da toolbar e do canvas — TP1 CG2D

Data: 2026-09-22

## Contexto e objetivo

O app (`Python + Pygame`, ver `README.md`) tem hoje um canvas preto onde os
algoritmos plotam pixel a pixel, e uma toolbar lateral em coluna única
(lista de modos → paleta de cor/espessura → sub-toolbar contextual → botão
"Limpar Tudo" fixo no rodapé). O trabalho precisa ser gravado em vídeo para
entrega (ver `roteiro-projeto-cg2d.md`), então clareza visual importa tanto
para o usuário quanto para quem assiste a gravação.

Objetivo: deixar o canvas mais fácil de "ler" (fundo branco + grade de
referência) e a toolbar mais fácil de entender (dividida em seções
rotuladas, com ações novas e controles com valor visível) — sem alterar o
comportamento dos algoritmos de rasterização/recorte/preenchimento/
transformação já implementados.

Inspiração: captura de tela anexada pelo usuário de um projeto semelhante de
outro grupo (canvas branco quadriculado + toolbar em seções com caixa e
rótulo). Não é para reproduzir igual — é referência de clareza, adaptada à
estrutura de modos já existente neste projeto (que é diferente: aqui há
Reta DDA e Reta Bresenham como modos separados, não um seletor de
algoritmo; há também Preencher e Transformar, que não existem no exemplo).

## Processo de implementação

Aplicado em fases pequenas, uma de cada vez, cada uma seguida de execução
manual do app (`python main.py`) e de **duas verificações** antes de seguir
para a próxima fase:

1. **Regressão funcional**: tudo que já funcionava antes continua
   funcionando e batendo com o que está documentado no `README.md` — todos
   os itens do roteiro de vídeo (`roteiro-projeto-cg2d.md`) continuam
   demonstráveis do mesmo jeito (nenhum algoritmo, fluxo de clique ou
   comportamento muda, só a apresentação visual).
2. **Harmonia visual e adequação à gravação**: a mudança, isolada, deixa o
   app com aparência consistente (sem sobreposição de elementos, sem
   contraste ruim, sem espaço cortado) e continua claro o suficiente para
   ser narrado/gravado em vídeo — nada "pisca", nada fica ilegível, nada
   corta na borda da janela.

## 1. Canvas: fundo branco + grade de referência

- `COR_FUNDO_CANVAS`: `PRETO` → `BRANCO`.
- Nova função de desenho de grade, chamada **antes** dos objetos em
  `_desenhar_frame`: linhas finas a cada 10px (cinza bem claro, ex.
  `(225,225,225)`) e linhas um pouco mais escuras a cada 50px (ex.
  `(195,195,195)`) para servir de referência de escala/distância.
- A grade é puramente visual — não altera nenhum algoritmo de
  rasterização; cada pixel calculado continua sendo plotado 1:1 como hoje
  (a espessura continua só ampliando visualmente em blocos).
- Novo estado `self.grade_visivel = True` em `App`; quando `False`, o
  canvas fica branco liso (sem linhas).

## 2. Cor padrão dos objetos

- `COR_OBJETO_PADRAO`: `BRANCO` → `PRETO` (contraste no novo fundo).
- `PALETA_CORES` continua com 9 cores, branco incluso (usuário pode
  escolher, mesmo que fique com baixo contraste — não é removido).
- Cores auxiliares existentes (seleção amarela, janela de recorte laranja,
  reta apagada cinza, recorte verde, preenchimento azul-claro) mantidas —
  todas já têm contraste aceitável sobre fundo branco.

## 3. Toolbar em seções

Nova classe `Secao` em `ui.py`: desenha uma caixa (retângulo com borda
arredondada) com um rótulo de cabeçalho, envolvendo um grupo de botões.
Reaproveitada nas 4 áreas fixas da toolbar:

| Seção | Conteúdo | Comportamento |
|---|---|---|
| **Desenho** | Ponto, Reta DDA, Reta Bresenham, Círculo, Polígono | caixa de tamanho fixo, sempre visível |
| **Edição** | Selecionar, Transformar, Preencher | caixa de tamanho fixo, sempre visível |
| **Recorte** | Recortar (+ Cohen-Sutherland / Liang-Barsky quando o modo Recortar está ativo) | caixa cresce só quando o modo Recortar está ativo |
| **Ações** | Limpar cena, Excluir selecionado, Mostrar/Ocultar grade, Remover recorte | caixa de tamanho fixo, ancorada perto do rodapé, sempre visível em qualquer modo |

Entre "Recorte" e "Ações" continua existindo uma área contextual **sem**
caixa fixa (porque o conteúdo muda de altura conforme o modo): paleta de
cor + slider de espessura (modos de desenho e Preencher), botão "Fechar
Polígono", lista de sub-modos de Transformar / sliders / Confirmar-Cancelar,
botões de algoritmo de Preencher. Mesmo comportamento de hoje
(`_botoes_ativos`, `_montar_painel_estilo`), só reorganizado visualmente.

**Dimensões da janela**: `ALTURA_JANELA` cresce de 750 para uma faixa entre
880–950px (valor final ajustado durante os testes manuais de cada fase,
verificando que nada corta/sobrepõe no pior caso — modo Transformar com a
lista completa de 6 sub-modos). `LARGURA_TOOLBAR` pode crescer de 220 para
~230px se necessário para caber os rótulos das seções sem apertar.

## 4. Novas ações na seção "Ações"

- **Excluir selecionado** (novo): remove `self.objeto_selecionado` de
  `self.objetos` e limpa a seleção. Sem seleção ativa, o botão aparece
  "desabilitado" (visual apagado) e o clique não faz nada. Funciona em
  qualquer modo (a seleção só existe de fato enquanto o app está em
  Selecionar/Transformar — comportamento de `_mudar_modo` não muda).
- **Mostrar/Ocultar grade** (novo): alterna `self.grade_visivel`.
- **Remover recorte**: é o atual "Limpar Recorte" (chama
  `self._limpar_recorte()`), migrado da sub-toolbar do modo Recortar para
  esta seção global — passa a funcionar em qualquer modo, não só dentro de
  Recortar.
- **Limpar cena**: é o atual "Limpar Tudo" (chama `self._limpar_tudo()`),
  renomeado.

## 5. Sliders com valor mais visível

`Slider.desenhar` em `ui.py` ganha um "chip" (retângulo pequeno com fundo e
texto em negrito) que acompanha a alça mostrando o valor atual com sufixo
de unidade:

- Espessura → `"Npx"`
- Ângulo (rotação) → `"N°"`
- Fator (escala) → `"Nx"`
- dx / dy (translação) → `"Npx"`

O rótulo textual que já existe acima do slider é mantido; o chip é um
reforço visual adicional, não uma substituição. Nenhum range, passo ou
comportamento de arraste muda.

**Fora de escopo por enquanto** (o usuário revisou e não pediu): paleta de
cores maior, preview de traço (amostra do próximo objeto), marcações/ticks
fixos nos sliders. Podem ser revisitados depois se fizer sentido.

## Arquivos afetados

- `constants.py` — cores de fundo/objeto padrão, cores/espaçamento de
  grade, `ALTURA_JANELA`/`LARGURA_TOOLBAR`.
- `ui.py` — nova classe `Secao`; `Slider.desenhar` com chip de valor.
- `app.py` — `_montar_toolbar`/`_botoes_ativos` reorganizados em seções;
  desenho da grade em `_desenhar_frame`; `self.grade_visivel`;
  `_excluir_selecionado`; migração de "Limpar Recorte" para Ações; ajuste
  dos textos de dica se necessário.
- `README.md` — atualizar a seção "Como usar cada modo" e a tabela, se a
  nomenclatura de botões mudar (ex. "Limpar Tudo" → "Limpar cena").

## Fora de escopo

- Qualquer alteração nos algoritmos de rasterização, preenchimento,
  transformação ou recorte (`rasterization.py`, `fill.py`,
  `transformations.py`, `clipping.py`) — só a apresentação visual muda.
- Entrada por teclado continua não existindo (requisito do PDF).
- 3ª coluna à direita (estilo da imagem de referência) — descartada em
  favor de só aumentar a altura da janela (decisão já tomada com o
  usuário).
