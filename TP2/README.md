# TP2 — Rasterizador 2D com antialiasing

Trabalho prático de Computação Gráfica (PUC Minas). A aplicação monta uma cena
com retas, circunferências e polígonos e rasteriza a mesma imagem **sem
antialiasing**, com **superamostragem (SSAA)** e com **amostragem por área**
(filtros caixa e cônico). Fundo branco, traço preto, bordas suavizadas em
tons de cinza.

Os algoritmos de rasterização e de antialiasing estão implementados no pacote
`rasterizador`. Pygame e NumPy entram só na interface, no armazenamento do
framebuffer e na gravação do PNG.

## Requisitos

- Windows com Python 3.10 ou superior (para rodar a partir do código).
- O executável `dist/TP2_Rasterizador.exe` não precisa de Python.

## Instalação e execução

Na pasta `TP2`:

```text
pip install -r requirements.txt
python main.py
```

Sem argumentos, abre a janela de 1280×720. Com argumentos, usa a linha de
comando (seção abaixo).

Para gerar o executável de novo:

```text
pyinstaller --onefile --windowed --name TP2_Rasterizador --add-data "cenas;cenas" main.py
```

O arquivo fica em `dist/TP2_Rasterizador.exe`. Na primeira abertura ele cria
a pasta `cenas/` ao lado do `.exe`, se ela ainda não existir. PNG exportado e
comparações vão para `saida/`, também ao lado do executável.

## Interface

A janela tem um painel à esquerda, a imagem no centro, uma barra no topo e
uma barra de status embaixo. A imagem renderizada é sempre a produzida pelo
rasterizador. A pré-visualização azul, enquanto uma primitiva está sendo
desenhada, é só um guia: ela não entra no PNG.

### Montar uma cena

1. Em **Desenhar**, escolha `Reta`, `Círculo` ou `Polígono`.
2. **Reta:** dois cliques (início e fim).
3. **Círculo:** clique no centro e clique num ponto da borda. Marque
   **Preenchido** antes do segundo clique para obter um disco.
4. **Polígono:** um clique por vértice. Feche clicando perto do primeiro
   vértice ou no botão **Fechar polígono** (aparece a partir do terceiro
   vértice). **Preenchido** vale para o polígono que está sendo fechado.
5. **Espessura** (1 a 5 px) vale para a próxima primitiva.
6. **Desfazer** remove a primitiva em construção ou, se não houver, a última
   já adicionada. **Limpar** esvazia a cena.
7. **Demo** carrega a casa com sol. **Estresse** carrega a cena feita para
   mostrar aliasing (leque de retas, círculos concêntricos, triângulo fino,
   estrela e polígono com vértices não inteiros).

As coordenadas do clique são contínuas: não são arredondadas para o pixel.

### Técnica, parâmetros e resolução

Em **Técnica**:

| Opção | O que faz | Parâmetros |
| --- | --- | --- |
| Sem AA | Bresenham, ponto médio e scanline. Pixel preto ou branco. | nenhum |
| SSAA | Superamostragem. A cobertura é a fração de amostras dentro da primitiva. | Fator `2× 3× 4× 6× 8×` e padrão `Regular`, `Jitter` ou `RGSS` |
| Área | Cobertura analítica pela distância com sinal até a borda. | Filtro `Caixa` ou `Cônico` |

O texto abaixo dos chips da SSAA mostra quantas amostras cada pixel recebe
(`fator²`: 4, 9, 16, 36 ou 64).

Em **Resolução**: `200×150`, `400×300`, `800×600` ou `1600×1200`. A cena é
escalada de modo uniforme para caber na resolução nova. A espessura do traço
continua em pixels da imagem final, para o aliasing mudar de verdade quando
a resolução muda. Se a imagem não cabe na área de trabalho (caso de
1600×1200), ela é reduzida só na tela; o PNG exportado sai na resolução
configurada. A legenda abaixo da imagem informa o fator de exibição.

A barra de status mostra técnica, parâmetros, resolução, número de primitivas
e o tempo do último render. A imagem só é recalculada quando a cena ou a
configuração mudam.

### Lupa

Segure o botão direito do mouse sobre a imagem. Aparece um recorte ampliado
8×, com uma grade por pixel, para ver a escadinha ou o tom de cinza da borda.
Solte o botão para fechar.

### Comparação

No canto superior direito, troque `Única` por `Comparar`. A mesma cena é
mostrada em três cartões: **Sem AA**, **SSAA** (com o fator e o padrão
escolhidos no painel) e **Área** (com o filtro escolhido). Embaixo de cada
cartão está o tempo de render e quantas vezes ele é mais lento que o Sem AA.
A lupa funciona nos três cartões ao mesmo tempo, na mesma posição relativa.
Nesse modo o desenho fica desabilitado.

### Exportar

- Em `Única`, **Exportar PNG** grava a imagem na resolução configurada em
  `saida/`. O nome junta a cena, a técnica, os parâmetros e a resolução, por
  exemplo `saida/estresse_ssaa_4x_rgss_800x600.png`.
- Em `Comparar`, o botão passa a **Exportar comparação** e gera, na resolução
  atual, as variantes Sem AA, SSAA (fatores 2, 4 e 8; padrões regular e RGSS)
  e Área (caixa e cônico), com recortes ampliados, um painel e um `tempos.csv`.
  Em 800×600 isso pode levar cerca de um minuto; a barra de status mostra
  `Renderizando…`. Para a apresentação, exporte o PNG no modo único.

### Abrir e salvar

**Salvar** grava a cena atual em `cenas/cena_ui.json`. **Abrir** lê esse mesmo
arquivo. Cenas prontas também estão em `cenas/demo.json` e `cenas/estresse.json`
e podem ser usadas pela linha de comando.

## Linha de comando

Renderizar uma cena:

```text
python main.py renderizar --cena cenas/estresse.json --largura 800 --altura 600 --tecnica ssaa --fator 4 --padrao rgss --saida saida/estresse_ssaa4.png
```

`--tecnica` aceita `sem_aa`, `ssaa` ou `area`. Para SSAA: `--fator` (1, 2, 3,
4, 6 ou 8), `--padrao` (`regular`, `jitter` ou `rgss`) e `--semente` (só no
jitter). Para área: `--filtro` (`caixa` ou `conico`).

Gerar a comparação (imagens, zooms, painel e mediana de 3 tempos):

```text
python main.py comparar --cena cenas/estresse.json --resolucoes 200x150 400x300 800x600 --fatores 2 4 8 --padroes regular rgss --filtros caixa conico --saida saida/comparacao
```

Ajuda: `python main.py --help`.

O gráfico de tempos do relatório foi gerado com:

```text
python gerar_grafico.py saida/final/tempos_estresse.csv saida/final/grafico_tempos.png
```

## Formato JSON da cena

Coordenadas em pixels do espaço de referência (`largura_ref` × `altura_ref`).
Origem no canto superior esquerdo, x para a direita, y para baixo.

```json
{
  "largura_ref": 400,
  "altura_ref": 300,
  "primitivas": [
    {
      "tipo": "reta",
      "x1": 20, "y1": 250, "x2": 380, "y2": 250,
      "largura": 2.0
    },
    {
      "tipo": "circunferencia",
      "cx": 160, "cy": 190, "raio": 18,
      "largura": 2.0, "preenchida": false
    },
    {
      "tipo": "poligono",
      "vertices": [[110, 150], [290, 150], [200, 80]],
      "largura": 2.0, "preenchido": true
    }
  ]
}
```

O polígono fecha sozinho (a última aresta liga o último vértice ao primeiro).
Com `"preenchido": true`, o miolo é pintado pela regra par-ímpar e o contorno
também é desenhado.

## Estrutura de pastas

```text
TP2/
├── main.py                 ponto de entrada (janela ou linha de comando)
├── requirements.txt
├── README.md               este manual
├── RELATORIO.md            documento técnico
├── APRESENTACAO.md         roteiro da demonstração de 5 minutos
├── gerar_grafico.py        gráfico de tempos a partir do CSV
├── rasterizador/           algoritmos (sem biblioteca de desenho)
├── ui/                     interface Pygame
├── cenas/                  demo.json, estresse.json
├── tests/                  pytest
├── saida/final/            imagens e tempos usados no relatório
└── dist/TP2_Rasterizador.exe
```

## Testes

```text
python -m pytest
```

A suíte cobre o framebuffer, a geometria, as três técnicas, a cena, a
comparação, a interface e a ausência de bibliotecas de desenho dentro de
`rasterizador/`.
