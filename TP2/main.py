"""Ponto de entrada do TP2.

Sem argumentos, abrira a interface grafica (Fase 8, ainda nao implementada).
Com argumentos, executa a linha de comando (Fase 7, ainda nao implementada).
Por enquanto apenas imprime a ajuda da CLI.
"""
import argparse
import sys


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="main.py",
        description="Rasterizador 2D com antialiasing (TP2).",
    )
    sub = parser.add_subparsers(dest="comando")
    sub.add_parser("renderizar", help="renderiza uma cena em PNG (Fase 7)")
    sub.add_parser("comparar", help="gera imagens comparativas e tempos (Fase 7)")
    return parser


def main(argv: list[str]) -> int:
    parser = construir_parser()
    args = parser.parse_args(argv)

    if args.comando is None:
        # Sem subcomando a UI ainda nao existe, entao mostramos a ajuda.
        parser.print_help()
        return 0

    print(f"Comando '{args.comando}' ainda nao implementado.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
