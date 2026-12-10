"""Roda um script Python do repositório da tradução (privado) sem mostrar o traceback no log, que aqui é público.

    python sem_traceback.py <script.py> [argumentos…]

O traceback do Python traz linhas do código-fonte; num erro inesperado, o log mostra só o tipo e a mensagem
(«KeyError: 'spell:x'»), e o detalhe se reproduz no PC, rodando o mesmo script. A saída normal do script
e o código de saída (sys.exit) não mudam.
"""
import runpy
import sys
from pathlib import Path


def so_a_mensagem(tipo, valor, _tb):
    print(f"ERRO {tipo.__name__}: {valor}", file=sys.stderr)
    print("(traceback omitido do log público: rode o mesmo comando no PC para ver o detalhe)", file=sys.stderr)


def main():
    if len(sys.argv) < 2:
        sys.exit("uso: python sem_traceback.py <script.py> [argumentos…]")
    script = Path(sys.argv[1]).resolve()
    sys.argv = [str(script), *sys.argv[2:]]
    sys.path.insert(0, str(script.parent))   # como `python script.py`: imports vizinhos (json_comum…)
    sys.excepthook = so_a_mensagem
    try:
        runpy.run_path(str(script), run_name="__main__")
    except SystemExit:
        raise
    except BaseException as e:   # noqa: BLE001 — qualquer erro sai só com a mensagem
        so_a_mensagem(type(e), e, None)
        sys.exit(1)


if __name__ == "__main__":
    main()
