# A5E SRD em português (PDFs)

Página de download dos PDFs da tradução não oficial para o português do Brasil do
A5E System Reference Document (Level Up: Advanced 5th Edition), © EN Publishing, CC BY 4.0.

**Baixar:** https://perseuwar.github.io/a5esrd-ptbr-pdf/

Os PDFs ficam nos [Releases](https://github.com/perseuwar/a5esrd-ptbr-pdf/releases), um por versão.
Este repositório guarda só a página e o script que a monta.

## Publicar uma versão

```
python publicar.py v2026.12.02 --previa   # monta com links locais; abra index.html para conferir
python publicar.py v2026.12.02            # cria o Release com os PDFs e publica a página
```

O script lê os PDFs de `../a5esrd-ptbr/saida/pdf-json` (mude com `--origem`), cria o Release
com cada capítulo e um ZIP, gera `index.html` apontando para os anexos dessa versão, faz commit e push.
Depois da prévia, rode a versão sem `--previa` (ou `git checkout index.html`) antes de qualquer commit.

## Pague o quanto quiser

Preencha `config.json` (código Pix copia e cola sem valor, link de pagamento de valor livre, página no
itch.io) e republique só a página, sem criar Release: `python publicar.py <versão atual> --so-pagina`.
Campo vazio não aparece na página. O QR Code Pix é estático, sem valor, e precisa do
pacote `segno` (`pip install segno`). Use chave aleatória ou e-mail, nunca o CPF.

## Licença

O conteúdo dos PDFs é distribuído sob a [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.pt-br),
a mesma do original. Veja [LICENSE.md](LICENSE.md).
