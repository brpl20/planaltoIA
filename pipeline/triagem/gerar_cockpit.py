#!/usr/bin/env python3
"""Gera os dados do cockpit de triagem: triagem/cockpit/dados.js

Junta inventario.jsonl + classificacao.jsonl num array compacto que o
index.html (estático, file://) carrega via <script src>. Formato por
linha (array posicional, para reduzir tamanho):

  [arquivo, categoria, data, numero, ementa, nivel, regra, flags, kb, titulo]

flags é bitmask: 1 revogado · 2 convertida · 4 stub · 8 pagina_erro ·
16 duplicata_nao_canonica · 32 tem_texto_compilado
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TRIAGEM = ROOT / "triagem"
OUT = TRIAGEM / "cockpit"

F_REVOGADO, F_CONVERTIDA, F_STUB, F_ERRO, F_DUP, F_COMPILADO = 1, 2, 4, 8, 16, 32


def main():
    classif = {}
    for l in open(TRIAGEM / "classificacao.jsonl", encoding="utf-8"):
        r = json.loads(l)
        classif[r["arquivo"]] = r

    linhas = []
    for l in open(TRIAGEM / "inventario.jsonl", encoding="utf-8"):
        r = json.loads(l)
        c = classif.get(r["arquivo"], {})
        flags = (
            (F_REVOGADO if r.get("revogado") else 0)
            | (F_CONVERTIDA if r.get("convertida") else 0)
            | (F_STUB if r.get("stub") else 0)
            | (F_ERRO if r.get("pagina_erro") else 0)
            | (F_DUP if c.get("duplicata_de") else 0)
            | (F_COMPILADO if r.get("tem_texto_compilado") else 0)
        )
        ementa = (r.get("ementa") or r.get("ementa_json")
                  or r.get("titulo_json") or "")[:180]
        linhas.append([
            r["arquivo"],
            r.get("categoria", ""),
            r.get("data_publicacao") or r.get("data_json") or "",
            r.get("numero_heading") or r.get("numero_json") or "",
            ementa,
            c.get("nivel", "?"),
            c.get("regra", ""),
            flags,
            round(r.get("tamanho", 0) / 1024),
            r.get("titulo_norma", ""),
        ])

    linhas.sort(key=lambda x: (x[2] or "0000", x[0]))
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "dados.js", "w", encoding="utf-8") as f:
        f.write("window.DADOS=")
        json.dump(linhas, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")
    tam = (OUT / "dados.js").stat().st_size / (1 << 20)
    print(f"{len(linhas)} registros → {OUT / 'dados.js'} ({tam:.1f} MB)")


if __name__ == "__main__":
    main()
