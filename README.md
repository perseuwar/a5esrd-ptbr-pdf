# A5E SRD em português (PDFs)

Página de download dos PDFs da tradução não oficial para o português do Brasil do
A5E System Reference Document (Level Up: Advanced 5th Edition), © EN Publishing, CC BY 4.0.

**Baixar:** https://perseuwar.github.io/a5esrd-ptbr-pdf/

Os PDFs ficam nos [Releases](https://github.com/perseuwar/a5esrd-ptbr-pdf/releases), um por versão.
Este repositório guarda só a página publicada (`index.html`, `capitulos.json`, `pix.svg`), gerada
por script a partir do repositório da tradução. Não edite esses arquivos à mão.

## Publicação automática

`.github/workflows/publicar-pdfs.yml`, a cada 3 horas (ou à mão, em *Actions → Publicar PDFs*):

1. **conferir**: compara o `main` do repositório da tradução com o commit anotado no Release mais recente
   (comentário escondido nas notas: `<!-- a5esrd-ptbr: <commit> -->`). Igual, termina.
2. **gerar**, num runner **Windows**: `tools/json_render.py pdf --todos` do commit novo, depois
   `.github/scripts/conferir_paginas.py` (cada «Fofoca, página 14» ou «capítulo Monstros, página 145» tem de cair
   na página que traz o nome citado) e `.github/scripts/comparar_pdfs.py` (imagem de cada página contra o Release
   atual). Tem de ser Windows: o Chromium no Linux, mesmo com Arial, quebra linhas de outro jeito e muda páginas
   (TT17 e TT18 perderam uma página no teste de 09/12/2026); no runner Windows o texto de todas as páginas saiu
   igual ao do PC.
3. **publicar**, se algum capítulo mudou: `tools/publicar_pdf.py` do próprio commit, com versão `vAAAA.MM.DD`
   (`.1`, `.2`… se já houver uma no dia, horário de Brasília) e as fichas copiadas do Release anterior (elas não
   estão no git da tradução). Cria o Release, atualiza a página, faz commit e push e anota o commit nas notas.
   Se nenhum capítulo mudou (mudança só em ferramentas, por exemplo), só anota o commit no Release atual.

Referência de página errada, erro no render ou na publicação: a execução falha sem publicar (o GitHub avisa por
e-mail) e o commit fica anotado como falho (`<!-- a5esrd-ptbr-falhou: … -->`); as execuções agendadas esperam um
commit novo, e a execução à mão tenta de novo. *Forçar* gera mesmo com o commit já publicado.

Publicar à mão (`python tools/publicar_pdf.py <versão>` no repositório da tradução) continua valendo; o Release
feito assim não tem a anotação, e a próxima execução agendada gera, compara e só anota, sem versão nova, se os
PDFs forem os mesmos. A diferença entre o render do PC e o do runner é mínima (um número de lista 0,8 pt
deslocado em duas páginas do AG05), mas conta como mudança.

Configuração (*Settings → Secrets and variables → Actions*): segredo `DADOS_DEPLOY_KEY`, chave SSH privada cuja
pública está em *Deploy keys* do repositório da tradução, só leitura. Versões fixas no workflow: Playwright
1.65.2 e PyMuPDF 2.1 no render (as mesmas do PC), pypdf 7.2.0 e segno 1.6.6 na publicação.

## Licença

O conteúdo dos PDFs é distribuído sob a [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.pt-br),
a mesma do original. Veja [LICENSE.md](LICENSE.md).
