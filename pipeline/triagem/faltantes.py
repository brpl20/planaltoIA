#!/usr/bin/env python3
"""Itens mapeados nos JSONs de downloads/ mas ausentes do disco.

Replica a lógica dos downloaders Go (download_all.go / download_leis.go):
  - dedupe por URL dentro da categoria; o primeiro período em que a URL
    aparece define o diretório
  - nome do arquivo = último segmento da URL; ganha ".html" se não
    terminar em .htm/.html
  - URLs fora de planalto.gov.br são ignoradas (não são "faltantes")

Uso:
  python3 pipeline/triagem/faltantes.py            # só lista → triagem/faltantes.jsonl
  python3 pipeline/triagem/faltantes.py --baixar   # lista e baixa os faltantes

Uma resposta 200 contendo a página "Ocorreu um erro!" do Planalto conta
como falha e não é salva em disco.
"""

import json
import re
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOWNLOADS = ROOT / "downloads"
OUT_DIR = ROOT / "triagem"

CATEGORIAS = [
    ("leis_ordinarias.json", "leis_ordinarias_html"),
    ("leis_complementares.json", "leis_complementares_html"),
    ("leis_delegadas.json", "leis_delegadas_html"),
    ("estatutos.json", "estatutos_html"),
    ("decretos.json", "decretos_html"),
    ("decretos_leis.json", "decretos_leis_html"),
    ("decretos_nao_numerados.json", "decretos_nao_numerados_html"),
    ("pecs.json", "pecs_html"),
    ("medidas_provisorias.json", "medidas_provisorias_html"),
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "pt-BR,pt;q=0.9",
}


def sanitize(s: str) -> str:
    s = s.replace(" ", "_").replace("/", "_")
    out = "".join(r for r in s if r.isascii() and (r.isalnum() or r in "_-"))
    return out or "outros"


def url_to_filename(url: str) -> str:
    parts = url.split("/")
    name = parts[-1] or (parts[-2] if len(parts) > 1 else "")
    if not (name.endswith(".htm") or name.endswith(".html")):
        name += ".html"
    return name


def mapear():
    """Retorna (faltantes, ignoradas): itens sem arquivo em disco e URLs não-planalto."""
    faltantes, ignoradas = [], []
    for json_file, out_dir in CATEGORIAS:
        with open(DOWNLOADS / json_file, encoding="utf-8") as f:
            paginas = json.load(f)
        seen: set[str] = set()
        for p in paginas:
            dir_rel = f"{out_dir}/{sanitize(p['periodo'])}"
            for item in p.get("itens") or []:
                url = item.get("url", "")
                if not url or url in seen:
                    continue
                if "planalto.gov.br" not in url.lower():
                    ignoradas.append({"categoria": out_dir, "url": url,
                                      "titulo": item.get("titulo", "")})
                    continue
                seen.add(url)
                rel = f"{dir_rel}/{url_to_filename(url)}"
                fp = DOWNLOADS / rel
                if not fp.is_file() or fp.stat().st_size == 0:
                    faltantes.append({
                        "categoria": out_dir,
                        "arquivo": rel,
                        "url": url,
                        "numero": item.get("numero", ""),
                        "data": item.get("data", ""),
                        "titulo": item.get("titulo", "")[:200],
                    })
    return faltantes, ignoradas


# página de erro é ISO-8859-1: "conteúdo não" = b"conte\xfado n\xe3o"
ERRO_PLANALTO = re.compile(rb"Ocorreu um erro!|conte\xfado n\xe3o foi encontrado")


def baixar(faltantes):
    ok, erros = 0, []
    for i, item in enumerate(faltantes):
        url = item["url"]
        # âncora é client-side: baixar sem o fragmento
        url_req = url.split("#")[0]
        try:
            req = urllib.request.Request(url_req, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=30) as resp:
                body = resp.read()
            if ERRO_PLANALTO.search(body) and len(body) < 2048:
                raise RuntimeError("página de erro do Planalto (200)")
            fp = DOWNLOADS / item["arquivo"]
            fp.parent.mkdir(parents=True, exist_ok=True)
            fp.write_bytes(body)
            ok += 1
        except Exception as e:
            erros.append({**item, "erro": str(e)})
        print(f"\r  [{i + 1}/{len(faltantes)}] ok={ok} erros={len(erros)}",
              end="", file=sys.stderr, flush=True)
        time.sleep(0.2)
    print(file=sys.stderr)
    return ok, erros


def main():
    faltantes, ignoradas = mapear()
    OUT_DIR.mkdir(exist_ok=True)
    with open(OUT_DIR / "faltantes.jsonl", "w", encoding="utf-8") as f:
        for item in faltantes:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
    with open(OUT_DIR / "urls_fora_planalto.jsonl", "w", encoding="utf-8") as f:
        for item in ignoradas:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

    por_cat = {}
    for item in faltantes:
        por_cat[item["categoria"]] = por_cat.get(item["categoria"], 0) + 1
    print(f"faltantes: {len(faltantes)}")
    for c, n in sorted(por_cat.items()):
        print(f"  {c}: {n}")
    print(f"URLs fora do planalto (nunca baixáveis pelo pipeline): {len(ignoradas)}")

    if "--baixar" in sys.argv and faltantes:
        ok, erros = baixar(faltantes)
        with open(OUT_DIR / "faltantes_erros.jsonl", "w", encoding="utf-8") as f:
            for e in erros:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")
        print(f"baixados: {ok} | falhas persistentes: {len(erros)} "
              f"(triagem/faltantes_erros.jsonl)")


if __name__ == "__main__":
    main()
