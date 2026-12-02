"""Monta e publica a página de download dos PDFs do A5E SRD em português.

Uso:
    python publicar.py v2026.12.02            # monta, cria o Release no GitHub e publica a página
    python publicar.py v2026.12.02 --previa   # só monta, com links locais, para conferir no navegador

Os PDFs vêm de ../a5esrd-ptbr/saida/pdf-json (mude com --origem). Eles vão como anexos
de um Release do GitHub, e não para o git, para o repositório não crescer a cada versão.
A página (index.html) aponta para os anexos do Release da mesma versão.

A seção «Pague o quanto quiser» só aparece quando config.json tiver ao menos um meio
de pagamento preenchido. O QR Code Pix precisa do pacote segno (pip install segno).
"""
import argparse
import html
import json
import re
import shutil
import subprocess
import sys
import unicodedata
import zipfile
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
DIST = RAIZ / "dist"
REPO = "perseuwar/a5esrd-ptbr-pdf"

LIVROS = {
    "AG": ("Regras e personagens", "Adventurer’s Guide, capítulos 1 a 12"),
    "TT": ("Ferramentas do Narrador", "Trials & Treasures, capítulos 13 a 18"),
    "MM": ("Criaturas", "Monstrous Menagerie, capítulos 19 a 21"),
}


def ascii_(texto):
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()


def slug(texto):
    return re.sub(r"[^a-z0-9]+", "-", ascii_(texto).lower()).strip("-")


def tamanho(n):
    return f"{n / 1024:.0f} KB" if n < 1024 * 1024 else f"{n / 1024 / 1024:.1f} MB".replace(".", ",")


def paginas(caminho):
    try:
        import pypdf
        return len(pypdf.PdfReader(str(caminho)).pages)
    except ImportError:
        return None


# ---------- Pix (BR Code estático, sem valor) ----------

def _emv(campo, valor):
    return f"{campo}{len(valor):02d}{valor}"


def crc16(texto):
    crc = 0xFFFF
    for b in texto.encode("ascii"):
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else crc << 1
            crc &= 0xFFFF
    return f"{crc:04X}"


def pix_copia_e_cola(chave, nome, cidade):
    conta = _emv("00", "br.gov.bcb.pix") + _emv("01", chave)
    corpo = (_emv("00", "01") + _emv("26", conta) + _emv("52", "0000") + _emv("53", "986")
             + _emv("58", "BR") + _emv("59", ascii_(nome)[:25]) + _emv("60", ascii_(cidade)[:15])
             + _emv("62", _emv("05", "***")) + "6304")
    return corpo + crc16(corpo)


# ---------- montagem ----------

def coletar(origem):
    capitulos = []
    for pdf in sorted(origem.glob("*.pdf")):
        m = re.match(r"([A-Z]{2})(\d{2}) - (.+)\.pdf$", pdf.name)
        if not m:
            print(f"ignorado (nome fora do padrão): {pdf.name}")
            continue
        livro, num, titulo = m.group(1), int(m.group(2)), m.group(3)
        arquivo = f"{livro.lower()}{num:02d}-{slug(titulo)}.pdf"
        capitulos.append({"livro": livro, "numero": num, "titulo": titulo, "arquivo": arquivo,
                          "origem": pdf, "bytes": pdf.stat().st_size, "paginas": paginas(pdf)})
    capitulos.sort(key=lambda c: c["numero"])
    if not capitulos:
        sys.exit(f"nenhum PDF encontrado em {origem}")
    return capitulos


def montar_dist(capitulos, versao):
    shutil.rmtree(DIST, ignore_errors=True)
    DIST.mkdir()
    for c in capitulos:
        shutil.copy2(c["origem"], DIST / c["arquivo"])
    nome_zip = f"a5esrd-ptbr-{versao}.zip"
    with zipfile.ZipFile(DIST / nome_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for c in capitulos:
            z.write(DIST / c["arquivo"], c["arquivo"])
    return nome_zip


def secao_pagamento(cfg):
    pix = cfg.get("pix") or {}
    blocos = []
    codigo = (pix.get("copia_e_cola") or "").strip()
    if codigo and crc16(codigo[:-4]) != codigo[-4:].upper():
        sys.exit("config.json: o CRC do pix.copia_e_cola não confere; copie o código de novo do app do banco")
    if not codigo and pix.get("chave"):
        codigo = pix_copia_e_cola(pix["chave"], pix.get("nome", ""), pix.get("cidade", ""))
    if codigo:
        import segno
        segno.make(codigo, error="m").save(str(RAIZ / "pix.svg"), scale=5, border=2, dark="#000", light="#fff")
        blocos.append(f"""
      <div class="pix">
        <img src="pix.svg?v={crc16(codigo)}" width="200" height="200" alt="QR Code Pix, sem valor definido">
        <div>
          <h3>Pix</h3>
          <p>Leia o QR Code no app do seu banco e digite o valor que quiser. Ou use o Pix copia e cola:</p>
          <textarea id="pix" readonly rows="5">{html.escape(codigo)}</textarea>
          <button type="button" id="copiar">Copiar código Pix</button>
        </div>
      </div>""")
    links = []
    if cfg.get("link_pagamento"):
        links.append(f'<a class="botao" href="{html.escape(cfg["link_pagamento"])}" rel="noopener">'
                     f'{html.escape(cfg.get("rotulo_link_pagamento") or "Pagar com cartão ou Pix")}</a>')
    if cfg.get("itch"):
        links.append(f'<a class="botao secundario" href="{html.escape(cfg["itch"])}" rel="noopener">'
                     'itch.io (exterior, cartão ou PayPal)</a>')
    if links:
        blocos.append(f'<p class="botoes">{" ".join(links)}</p>')
    if not blocos:
        (RAIZ / "pix.svg").unlink(missing_ok=True)
        return ""
    return f"""
    <section class="apoio" aria-labelledby="apoio">
      <h2 id="apoio">Pague o quanto quiser</h2>
      <p>Os PDFs são livres. Se a tradução foi útil, você pode contribuir com qualquer valor, inclusive nenhum.</p>
      {"".join(blocos)}
    </section>"""


def gerar_pagina(capitulos, versao, nome_zip, base, cfg, zip_bytes=None):
    grupos = []
    for livro, (nome, sub) in LIVROS.items():
        itens = [c for c in capitulos if c["livro"] == livro]
        if not itens:
            continue
        linhas = "".join(
            f'<li><a href="{base}{c["arquivo"]}" download><span class="n">{c["numero"]}</span>'
            f'<span class="t">{html.escape(c["titulo"])}</span>'
            f'<span class="m">{(str(c["paginas"]) + " p. · ") if c["paginas"] else ""}{tamanho(c["bytes"])}</span></a></li>'
            for c in itens)
        grupos.append(f'<section><h2>{nome}</h2><p class="sub">{html.escape(sub)}</p><ol>{linhas}</ol></section>')
    total = sum(c["bytes"] for c in capitulos)
    if zip_bytes is None:
        zip_bytes = (DIST / nome_zip).stat().st_size
    modelo = (RAIZ / "modelo.html").read_text(encoding="utf-8")
    trocas = {
        "{{versao}}": html.escape(versao),
        "{{data}}": date.today().strftime("%d/%m/%Y"),
        "{{zip}}": f"{base}{nome_zip}",
        "{{zip_tamanho}}": tamanho(zip_bytes),
        "{{qtd}}": str(len(capitulos)),
        "{{total}}": tamanho(total),
        "{{capitulos}}": "\n".join(grupos),
        "{{pagamento}}": secao_pagamento(cfg),
        "{{repo}}": REPO,
    }
    for k, v in trocas.items():
        modelo = modelo.replace(k, v)
    (RAIZ / "index.html").write_text(modelo, encoding="utf-8")
    (RAIZ / "capitulos.json").write_text(json.dumps(
        {"versao": versao, "data": date.today().isoformat(), "zip": nome_zip, "zip_bytes": zip_bytes,
         "capitulos": [{k: c[k] for k in ("numero", "livro", "titulo", "arquivo", "paginas", "bytes")} for c in capitulos]},
        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def rodar(*cmd):
    print("$", " ".join(cmd))
    subprocess.run(cmd, cwd=RAIZ, check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("versao", help="tag da versão, ex.: v2026.12.02")
    ap.add_argument("--origem", default=str(RAIZ.parent / "a5esrd-ptbr" / "saida" / "pdf-json"))
    ap.add_argument("--previa", action="store_true", help="só monta, com links locais; não publica")
    ap.add_argument("--so-pagina", action="store_true",
                    help="regera e publica só a página (ex.: mudou config.json), apontando para o Release já existente")
    a = ap.parse_args()
    if not re.fullmatch(r"v[\w.\-]+", a.versao):
        sys.exit("versão deve começar com v, ex.: v2026.12.02")

    cfg = json.loads((RAIZ / "config.json").read_text(encoding="utf-8"))

    if a.so_pagina:
        atual = json.loads((RAIZ / "capitulos.json").read_text(encoding="utf-8"))
        if atual["versao"] != a.versao:
            sys.exit(f"a página publicada é da versão {atual['versao']}; use essa versão com --so-pagina")
        assets = json.loads(subprocess.run(["gh", "release", "view", a.versao, "-R", REPO, "--json", "assets"],
                                           cwd=RAIZ, capture_output=True, text=True, check=True).stdout)["assets"]
        nome_zip = f"a5esrd-ptbr-{a.versao}.zip"
        zip_bytes = next(x["size"] for x in assets if x["name"] == nome_zip)
        gerar_pagina(atual["capitulos"], a.versao, nome_zip,
                     f"https://github.com/{REPO}/releases/download/{a.versao}/", cfg, zip_bytes)
        rodar("git", "add", "-A")
        rodar("git", "commit", "-m", f"Página da versão {a.versao}: config.json atualizado")
        rodar("git", "push")
        print("publicado: https://perseuwar.github.io/a5esrd-ptbr-pdf/")
        return
    capitulos = coletar(Path(a.origem))
    nome_zip = montar_dist(capitulos, a.versao)

    if a.previa:
        gerar_pagina(capitulos, a.versao, nome_zip, "dist/", cfg)
        print(f"prévia pronta: {RAIZ / 'index.html'} (não faça commit desta versão da página)")
        return

    if subprocess.run(["gh", "release", "view", a.versao, "-R", REPO], cwd=RAIZ,
                      capture_output=True).returncode == 0:
        sys.exit(f"o Release {a.versao} já existe; use outra versão")
    notas = "PDFs da tradução para o português do Brasil do A5E System Reference Document " \
            "(CC BY 4.0, © EN Publishing). Tradução não oficial.\n\n" + \
            "\n".join(f"- {c['numero']}. {c['titulo']}" for c in capitulos)
    rodar("gh", "release", "create", a.versao, "-R", REPO, "--title", f"A5E SRD em português, {a.versao}",
          "--notes", notas, *[str(p) for p in sorted(DIST.iterdir())])
    gerar_pagina(capitulos, a.versao, nome_zip, f"https://github.com/{REPO}/releases/download/{a.versao}/", cfg)
    rodar("git", "add", "-A")
    rodar("git", "commit", "-m", f"Página da versão {a.versao}")
    rodar("git", "push")
    print(f"publicado: https://perseuwar.github.io/a5esrd-ptbr-pdf/")


if __name__ == "__main__":
    main()
