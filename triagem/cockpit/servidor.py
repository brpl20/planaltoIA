#!/usr/bin/env python3
"""Servidor local do cockpit com charset correto por arquivo.

O corpus é majoritariamente ISO-8859-1, mas há arquivos UTF-8 (com e sem
BOM). O http.server padrão não declara charset e o navegador assume UTF-8,
o que rende '�' em todo acento. Aqui o charset é detectado por arquivo:
BOM → utf-8; primeiro bloco decodifica como UTF-8 estrito → utf-8;
senão → iso-8859-1.
"""

import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
PORTA = int(sys.argv[1]) if len(sys.argv) > 1 else 8742


def charset_de(fp: Path) -> str:
    try:
        head = fp.open("rb").read(8192)
    except OSError:
        return "iso-8859-1"
    if head.startswith(b"\xef\xbb\xbf"):
        return "utf-8"
    try:
        # descarta possível multibyte cortado no fim do bloco
        head[: len(head) - 3].decode("utf-8")
        # ASCII puro decodifica como ambos; latin-1 real falha acima
        return "utf-8" if any(b > 0x7F for b in head) else "iso-8859-1"
    except UnicodeDecodeError:
        return "iso-8859-1"


class Handler(SimpleHTTPRequestHandler):
    def send_head(self):
        # nunca responder 304: um 304 faria o navegador reutilizar a
        # entrada de cache antiga (inclusive o Content-Type errado)
        del self.headers["If-Modified-Since"]
        del self.headers["If-None-Match"]
        return super().send_head()

    def end_headers(self):
        # sem cache: um 304 manteria o Content-Type antigo do navegador,
        # e o charset por arquivo é justamente o que este servidor corrige
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def guess_type(self, path):
        tipo = super().guess_type(path)
        if str(path).lower().endswith((".htm", ".html")):
            return f"text/html; charset={charset_de(Path(path))}"
        return tipo

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    servidor = ThreadingHTTPServer(
        ("127.0.0.1", PORTA), partial(Handler, directory=str(RAIZ)))
    print(f"PlanaltoIA cockpit → http://localhost:{PORTA}/triagem/cockpit/index.html")
    servidor.serve_forever()
