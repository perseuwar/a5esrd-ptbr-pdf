"""Confere as referências de página dos PDFs: «(veja Fofoca, página 14)», «Ricochete (capítulo Manobras de Combate,
página 33)», «Encontros Sociais no capítulo Exploração, página 24», «tabela de Itens Peculiares (página 33)».

    python conferir_paginas.py <pasta dos PDFs>

Para cada referência, a página citada do capítulo de destino (o citado, ou o próprio) tem de trazer o nome citado.
Referência ao capítulo inteiro («veja o capítulo Desafios de Exploração, página 4») só confere que a página existe.
Aceita os nomes de arquivo do render («TT14 - Exploração.pdf») e os do Release («tt14-exploracao.pdf»).
Sai com 1 se alguma referência falhar ou não for reconhecida.
"""
import re
import sys
import unicodedata
from pathlib import Path

import pymupdf


def norm(t):
    t = unicodedata.normalize("NFKD", t.replace("­", "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", t).strip()


def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", norm(t)).strip("-")


def texto(pagina):
    # junta a quebra de linha (e a hifenização) do layout em duas colunas; U+2010 é a hifenização automática do Chromium
    t = re.sub(r"(\w)‐\s*(\w)", r"\1\2", pagina.get_text())
    return re.sub(r"\s+", " ", re.sub(r"(\w)-\n(\w)", r"\1\2", t))


REF = re.compile(r"página (\d+)")
CAP = re.compile(r"capítulo ([A-ZÀ-Ú][^,()]*?), $")
ARTIGOS = re.compile(r"^(?:veja |como em |ver |ou |e |um |uma |o |a |os |as )+")


def nome_citado(antes, cap):
    """Nome citado antes de «página N» (o contexto termina logo antes de «página»), ou "" para o capítulo inteiro."""
    if cap:
        pre = antes[:cap.start()]
        if re.search(r"(?:^|[(,] ?)(?:veja |ver )?o $", pre):
            return ""
        m = re.search(r"([^(),.;:]+?) no $", pre) or re.search(r"([^(),.;:]+?) \($", pre)
    else:
        m = re.search(r"\((?:veja |como em |ver )?([^(),;:]+?), $", antes) or re.search(r"([^(),.;:]+?) \($", antes)
    if not m:
        return None
    n = ARTIGOS.sub("", m.group(1).strip(" *_"))
    n = re.sub(r"^(?:.* )?(?:tabela de|tabela|seção) ", "", n)
    return n.strip(" *_") or None


def candidatos(nome):
    """O nome inteiro e, do mais longo ao mais curto, os finais dele que começam com maiúscula («… de combate Ricochete»)
    ou logo depois de um artigo («… para convocar um esqueleto»)."""
    p = nome.split()
    finais = [" ".join(p[i:]) for i in range(1, len(p)) if p[i][:1].isupper() or p[i - 1] in ("um", "uma", "o", "a", "os", "as")]
    return [nome] + finais


def main(pasta):
    caps = {}
    for f in sorted(Path(pasta).glob("*.pdf")):
        m = re.match(r"^[a-z]{2}\d{2}-(.+)$", slug(f.stem))
        if m:
            caps[m.group(1)] = (f.name, pymupdf.open(f))
    if not caps:
        sys.exit(f"nenhum PDF de capítulo em {pasta}")
    falhas = total = 0
    for chave, (arq, doc) in caps.items():
        for i, pag in enumerate(doc, 1):
            t = texto(pag)
            for m in REF.finditer(t):
                total += 1
                n_pag = int(m.group(1))
                antes = t[max(0, m.start() - 160):m.start()]
                cap = CAP.search(antes)
                destino = slug(cap.group(1)) if cap else chave
                trecho = (antes[-70:] + t[m.start():m.end()]).strip()
                onde = f"{arq} p. {i}: «…{trecho}»"
                if destino not in caps:
                    print(f"FALHA {onde}: capítulo «{cap.group(1)}» não encontrado")
                    falhas += 1
                    continue
                arq_d, doc_d = caps[destino]
                if n_pag < 1 or n_pag > doc_d.page_count:
                    print(f"FALHA {onde}: {arq_d} tem {doc_d.page_count} páginas")
                    falhas += 1
                    continue
                nome = nome_citado(antes, cap)
                if nome == "":
                    print(f"ok    {onde}: capítulo inteiro, página existe")
                    continue
                if not nome:
                    print(f"FALHA {onde}: nome citado não reconhecido")
                    falhas += 1
                    continue
                alvo = norm(texto(doc_d[n_pag - 1]))
                certo = next((c for c in candidatos(nome) if norm(c) in alvo), None)
                if certo:
                    print(f"ok    {onde}: «{certo}» na p. {n_pag} de {arq_d}")
                else:
                    achou = [j for j, p in enumerate(doc_d, 1) if norm(nome) in norm(texto(p))]
                    print(f"FALHA {onde}: «{nome}» não está na p. {n_pag} de {arq_d}"
                          f" (aparece em {', '.join(map(str, achou[:6])) or 'nenhuma'})")
                    falhas += 1
    print(f"{total} referências, {falhas} falhas")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
