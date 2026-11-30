import os

import pytest

from main import _par_resolucao
from rasterizador.cena import cena_estresse
from rasterizador.comparacao import comparar


def test_par_resolucao_valido_e_invalido():
    assert _par_resolucao("800x600") == (800, 600)
    with pytest.raises(Exception):
        _par_resolucao("abc")


def test_comparar_gera_imagens_e_csv(tmp_path):
    cena = cena_estresse()
    saida = str(tmp_path / "comp")
    linhas = comparar(cena, [(40, 30)], fatores=[2], padroes=["regular"],
                      filtros=["caixa"], saida_dir=saida, repeticoes=1)

    # Variantes: sem_aa + ssaa (1 fator x 1 padrao) + area (1 filtro) = 3.
    assert len(linhas) == 3
    tecnicas = {l["tecnica"] for l in linhas}
    assert tecnicas == {"sem_aa", "ssaa", "area"}

    dir_res = os.path.join(saida, "40x30")
    for nome in ("sem_aa.png", "ssaa_regular_2x.png", "area_caixa.png",
                 "painel.png"):
        assert os.path.exists(os.path.join(dir_res, nome))
    # Ao menos um recorte ampliado de cada regiao da variante sem_aa.
    assert os.path.exists(os.path.join(dir_res, "zoom_leque_sem_aa.png"))
    assert os.path.exists(os.path.join(saida, "tempos.csv"))
