"""Amostra aleatória do DJEN (comunicaapi.pje.jus.br) para medir que normas os TJs citam.

Desenho: para cada tribunal, DIAS dias úteis sorteados entre 2022 e hoje; em cada dia, a página 1 e,
se ela veio cheia, mais uma página sorteada entre 2 e PAGINA_MAX (100 comunicações cada). O tipo do documento no DJEN não é padronizado entre tribunais, então
a decisão é classificada pelo próprio texto; ficam só sentenças e acórdãos (monocráticas e despachos
saem). Uma consulta a cada PAUSA segundos. Reexecutável: página já lida é pulada.

Uso: python3 djen_amostra.py [--tribunais TJSP,TJPR] [--dias 6] [--pagina-max 30] [--semente 2026]
Grava em dados/relevancia/relevancia_djen.sqlite (mesmo esquema; junta-se ao principal depois).
"""
import argparse
import datetime as dt
import gzip
import html
import json
import random
import re
import sys
import time
import urllib.error
import urllib.request

from carregar_stj import DADOS, abrir
from carregar_texto import carregar

API = ("https://comunicaapi.pje.jus.br/api/v1/comunicacao?siglaTribunal={t}"
       "&dataDisponibilizacaoInicio={d}&dataDisponibilizacaoFim={d}&itensPorPagina=100&pagina={p}")
TJS = ("TJAC TJAL TJAM TJAP TJBA TJCE TJDFT TJES TJGO TJMA TJMG TJMS TJMT TJPA TJPB TJPE TJPI TJPR "
       "TJRJ TJRN TJRO TJRR TJRS TJSC TJSE TJSP TJTO").split()


def limpa(t: str) -> str:
    return re.sub(r"[ \t]+", " ", html.unescape(re.sub(r"<br\s*/?>|</p>", "\n", re.sub(r"<(?!br|/p)[^>]+>", " ", t or ""))))


def tipo_decisao(texto: str) -> str:
    u = texto[:3000].upper()
    if re.search(r"\bAC[ÓO]RD[ÃA]O\b|\bEMENTA\b", u):
        return "acordao"
    if re.search(r"JULGO\s+(?:IM)?PROCEDENTE|HOMOLOGO|EXTINGO\s+O\s+PROCESSO|\bSENTEN[ÇC]A\b", u):
        return "sentenca"
    if re.search(r"\bDECIS[ÃA]O\b|\bDEFIRO\b|\bINDEFIRO\b", u):
        return "monocratica"
    return "outro"


def dias_uteis(n: int, rng: random.Random, de=dt.date(2022, 1, 3), ate=None) -> list[str]:
    ate = ate or dt.date.today() - dt.timedelta(days=7)
    out = set()
    while len(out) < n:
        d = de + dt.timedelta(days=rng.randrange((ate - de).days))
        if d.weekday() < 5:
            out.add(d.isoformat())
    return sorted(out)


CACHE = DADOS / "textos" / "djen"


def buscar(t, d, p, tentativas=4):
    """Página do DJEN, com cache em disco (a página bruta fica guardada para reextrair depois)."""
    arq = CACHE / f"{t}_{d}_p{p}.json.gz"
    if arq.exists():
        return json.loads(gzip.decompress(arq.read_bytes()))
    for i in range(tentativas):
        try:
            req = urllib.request.Request(API.format(t=t, d=d, p=p), headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=180) as r:
                itens = json.load(r).get("items") or []
            CACHE.mkdir(parents=True, exist_ok=True)
            arq.write_bytes(gzip.compress(json.dumps(itens).encode()))
            return itens
        except urllib.error.HTTPError as e:
            espera = int(e.headers.get("Retry-After") or 60) if e.code == 429 else 30
        except Exception:
            espera = 30
        time.sleep(espera * (i + 1))
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tribunais", default=",".join(TJS))
    ap.add_argument("--dias", type=int, default=6)
    ap.add_argument("--pagina-max", type=int, default=30)
    ap.add_argument("--pausa", type=float, default=6)
    ap.add_argument("--semente", type=int, default=2026)
    a = ap.parse_args()
    db = abrir(DADOS / "relevancia_djen.sqlite")
    db.execute("""create table if not exists amostra_djen (tribunal TEXT, dia TEXT, pagina INTEGER, itens INTEGER,
                  mantidos INTEGER, tipos TEXT, primary key (tribunal, dia, pagina))""")
    rng = random.Random(a.semente)
    for t in a.tribunais.split(","):
        for d in dias_uteis(a.dias, rng):
            # página 1 sempre; uma página sorteada a mais só se a 1 veio cheia (dia com mais de 100)
            sorteada = rng.randrange(2, a.pagina_max + 1)
            for p in (1, sorteada):
                if p > 1 and (db.execute("select itens from amostra_djen where tribunal=? and dia=? and pagina=1",
                                         (t, d)).fetchone() or [0])[0] < 100:
                    break
                if db.execute("select 1 from amostra_djen where tribunal=? and dia=? and pagina=?", (t, d, p)).fetchone():
                    continue
                em_cache = (CACHE / f"{t}_{d}_p{p}.json.gz").exists()
                itens = buscar(t, d, p)
                if itens is None:
                    print(f"{t} {d} p{p}: falhou", file=sys.stderr, flush=True)
                    continue
                tipos, docs = {}, []
                for x in itens:
                    texto = limpa(x.get("texto"))
                    k = tipo_decisao(texto)
                    tipos[k] = tipos.get(k, 0) + 1
                    if k in ("sentenca", "acordao"):
                        docs.append((k, {"id": x["id"], "processo": x.get("numero_processo"), "classe": x.get("nomeClasse"),
                                         "orgao": x.get("nomeOrgao"), "data_publicacao": x.get("data_disponibilizacao"),
                                         "texto": texto}))
                for k in ("sentenca", "acordao"):
                    carregar((json.dumps(doc) for kk, doc in docs if kk == k), db, "djen", t, k)
                db.execute("insert or replace into amostra_djen values (?,?,?,?,?,?)",
                           (t, d, p, len(itens), len(docs), json.dumps(tipos)))
                db.commit()
                print(f"{t} {d} p{p}: {len(itens)} itens, {len(docs)} decisões {tipos}", flush=True)
                if not em_cache:
                    time.sleep(a.pausa)


if __name__ == "__main__":
    main()
