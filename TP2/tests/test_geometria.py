import numpy as np

from rasterizador import geometria


def test_distancia_ponto_segmento_escalar():
    # Ponto acima do meio de um segmento horizontal.
    d = geometria.distancia_ponto_segmento((5.0, 3.0), (0.0, 0.0), (10.0, 0.0))
    assert np.isclose(d, 3.0)


def test_distancia_ponto_segmento_fora_das_pontas():
    # Projeta alem da ponta b: distancia e ate b.
    d = geometria.distancia_ponto_segmento((13.0, 4.0), (0.0, 0.0), (10.0, 0.0))
    assert np.isclose(d, 5.0)


def test_distancia_vetorizada():
    pts = np.array([[5.0, 3.0], [5.0, 0.0]])
    d = geometria.distancia_ponto_segmento(pts, (0.0, 0.0), (10.0, 0.0))
    assert np.allclose(d, [3.0, 0.0])


def test_ponto_em_poligono_quadrado():
    quad = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)]
    assert bool(geometria.ponto_em_poligono((5.0, 5.0), quad))
    assert not bool(geometria.ponto_em_poligono((15.0, 5.0), quad))


def test_regiao_anel_e_disco():
    centro = (0.0, 0.0)
    # Anel de raio 10 largura 2: ponto a distancia 10 esta dentro, a 5 fora.
    assert bool(geometria.regiao_anel((10.0, 0.0), centro, 10.0, 2.0))
    assert not bool(geometria.regiao_anel((5.0, 0.0), centro, 10.0, 2.0))
    # Disco preenchido: ponto a 5 esta dentro.
    assert bool(geometria.regiao_disco((5.0, 0.0), centro, 10.0, 2.0))
