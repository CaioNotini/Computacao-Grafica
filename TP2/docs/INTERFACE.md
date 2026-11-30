# Especificação Visual da Interface (TP2)

Papel: define a aparência e o layout da interface gráfica do TP2.
Relaciona-se com: [PLANO_TP2.md](../PLANO_TP2.md) (Fase 8)

## 1. Objetivo

A interface deve ser clara, limpa e agradável de assistir em vídeo. O foco visual é sempre a imagem renderizada. Todo o resto (painel, botões, textos) fica em segundo plano, com cores neutras e uma única cor de destaque.

Princípios:

1. **A imagem é a protagonista.** Nada compete com ela em cor ou contraste.
2. **Poucas cores.** Tons de cinza neutros e um azul de destaque.
3. **Espaço em branco generoso.** Elementos alinhados numa grade de 8 px.
4. **Estados visíveis.** Hover, seleção e ação concluída sempre têm resposta visual, porque no vídeo o espectador precisa ver o que foi clicado.
5. **Só aparece o que é útil no momento.** Controles de um modo ficam ocultos nos outros.

## 2. Janela

- Tamanho lógico: **1280 × 720** (16:9, ideal para gravação em 720p ou 1080p).
- Título da janela: `Rasterizador 2D · TP2 Computação Gráfica`.
- Tema claro.

## 3. Layout

```
┌──────────────┬─────────────────────────────────────────────────────────┐
│              │  BARRA SUPERIOR (48 px)                                 │
│              │  [Demo] [Estresse] [Abrir] [Salvar]   [Desfazer] [Limpar]   (Comparar ◐) │
│   PAINEL     ├─────────────────────────────────────────────────────────┤
│  LATERAL     │                                                         │
│  (288 px)    │                                                         │
│              │                ÁREA DE TRABALHO                         │
│  cabeçalho   │                                                         │
│  Desenhar    │          ┌───────────────────────────┐                  │
│  Técnica     │          │                           │                  │
│  Parâmetros  │          │     imagem renderizada    │                  │
│  Resolução   │          │                           │                  │
│              │          └───────────────────────────┘                  │
│              │           400 × 300 · exibida a 2×                      │
│              │                                                         │
│ [Exportar PNG]├─────────────────────────────────────────────────────────┤
│              │  BARRA DE STATUS (32 px)                                │
└──────────────┴─────────────────────────────────────────────────────────┘
```

| Região           | Posição              | Tamanho   |
| ---------------- | -------------------- | --------- |
| Painel lateral   | esquerda             | 288 × 720 |
| Barra superior   | topo da área direita | 992 × 48  |
| Área de trabalho | centro               | 992 × 640 |
| Barra de status  | base da área direita | 992 × 32  |

Uma linha divisória de 1 px separa o painel da área direita, e outra separa as barras da área de trabalho.

## 4. Paleta de cores

| Nome               | Uso                                            | Cor       |
| ------------------ | ---------------------------------------------- | --------- |
| `fundo_trabalho`   | área de trabalho (a "mesa" onde a imagem fica) | `#E9ECF0` |
| `superficie`       | painel lateral, barras superior e de status    | `#FFFFFF` |
| `divisor`          | linhas divisórias e bordas                     | `#E2E5EA` |
| `controle`         | fundo de botões e chips não selecionados       | `#F3F4F6` |
| `controle_hover`   | hover em controles                             | `#E8EAEE` |
| `texto`            | texto principal                                | `#1F2937` |
| `texto_secundario` | valores, legendas, barra de status             | `#6B7280` |
| `rotulo_secao`     | títulos de seção                               | `#9CA3AF` |
| `destaque`         | seleção, botão principal, slider               | `#2563EB` |
| `destaque_hover`   | hover do botão principal                       | `#1D4ED8` |
| `destaque_suave`   | fundo de item selecionado                      | `#DBEAFE` |
| `sucesso`          | aviso de exportação concluída                  | `#16A34A` |
| `erro`             | aviso de erro                                  | `#DC2626` |

Regras:

- Nenhuma outra cor deve ser usada na interface.
- A imagem renderizada continua em branco, preto e cinzas (definido pelo enunciado).
- A pré-visualização de primitivas em construção usa `destaque`.

## 5. Tipografia

- Fonte: `Segoe UI` via `pygame.font.SysFont`, com fallback para `Arial` e depois para a fonte padrão do Pygame.
- Texto sempre com antialiasing ligado.

| Estilo          | Tamanho | Peso                                                | Cor                | Uso                                |
| --------------- | ------- | --------------------------------------------------- | ------------------ | ---------------------------------- |
| Título          | 20      | negrito                                             | `texto`            | nome do app no cabeçalho           |
| Subtítulo       | 14      | normal                                              | `texto_secundario` | linha abaixo do título             |
| Rótulo de seção | 12      | negrito, MAIÚSCULAS, espaçamento extra entre letras | `rotulo_secao`     | DESENHAR, TÉCNICA...               |
| Controle        | 15      | normal                                              | `texto`            | texto de botões e chips            |
| Valor           | 14      | normal                                              | `texto_secundario` | valor de slider, legenda da imagem |
| Status          | 14      | normal                                              | `texto_secundario` | barra de status                    |

Nenhum texto abaixo de 12 px, para continuar legível no vídeo.

## 6. Espaçamento e formas

- Grade base de **8 px**. Todas as margens e distâncias são múltiplos de 8 (ou 4 em ajustes finos).
- Margem interna do painel: 24 px nas laterais.
- Distância entre seções: 24 px. Entre o rótulo da seção e seus controles: 8 px.
- Altura de botões e chips: 36 px. Segmented control: 40 px.
- Cantos arredondados: 8 px em botões e chips, 10 px no segmented control, 12 px nos cards do modo comparação.
- Sem sombras pesadas. A única sombra é a da imagem (seção 9).

`pygame.draw` com `border_radius` pode ser usado livremente na interface. A restrição de não usar bibliotecas de desenho vale só para a renderização da cena.

## 7. Componentes

### 7.1 Botão secundário

- Fundo `controle`, texto `texto`, sem borda.
- Hover: fundo `controle_hover`.
- Pressionado: deslocar o conteúdo 1 px para baixo enquanto o mouse está pressionado.
- Desabilitado: texto `rotulo_secao`, sem hover.

### 7.2 Botão principal

Usado apenas em **Exportar PNG**.

- Fundo `destaque`, texto branco em negrito, largura total do painel.
- Hover: `destaque_hover`.

### 7.3 Segmented control

Usado para trocar de modo de desenho e de técnica.

- Trilho com fundo `controle` e cantos de 10 px.
- Opção selecionada: "pílula" branca com borda `divisor` de 1 px e texto `destaque` em negrito.
- Opções não selecionadas: texto `texto_secundario`. Hover: texto `texto`.
- Ao trocar de opção, a pílula desliza até a nova posição em cerca de 120 ms (interpolação simples). É um detalhe pequeno que fica muito bom no vídeo.

### 7.4 Chips

Usados para escolher valores discretos: fator, padrão, filtro e resolução.

- Não selecionado: fundo `controle`, texto `texto`.
- Selecionado: fundo `destaque_suave`, texto `destaque` em negrito, borda `destaque` de 1 px.
- Dispostos em linha, com 8 px entre eles. Quebram para a linha seguinte se não couberem.

### 7.5 Slider

- Trilho de 4 px de altura, cor `divisor`. O trecho preenchido usa `destaque`.
- Alça circular de 16 px, branca, com borda `destaque` de 2 px. Cresce para 18 px no hover e durante o arraste.
- Rótulo à esquerda e valor atual à direita, na mesma linha acima do trilho (ex.: `Espessura` ... `2 px`).

### 7.6 Checkbox

- Caixa de 18 px com cantos de 4 px e borda `divisor`.
- Marcada: fundo `destaque` com um check branco desenhado com duas linhas.
- O texto ao lado também é clicável.

### 7.7 Aviso flutuante (toast)

- Aparece no canto inferior direito da área de trabalho, 16 px acima da barra de status.
- Cartão branco com cantos de 8 px, borda `divisor` e uma faixa vertical de 4 px à esquerda na cor `sucesso` ou `erro`.
- Texto curto, por exemplo: `PNG salvo em saida/estresse_ssaa_4x_800x600.png`.
- Permanece 2,5 s e some com fade de 300 ms.

## 8. Painel lateral

Do topo para a base:

1. **Cabeçalho**
   - `Rasterizador 2D` (título)
   - `TP2 · Computação Gráfica` (subtítulo)
2. **DESENHAR**
   - Segmented control: `Reta` | `Círculo` | `Polígono`
   - Checkbox `Preenchido` (visível apenas em Círculo e Polígono)
   - Slider `Espessura` de 1 a 5 px
   - Botão `Fechar polígono` (visível apenas no modo Polígono, a partir do 3º vértice)
3. **TÉCNICA**
   - Segmented control: `Sem AA` | `SSAA` | `Área`
4. **PARÂMETROS** (conteúdo muda conforme a técnica)
   - Sem AA: texto `texto_secundario` dizendo "Rasterização direta, sem suavização."
   - SSAA: rótulo `Fator` com chips `2× 3× 4× 6× 8×`, rótulo `Padrão` com chips `Regular Jitter RGSS`, e abaixo o texto `16 amostras por pixel` (atualizado conforme o fator)
   - Área: rótulo `Filtro` com chips `Caixa Cônico`
5. **RESOLUÇÃO**
   - Chips `200×150` `400×300` `800×600` `1600×1200`
6. **Base do painel** (fixa, alinhada a 24 px da borda inferior)
   - Botão principal `Exportar PNG`

As seções devem caber na altura do painel sem rolagem. Se não couberem, reduzir os espaçamentos entre seções de 24 para 16 px antes de qualquer outra mudança.

## 9. Área de trabalho

- Fundo `fundo_trabalho`, sem grade e sem textura.
- A imagem renderizada fica **centralizada**.
- Escala de exibição: o **maior fator inteiro** que faça a imagem caber na área com 48 px de folga em cada lado. Ampliação por vizinho mais próximo, para os pixels aparecerem nítidos. Se nem 1× couber (1600×1200), reduzir por amostragem simples apenas para exibição e informar isso na legenda.
- A imagem tem borda de 1 px `divisor` e uma sombra suave: 3 retângulos deslocados para baixo, com transparência decrescente (ex.: alfa 18, 10 e 5).
- Legenda centralizada 12 px abaixo da imagem, estilo Valor: `400 × 300 · exibida a 2×`.
- Cursor em formato de mira (`pygame.SYSTEM_CURSOR_CROSSHAIR`) sobre a imagem e seta padrão fora dela.

### 9.1 Pré-visualização de construção

Enquanto uma primitiva é desenhada:

- O traço provisório aparece em `destaque` com 2 px.
- Os vértices já clicados aparecem como círculos de 6 px brancos com borda `destaque`.
- No polígono, o primeiro vértice ganha um anel maior quando o mouse está perto dele, indicando que o clique vai fechar o polígono.
- A pré-visualização é só guia de interface. Ela não entra na imagem renderizada nem na exportada.

### 9.2 Lupa

- Ativada segurando o botão direito do mouse sobre a imagem.
- Quadrado de 224 × 224 px, com cantos de 12 px, borda `destaque` de 2 px e a mesma sombra da imagem.
- Mostra a região ao redor do cursor ampliada **8×** a partir da imagem renderizada (não da imagem exibida na tela).
- Linhas finas de grade a cada pixel ampliado, em branco com alfa 40, para destacar os pixels individuais. Este é o recurso que mais evidencia o antialiasing no vídeo.
- Posicionada acima e à direita do cursor. Se for sair da área de trabalho, inverter o lado.

## 10. Barra superior

- Fundo `superficie`, com divisor de 1 px na base.
- Esquerda: botões secundários `Demo`, `Estresse`, `Abrir`, `Salvar`. Um espaço de 16 px e depois `Desfazer` e `Limpar`.
- Direita: segmented control pequeno com `Única` | `Comparar`.

## 11. Modo comparação

- Ativado pelo seletor `Comparar` da barra superior.
- A área de trabalho mostra **três cards** lado a lado, com 24 px entre eles:
  - Cards brancos com cantos de 12 px, borda `divisor` e padding de 16 px.
  - Topo do card: nome da técnica (estilo Controle, negrito) e, abaixo, os parâmetros (estilo Valor). Ex.: `SSAA` / `4× · RGSS`.
  - Centro: imagem renderizada com a mesma regra de escala inteira, usando a mesma escala nos três cards.
  - Base: tempo de render em destaque (ex.: `128 ms`) e, ao lado, quantas vezes é mais lento que o Sem AA (ex.: `· 14× o Sem AA`).
- A lupa funciona nos três cards **ao mesmo tempo**, na mesma posição relativa. Isso permite comparar a mesma borda nas três técnicas num único quadro do vídeo.
- O desenho de primitivas fica desabilitado neste modo, e a seção DESENHAR do painel aparece esmaecida.

## 12. Barra de status

- Fundo `superficie`, com divisor de 1 px no topo. Texto estilo Status, alinhado à esquerda, com 16 px de margem.
- Conteúdo, separado por `·`:
  `SSAA 4× RGSS · 800 × 600 · 12 primitivas · render 128 ms`
- À direita: dica contextual curta, por exemplo `Clique no primeiro vértice para fechar` ou `Segure o botão direito para usar a lupa`.

## 13. Comportamento e desempenho

- Re-renderizar só quando a cena ou a configuração mudarem.
- Enquanto um render demora mais de 150 ms, mostrar o texto `Renderizando…` na barra de status. A interface não precisa ser assíncrona, mas o texto deve ser desenhado antes de iniciar o render.
- Hover, seleção e animações devem rodar a 60 FPS, sem depender do render da imagem.

## 14. Checklist visual

- [ ] Só as cores da seção 4 aparecem na interface.
- [ ] Todos os elementos seguem a grade de 8 px e estão alinhados entre si.
- [ ] Nenhum texto menor que 12 px.
- [ ] Todo controle clicável tem estado de hover.
- [ ] Controles de modos inativos ficam ocultos.
- [ ] A imagem renderizada é o elemento de maior contraste da tela.
- [ ] A lupa evidencia a diferença entre as técnicas no modo comparação.
- [ ] A tela fica limpa e legível numa gravação em 1280 × 720.
