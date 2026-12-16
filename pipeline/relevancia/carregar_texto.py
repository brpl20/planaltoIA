"""Roda o extrator de texto em decisões (JSONL gzip) e grava as citações no banco de relevância.

Uso: h2/rodar.sh h2/exportar_acordaos.js DE=2022-01-01 ATE=2022-02-01 | python3 carregar_texto.py stj_integra STJ
     python3 carregar_texto.py <fonte> <tribunal> [arquivo.jsonl.gz]   (sem arquivo: lê do stdin)
Campos esperados por linha: seq (ou id), registro (ou processo), classe, orgao, data_publicacao, ementa, texto.
Reexecutável: documento já carregado é pulado.
"""
import gzip
import json
import sqlite3
import sys
from pathlib import Path

from carregar_stj import DADOS, abrir
from extrator import extrair


class Normas:
    """chave_stj -> id; corrige ano trocado no texto ('Lei 11.343/2016') quando o número é único."""

    def __init__(self, db: sqlite3.Connection):
        self.db = db
        self.ids = dict(db.execute("select chave_stj, id from norma"))
        self.por_numero: dict[tuple, list[str]] = {}
        for k in self.ids:
            self._indexa(k)

    def _indexa(self, k: str):
        p = k.split()
        self.por_numero.setdefault((p[0], p[1], p[2]), []).append(k)

    def id(self, chave: str) -> int:
        if chave not in self.ids:
            p = chave.split()
            mesmas = self.por_numero.get((p[0], p[1], p[2]), [])
            if len(mesmas) == 1 and p[2] != "*":
                return self.ids[mesmas[0]]
            esfera, tipo, num, ano = p[:4]
            self.ids[chave] = self.db.execute(
                "insert into norma (chave_stj, esfera, tipo_stj, numero, ano) values (?,?,?,?,?)",
                (chave, esfera, tipo, None if num == "*" else num, None if ano == "*" else ano)).lastrowid
            self._indexa(chave)
        return self.ids[chave]


def carregar(linhas, db: sqlite3.Connection, fonte: str, tribunal: str, tipo_decisao: str = "acordao") -> dict:
    normas = Normas(db)
    n = docs = cits = sem = 0
    for linha in linhas:
        d = json.loads(linha)
        n += 1
        chave = str(d.get("seq") or d.get("id"))
        cur = db.execute(
            """insert or ignore into documento (fonte, chave_fonte, tribunal, tipo_decisao, processo, classe, orgao,
               data_publicacao) values (?,?,?,?,?,?,?,?)""",
            (fonte, chave, tribunal, tipo_decisao, d.get("registro") or d.get("processo"), d.get("classe"),
             d.get("orgao"), d.get("data_publicacao")))
        if not cur.rowcount:
            continue
        docs += 1
        achadas, s = extrair((d.get("ementa") or "") + "\n" + (d.get("texto") or ""))
        sem += s
        for c in achadas:
            cits += db.execute("insert or ignore into citacao values (?,?,?,?,'texto')",
                               (cur.lastrowid, normas.id(c.chave), c.dispositivo, c.dispositivo.split("_")[0])).rowcount
        if docs % 2000 == 0:
            db.commit()
            print(f"  {docs} documentos, {cits} citações", file=sys.stderr, flush=True)
    db.commit()
    return {"lidos": n, "documentos_novos": docs, "citacoes": cits, "sem_diploma": sem}


if __name__ == "__main__":
    fonte, tribunal = sys.argv[1], sys.argv[2]
    entrada = gzip.open(sys.argv[3], "rt") if len(sys.argv) > 3 else gzip.open(sys.stdin.buffer, "rt")
    print(carregar(entrada, abrir(DADOS / "relevancia.sqlite"), fonte, tribunal))
