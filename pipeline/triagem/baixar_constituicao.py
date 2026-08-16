#!/usr/bin/env python3
"""Baixa a Constituição Federal de 1988 e suas emendas para o corpus.

Cria downloads/constituicao_html/ com:
  - constituicao.htm            CF/1988 versão base (histórico inline, ADCT incluso)
  - constituicaocompilado.htm   CF/1988 versão compilada (só texto vigente)
  - emendas/emcNN.htm           Emendas Constitucionais (sonda até 404 em sequência)
  - emendas/ecrNN.htm           Emendas Constitucionais de Revisão (1994)

Gera downloads/constituicao.json no mesmo formato das demais categorias.
"""

import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "downloads" / "constituicao_html"
BASE = "http://www.planalto.gov.br/ccivil_03/constituicao"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "pt-BR,pt;q=0.9",
}


def get(url: str) -> bytes | None:
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read()
        if b"Ocorreu um erro!" in body and len(body) < 2048:
            return None
        return body
    except Exception:
        return None
    finally:
        time.sleep(0.25)


def salvar(rel: str, body: bytes):
    fp = OUT / rel
    fp.parent.mkdir(parents=True, exist_ok=True)
    fp.write_bytes(body)
    print(f"OK {len(body):>9} {rel}", file=sys.stderr)


def main():
    itens = []

    principais = [
        ("constituicao.htm", f"{BASE}/constituicao.htm",
         "Constituição da República Federativa do Brasil de 1988 (texto base com histórico)"),
        ("constituicaocompilado.htm", f"{BASE}/constituicaocompilado.htm",
         "Constituição da República Federativa do Brasil de 1988 (texto compilado vigente)"),
    ]
    for nome, url, titulo in principais:
        body = get(url)
        if body is None:
            print(f"FALHA {url}", file=sys.stderr)
            continue
        salvar(nome, body)
        itens.append({"numero": "CF/1988", "data": "5.10.1988", "url": url,
                      "titulo": titulo, "arquivo": f"constituicao_html/{nome}"})

    # Emendas Constitucionais: emc01, emc02, ... sonda até 5 404s seguidos
    faltas_seguidas, n = 0, 1
    while faltas_seguidas < 5:
        nome = f"emc{n:02d}.htm"
        body = get(f"{BASE}/Emendas/Emc/{nome}")
        if body is None:
            faltas_seguidas += 1
        else:
            faltas_seguidas = 0
            salvar(f"emendas/{nome}", body)
            itens.append({"numero": f"EC {n}", "data": "",
                          "url": f"{BASE}/Emendas/Emc/{nome}",
                          "titulo": f"Emenda Constitucional nº {n}",
                          "arquivo": f"constituicao_html/emendas/{nome}"})
        n += 1

    # Emendas Constitucionais de Revisão (6, de 1994)
    for n in range(1, 7):
        nome = f"ecr{n}.htm"
        body = get(f"{BASE}/Emendas/ECR/{nome}")
        if body is None:
            print(f"FALHA ECR {n}", file=sys.stderr)
            continue
        salvar(f"emendas/{nome}", body)
        itens.append({"numero": f"ECR {n}", "data": "1994",
                      "url": f"{BASE}/Emendas/ECR/{nome}",
                      "titulo": f"Emenda Constitucional de Revisão nº {n}",
                      "arquivo": f"constituicao_html/emendas/{nome}"})

    manifest = [{"periodo": "1988-presente",
                 "url": f"{BASE}/constituicao.htm", "itens": itens}]
    with open(ROOT / "downloads" / "constituicao.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(f"\n{len(itens)} itens em downloads/constituicao.json")


if __name__ == "__main__":
    main()
