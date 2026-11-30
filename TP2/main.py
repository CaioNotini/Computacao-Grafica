"""Ponto de entrada do TP2.

Sem argumentos, abre a interface grafica.
Com argumentos, executa a linha de comando: `renderizar` grava um PNG de uma
cena e `comparar` gera imagens comparativas, recortes, paineis e tempos.csv.
"""
import argparse
import os
import shutil
import sys


def preparar_ambiente() -> None:
    """No executavel, trabalha na pasta do .exe e copia cenas/ na primeira vez."""
    if not getattr(sys, "frozen", False):
        return
    os.chdir(os.path.dirname(os.path.abspath(sys.executable)))
    origem = os.path.join(getattr(sys, "_MEIPASS", ""), "cenas")
    if os.path.isdir(origem) and not os.path.isdir("cenas"):
        shutil.copytree(origem, "cenas")


def _par_resolucao(texto: str):
    try:
        larg, alt = texto.lower().split("x")
        return int(larg), int(alt)
    except (ValueError, AttributeError):
        raise argparse.ArgumentTypeError(
            f"resolucao invalida: {texto!r} (use LARGURAxALTURA, ex.: 800x600)")


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="main.py",
        description="Rasterizador 2D com antialiasing (TP2).",
    )
    sub = parser.add_subparsers(dest="comando")

    pr = sub.add_parser("renderizar", help="renderiza uma cena em PNG")
    pr.add_argument("--cena", required=True, help="arquivo JSON da cena")
    pr.add_argument("--largura", type=int, default=800)
    pr.add_argument("--altura", type=int, default=600)
    pr.add_argument("--tecnica", default="sem_aa",
                    choices=("sem_aa", "ssaa", "area"))
    pr.add_argument("--fator", type=int, default=4)
    pr.add_argument("--padrao", default="regular",
                    choices=("regular", "jitter", "rgss"))
    pr.add_argument("--semente", type=int, default=0)
    pr.add_argument("--filtro", default="conico", choices=("caixa", "conico"))
    pr.add_argument("--saida", required=True, help="caminho do PNG de saida")

    pc = sub.add_parser("comparar", help="gera imagens comparativas e tempos")
    pc.add_argument("--cena", required=True, help="arquivo JSON da cena")
    pc.add_argument("--resolucoes", nargs="+", type=_par_resolucao,
                    default=[(200, 150), (400, 300), (800, 600)])
    pc.add_argument("--fatores", nargs="+", type=int, default=[2, 4, 8])
    pc.add_argument("--padroes", nargs="+", default=["regular", "rgss"],
                    choices=("regular", "jitter", "rgss"))
    pc.add_argument("--filtros", nargs="+", default=["caixa", "conico"],
                    choices=("caixa", "conico"))
    pc.add_argument("--saida", default="saida/comparacao",
                    help="diretorio de saida")

    return parser


def _cmd_renderizar(args) -> int:
    from rasterizador.cena import Cena
    from rasterizador.renderizador import ConfigRender, renderizar

    cena = Cena.carregar_json(args.cena)
    config = ConfigRender(
        largura=args.largura, altura=args.altura, tecnica=args.tecnica,
        fator=args.fator, padrao=args.padrao, semente=args.semente,
        filtro=args.filtro,
    )
    fb, tempo = renderizar(cena, config)
    fb.salvar_png(args.saida)
    print(f"PNG salvo em {args.saida} ({args.largura}x{args.altura}, "
          f"{args.tecnica}, render {tempo * 1000:.1f} ms)")
    return 0


def _cmd_comparar(args) -> int:
    from rasterizador.cena import Cena
    from rasterizador.comparacao import comparar

    cena = Cena.carregar_json(args.cena)
    linhas = comparar(cena, args.resolucoes, args.fatores, args.padroes,
                      args.filtros, args.saida)
    print(f"{len(linhas)} renders registrados em {args.saida}/tempos.csv")
    return 0


def main(argv: list[str]) -> int:
    preparar_ambiente()
    parser = construir_parser()
    args = parser.parse_args(argv)

    if args.comando == "renderizar":
        return _cmd_renderizar(args)
    if args.comando == "comparar":
        return _cmd_comparar(args)

    # Sem subcomando, abre a interface grafica.
    from ui.app import main as abrir_ui
    abrir_ui()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
