"""Mede o extrator de texto contra o espelho do STJ (gabarito).

O espelho marca só os dispositivos centrais do acórdão, então ele mede bem o RECALL
(o extrator acha o que o STJ marcou?). O que o extrator acha a mais não é erro por si:
sai uma amostra das extras para conferência manual da PRECISÃO.

Uso: python3 avaliar_extrator.py [gabarito.jsonl.gz] [--amostra N]
"""
import argparse
import collections
import gzip
import json
import random
from pathlib import Path

from extrator import extrair
from stj_refs import parse

RAIZ = Path(__file__).resolve().parents[2]
FORA = {"SUM"}  # súmulas não são extraídas do texto nesta versão


def avaliar(caminho: Path, amostra: int = 40, semente: int = 7) -> dict:
    tot = collections.Counter()
    falta_por_norma, extras = collections.Counter(), []
    for linha in gzip.open(caminho, "rt"):
        d = json.loads(linha)
        gold_d = {(r.chave, x) for r in parse(d["referencias"]) if r.tipo not in FORA for x in r.dispositivos}
        if not gold_d:
            continue
        gold_a = {(k, x.split("_")[0]) for k, x in gold_d}
        cits, sem = extrair((d.get("ementa") or "") + "\n" + (d.get("texto") or ""))
        ext_d = {(c.chave, c.dispositivo) for c in cits}
        ext_a = {(k, x.split("_")[0]) for k, x in ext_d}
        tot["docs"] += 1
        tot["gold_artigos"] += len(gold_a)
        tot["achou_artigos"] += len(gold_a & ext_a)
        tot["gold_disp"] += len(gold_d)
        tot["achou_disp"] += len(gold_d & ext_d)
        tot["extraidos_artigos"] += len(ext_a)
        tot["sem_diploma"] += sem
        tot["citacoes_texto"] += len(cits)
        for k, _ in gold_a - ext_a:
            falta_por_norma[k] += 1
        trechos = {(c.chave, c.dispositivo.split("_")[0]): c.trecho for c in cits}
        extras += [(d["registro"], k, a, trechos[(k, a)]) for k, a in ext_a - gold_a]
    random.seed(semente)
    return {
        "totais": dict(tot),
        "recall_artigo": round(tot["achou_artigos"] / tot["gold_artigos"], 3),
        "recall_dispositivo": round(tot["achou_disp"] / tot["gold_disp"], 3),
        "extras_por_doc": round((tot["extraidos_artigos"] - tot["achou_artigos"]) / tot["docs"], 2),
        "faltas_por_norma": falta_por_norma.most_common(15),
        "amostra_extras": random.sample(extras, min(amostra, len(extras))),
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("gabarito", nargs="?", default=str(RAIZ / "dados/relevancia/stj_gabarito.jsonl.gz"))
    ap.add_argument("--amostra", type=int, default=40)
    a = ap.parse_args()
    r = avaliar(Path(a.gabarito), a.amostra)
    amostra = r.pop("amostra_extras")
    print(json.dumps(r, ensure_ascii=False, indent=1))
    print("\nAMOSTRA DE EXTRAS (conferir à mão):")
    for reg, k, art, trecho in amostra:
        print(f"  {reg} {k:22} {art:10} | {trecho[:120]}")
