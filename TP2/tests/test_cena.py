import math

from rasterizador.cena import Cena, cena_demo, cena_estresse
from rasterizador.primitivas import Circunferencia, Poligono, Reta


def test_round_trip_dict_primitivas():
    reta = Reta(1.0, 2.0, 3.0, 4.0, largura=2.0)
    circ = Circunferencia(5.0, 6.0, 7.0, largura=1.5, preenchida=True)
    pol = Poligono([(0.0, 0.0), (1.5, 0.0), (0.0, 1.5)], largura=3.0, preenchido=True)
    assert Reta.de_dict(reta.para_dict()) == reta
    assert Circunferencia.de_dict(circ.para_dict()) == circ
    assert Poligono.de_dict(pol.para_dict()) == pol


def test_round_trip_json_demo(tmp_path):
    cena = cena_demo()
    caminho = tmp_path / "demo.json"
    cena.salvar_json(str(caminho))
    assert Cena.carregar_json(str(caminho)) == cena


def test_round_trip_json_estresse(tmp_path):
    cena = cena_estresse()
    caminho = tmp_path / "estresse.json"
    cena.salvar_json(str(caminho))
    assert Cena.carregar_json(str(caminho)) == cena


def test_bbox_inclui_metade_da_largura_e_margem():
    reta = Reta(10.0, 10.0, 20.0, 10.0, largura=4.0)
    xmin, ymin, xmax, ymax = reta.bbox(margem=1.0)
    # metade da largura (2) + margem (1) = 3 de folga em cada lado
    assert (xmin, ymin, xmax, ymax) == (7.0, 7.0, 23.0, 13.0)


def test_bbox_circunferencia_usa_raio_mais_metade_da_largura():
    circ = Circunferencia(50.0, 50.0, 20.0, largura=4.0)
    assert circ.bbox() == (28.0, 28.0, 72.0, 72.0)


def test_escalar_dobra_coordenadas_sem_mudar_espessura():
    cena = Cena(100, 100, [Reta(10.0, 20.0, 30.0, 40.0, largura=3.0)])
    escalada = cena.escalar(200, 200)
    reta = escalada.primitivas[0]
    # s = min(200/100, 200/100) = 2, proporcao igual -> sem deslocamento
    assert (reta.x1, reta.y1, reta.x2, reta.y2) == (20.0, 40.0, 60.0, 80.0)
    assert reta.largura == 3.0


def test_escalar_centraliza_quando_proporcao_difere():
    cena = Cena(100, 100, [Circunferencia(50.0, 50.0, 10.0)])
    escalada = cena.escalar(200, 100)
    circ = escalada.primitivas[0]
    # s = min(200/100, 100/100) = 1; largura final 200 > 100*1 -> ox = 50
    assert circ.cx == 100.0
    assert circ.cy == 50.0
    assert circ.raio == 10.0


def test_estrela_tem_dez_vertices():
    cena = cena_estresse()
    estrelas = [p for p in cena.primitivas
                if isinstance(p, Poligono) and len(p.vertices) == 10]
    assert len(estrelas) == 1
