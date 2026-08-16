#!/usr/bin/env python3
"""Fase 00 / D1 — inventário do corpus: HTML → triagem/inventario.jsonl

Para cada arquivo HTML de downloads/, extrai do cabeçalho:
  numero, data de publicação, ementa, marcações (revogação, vide,
  conversão, texto compilado) e flags de qualidade (stub, página de erro).

Cruza com os JSONs do scraper (numero/data/titulo por URL) pelo mesmo
mapeamento URL→arquivo dos downloaders Go.

O corpus é ISO-8859-1/cp1252 com CRLF; tudo é decodificado como latin-1
(nunca falha) e normalizado.
"""

import html as html_mod
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOWNLOADS = ROOT / "downloads"
OUT_DIR = ROOT / "triagem"

CATEGORIAS_JSON = [
    ("leis_ordinarias.json", "leis_ordinarias_html"),
    ("leis_complementares.json", "leis_complementares_html"),
    ("leis_delegadas.json", "leis_delegadas_html"),
    ("estatutos.json", "estatutos_html"),
    ("decretos.json", "decretos_html"),
    ("decretos_leis.json", "decretos_leis_html"),
    ("decretos_nao_numerados.json", "decretos_nao_numerados_html"),
    ("pecs.json", "pecs_html"),
    ("medidas_provisorias.json", "medidas_provisorias_html"),
    ("constituicao.json", "constituicao_html"),
]

MESES = {"janeiro": 1, "fevereiro": 2, "marco": 3, "março": 3, "abril": 4,
         "maio": 5, "junho": 6, "julho": 7, "agosto": 8, "setembro": 9,
         "outubro": 10, "novembro": 11, "dezembro": 12}

RE_TAG = re.compile(r"<[^>]+>")
RE_SCRIPT = re.compile(r"<(script|style)[^>]*>.*?</\1>", re.S | re.I)
RE_COMMENT = re.compile(r"<!--.*?-->", re.S)
RE_WS = re.compile(r"\s+")

RE_HEADING = re.compile(
    r"\b(CONSTITUI[ÇC][ÃA]O|EMENDA CONSTITUCIONAL DE REVIS[ÃA]O|"
    r"EMENDA CONSTITUCIONAL|LEI COMPLEMENTAR|LEI DELEGADA|DECRETO-LEI|"
    r"DECRETO LEGISLATIVO|MEDIDA PROVIS[ÓO]RIA|DECRETO|LEI)"
    r"\s*(?:N\s*[ºo°.\s]*\s*([\d.\-A-Z]+))?\s*,?\s*"
    r"DE\s+((?:1[ºo°]|\d{1,2})?\.?\s*(?:DE\s+)?[A-ZÇÃÉÊÔ]*0?\s*(?:DE\s*)?\d{4})",
    re.I)

RE_DATA_EXTENSO = re.compile(
    r"(1[ºo°]|\d{1,2})?\.?\s*(?:DE\s+)?"
    r"(JANEIRO|FEVEREIRO|MAR[ÇC]O|ABRIL|MAIO|JUNHO|JULHO|AGOSTO|"
    r"SETEMBRO|OUTUBRO|NOVEMBRO|DEZEMBRO)?0?\s*(?:DE\s*)?(\d{4})", re.I)

# miolo de referência normativa: não-guloso, aceita pontos de datas
# (15.2.1991) e de números de lei (14.600), ancorado no ano final
_REF = r"(?:[^.)]|\.(?=\d)){0,90}?\d{4}"
RE_REVOGADO = re.compile(
    r"\b(Revogad[oa]\s+(?:pel[oa]|em|por)\s+" + _REF + r"|Revogad[oa]\.?\s|"
    r"Sem\s+efic[áa]cia|Prejudicad[oa]|Eficácia\s+exaurida|"
    r"Declarad[oa]\s+inconstitucional(?:\s+" + _REF + r")?)", re.I)
RE_CONVERTIDA = re.compile(r"Convertid[oa]\s+n[ao]\s+" + _REF, re.I)
RE_VIDE = re.compile(r"\(?\s*Vide[^)]{0,120}\)?", re.I)
RE_COMPILADO = re.compile(r"Texto\s+compilado|Texto\s+consolidado", re.I)
RE_VETO = re.compile(r"Mensagem\s+de\s+veto", re.I)

# fim do cabeçalho / início do corpo
RE_CORPO = re.compile(
    r"O\s+PRESIDENTE\s+DA\s+REP[ÚU]BLICA|A\s+PRESIDENTA\s+DA\s+REP[ÚU]BLICA|"
    r"O\s+VICE[\s-]PRESIDENTE|Fa[çc]o\s+saber|"
    r"As\s+Mesas\s+da\s+C[âa]mara|O\s+CONGRESSO\s+NACIONAL|"
    r"OS\s+MINISTROS?\s+D[AEO]|A\s+JUNTA\s+MILITAR", re.I)

# título consagrado da norma (Código Penal, Estatuto da Criança, CLT…)
RE_TITULO = re.compile(
    r"\b((?:Novo\s+)?(?:C[óo]digo|Estatuto|Consolida[çc][ãa]o|"
    r"Lei\s+Org[âa]nica|Marco\s+(?:Civil|Legal))"
    r"(?:\s+(?:d[aeo]s?|de|para))?\s+[A-ZÀ-Ü][^.,;()]{2,60})")
RE_TITULO_CORTE = re.compile(
    r"\s+(?:e\s+d[áa]\s+outras.*|pel[oa]\s.*|Produ[çc][ãa]o\s+de\s+efeito.*|"
    r"aprovad[oa]\s.*|institu[íi]d[oa]\s.*|Vig[êe]ncia.*|Regulamento.*|"
    r"Texto\s+compilado.*|Os\s+Ministros.*|O\s+Presidente.*)$", re.I)


def extrair_titulo(*textos: str) -> str | None:
    for t in textos:
        if not t:
            continue
        m = RE_TITULO.search(t)
        if m:
            titulo = RE_TITULO_CORTE.sub("", m.group(1)).strip(" .,;-")
            # descarta capturas genéricas curtas demais ("Código de")
            if len(titulo) >= 8:
                return titulo[:80]
    return None

# ruído de navegação que aparece entre as marcações do cabeçalho.
# O bloco institucional ("Presidência da República / Casa Civil / Subchefia…")
# vem ANTES do heading e só é removido quando o heading não é encontrado —
# nunca daqui, porque "Presidência da República" aparece em ementas legítimas.
RUIDO = ["Texto para impressão", "Texto compilado", "Texto consolidado",
         "Exposição de motivos", "Mensagem de veto", "Vigência",
         "Este texto não substitui"]
RE_BLOCO_INSTITUCIONAL = re.compile(
    r"^.{0,40}?Presid[êe]ncia\s+da\s+Rep[úu]blica\s+"
    r"(?:Casa\s+Civil|Secretaria(?:-Geral)?[^S]{0,40})?\s*"
    r"(?:Subchefia\s+(?:para|de)\s+Assuntos\s+Jur[íi]dicos)?", re.I)


RE_CHARSET = re.compile(rb"charset\s*=\s*[\"']?\s*([a-zA-Z0-9_\-]+)", re.I)


def decodificar(raw: bytes) -> str:
    """Corpus é majoritariamente ISO-8859-1, mas há arquivos UTF-8 (alguns
    com BOM). Ordem: BOM → meta charset → heurística de mojibake → latin-1."""
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig", errors="replace")
    m = RE_CHARSET.search(raw[:2048])
    if m:
        cs = m.group(1).decode().lower()
        if cs in ("utf-8", "utf8"):
            return raw.decode("utf-8", errors="replace")
    txt = raw.decode("latin-1")
    # "Ã©", "Ã§", "Âº"… = UTF-8 lido como latin-1
    if txt.count("Ã") + txt.count("Â") > 5:
        try:
            return raw.decode("utf-8")
        except UnicodeDecodeError:
            pass
    return txt


def visivel(raw: bytes, limite: int = 25000) -> str:
    txt = decodificar(raw[:limite])
    txt = RE_SCRIPT.sub(" ", txt)
    txt = RE_COMMENT.sub(" ", txt)
    txt = RE_TAG.sub(" ", txt)
    txt = html_mod.unescape(txt)
    txt = txt.replace(" ", " ")
    return RE_WS.sub(" ", txt).strip()


def parse_data(fragmento: str) -> str | None:
    m = RE_DATA_EXTENSO.search(fragmento or "")
    if not m:
        return None
    dia, mes, ano = m.groups()
    ano = int(ano)
    if not mes:
        return f"{ano:04d}"
    mes_n = MESES.get(unicodedata.normalize("NFD", mes.lower())
                      .encode("ascii", "ignore").decode())
    if not mes_n:
        return f"{ano:04d}"
    dia_n = 1 if not dia or dia.lower().startswith("1º") else int(re.sub(r"\D", "", dia) or 1)
    return f"{ano:04d}-{mes_n:02d}-{min(dia_n, 31):02d}"


def parse_data_json(s: str) -> str | None:
    """Datas dos JSONs: '16.3.2015', '16-3-2015', '1º.1.2023'…"""
    if not s:
        return None
    m = re.search(r"(\d{1,2}|1[ºo°])[.\-/](\d{1,2})[.\-/](\d{4})", s)
    if m:
        d, mo, a = m.groups()
        d = 1 if "º" in d or "o" in d or "°" in d else int(d)
        return f"{int(a):04d}-{int(mo):02d}-{min(int(d), 31):02d}"
    m = re.search(r"(\d{4})", s)
    return f"{int(m.group(1)):04d}" if m else None


def url_to_filename(url: str) -> str:
    parts = url.split("/")
    name = parts[-1] or (parts[-2] if len(parts) > 1 else "")
    if not (name.endswith(".htm") or name.endswith(".html")):
        name += ".html"
    return name


def sanitize(s: str) -> str:
    s = s.replace(" ", "_").replace("/", "_")
    out = "".join(r for r in s if r.isascii() and (r.isalnum() or r in "_-"))
    return out or "outros"


def indice_json() -> dict[str, dict]:
    """arquivo relativo → {numero, data, titulo, url} vindos do scraper."""
    idx = {}
    for json_file, out_dir in CATEGORIAS_JSON:
        fp = DOWNLOADS / json_file
        if not fp.is_file():
            continue
        with open(fp, encoding="utf-8") as f:
            paginas = json.load(f)
        for p in paginas:
            dir_rel = f"{out_dir}/{sanitize(p['periodo'])}"
            for item in p.get("itens") or []:
                url = item.get("url", "")
                if not url or "planalto.gov.br" not in url.lower():
                    continue
                if item.get("arquivo"):        # constituicao.json já traz o caminho
                    rel = item["arquivo"]
                else:
                    rel = f"{dir_rel}/{url_to_filename(url)}"
                idx.setdefault(rel, {
                    "numero_json": item.get("numero", ""),
                    "data_json": parse_data_json(item.get("data", "")),
                    "titulo_json": (item.get("titulo") or "")[:250],
                    "ementa_json": (item.get("ementa") or "")[:300] or None,
                    "url": url,
                })
    return idx


def extrair(fp: Path, rel: str) -> dict:
    raw = fp.read_bytes()
    tamanho = len(raw)
    rec: dict = {"arquivo": rel,
                 "categoria": rel.split("/", 1)[0].removesuffix("_html"),
                 "pasta": rel.split("/")[1] if "/" in rel else "",
                 "tamanho": tamanho}

    if tamanho < 3072:
        rec["stub"] = True
    txt = visivel(raw)
    if "Ocorreu um erro!" in txt and tamanho < 2048:
        rec["pagina_erro"] = True
        return rec

    # a página da CF é um caso especial: traz o índice de emendas no topo,
    # o que confunde o heading genérico
    if rel.startswith("constituicao_html/constituicao"):
        rec.update({"tipo_heading": "CONSTITUIÇÃO",
                    "numero_heading": "CF/1988",
                    "data_publicacao": "1988-10-05",
                    "titulo_norma": "Constituição Federal"
                                    + (" (compilada)" if "compilado" in rel else ""),
                    "ementa": "Constituição da República Federativa do Brasil de 1988"
                              + (" (texto compilado)" if "compilado" in rel else "")})
        return rec

    m = RE_HEADING.search(txt[:3000])
    cabecalho_fim = len(txt)
    if m:
        rec["tipo_heading"] = m.group(1).upper()
        if m.group(2):
            rec["numero_heading"] = m.group(2).strip(".-")
        rec["data_publicacao"] = parse_data(m.group(3))
        janela_ini = m.end()
    else:
        janela_ini = 0
        bloco = RE_BLOCO_INSTITUCIONAL.match(txt)
        if bloco:
            janela_ini = bloco.end()

    corpo = RE_CORPO.search(txt, janela_ini)
    if corpo:
        cabecalho_fim = corpo.start()
    janela = txt[janela_ini:min(cabecalho_fim, janela_ini + 4000)]

    rev = RE_REVOGADO.search(janela)
    if rev:
        rec["revogado"] = True
        rec["revogado_marcacao"] = RE_WS.sub(" ", rev.group(0)).strip()[:150]
    conv = RE_CONVERTIDA.search(janela)
    if conv:
        rec["convertida"] = RE_WS.sub(" ", conv.group(0)).strip()[:120]
    vides = RE_VIDE.findall(janela)
    if vides:
        rec["vide_count"] = len(vides)
    if RE_COMPILADO.search(janela):
        rec["tem_texto_compilado"] = True
    if RE_VETO.search(janela):
        rec["mensagem_veto"] = True

    # ementa: janela sem marcações e sem ruído de navegação
    ementa = janela
    for pat in (RE_VIDE, RE_REVOGADO, RE_CONVERTIDA):
        ementa = pat.sub(" ", ementa)
    for r in RUIDO:
        ementa = ementa.replace(r, " ")
    ementa = re.sub(r"\((?:Vig[êe]ncia|Produç[ãa]o de efeito[s]?|Regulamento)\)", " ", ementa, flags=re.I)
    ementa = re.sub(r"\(\s*\)", " ", ementa)          # parênteses vazios de marcações removidas
    # anotação "Denominado Código X pelo ..." inteira (o título vai para titulo_norma)
    ementa = re.sub(r"Denominad[oa]\s+[^.]{0,90}(?:\.|(?=\bDisp[õo]e|\bInstitui|\bAprova|\bEstabelece|\bRegula\b))",
                    " ", ementa, flags=re.I)
    ementa = RE_WS.sub(" ", ementa).strip(" .;-")
    # links de navegação do cabeçalho que sobram no início da ementa
    RUIDO_INICIO = re.compile(
        r"^(?:Regulamento|Vig[êe]ncia|Produ[çc][ãa]o\s+de\s+efeitos?|"
        r"Mensagem\s+de\s+veto|[ÍI]NDICE|"
        r"Lei\s+de\s+Introdu[çc][ãa]o\s+(?:às\s+normas\s+do\s+Direito\s+Brasileiro|"
        r"ao\s+C[óo]digo\s+Civil)|[.;:–—-])\s*", re.I)
    while True:
        novo = RUIDO_INICIO.sub("", ementa, count=1).lstrip()
        if novo == ementa:
            break
        ementa = novo
    if ementa:
        fim = ementa.find(". ")
        if 0 < fim < 40:  # primeira "frase" curta demais é resto de marcação
            fim2 = ementa.find(". ", fim + 2)
            fim = fim2 if fim2 > 0 else fim
        rec["ementa"] = (ementa[:fim + 1] if fim > 0 else ementa)[:400]

    titulo = extrair_titulo(janela, rec.get("ementa", ""))
    if titulo:
        # norma que apenas ALTERA/menciona o código não é o código:
        # ganha "→ " (refere-se a), para não parecer a norma principal
        em = rec.get("ementa", "")
        refere = re.match(
            r"\s*(Alter|D[áa]\s+nova\s+reda|Acrescent|Modific|Revog|Inclui|"
            r"Suspende|Prorrog|Regulament|Disp[õo]e\s+sobre\s+a\s+aplica)", em, re.I)
        rec["titulo_norma"] = ("→ " + titulo) if refere else titulo
    return rec


def main():
    idx = indice_json()
    arquivos = sorted(
        p for p in DOWNLOADS.rglob("*")
        if p.is_file() and p.suffix.lower() in (".htm", ".html")
    )
    OUT_DIR.mkdir(exist_ok=True)
    n_erros = 0
    with open(OUT_DIR / "inventario.jsonl", "w", encoding="utf-8") as out:
        for i, fp in enumerate(arquivos):
            rel = str(fp.relative_to(DOWNLOADS))
            try:
                rec = extrair(fp, rel)
            except Exception as e:
                rec = {"arquivo": rel, "erro_extracao": str(e)[:200]}
                n_erros += 1
            rec.update(idx.get(rel, {}))
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            if (i + 1) % 10000 == 0:
                print(f"  {i + 1}/{len(arquivos)}", file=sys.stderr)
    print(f"{len(arquivos)} arquivos processados, {n_erros} erros de extração")
    print(f"→ {OUT_DIR / 'inventario.jsonl'}")


if __name__ == "__main__":
    main()
