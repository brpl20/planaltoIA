"""Move as normas de downloads/lacunas_html/ para a pasta da categoria e as acrescenta ao JSON da categoria.

Também acrescenta os registros novos a triagem/inventario.jsonl e triagem/classificacao.jsonl, sem refazer
o resto: o corpus HTML não precisa estar nesta máquina (extrair_ementa.py reescreve o inventário com o que
achar em disco). downloads/lacunas.json fica como registro de origem.
"""

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
DOWNLOADS = RAIZ / "downloads"
TRIAGEM = RAIZ / "triagem"
sys.path.insert(0, str(RAIZ / "pipeline" / "triagem"))


def destino(tipo: str, ano: int) -> tuple[str, str]:
    """(categoria, período no formato do índice do Planalto)."""
    if tipo == "decreto.lei":
        return "decretos_leis", "1937 a 1946" if ano <= 1946 else "1965 a 1988"
    if tipo == "decreto":
        if ano < 1960:
            return "decretos", "Anteriores a 1960"
        if ano < 1970:
            return "decretos", "1969 a 1960"
        if ano < 1980:
            return "decretos", "1979 a 1970"
        return "decretos", str(ano)
    if tipo == "lei":
        if ano < 1960:
            return "leis_ordinarias", "Anteriores a 1960"
        if ano <= 1980:
            return "leis_ordinarias", "1960 a 1980"
        if ano <= 1987:
            return "leis_ordinarias", "1981 a 1987"
        return "leis_ordinarias", str(ano)
    if tipo == "decreto.legislativo":
        return "decretos_legislativos", str(ano)
    raise ValueError(tipo)


def pasta(periodo: str) -> str:
    """Mesma regra de sanitize() do download_all.go."""
    s = periodo.replace(" ", "_").replace("/", "_")
    return "".join(c for c in s if c.isascii() and (c.isalnum() or c in "_-")) or "outros"


def main():
    origem = json.loads((DOWNLOADS / "lacunas.json").read_text())
    indices: dict[str, list] = {}
    movidos = 0
    for grupo in origem:
        for item in grupo["itens"]:
            arq = DOWNLOADS / item["arquivo"]
            cat, periodo = destino(grupo["periodo"], int(item["data"][:4]))
            alvo = DOWNLOADS / f"{cat}_html" / pasta(periodo) / arq.name
            if arq.exists():
                alvo.parent.mkdir(parents=True, exist_ok=True)
                if alvo.exists():
                    print(f"já existe, mantido: {alvo.relative_to(DOWNLOADS)}")
                else:
                    arq.rename(alvo)
                    movidos += 1
            if cat not in indices:
                p = DOWNLOADS / f"{cat}.json"
                indices[cat] = json.loads(p.read_text()) if p.exists() else []
            paginas = {p["periodo"]: p for p in indices[cat]}
            pag = paginas.get(periodo)
            if pag is None:
                pag = {"periodo": periodo, "url": "", "itens": []}
                indices[cat].append(pag)
            if all(i["url"] != item["url"] for i in pag["itens"]):
                a, m, d = item["data"].split("-")
                pag["itens"].append({"numero": f"{int(item['numero']):,}".replace(",", "."),
                                     "data": f"{int(d)}.{int(m)}.{a}", "url": item["url"],
                                     "titulo": item["titulo"], "ementa": "lacuna: fora do índice do Planalto"})
            item["arquivo"] = str(alvo.relative_to(DOWNLOADS))
    for cat, paginas in indices.items():
        (DOWNLOADS / f"{cat}.json").write_text(json.dumps(paginas, ensure_ascii=False, indent=2))
    (DOWNLOADS / "lacunas.json").write_text(json.dumps(origem, ensure_ascii=False, indent=1))
    for d in sorted((DOWNLOADS / "lacunas_html").glob("*"), reverse=True):
        if d.is_dir() and not any(d.iterdir()):
            d.rmdir()
    if (DOWNLOADS / "lacunas_html").exists() and not any((DOWNLOADS / "lacunas_html").iterdir()):
        (DOWNLOADS / "lacunas_html").rmdir()
    novos = acrescentar_triagem([i for g in origem for i in g["itens"]])
    print(json.dumps({"movidos": movidos, "categorias": sorted(indices), "novos_no_inventario": novos}))


def acrescentar_triagem(itens: list[dict]) -> int:
    """Acrescenta ao inventário e à classificação os arquivos que ainda não estão lá."""
    from classificar import classificar
    from extrair_ementa import extrair, indice_json

    inv = TRIAGEM / "inventario.jsonl"
    ja = {json.loads(l)["arquivo"] for l in open(inv, encoding="utf-8")}
    idx = indice_json()
    novos = 0
    with open(inv, "a", encoding="utf-8") as fi, open(TRIAGEM / "classificacao.jsonl", "a", encoding="utf-8") as fc:
        for item in itens:
            rel = item["arquivo"]
            if rel in ja or not (DOWNLOADS / rel).is_file():
                continue
            rec = extrair(DOWNLOADS / rel, rel)
            # arquivo da Câmara tem nome diferente do da URL: o índice não o acha, então o catálogo vem do item
            rec.update(idx.get(rel) or {"numero_json": item["numero"], "data_json": item["data"], "url": item["url"]})
            rec["fonte"] = item.get("fonte", "planalto")
            fi.write(json.dumps(rec, ensure_ascii=False) + "\n")
            nivel, regra = classificar(rec)
            fc.write(json.dumps({"arquivo": rel, "nivel": nivel, "regra": regra}, ensure_ascii=False) + "\n")
            novos += 1
    return novos


if __name__ == "__main__":
    main()
