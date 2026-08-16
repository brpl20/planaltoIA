#!/usr/bin/env python3
"""Deduplicação do corpus em downloads/.

Gera triagem/duplicatas.jsonl — um registro por grupo de duplicatas, com
arquivo canônico eleito e o mecanismo de detecção:

  - conteudo:           bytes idênticos (SHA-256)
  - url_ancora:         nome com '#' — mesma URL de origem que o arquivo
                        base, a âncora é client-side
  - codigo_redownload:  codigos/*.html é redownload da mesma lei já
                        presente na pasta da categoria (via codigos.json)

Nada é apagado do disco (decisão D-01): o manifesto controla o que o
pipeline usa, não o que existe.

Critério de canônico, na ordem:
  1. nome sem âncora ('#') — artefatos de scraper perdem
  2. fora de codigos/ — redownloads com nome legível perdem para o
     arquivo original da categoria (padrão de URL do Planalto)
  3. extensão .htm sobre .html
  4. caminho lexicograficamente menor (desempate estável)
"""

import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOWNLOADS = ROOT / "downloads"
OUT_DIR = ROOT / "triagem"
OUT_FILE = OUT_DIR / "duplicatas.jsonl"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical_sort_key(rel: str):
    return (
        "#" in rel,                      # âncora perde
        rel.startswith("codigos/"),      # redownload perde
        not rel.endswith(".htm"),        # .htm ganha de .html
        rel,
    )


def find_by_basename(files_rel: list[str], basename: str) -> list[str]:
    hits = [f for f in files_rel if f.rsplit("/", 1)[-1] == basename
            and "#" not in f and not f.startswith("codigos/")]
    return sorted(hits, key=canonical_sort_key)


def main():
    files = sorted(
        p for p in DOWNLOADS.rglob("*")
        if p.is_file() and p.suffix.lower() in (".htm", ".html")
    )
    files_rel = [str(p.relative_to(DOWNLOADS)) for p in files]
    print(f"{len(files)} arquivos HTML em {DOWNLOADS}", file=sys.stderr)

    hashes: dict[str, str] = {}
    by_hash: dict[str, list[str]] = defaultdict(list)
    for i, p in enumerate(files):
        h = sha256_file(p)
        rel = files_rel[i]
        hashes[rel] = h
        by_hash[h].append(rel)
        if (i + 1) % 10000 == 0:
            print(f"  {i + 1} hasheados...", file=sys.stderr)

    registros = []
    ja_cobertos: set[str] = set()

    # Passe 1 — bytes idênticos
    for h, paths in by_hash.items():
        if len(paths) < 2:
            continue
        paths = sorted(paths, key=canonical_sort_key)
        registros.append({
            "mecanismo": "conteudo",
            "canonico": paths[0],
            "duplicatas": paths[1:],
            "conteudo_identico": True,
            "tamanho": (DOWNLOADS / paths[0]).stat().st_size,
        })
        ja_cobertos.update(paths[1:])

    # Passe 2 — mesma URL de origem: arquivos com âncora no nome
    for rel in files_rel:
        if "#" not in rel or rel in ja_cobertos:
            continue
        base_rel = rel.split(".htm#")[0] + ".htm"
        if (DOWNLOADS / base_rel).is_file():
            base = base_rel
        else:
            hits = find_by_basename(files_rel, base_rel.rsplit("/", 1)[-1])
            if not hits:
                continue  # sem base em disco: âncora fica como canônico
            base = hits[0]
        registros.append({
            "mecanismo": "url_ancora",
            "canonico": base,
            "duplicatas": [rel],
            "conteudo_identico": hashes[rel] == hashes[base],
            "tamanho": (DOWNLOADS / base).stat().st_size,
        })
        ja_cobertos.add(rel)

    # Passe 3 — codigos/ são redownloads das mesmas leis (codigos.json)
    slug_por_nome = {
        "Código Civil": "código_civil.html",
        "Código de Processo Civil (antigo)": "código_de_processo_civil_antigo.html",
        "Novo Código de Processo Civil": "novo_código_de_processo_civil.html",
        "Código Penal": "código_penal.html",
        "Código de Processo Penal": "código_de_processo_penal.html",
        "Código Tributário Nacional": "código_tributário_nacional.html",
        "CLT": "clt.html",
        "Código de Defesa do Consumidor": "código_de_defesa_do_consumidor.html",
        "Código de Trânsito Brasileiro": "código_de_trânsito_brasileiro.html",
        "Código Eleitoral": "código_eleitoral.html",
        "Código Florestal": "código_florestal.html",
        "Código de Águas": "código_de_águas.html",
        "Código de Minas": "código_de_minas.html",
        "Código Penal Militar": "código_penal_militar.html",
    }
    with open(DOWNLOADS / "codigos.json", encoding="utf-8") as f:
        codigos = json.load(f)
    for item in codigos:
        slug = slug_por_nome.get(item["nome"])
        if slug is None:
            print(f"AVISO: código sem slug mapeado: {item['nome']}", file=sys.stderr)
            continue
        rel = f"codigos/{slug}"
        if rel in ja_cobertos or not (DOWNLOADS / rel).is_file():
            continue
        basename = item["url"].rsplit("/", 1)[-1]
        hits = find_by_basename(files_rel, basename)
        if not hits:
            print(f"AVISO: {rel} sem contraparte em disco ({basename})", file=sys.stderr)
            continue
        base = hits[0]
        registros.append({
            "mecanismo": "codigo_redownload",
            "canonico": base,
            "duplicatas": [rel],
            "conteudo_identico": hashes[rel] == hashes[base],
            "tamanho": (DOWNLOADS / base).stat().st_size,
        })
        ja_cobertos.add(rel)

    OUT_DIR.mkdir(exist_ok=True)
    registros.sort(key=lambda r: (r["mecanismo"], r["canonico"]))
    with open(OUT_FILE, "w", encoding="utf-8") as out:
        for r in registros:
            out.write(json.dumps(r, ensure_ascii=False) + "\n")

    n_dupes = sum(len(r["duplicatas"]) for r in registros)
    por_mecanismo = defaultdict(int)
    for r in registros:
        por_mecanismo[r["mecanismo"]] += len(r["duplicatas"])
    print(f"grupos: {len(registros)}")
    print(f"arquivos redundantes (não-canônicos): {n_dupes}")
    for m, n in sorted(por_mecanismo.items()):
        print(f"  {m}: {n}")
    ni = [r for r in registros if not r["conteudo_identico"]]
    print(f"grupos com conteúdo divergente (snapshots diferentes): {len(ni)}")
    print(f"manifesto: {OUT_FILE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
