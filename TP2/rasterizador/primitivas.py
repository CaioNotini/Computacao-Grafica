"""Primitivas geometricas do rasterizador.

As coordenadas sao float, em unidades de pixel da imagem final. Cada primitiva
sabe calcular sua bounding box (ja incluindo metade da espessura mais uma
margem) e serializar para/de dicionario. A escala para outra resolucao e
aplicada por `escalada`, que escala as coordenadas e o raio mas nunca a
espessura do traco.
"""
from dataclasses import dataclass, field


@dataclass
class Reta:
    x1: float
    y1: float
    x2: float
    y2: float
    largura: float = 1.0

    def bbox(self, margem: float = 0.0):
        m = self.largura / 2.0 + margem
        xmin = min(self.x1, self.x2) - m
        ymin = min(self.y1, self.y2) - m
        xmax = max(self.x1, self.x2) + m
        ymax = max(self.y1, self.y2) + m
        return (xmin, ymin, xmax, ymax)

    def escalada(self, s: float, ox: float, oy: float) -> "Reta":
        return Reta(
            self.x1 * s + ox,
            self.y1 * s + oy,
            self.x2 * s + ox,
            self.y2 * s + oy,
            self.largura,
        )

    def para_dict(self) -> dict:
        return {
            "tipo": "reta",
            "x1": self.x1,
            "y1": self.y1,
            "x2": self.x2,
            "y2": self.y2,
            "largura": self.largura,
        }

    @classmethod
    def de_dict(cls, d: dict) -> "Reta":
        return cls(d["x1"], d["y1"], d["x2"], d["y2"], d.get("largura", 1.0))


@dataclass
class Circunferencia:
    cx: float
    cy: float
    raio: float
    largura: float = 1.0
    preenchida: bool = False

    def bbox(self, margem: float = 0.0):
        m = self.raio + self.largura / 2.0 + margem
        return (self.cx - m, self.cy - m, self.cx + m, self.cy + m)

    def escalada(self, s: float, ox: float, oy: float) -> "Circunferencia":
        return Circunferencia(
            self.cx * s + ox,
            self.cy * s + oy,
            self.raio * s,
            self.largura,
            self.preenchida,
        )

    def para_dict(self) -> dict:
        return {
            "tipo": "circunferencia",
            "cx": self.cx,
            "cy": self.cy,
            "raio": self.raio,
            "largura": self.largura,
            "preenchida": self.preenchida,
        }

    @classmethod
    def de_dict(cls, d: dict) -> "Circunferencia":
        return cls(
            d["cx"],
            d["cy"],
            d["raio"],
            d.get("largura", 1.0),
            d.get("preenchida", False),
        )


@dataclass
class Poligono:
    vertices: list = field(default_factory=list)
    largura: float = 1.0
    preenchido: bool = False

    def bbox(self, margem: float = 0.0):
        m = self.largura / 2.0 + margem
        xs = [v[0] for v in self.vertices]
        ys = [v[1] for v in self.vertices]
        return (min(xs) - m, min(ys) - m, max(xs) + m, max(ys) + m)

    def escalada(self, s: float, ox: float, oy: float) -> "Poligono":
        vertices = [(x * s + ox, y * s + oy) for (x, y) in self.vertices]
        return Poligono(vertices, self.largura, self.preenchido)

    def para_dict(self) -> dict:
        return {
            "tipo": "poligono",
            "vertices": [[x, y] for (x, y) in self.vertices],
            "largura": self.largura,
            "preenchido": self.preenchido,
        }

    @classmethod
    def de_dict(cls, d: dict) -> "Poligono":
        vertices = [(v[0], v[1]) for v in d["vertices"]]
        return cls(vertices, d.get("largura", 1.0), d.get("preenchido", False))


def primitiva_de_dict(d: dict):
    """Reconstroi a primitiva a partir do campo 'tipo' do dicionario."""
    tipo = d["tipo"]
    if tipo == "reta":
        return Reta.de_dict(d)
    if tipo == "circunferencia":
        return Circunferencia.de_dict(d)
    if tipo == "poligono":
        return Poligono.de_dict(d)
    raise ValueError(f"tipo de primitiva desconhecido: {tipo!r}")
