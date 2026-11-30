"""API unica de renderizacao.

Recebe uma Cena no seu espaco de referencia e uma ConfigRender, escala a cena
para a resolucao pedida, despacha para a tecnica escolhida e devolve o
framebuffer com o tempo de rasterizacao (sem I/O).
"""
import time
from dataclasses import dataclass

from .area import FILTROS, renderizar_area
from .framebuffer import Framebuffer
from .sem_aa import renderizar_sem_aa
from .supersampling import FATORES, PADROES, renderizar_ssaa

TECNICAS = ("sem_aa", "ssaa", "area")


@dataclass
class ConfigRender:
    """Parametros de uma renderizacao: resolucao, tecnica e seus ajustes."""
    largura: int = 800
    altura: int = 600
    tecnica: str = "sem_aa"      # "sem_aa" | "ssaa" | "area"
    fator: int = 4               # SSAA
    padrao: str = "regular"      # SSAA: "regular" | "jitter" | "rgss"
    semente: int = 0             # SSAA jitter
    filtro: str = "conico"       # area: "caixa" | "conico"


def _validar(config: ConfigRender) -> None:
    if config.largura <= 0 or config.altura <= 0:
        raise ValueError("largura e altura devem ser positivas")
    if config.tecnica not in TECNICAS:
        raise ValueError(
            f"tecnica invalida: {config.tecnica!r} (use {TECNICAS})")
    if config.tecnica == "ssaa":
        if config.fator not in FATORES:
            raise ValueError(
                f"fator invalido: {config.fator!r} (use {FATORES})")
        if config.padrao not in PADROES:
            raise ValueError(
                f"padrao invalido: {config.padrao!r} (use {PADROES})")
    if config.tecnica == "area" and config.filtro not in FILTROS:
        raise ValueError(
            f"filtro invalido: {config.filtro!r} (use {FILTROS})")


def amostras_por_pixel(config: ConfigRender) -> int:
    """Numero de amostras por pixel da configuracao (1 para sem_aa e area)."""
    if config.tecnica == "ssaa":
        return config.fator * config.fator
    return 1


def renderizar(cena, config: ConfigRender):
    """Renderiza a cena na resolucao da config e retorna (Framebuffer, tempo).

    O tempo em segundos (time.perf_counter) mede apenas a rasterizacao."""
    _validar(config)
    cena_escalada = cena.escalar(config.largura, config.altura)
    fb = Framebuffer(config.largura, config.altura)

    inicio = time.perf_counter()
    if config.tecnica == "sem_aa":
        renderizar_sem_aa(cena_escalada, fb)
    elif config.tecnica == "ssaa":
        renderizar_ssaa(cena_escalada, fb, config.fator, config.padrao,
                        config.semente)
    elif config.tecnica == "area":
        renderizar_area(cena_escalada, fb, config.filtro)
    tempo = time.perf_counter() - inicio

    return fb, tempo
