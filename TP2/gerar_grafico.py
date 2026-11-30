"""Gera um grafico de tempo x tecnica x resolucao a partir de um tempos.csv
produzido pelo comando comparar. Script avulso (nao faz parte do app nem do
executavel), usado so na Fase 10 para o relatorio.

Uso: python gerar_grafico.py [tempos.csv] [saida.png]
"""
import csv
import sys

import matplotlib
matplotlib.use("Agg")  # backend sem janela, para salvar arquivo
import matplotlib.pyplot as plt  # noqa: E402

# Tecnicas destacadas no grafico: (rotulo, filtro sobre as linhas do CSV).
SERIES = [
    ("Sem AA", lambda r: r["tecnica"] == "sem_aa"),
    ("SSAA 4x RGSS", lambda r: r["tecnica"] == "ssaa" and r["fator"] == "4"
     and r["padrao"] == "rgss"),
    ("SSAA 8x RGSS", lambda r: r["tecnica"] == "ssaa" and r["fator"] == "8"
     and r["padrao"] == "rgss"),
    ("Área Cônico", lambda r: r["tecnica"] == "area" and r["filtro"] == "conico"),
]


def carregar(caminho):
    with open(caminho, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def gerar(caminho_csv, caminho_png):
    linhas = carregar(caminho_csv)
    resolucoes = []
    for r in linhas:
        if r["resolucao"] not in resolucoes:
            resolucoes.append(r["resolucao"])

    fig, ax = plt.subplots(figsize=(8, 4.5))
    n = len(SERIES)
    largura = 0.8 / n
    x = range(len(resolucoes))
    for i, (rotulo, filtro) in enumerate(SERIES):
        tempos = []
        for res in resolucoes:
            valor = next((float(r["tempo_s"]) for r in linhas
                          if r["resolucao"] == res and filtro(r)), 0.0)
            tempos.append(valor * 1000.0)  # ms
        posicoes = [p + (i - (n - 1) / 2) * largura for p in x]
        ax.bar(posicoes, tempos, largura, label=rotulo)

    ax.set_yscale("log")
    ax.set_ylabel("Tempo de render (ms, escala log)")
    ax.set_xlabel("Resolução")
    ax.set_title("Tempo por técnica e resolução (cena de estresse)")
    ax.set_xticks(list(x))
    ax.set_xticklabels(resolucoes)
    ax.legend()
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    fig.tight_layout()
    fig.savefig(caminho_png, dpi=120)
    print(f"grafico salvo em {caminho_png}")


if __name__ == "__main__":
    csv_entrada = sys.argv[1] if len(sys.argv) > 1 else "saida/final/tempos_estresse.csv"
    png_saida = sys.argv[2] if len(sys.argv) > 2 else "saida/final/grafico_tempos.png"
    gerar(csv_entrada, png_saida)
