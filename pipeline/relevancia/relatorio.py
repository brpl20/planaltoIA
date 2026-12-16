"""Relevância por norma e por artigo, ligada ao inventário do Planalto (triagem/).

Junta o banco principal (STJ) e o da amostra do DJEN pela chave da norma e grava:
  triagem/relevancia_normas.jsonl    uma linha por norma citada (contagens por fonte, URN, arquivo)
  triagem/relevancia_artigos.jsonl   uma linha por artigo citado
  triagem/relevancia_inventario.jsonl  uma linha por arquivo do inventário: citado? quanto? faixa
Contagem = processos distintos (embargos/agravos do mesmo processo contam uma vez).
"""
import collections
import json
import re
import sqlite3
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
DADOS, TRIAGEM = RAIZ / "dados" / "relevancia", RAIZ / "triagem"
PASTA_TIPO = {"leis_ordinarias": "LEI", "decretos_leis": "DEL", "leis_complementares": "LCP",
              "medidas_provisorias": "MPR", "decretos": "DEC", "leis_delegadas": "LDL", "codigos": None,
              "estatutos": None, "decretos_nao_numerados": None,
              "decretos_legislativos": "DLG"}
HEADING_TIPO = {"LEI": "LEI", "DECRETO-LEI": "DEL", "LEI COMPLEMENTAR": "LCP", "MEDIDA PROVISÓRIA": "MPR",
                "DECRETO": "DEC", "LEI DELEGADA": "LDL", "EMENDA CONSTITUCIONAL": "EMC",
                "DECRETO LEGISLATIVO": "DLG"}


URN_TIPO = {"lei": "LEI", "decreto": "DEC", "decreto.lei": "DEL", "lei.complementar": "LCP",
            "medida.provisoria": "MPR", "emenda.constitucional": "EMC", "decreto.legislativo": "DLG",
            "lei.delegada": "LDL"}


def grupo(fonte: str, tribunal: str) -> str:
    if fonte == "stj_espelho":
        return "stj_espelho"
    if fonte == "stj_integra":
        return "stj_texto"
    t = tribunal or ""
    return "tj" if t.startswith("TJ") else "trf" if t.startswith("TRF") else "trab" if t.startswith(("TRT", "TST")) else "outro"


GRUPOS = ("stj_espelho", "stj_texto", "tj", "trf", "trab")


def conectar(banco: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{banco}?mode=ro", uri=True, timeout=300)


class Canon:
    """Unifica chaves da mesma norma: pela URN (DEL 20910 1932 do STJ = DEC 20910 1932) e, sem URN,
    pelo número quando só uma norma resolvida o tem (ano trocado no texto: 'Lei 11.343/2016')."""

    def __init__(self, bancos):
        self.urn, self.info = {}, {}
        for b in bancos:
            for chave, urn, sigla, nome in conectar(b).execute("select chave_stj, urn, sigla, nome from norma"):
                if urn:
                    self.urn[chave] = urn
                if sigla or nome:
                    self.info.setdefault(chave, {"sigla": sigla, "nome": nome})
        self.por_num = collections.defaultdict(set)
        for chave, urn in self.urn.items():
            p = chave.split()
            self.por_num[(p[1], p[2])].add(urn)

    def __call__(self, chave: str) -> str:
        if chave in self.urn:
            return self.urn[chave]
        p = chave.split()
        if len(p) >= 4 and p[1] in ("LEI", "LCP", "EMC") and p[3].isdigit() and int(p[3]) > 1946:
            urns = self.por_num.get((p[1], p[2]), set())
            if len(urns) == 1:
                return next(iter(urns))
        return chave


def contar(banco: Path, canon: Canon, normas, artigos, nomes):
    db = conectar(banco)
    q = """select n.chave_stj, d.fonte, d.tribunal, c.artigo, d.processo
           from citacao c join norma n on n.id=c.norma_id join documento d on d.id=c.documento_id"""
    for chave_orig, fonte, trib, artigo, proc in db.execute(q):
        chave = canon(chave_orig)
        g = grupo(fonte, trib)
        normas[chave][g].add(proc or "?")
        if artigo:
            artigos[(chave, artigo)][g].add(proc or "?")
        n = nomes.setdefault(chave, {"chaves_stj": set()})
        n["chaves_stj"].add(chave_orig)
        for k, v in canon.info.get(chave_orig, {}).items():
            if v and not n.get(k):
                n[k] = v


def chave_inventario(d: dict) -> str | None:
    """Arquivo do Planalto -> chave_stj ('FED LEI 13105 2015'), pela pasta + catálogo (numero_json/data_json)."""
    cat = d.get("categoria", "")
    if cat == "constituicao" and not d["arquivo"].rsplit("/", 1)[1].lower().startswith("emc"):
        return "FED CFB * 1988" if "constituicao.htm" in d["arquivo"] else None
    nome = d["arquivo"].rsplit("/", 1)[1]
    if cat == "constituicao" and nome.lower().startswith("emc"):
        tipo = "EMC"
    elif cat in ("decretos_nao_numerados", "pecs"):
        return None  # sem número: não casa com citação por número
    else:
        tipo = PASTA_TIPO.get(cat) or HEADING_TIPO.get(d.get("tipo_heading") or "")
    m = re.match(r"(?i)(?:del|lcp|ldl|mpv|emc|dlg-?|l|d)?0*(\d+(?:\.\d{3})*)", nome)  # L10.826.htm
    num_arq = m.group(1).replace(".", "") if m else ""
    num_cab = re.sub(r"\D", "", (d.get("numero_heading") or "").split("-")[0]).lstrip("0")
    num = num_arq or num_cab
    # ano do cabeçalho só vale se o cabeçalho é desta norma (às vezes ele cita outra)
    ano = ((d.get("data_publicacao") or "")[:4] if num_cab == num else "") or (d.get("data_json") or "")[:4] \
        or (d.get("pasta") if re.fullmatch(r"\d{4}", d.get("pasta") or "") else "")
    if not (tipo and num and ano.isdigit()):
        return None
    return f"FED {tipo} {int(num)} {ano}"


def main():
    normas = collections.defaultdict(lambda: collections.defaultdict(set))
    artigos = collections.defaultdict(lambda: collections.defaultdict(set))
    nomes: dict = {}
    bancos = [DADOS / b for b in ("relevancia.sqlite", "relevancia_djen.sqlite") if (DADOS / b).exists()]
    canon = Canon(bancos)
    for b in bancos:
        contar(b, canon, normas, artigos, nomes)
    for v in nomes.values():
        v["chaves_stj"] = sorted(v["chaves_stj"])

    def linha(cont):
        c = {g: len(cont.get(g, ())) for g in GRUPOS}
        c["stj"] = len(cont.get("stj_espelho", set()) | cont.get("stj_texto", set()))
        c["total"] = len(set().union(*cont.values())) if cont else 0
        return c

    saida_n = sorted(({"chave": k, "urn": k if k.startswith("urn:") else None, **nomes.get(k, {}), **linha(v)}
                     for k, v in normas.items()), key=lambda x: -x["total"])
    tot = sum(x["total"] for x in saida_n)
    acc = 0
    for i, x in enumerate(saida_n, 1):
        acc += x["total"]
        x["rank"], x["cobertura_acumulada"] = i, round(acc / tot, 4)
    with open(TRIAGEM / "relevancia_normas.jsonl", "w") as f:
        f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in saida_n)
    saida_a = sorted(({"chave": k, "artigo": a, "sigla": nomes.get(k, {}).get("sigla"), **linha(v)}
                      for (k, a), v in artigos.items()), key=lambda x: -x["total"])
    with open(TRIAGEM / "relevancia_artigos.jsonl", "w") as f:
        f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in saida_a)

    # liga ao inventário: só os arquivos canônicos (duplicatas apontam para o canônico)
    por_chave = {x["chave"]: x for x in saida_n}
    por_num = collections.defaultdict(list)  # (tipo, numero) -> [(ano, registro)]
    for x in saida_n:
        for k in x.get("chaves_stj", []):
            p = k.split()
            if len(p) >= 4 and p[3].isdigit():
                por_num[(p[1], p[2])].append((int(p[3]), x))
        # também pela URN: o STJ às vezes erra o tipo (DEL 5943/2006 é o Decreto 5.943) e a URN corrige
        m = re.match(r"urn:lex:br:federal:([a-z.]+):(\d{4})[^;]*;(\d+)$", x["chave"])
        if m and m.group(1) in URN_TIPO:
            por_num[(URN_TIPO[m.group(1)], m.group(3))].append((int(m.group(2)), x))
    cls = {json.loads(l)["arquivo"]: json.loads(l) for l in open(TRIAGEM / "classificacao.jsonl")}
    inv_saida, faixas = [], collections.Counter()
    for l in open(TRIAGEM / "inventario.jsonl"):
        d = json.loads(l)
        c = cls.get(d["arquivo"], {})
        if c.get("regra") == "duplicata-nao-canonica":
            continue
        k = chave_inventario(d)
        r = por_chave.get(canon(k)) if k else None
        if k and not r:
            p = k.split()
            alt = {id(x): x for a, x in por_num.get((p[1], p[2]), []) if abs(a - int(p[3])) <= 1}
            r = next(iter(alt.values())) if len(alt) == 1 else None
        total = r["total"] if r else 0
        faixa = ("nucleo" if r and r["cobertura_acumulada"] <= 0.95 else "citada" if total >= 2 else
                 "rara" if total == 1 else "nao_citada")
        faixas[(faixa, c.get("nivel"))] += 1
        inv_saida.append({"arquivo": d["arquivo"], "chave": k, "chave_citada": r["chave"] if r else None,
                          "nivel": c.get("nivel"), "faixa": faixa, "processos": total,
                          **({g: r[g] for g in ("stj", "tj", "trf", "trab")} if r else {})})
    with open(TRIAGEM / "relevancia_inventario.jsonl", "w") as f:
        f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in inv_saida)

    # federal = URN resolvida no Senado. Número de lei federal que não existe naquele ano (lei estadual
    # citada sem qualificador, erro de digitação) fica de fora e é contado à parte.
    citadas_fed = [x for x in saida_n if x["chave"].startswith("urn:lex:br:federal:")]
    nao_resolvidas = [x for x in saida_n if x["chave"].startswith("FED ") and x["chave"].split()[1] in
                      ("LEI", "DEL", "LCP", "MPR", "DEC", "EMC") and x["chave"].split()[2] != "*"]
    achadas = {x["chave_citada"] for x in inv_saida if x["chave_citada"]}
    lacunas = [{k: x.get(k) for k in ("rank", "chave", "chaves_stj", "sigla", "nome", "total", "stj", "tj", "trf", "trab")}
               for x in citadas_fed if x["chave"] not in achadas]
    with open(TRIAGEM / "relevancia_lacunas.jsonl", "w") as f:
        f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in lacunas)
    print(json.dumps({
        "normas_citadas": len(saida_n), "artigos_citados": len(saida_a),
        "normas_federais_citadas": len(citadas_fed),
        "federais_citadas_achadas_no_inventario": len(citadas_fed) - len(lacunas),
        "lacunas_citadas_em_10_ou_mais_processos": sum(x["total"] >= 10 for x in lacunas),
        "federais_nao_resolvidas_no_senado": len(nao_resolvidas),
        "inventario_por_faixa_e_nivel": {f"{a}/{b}": n for (a, b), n in sorted(faixas.items())},
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
