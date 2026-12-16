"""Carrega os espelhos do STJ (exportados do h2) no banco de relevância.

Uso: python3 carregar_stj.py [espelhos.jsonl.gz] [banco.sqlite]
Padrões: dados/relevancia/stj_espelhos_2022.jsonl.gz -> dados/relevancia/relevancia.sqlite
Reexecutável: documentos e citações já carregados são ignorados.
"""
import gzip
import json
import sqlite3
import sys
from pathlib import Path

from stj_refs import parse
from urn import Senado, resolver

RAIZ = Path(__file__).resolve().parents[2]
DADOS = RAIZ / "dados" / "relevancia"


def abrir(banco: Path) -> sqlite3.Connection:
    db = sqlite3.connect(banco, timeout=300)
    db.execute("pragma journal_mode=wal")  # leitura (relatório) sem bloquear a carga
    db.executescript((Path(__file__).parent / "schema.sql").read_text())
    return db


def carregar(entrada: Path, db: sqlite3.Connection) -> dict:
    normas: dict[str, int] = dict(db.execute("select chave_stj, id from norma"))
    n_doc = n_cit = 0
    with gzip.open(entrada, "rt") as f:
        for linha in f:
            e = json.loads(linha)
            refs = parse(e.get("referencias"))
            if not refs:
                continue
            cur = db.execute(
                """insert or ignore into documento (fonte, chave_fonte, tribunal, tipo_decisao, processo,
                   classe, orgao, data_julgamento, data_publicacao) values ('stj_espelho',?,'STJ','acordao',?,?,?,?,?)""",
                (str(e["id"]), e.get("registro"), e.get("classe"), e.get("orgao"),
                 e.get("data_julgamento"), e.get("data_publicacao")))
            doc_id = cur.lastrowid if cur.rowcount else db.execute(
                "select id from documento where fonte='stj_espelho' and chave_fonte=?", (str(e["id"]),)).fetchone()[0]
            n_doc += cur.rowcount
            for r in refs:
                if r.chave not in normas:
                    normas[r.chave] = db.execute(
                        "insert into norma (chave_stj, esfera, tipo_stj, numero, ano, uf, sigla, nome) values (?,?,?,?,?,?,?,?)",
                        (r.chave, r.esfera, r.tipo, r.numero, r.ano, r.uf, r.sigla, r.nome)).lastrowid
                for disp in r.dispositivos or [""]:
                    n_cit += db.execute(
                        "insert or ignore into citacao values (?,?,?,?,'estruturado')",
                        (doc_id, normas[r.chave], disp, disp.split("_")[0])).rowcount
    db.commit()
    return {"documentos_novos": n_doc, "citacoes_novas": n_cit, "normas": len(normas)}


def resolver_urns(db: sqlite3.Connection, senado: Senado) -> dict:
    pend = db.execute("select id, esfera, tipo_stj, numero, ano from norma where resolucao is null").fetchall()
    for nid, esfera, tipo, numero, ano in pend:
        try:
            urn, data, res = resolver(senado, esfera, tipo, numero, ano)
        except Exception as ex:  # rede: fica pendente para a próxima execução
            print(f"  falha ao resolver {tipo} {numero}/{ano}: {ex}", file=sys.stderr)
            continue
        db.execute("update norma set urn=?, data_assinatura=?, resolucao=? where id=?", (urn, data, res, nid))
        db.commit()
    return dict(db.execute("select coalesce(resolucao,'pendente'), count(*) from norma group by 1"))


if __name__ == "__main__":
    entrada = Path(sys.argv[1]) if len(sys.argv) > 1 else DADOS / "stj_espelhos_2022.jsonl.gz"
    banco = Path(sys.argv[2]) if len(sys.argv) > 2 else DADOS / "relevancia.sqlite"
    db = abrir(banco)
    print("carga:", carregar(entrada, db))
    print("urns:", resolver_urns(db, Senado(DADOS / "cache_senado")))
