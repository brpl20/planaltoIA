#!/usr/bin/env python3
"""Fase 00 / D2 — classificação A/B/C/D sobre triagem/inventario.jsonl

  A  norma vigente de conteúdo geral      → site + índice + banco
  B  norma revogada de conteúdo geral     → site + banco
  C  ato de efeito concreto               → site + banco (só metadado)
  D  stub / erro / duplicata não-canônica → nada

Regras da FASE-00 (padrões de ementa para C, marcações de cabeçalho
para B, tamanho/erro para D). Documento sem ementa nem marcação cai em
`indefinido` e recebe A por segurança.

Saída: triagem/classificacao.jsonl (arquivo → nivel + regra que decidiu)
e um relatório de frequência das ementas-padrão.
"""

import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TRIAGEM = ROOT / "triagem"


def sem_acento(s: str) -> str:
    return unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()


# Padrões de efeito concreto (nível C), aplicados sobre ementa sem acento.
# Cada entrada: (slug da regra, regex)
REGRAS_C = [(slug, re.compile(rx)) for slug, rx in [
    ("desapropriacao", r"declara de utilidade publica|declara de interesse social"),
    ("credito-orcamentario", r"\babre\b.{0,80}(credito|ao ministerio|a presidencia|aos ministerios|ao orgao)|reabre,? em favor"),
    ("grupo-trabalho", r"institui (o )?grupo de trabalho|cria (o )?grupo de trabalho|comissao interministerial|grupo de trabalho interministerial"),
    ("ato-individual", r"autoriza o cidadao|autoriza .{0,40}(a pesquisar|a lavrar|o funcionamento)|concede reconhecimento|declara caduc"),
    ("radiodifusao", r"(renova|outorga|transfere|declara perempta).{0,50}(concessao|permissao|autorizacao).{0,60}(radiodifusao|sons e imagens|sonora)|servico de radiodifusao"),
    ("administrativo", r"aprova o regimento interno|homologa |aprova o estatuto|aprova a estrutura regimental"),
    ("remanejamento", r"(transfere|remaneja|transforma).{0,60}(dotac|cargo|funcao|orcament)"),
    ("credenciamento", r"credencia |descredencia "),
    ("pessoal-individual", r"(nomeia|exonera|designa|dispensa|promove|reforma).{0,50}(para exercer|do cargo|no cargo|ao posto)"),
    ("permissao-lavra", r"(autoriza|concede).{0,60}(lavra|pesquisa de|aproveitamento de).{0,40}(jazida|mineral|minerio|diamante|ouro)"),
    ("doacao-cessao", r"(autoriza a (doacao|cessao|alienacao|permuta)|cede ).{0,80}(imovel|terreno|area)"),
]]

RE_INCONSTITUCIONAL = re.compile(r"declarad[oa] inconstitucional", re.I)


def classificar(rec: dict) -> tuple[str, str]:
    """→ (nivel, regra)"""
    # D — lixo
    if rec.get("pagina_erro"):
        return "D", "pagina-erro"
    if rec.get("erro_extracao"):
        return "D", "erro-extracao"
    if rec.get("stub") and rec.get("tamanho", 0) < 3072 and not rec.get("ementa"):
        return "D", "stub-sem-conteudo"
    if rec.get("duplicata_de"):
        return "D", "duplicata-nao-canonica"

    ementa = sem_acento(rec.get("ementa") or rec.get("ementa_json")
                        or rec.get("titulo_json") or "")

    # MP convertida em lei: o conteúdo vigente vive na lei de conversão
    if rec.get("convertida"):
        return "B", "mp-convertida"
    # MPs rejeitadas / sem eficácia detectáveis pelo nome do arquivo
    arq = sem_acento(rec.get("arquivo", ""))
    if "sem%20eficacia" in arq or "sem eficacia" in arq or "rejeitada" in arq:
        return "B", "mp-sem-eficacia"

    # C — efeito concreto pela ementa. Vem antes da checagem de revogação:
    # C é sobre a natureza do ato, não sobre vigência — um decreto de
    # desapropriação revogado continua sendo ato de efeito concreto.
    if ementa:
        for slug, rx in REGRAS_C:
            if rx.search(ementa):
                return "C", f"c-{slug}"

    # B — revogada / sem eficácia (marcação de cabeçalho do Planalto)
    if rec.get("revogado"):
        marc = rec.get("revogado_marcacao", "")
        if RE_INCONSTITUCIONAL.search(marc):
            return "B", "inconstitucional"
        return "B", "revogado-cabecalho"

    # A por padrão; sem ementa vira indefinido→A por segurança
    if not ementa:
        return "A", "indefinido-sem-ementa"
    return "A", "geral-vigente"


def main():
    inventario = TRIAGEM / "inventario.jsonl"
    duplicatas = TRIAGEM / "duplicatas.jsonl"

    # arquivos não-canônicos do manifesto de dedup
    nao_canonicos: dict[str, str] = {}
    if duplicatas.is_file():
        for l in open(duplicatas, encoding="utf-8"):
            g = json.loads(l)
            for d in g["duplicatas"]:
                nao_canonicos[d] = g["canonico"]

    niveis = Counter()
    regras = Counter()
    bytes_por_nivel = Counter()
    with open(inventario, encoding="utf-8") as fin, \
         open(TRIAGEM / "classificacao.jsonl", "w", encoding="utf-8") as fout:
        for l in fin:
            rec = json.loads(l)
            if rec["arquivo"] in nao_canonicos:
                rec["duplicata_de"] = nao_canonicos[rec["arquivo"]]
            nivel, regra = classificar(rec)
            niveis[nivel] += 1
            regras[regra] += 1
            bytes_por_nivel[nivel] += rec.get("tamanho", 0)
            out = {"arquivo": rec["arquivo"], "nivel": nivel, "regra": regra}
            if rec.get("duplicata_de"):
                out["duplicata_de"] = rec["duplicata_de"]
            fout.write(json.dumps(out, ensure_ascii=False) + "\n")

    total = sum(niveis.values())
    print(f"total: {total}")
    for n in "ABCD":
        pct = 100 * niveis[n] / total if total else 0
        mb = bytes_por_nivel[n] / (1 << 20)
        print(f"  {n}: {niveis[n]:>6}  ({pct:4.1f}%)  {mb:,.0f} MB")
    print("\nregras mais acionadas:")
    for regra, n in regras.most_common(20):
        print(f"  {n:>6}  {regra}")


if __name__ == "__main__":
    main()
