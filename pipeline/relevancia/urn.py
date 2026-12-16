"""Resolve (tipo do STJ, número, ano) -> URN do LexML, pela lista de legislação do Senado.

O espelho do STJ traz só o ano; a URN precisa da data de assinatura. A API do Senado
(`/dadosabertos/legislacao/lista?tipo=&ano=`) devolve `norma` = 'LEI-13105-2015-03-16'.
Cada (tipo, ano) é baixado uma vez e guardado em cache no disco.
"""
import json
import re
import time
import urllib.request
from pathlib import Path

# tipo no STJ -> (sigla no Senado, tipo na URN do LexML)
TIPOS = {
    "LEI": ("LEI-n", "lei"),
    "DEL": ("DEL", "decreto.lei"),
    "LCP": ("LCP", "lei.complementar"),
    "MPR": ("MPV", "medida.provisoria"),
    "DEC": ("DEC-n", "decreto"),
    "EMC": ("EMC-n", "emenda.constitucional"),
    "DLG": ("DLG", "decreto.legislativo"),
}
FIXAS = {  # normas que o STJ manda sem número
    ("CFB", "1988"): ("urn:lex:br:federal:constituicao:1988-10-05;1988", "1988-10-05"),
}
API = "https://legis.senado.leg.br/dadosabertos/legislacao/lista?tipo={}&ano={}"


class Senado:
    def __init__(self, cache: Path, pausa: float = 1.0):
        self.cache, self.pausa = cache, pausa
        cache.mkdir(parents=True, exist_ok=True)

    def lista(self, sigla: str, ano: str) -> dict[str, list[str]]:
        """numero -> datas de assinatura (pode haver mais de uma norma com o mesmo número no ano)."""
        arq = self.cache / f"{sigla}_{ano}.json"
        if not arq.exists():
            req = urllib.request.Request(API.format(sigla, ano), headers={"Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                arq.write_bytes(r.read())
            time.sleep(self.pausa)
        d = json.loads(arq.read_text())
        docs = ((d.get("ListaDocumento") or {}).get("documentos") or {}).get("documento") or []
        out: dict[str, list[str]] = {}
        for doc in docs if isinstance(docs, list) else [docs]:
            data = (doc.get("norma") or "")[-10:]  # 'LEI-13105-2015-03-16' -> '2015-03-16'
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", data):
                out.setdefault((doc.get("numero") or "").lstrip("0"), []).append(data)
        return out


def resolver(senado: Senado, esfera: str, tipo: str, numero: str | None, ano: str | None):
    """-> (urn | None, data | None, resolucao)."""
    if (tipo, ano) in FIXAS:
        urn, data = FIXAS[(tipo, ano)]
        return urn, data, "fixa"
    if esfera != "FED" or tipo not in TIPOS or not numero or not ano:
        return None, None, "fora_escopo"
    tentativas = [(tipo, ano, "senado")]
    if tipo == "DEL":  # o STJ marca decretos como DEL (ex.: DEL 20910 1932, DEL 11302 2022)
        tentativas.append(("DEC", ano, "senado_dec"))
    if tipo == "DEC" and int(ano) <= 1988:  # no texto, "Decreto 3.365/41" costuma ser o Decreto-Lei
        tentativas.append(("DEL", ano, "senado_del"))
    tentativas += [(tipo, str(int(ano) + d), "senado_ano") for d in (-1, 1)]  # ano trocado no espelho
    for t, a, como in tentativas:
        sigla, tipo_urn = TIPOS[t]
        datas = sorted(set(senado.lista(sigla, a).get(numero, [])))
        if len(datas) > 1 and t == "MPR":
            datas = datas[-1:]  # reedições da MP: vale a última
        if len(datas) == 1:
            return f"urn:lex:br:federal:{tipo_urn}:{datas[0]};{numero}", datas[0], como
        if datas:
            return None, None, "ambigua"
    return None, None, "nao_encontrada"
