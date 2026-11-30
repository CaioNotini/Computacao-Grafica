"""Componentes visuais da interface (secao 7 do docs/INTERFACE.md).

O desenho da interface pode usar pygame.draw livremente (a restricao de nao
usar bibliotecas de desenho vale so para a rasterizacao da cena). Cada
componente sabe desenhar-se e reagir a posicao do mouse (hover) e, quando
aplicavel, a cliques (selecao).
"""
import pygame


class Paleta:
    fundo_trabalho = (0xE9, 0xEC, 0xF0)
    superficie = (0xFF, 0xFF, 0xFF)
    divisor = (0xE2, 0xE5, 0xEA)
    controle = (0xF3, 0xF4, 0xF6)
    controle_hover = (0xE8, 0xEA, 0xEE)
    texto = (0x1F, 0x29, 0x37)
    texto_secundario = (0x6B, 0x72, 0x80)
    rotulo_secao = (0x9C, 0xA3, 0xAF)
    destaque = (0x25, 0x63, 0xEB)
    destaque_hover = (0x1D, 0x4E, 0xD8)
    destaque_suave = (0xDB, 0xEA, 0xFE)
    sucesso = (0x16, 0xA3, 0x4A)
    erro = (0xDC, 0x26, 0x26)


def criar_fontes():
    """Fontes da secao 5: Segoe UI com fallback para Arial e padrao."""
    def sys(tam, negrito=False):
        return pygame.font.SysFont("Segoe UI,Arial", tam, bold=negrito)
    return {
        "titulo": sys(20, True),
        "subtitulo": sys(14),
        "rotulo": sys(12, True),
        "controle": sys(15),
        "controle_negrito": sys(15, True),
        "valor": sys(14),
        "status": sys(14),
    }


def render_rotulo_secao(fonte, texto, cor, tracking=2):
    """Rotulo de secao em maiusculas com espacamento extra entre letras."""
    texto = texto.upper()
    imgs = [fonte.render(c, True, cor) for c in texto]
    larg = sum(i.get_width() for i in imgs) + tracking * (len(texto) - 1)
    alt = max((i.get_height() for i in imgs), default=0)
    sup = pygame.Surface((max(larg, 1), max(alt, 1)), pygame.SRCALPHA)
    x = 0
    for i in imgs:
        sup.blit(i, (x, 0))
        x += i.get_width() + tracking
    return sup


class Botao:
    """Botao secundario (secao 7.1)."""

    def __init__(self, rect, texto, habilitado=True):
        self.rect = pygame.Rect(rect)
        self.texto = texto
        self.habilitado = habilitado
        self.pressionado = False

    def desenhar(self, tela, fontes, mouse):
        hover = self.habilitado and self.rect.collidepoint(mouse)
        cor = Paleta.controle_hover if hover else Paleta.controle
        pygame.draw.rect(tela, cor, self.rect, border_radius=8)
        cor_txt = Paleta.texto if self.habilitado else Paleta.rotulo_secao
        img = fontes["controle"].render(self.texto, True, cor_txt)
        dy = 1 if (self.pressionado and self.habilitado) else 0
        tela.blit(img, img.get_rect(center=(self.rect.centerx,
                                            self.rect.centery + dy)))

    def clicou(self, pos):
        return self.habilitado and self.rect.collidepoint(pos)


class BotaoPrincipal:
    """Botao principal (secao 7.2), usado em Exportar PNG."""

    def __init__(self, rect, texto):
        self.rect = pygame.Rect(rect)
        self.texto = texto

    def desenhar(self, tela, fontes, mouse):
        hover = self.rect.collidepoint(mouse)
        cor = Paleta.destaque_hover if hover else Paleta.destaque
        pygame.draw.rect(tela, cor, self.rect, border_radius=8)
        img = fontes["controle_negrito"].render(self.texto, True, (255, 255, 255))
        tela.blit(img, img.get_rect(center=self.rect.center))

    def clicou(self, pos):
        return self.rect.collidepoint(pos)


class SegmentedControl:
    """Seletor segmentado (secao 7.3) com pilula deslizante animada."""

    def __init__(self, rect, opcoes, selecionado=0):
        self.rect = pygame.Rect(rect)
        self.opcoes = opcoes
        self.selecionado = selecionado
        self.pilula_x = None  # posicao animada da pilula

    def _larg_celula(self):
        return self.rect.width / len(self.opcoes)

    def _alvo_x(self):
        return self.rect.x + self.selecionado * self._larg_celula()

    def atualizar(self, dt):
        alvo = self._alvo_x()
        if self.pilula_x is None:
            self.pilula_x = alvo
        else:
            # interpolacao exponencial, ~120 ms para assentar
            passo = min(1.0, dt / 0.12)
            self.pilula_x += (alvo - self.pilula_x) * passo

    def ajustar_pilula(self):
        self.pilula_x = self._alvo_x()

    def desenhar(self, tela, fontes, mouse):
        pygame.draw.rect(tela, Paleta.controle, self.rect, border_radius=10)
        lc = self._larg_celula()
        if self.pilula_x is None:
            self.pilula_x = self._alvo_x()
        pil = pygame.Rect(int(self.pilula_x) + 2, self.rect.y + 2,
                          int(lc) - 4, self.rect.height - 4)
        pygame.draw.rect(tela, Paleta.superficie, pil, border_radius=8)
        pygame.draw.rect(tela, Paleta.divisor, pil, width=1, border_radius=8)
        for i, op in enumerate(self.opcoes):
            cx = self.rect.x + lc * i + lc / 2
            cel = pygame.Rect(self.rect.x + lc * i, self.rect.y, lc,
                              self.rect.height)
            if i == self.selecionado:
                cor, fonte = Paleta.destaque, fontes["controle_negrito"]
            elif cel.collidepoint(mouse):
                cor, fonte = Paleta.texto, fontes["controle"]
            else:
                cor, fonte = Paleta.texto_secundario, fontes["controle"]
            img = fonte.render(op, True, cor)
            tela.blit(img, img.get_rect(center=(cx, self.rect.centery)))

    def clicou(self, pos):
        if self.rect.collidepoint(pos):
            idx = int((pos[0] - self.rect.x) // self._larg_celula())
            self.selecionado = max(0, min(len(self.opcoes) - 1, idx))
            return True
        return False


class GrupoChips:
    """Chips para valores discretos (secao 7.4), dispostos em linha com quebra."""

    def __init__(self, x, y, largura_max, rotulos, fonte, selecionado=0,
                 altura=36, pad=12):
        self.rotulos = rotulos
        self.selecionado = selecionado
        self.altura = altura
        self.fonte = fonte
        self.pad = pad
        self.rects = []
        self._dispor(x, y, largura_max)

    def _dispor(self, x, y, largura_max):
        self.rects = []
        cx, cy = x, y
        for rot in self.rotulos:
            larg = self._larg_chip(rot)
            if cx + larg > x + largura_max and cx > x:
                cx = x
                cy += self.altura + 8
            self.rects.append(pygame.Rect(cx, cy, larg, self.altura))
            cx += larg + 8
        self.base_inferior = cy + self.altura

    def _larg_chip(self, rot):
        return self.fonte.size(rot)[0] + 2 * self.pad

    def desenhar(self, tela, fontes, mouse):
        for i, (rot, rect) in enumerate(zip(self.rotulos, self.rects)):
            selec = (i == self.selecionado)
            hover = rect.collidepoint(mouse)
            if selec:
                pygame.draw.rect(tela, Paleta.destaque_suave, rect, border_radius=8)
                pygame.draw.rect(tela, Paleta.destaque, rect, width=1, border_radius=8)
                cor, fonte = Paleta.destaque, fontes["controle_negrito"]
            else:
                cor_fundo = Paleta.controle_hover if hover else Paleta.controle
                pygame.draw.rect(tela, cor_fundo, rect, border_radius=8)
                cor, fonte = Paleta.texto, fontes["controle"]
            img = fonte.render(rot, True, cor)
            tela.blit(img, img.get_rect(center=rect.center))

    def clicou(self, pos):
        for i, rect in enumerate(self.rects):
            if rect.collidepoint(pos):
                self.selecionado = i
                return True
        return False


class Slider:
    """Slider horizontal (secao 7.5)."""

    def __init__(self, x, y, largura, minimo, maximo, valor, rotulo, sufixo=""):
        self.x = x
        self.y = y  # linha do trilho
        self.largura = largura
        self.minimo = minimo
        self.maximo = maximo
        self.valor = valor
        self.rotulo = rotulo
        self.sufixo = sufixo
        self.arrastando = False

    def _x_alca(self):
        frac = (self.valor - self.minimo) / (self.maximo - self.minimo)
        return self.x + frac * self.largura

    def desenhar(self, tela, fontes, mouse):
        # rotulo a esquerda e valor a direita, acima do trilho
        img_rot = fontes["valor"].render(self.rotulo, True, Paleta.texto)
        tela.blit(img_rot, (self.x, self.y - 24))
        txt_val = f"{self.valor}{self.sufixo}"
        img_val = fontes["valor"].render(txt_val, True, Paleta.texto_secundario)
        tela.blit(img_val, img_val.get_rect(topright=(self.x + self.largura,
                                                      self.y - 24)))
        # trilho
        pygame.draw.rect(tela, Paleta.divisor,
                         pygame.Rect(self.x, self.y - 2, self.largura, 4),
                         border_radius=2)
        xa = self._x_alca()
        pygame.draw.rect(tela, Paleta.destaque,
                         pygame.Rect(self.x, self.y - 2, xa - self.x, 4),
                         border_radius=2)
        # alca
        raio = 9 if (self.arrastando or
                     abs(mouse[0] - xa) < 12 and abs(mouse[1] - self.y) < 12) else 8
        pygame.draw.circle(tela, Paleta.superficie, (int(xa), self.y), raio)
        pygame.draw.circle(tela, Paleta.destaque, (int(xa), self.y), raio, width=2)

    def clicou(self, pos):
        xa = self._x_alca()
        if abs(pos[0] - xa) < 14 and abs(pos[1] - self.y) < 14:
            self.arrastando = True
            return True
        return False

    def arrastar(self, pos):
        if not self.arrastando:
            return
        frac = (pos[0] - self.x) / self.largura
        frac = max(0.0, min(1.0, frac))
        self.valor = round(self.minimo + frac * (self.maximo - self.minimo))


class Checkbox:
    """Checkbox (secao 7.6)."""

    def __init__(self, x, y, texto, marcada=False):
        self.rect_caixa = pygame.Rect(x, y, 18, 18)
        self.texto = texto
        self.marcada = marcada

    def _area_clique(self, fontes):
        larg = 18 + 8 + fontes["controle"].size(self.texto)[0]
        return pygame.Rect(self.rect_caixa.x, self.rect_caixa.y, larg, 18)

    def desenhar(self, tela, fontes, mouse):
        if self.marcada:
            pygame.draw.rect(tela, Paleta.destaque, self.rect_caixa, border_radius=4)
            # check com duas linhas brancas
            x, y = self.rect_caixa.x, self.rect_caixa.y
            pygame.draw.lines(tela, (255, 255, 255), False,
                              [(x + 4, y + 9), (x + 8, y + 13), (x + 14, y + 5)], 2)
        else:
            hover = self._area_clique(fontes).collidepoint(mouse)
            borda = Paleta.texto_secundario if hover else Paleta.divisor
            pygame.draw.rect(tela, Paleta.superficie, self.rect_caixa, border_radius=4)
            pygame.draw.rect(tela, borda, self.rect_caixa, width=1, border_radius=4)
        img = fontes["controle"].render(self.texto, True, Paleta.texto)
        tela.blit(img, (self.rect_caixa.right + 8, self.rect_caixa.centery -
                        img.get_height() // 2))

    def clicou(self, pos, fontes):
        if self._area_clique(fontes).collidepoint(pos):
            self.marcada = not self.marcada
            return True
        return False


class Toast:
    """Aviso flutuante (secao 7.7) com faixa de sucesso ou erro e fade."""

    DURACAO = 2.5
    FADE = 0.3

    def __init__(self, mensagem, tipo="sucesso"):
        self.mensagem = mensagem
        self.tipo = tipo
        self.tempo = 0.0

    def atualizar(self, dt):
        self.tempo += dt

    def expirado(self):
        return self.tempo > self.DURACAO

    def _alfa(self):
        restante = self.DURACAO - self.tempo
        if restante < self.FADE:
            return max(0, int(255 * restante / self.FADE))
        return 255

    def desenhar(self, tela, fontes, ancora_dir, ancora_baixo):
        img = fontes["valor"].render(self.mensagem, True, Paleta.texto)
        larg = img.get_width() + 24 + 16
        alt = 40
        x = ancora_dir - larg
        y = ancora_baixo - alt
        cartao = pygame.Surface((larg, alt), pygame.SRCALPHA)
        cartao.fill((*Paleta.superficie, 255))
        pygame.draw.rect(cartao, Paleta.superficie, cartao.get_rect(),
                         border_radius=8)
        pygame.draw.rect(cartao, Paleta.divisor, cartao.get_rect(), width=1,
                         border_radius=8)
        faixa = Paleta.sucesso if self.tipo == "sucesso" else Paleta.erro
        pygame.draw.rect(cartao, faixa, pygame.Rect(0, 4, 4, alt - 8))
        cartao.blit(img, (16, alt // 2 - img.get_height() // 2))
        cartao.set_alpha(self._alfa())
        tela.blit(cartao, (x, y))
