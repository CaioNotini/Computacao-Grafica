import numpy as np
import pytest

from rasterizador.cena import cena_demo, cena_estresse
from rasterizador.renderizador import ConfigRender, amostras_por_pixel, renderizar


def _configs_das_quatro_tecnicas():
    return [
        ConfigRender(400, 300, tecnica="sem_aa"),
        ConfigRender(400, 300, tecnica="ssaa", fator=4, padrao="regular"),
        ConfigRender(400, 300, tecnica="ssaa", fator=4, padrao="rgss"),
        ConfigRender(400, 300, tecnica="area", filtro="caixa"),
        ConfigRender(400, 300, tecnica="area", filtro="conico"),
    ]


@pytest.mark.parametrize("cena_fn", [cena_demo, cena_estresse])
def test_tecnicas_renderizam_sem_erro_e_cobertura_valida(cena_fn):
    cena = cena_fn()
    for config in _configs_das_quatro_tecnicas():
        fb, tempo = renderizar(cena, config)
        assert fb.largura == 400 and fb.altura == 300
        assert tempo >= 0.0
        assert np.all(fb.cobertura >= 0.0) and np.all(fb.cobertura <= 1.0)


def test_configuracao_invalida_lanca_value_error():
    cena = cena_demo()
    for config in (
        ConfigRender(0, 300),
        ConfigRender(400, 300, tecnica="inexistente"),
        ConfigRender(400, 300, tecnica="ssaa", fator=5),
        ConfigRender(400, 300, tecnica="ssaa", padrao="xxx"),
        ConfigRender(400, 300, tecnica="area", filtro="xxx"),
    ):
        with pytest.raises(ValueError):
            renderizar(cena, config)


def test_amostras_por_pixel():
    assert amostras_por_pixel(ConfigRender(tecnica="sem_aa")) == 1
    assert amostras_por_pixel(ConfigRender(tecnica="area")) == 1
    assert amostras_por_pixel(ConfigRender(tecnica="ssaa", fator=4)) == 16
