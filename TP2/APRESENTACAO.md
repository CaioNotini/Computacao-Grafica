# Roteiro — demonstração de 5 minutos

Falem os dois nomes no começo. A janela do programa já é 1280×720: gravem a
tela inteira, ou só essa janela, em 1080p se der. No Windows, `Win + Alt + R`
começa e para a gravação da Game Bar; se ela não capturar a janela do Pygame,
usem o OBS em gravação de tela.

Deixem o app aberto **antes** de gravar, já na cena **Estresse**, técnica
**Sem AA**, resolução **400×300**. Assim o primeiro render não come o tempo
do vídeo. Não cliquem em **Exportar comparação** durante a gravação: em
resolução alta ela trava a janela por cerca de um minuto. O PNG do modo único
é instantâneo e basta para mostrar a exportação.

Ensaiem uma vez em silêncio. O texto abaixo cabe em 5 minutos se não houver
pausa longa.

---

### 0:00–0:30 — Objetivo

> “O TP2 é um rasterizador 2D. A gente compõe a cena com retas, círculos e
> polígonos, fundo branco e traço preto, e gera a mesma imagem de três
> jeitos: sem antialiasing, com superamostragem e com amostragem por área.
> Os algoritmos são nossos. O Pygame só abre a janela e grava o PNG.”

Aponte a cena de estresse na tela: leque, círculos, estrela, triângulo fino.

### 0:30–1:30 — Compor a cena

Cliquem em **Limpar**. Espessura em 2 px.

1. **Reta:** dois cliques, um chão.
2. **Círculo**, **Preenchido** marcado: centro e borda, um sol.
3. **Polígono**, **Preenchido** marcado: três cliques num telhado e **Fechar
   polígono**.

Enquanto clicam:

> “Cada clique vira coordenada contínua. A linha azul é só pré-visualização:
> ela não entra na imagem. O polígono preenchido usa scanline par-ímpar.”

Cliquem em **Demo** para voltar a uma cena pronta, e em seguida em
**Estresse**.

### 1:30–3:00 — As três técnicas e a lupa

Continua em **Estresse**, **400×300**.

1. **Sem AA.** Segurem o botão direito no centro do leque.

> “Sem antialiasing o pixel é preto ou branco. A escadinha é o aliasing: a
> reta contínua cai num grid inteiro.”

2. **SSAA**, fator **2×**, padrão **Regular**. Lupa de novo no mesmo ponto.

> “Superamostragem: cada pixel recebe 4 amostras e a cobertura é a média. A
> borda vira cinza.”

3. Subam para **4×** e depois **8×**.

> “O fator é por eixo. 4× são 16 amostras, 8× são 64. A borda fica mais limpa
> e o custo sobe com o quadrado.”

4. Troquem o padrão para **RGSS**, ainda em 4×. Se der tempo, desçam a
   resolução para **200×150** um instante e voltem: a escadinha grande deixa
   o RGSS mais óbvio nas retas quase horizontais.

> “A grade rotacionada, com o mesmo número de amostras, quebra o padrão
> periódico das retas quase horizontais.”

5. **Área**, filtro **Cônico**, lupa no leque. Troquem para **Caixa**.

> “A segunda técnica não amostra. Ela calcula a distância do centro do pixel
> até a borda e aplica um filtro. O cônico espalha mais e fica mais macio; o
> caixa é mais curto e mais nítido. O tempo fica perto do sem antialiasing,
> não perto das 64 amostras.”

### 3:00–4:15 — Comparação e tempos

No canto superior direito, **Comparar**. Esperem os três cartões. A barra
mostra `Renderizando…` se passar de um instante.

Segurem o botão direito sobre um cartão: as três lupas acompanham o mesmo
ponto.

> “Mesma cena, mesma resolução. À esquerda, sem antialiasing. No centro, a
> SSAA com o fator que estava selecionado. À direita, a área. O número em
> azul é o tempo, e ao lado quantas vezes é mais lento que o sem
> antialiasing.”

Mostrem, se estiver aberto num editor, a tabela do relatório ou o gráfico
`saida/final/grafico_tempos.png`. Não precisam ler todos os números. Digam
estes:

> “Em 400×300, o sem antialiasing levou 32 ms, a área cônica 112 ms, e a
> SSAA 8× cerca de 1 segundo, mais de 30 vezes o sem antialiasing. A área
> entrega uma suavização parecida com a SSAA 4× por uma fração do custo. Em
> 800×600 uma medida do sem antialiasing ficou inflada pela máquina; a
> tendência que a gente usa é a das duas resoluções menores. O custo de todas
> cresce com largura vezes altura.”

Se quiserem mostrar a exportação: voltem para **Única**, **Exportar PNG**, e
leiam o aviso verde com o caminho em `saida/`.

### 4:15–5:00 — Conclusão

> “Sem antialiasing é rápido e deixa escadinha, sobretudo em resolução baixa
> e em retas quase horizontais. A superamostragem resolve isso e o preço é
> s ao quadrado; a grade rotacionada aproveita melhor as mesmas amostras. A
> amostragem por área chega numa qualidade próxima com uma avaliação por
> pixel, e o filtro cônico troca um pouco de nitidez por uma borda mais
> suave. Subir a resolução diminui o degrau, mas não substitui o
> antialiasing. O código, o executável, as imagens e o relatório estão na
> entrega.”

Parem a gravação. Confiram se o arquivo tem entre 4:40 e 5:10 e se a lupa
aparece em pelo menos um plano. Se a fala estourar 5:30, cortem a ida até
200×150 e a troca caixa/cônico: o cônico sozinho já mostra a segunda técnica.
