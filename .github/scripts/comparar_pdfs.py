"""Compara os PDFs dos capítulos recém-gerados com os da versão publicada, página por página, pela imagem.

    python comparar_pdfs.py <pasta nova> <pasta publicada>

Aceita os nomes do render («TT14 - Exploração.pdf») e os do Release («tt14-exploracao.pdf»). Uma página mudou se o
texto mudou ou se mais de 0,1% dos pixels da imagem dela (50 dpi, tons de cinza) mudaram: pega mudança de diagramação
e ignora o que separa o render do PC do render do runner (um número de lista 0,8 pt deslocado, ~20 pixels). Os
metadados do PDF (data de criação) não contam.
Imprime os capítulos que mudaram; no Actions grava mudou=true|false em $GITHUB_OUTPUT.
"""
import os
import re
import sys
import unicodedata
from pathlib import Path

import pymupdf


def chave(nome):
    t = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:4]   # ag01, tt14, mm19…


LIMITE = 0.001


def paginas(caminho):
    with pymupdf.open(caminho) as d:
        return [(re.sub(r"\s+", " ", p.get_text()), p.get_pixmap(dpi=50, colorspace=pymupdf.csGRAY).samples) for p in d]


def igual(a, b):
    if a[0] != b[0] or len(a[1]) != len(b[1]):
        return False
    return sum(x != y for x, y in zip(a[1], b[1])) <= LIMITE * len(a[1])


def main(nova, publicada):
    novos = {chave(f.stem): f for f in Path(nova).glob("*.pdf") if re.match(r"^[a-z]{2}\d{2}$", chave(f.stem))}
    velhos = {chave(f.stem): f for f in Path(publicada).glob("*.pdf") if re.match(r"^[a-z]{2}\d{2}$", chave(f.stem))}
    if not novos:
        sys.exit(f"nenhum PDF de capítulo em {nova}")
    mudou = []
    for k in sorted(set(novos) | set(velhos)):
        if k not in novos or k not in velhos:
            mudou.append(f"{k.upper()}: {'novo' if k in novos else 'saiu'}")
            continue
        a, b = paginas(novos[k]), paginas(velhos[k])
        dif = [i + 1 for i in range(max(len(a), len(b))) if i >= len(a) or i >= len(b) or not igual(a[i], b[i])]
        if dif:
            mudou.append(f"{k.upper()}: {len(b)} → {len(a)} páginas, {len(dif)} diferentes (a partir da {dif[0]})")
    print("\n".join(mudou) if mudou else "nenhum capítulo mudou")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"mudou={'true' if mudou else 'false'}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
