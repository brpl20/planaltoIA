"""Extrai citações de dispositivos legais de texto livre (decisões judiciais).

Reconhece variantes como:
    art. 121 do CP | artigo 121 do Código Penal | art. 121, § 2º, IV, do CP
    arts. 421, 421-A e 422 do Código Civil | CC, arts. 421 e 422
    art. 41 da Lei nº 11.343/2006 | art. 41 da Lei n. 11.343, de 23 de agosto de 2006
    art. 105, inciso III, alíneas "a" e "c", da Constituição Federal

Saída: (chave_stj da norma, id do dispositivo no padrão LexML), as mesmas chaves do
espelho do STJ (stj_refs.py), para que as duas fontes se somem e se comparem.
Citação sem diploma identificável perto do artigo não é atribuída (fica em `sem_diploma`).
"""
import re
import unicodedata
from dataclasses import dataclass

from stj_refs import dispositivos

# --- diplomas -------------------------------------------------------------------------------

# Apelidos -> chave_stj. Ordem importa: o mais específico primeiro (CPC/73 antes de CPC).
APELIDOS = [
    (r"CPC\s*/\s*(?:19)?73|C[oó]digo de Processo Civil de 1973|C[oó]digo Buzaid", "FED LEI 5869 1973"),
    (r"CPC(?:\s*/\s*(?:20)?15)?|NCPC|C[oó]digo de Processo Civil(?: de 2015)?", "FED LEI 13105 2015"),
    (r"CC\s*/\s*(?:19)?16|C[oó]digo Civil de 1916", "FED LEI 3071 1916"),
    (r"CC(?:\s*/\s*(?:20)?02)?|C[oó]digo Civil(?: de 2002)?", "FED LEI 10406 2002"),
    (r"CPP|C[oó]digo de Processo Penal", "FED DEL 3689 1941"),
    (r"CPM|C[oó]digo Penal Militar", "FED DEL 1001 1969"),
    (r"CP|C[oó]digo Penal", "FED DEL 2848 1940"),
    (r"CF\s*/\s*(?:19)?88|CF|CRFB(?:\s*/\s*(?:19)?88)?|Constitui[cç][aã]o(?: Federal| da Rep[uú]blica)?(?: de 1988)?|Carta (?:Magna|Constitucional|da Rep[uú]blica)|[Tt]exto [Cc]onstitucional", "FED CFB * 1988"),
    (r"ADCT|Ato das Disposi[cç][oõ]es Constitucionais Transit[oó]rias", "FED ADT * 1988"),
    (r"CDC|C[oó]digo de Defesa do Consumidor", "FED LEI 8078 1990"),
    (r"CTN|C[oó]digo Tribut[aá]rio Nacional", "FED LEI 5172 1966"),
    (r"CLT|Consolida[cç][aã]o das Leis do Trabalho", "FED DEL 5452 1943"),
    (r"CTB|C[oó]digo de Tr[aâ]nsito Brasileiro", "FED LEI 9503 1997"),
    (r"ECA|Estatuto da Crian[cç]a e do Adolescente", "FED LEI 8069 1990"),
    (r"LEP|Lei de Execu[cç](?:[aã]o|[oõ]es) Pena(?:l|is)", "FED LEI 7210 1984"),
    (r"Lei de Drogas|Lei Antidrogas|Lei de T[oó]xicos", "FED LEI 11343 2006"),
    (r"LINDB|LICC|Lei de Introdu[cç][aã]o (?:[aà]s Normas do Direito Brasileiro|ao C[oó]digo Civil)", "FED DEL 4657 1942"),
    (r"LREF|LRF|LFRE|Lei de (?:Recupera[cç][aã]o Judicial|Fal[eê]ncias)[\w\s,]{0,40}?(?=\W)", "FED LEI 11101 2005"),
    (r"LIA|Lei de Improbidade(?: Administrativa)?", "FED LEI 8429 1992"),
    (r"Lei Maria da Penha", "FED LEI 11340 2006"),
    (r"LMS|Lei do Mandado de Seguran[cç]a", "FED LEI 12016 2009"),
    (r"Estatuto da (?:OAB|Advocacia)|EOAB", "FED LEI 8906 1994"),
    (r"LEF|Lei de Execu[cç][aã]o Fiscal|Lei de Execu[cç][oõ]es Fiscais", "FED LEI 6830 1980"),
    (r"Lei de Benef[ií]cios(?: da Previd[eê]ncia Social)?|LBPS", "FED LEI 8213 1991"),
    (r"Lei de Planos de Sa[uú]de|Lei dos Planos de Sa[uú]de", "FED LEI 9656 1998"),
    (r"Estatuto do Desarmamento", "FED LEI 10826 2003"),
    (r"Lei de Licita[cç][oõ]es", "FED LEI 8666 1993"),
    (r"Lei da A[cç][aã]o Civil P[uú]blica|LACP", "FED LEI 7347 1985"),
    (r"Lei do Inquilinato|Lei de Loca[cç][oõ]es", "FED LEI 8245 1991"),
    (r"Lei de Abuso de Autoridade", "FED LEI 13869 2019"),
    (r"Lei de Lavagem de (?:Dinheiro|Capitais)", "FED LEI 9613 1998"),
    (r"Lei das Organiza[cç][oõ]es Criminosas", "FED LEI 12850 2013"),
    (r"Lei dos Juizados Especiais(?: C[ií]veis(?: e Criminais)?)?", "FED LEI 9099 1995"),
    (r"RISTJ|RI\s*/\s*STJ|Regimento Interno (?:do (?:Superior Tribunal de Justi[cç]a|STJ)|desta (?:Corte|Casa)(?: Superior)?)", "FED RGI * 1989"),
    (r"RISTF|Regimento Interno do (?:Supremo Tribunal Federal|STF)", "FED RGI * 1980"),
]
TIPOS_LEI = [  # "<tipo> nº 11.343/2006" -> tipo do STJ
    (r"Lei Complementar|LC", "LCP"),
    (r"Decreto[- ]Lei|DL", "DEL"),
    (r"Medida Provis[oó]ria|MP", "MPR"),
    (r"Emenda Constitucional|EC", "EMC"),
    (r"Decreto", "DEC"),
    (r"Lei", "LEI"),
]
NUM = r"n?(?:[ºo°]|\.\s*[ºo°]?)?\s*"  # nº | n. | n.º | n° | (nada)
LOCAL = (r"estaduais|estadual|municipais|municipal|distrital|paulista|mineira|fluminense|carioca|ga[uú]cha|"
         r"paranaense|catarinense|baiana|pernambucana|cearense|goiana|capixaba|amazonense|paraense|potiguar")
LEI_NUMERADA = re.compile(
    r"\b(?P<tipo>" + "|".join(t for t, _ in TIPOS_LEI) + r")(?:\s+(?P<local>" + LOCAL + r"))?\s+" + NUM +
    r"(?P<num>\d{1,3}(?:\.\d{3})*|\d+)(?:-\d+)?"                 # 11.343 | 8213 | 2.158-35
    r"(?:\s*/\s*(?P<ano2>\d{4}|\d{2})\b|,?\s+de\s+\d{1,2}(?:º|o)?\s+de\s+\w+\s+de\s+(?P<ano4>\d{4}))?",
    re.I)
# qualificador depois da lei: "Lei 6.374/89, do Estado de São Paulo", "Lei nº 1.234/2010 (municipal)"
LOCAL_DEPOIS = re.compile(r"\s*[,(]?\s*(?:" + LOCAL + r"|do (?:Estado|Munic[ií]pio|Distrito Federal)\b)", re.I)
def _alternativas(p: str) -> list[str]:
    """Divide um padrão nas alternativas de topo (respeitando parênteses)."""
    out, nivel, atual = [], 0, ""
    for c in p:
        nivel += (c == "(") - (c == ")")
        if c == "|" and nivel == 0:
            out.append(atual)
            atual = ""
        else:
            atual += c
    return out + [atual]


def _caixa(p: str) -> str:
    """Nome por extenso casa sem caixa (CÓDIGO PENAL); sigla só em maiúsculas (cf. != CF)."""
    return "|".join(f"(?i:{a})" if re.search(r"[a-z]", re.sub(r"\[[^]]*\]|\\.|\(\?[:=!<]+", "", a)) else a
                    for a in _alternativas(p))


APELIDO = re.compile(r"(?<![\w/])(?:" + "|".join(f"(?P<a{i}>{_caixa(p)})" for i, (p, _) in enumerate(APELIDOS)) + r")(?![\w])")


def _ano4(a: str, numero: int, tipo: str) -> str:
    if len(a) == 4:
        return a
    # 2 dígitos: leis com número alto são recentes (Lei 13.105/15); heurística suficiente.
    return ("19" if int(a) > 30 else "20") + a


def diplomas(texto: str) -> list[tuple[int, int, str]]:
    """Ocorrências de diploma no texto: (início, fim, chave_stj)."""
    out = []
    for m in LEI_NUMERADA.finditer(texto):
        tipo = next(t for p, t in TIPOS_LEI if re.fullmatch(p, m.group("tipo"), re.I))
        ano = m.group("ano2") or m.group("ano4")
        if not ano:
            continue  # "Lei 8.213" sem ano: ambíguo demais para atribuir
        n = int(m.group("num").replace(".", ""))
        esfera = "LOC" if m.group("local") or LOCAL_DEPOIS.match(texto, m.end()) else "FED"
        out.append((m.start(), m.end(), f"{esfera} {tipo} {n} {_ano4(ano, n, tipo)}"))
    ocupados = [(s, e) for s, e, _ in out]
    for m in APELIDO.finditer(texto):
        if any(s <= m.start() < e for s, e in ocupados):
            continue
        i = int(next(k for k, v in m.groupdict().items() if v)[1:])
        out.append((m.start(), m.end(), APELIDOS[i][1]))
    return sorted(out)


# --- dispositivos ---------------------------------------------------------------------------

ROMANO = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}


def _romano(s: str) -> int | None:
    s = s.upper()
    if not s or any(c not in ROMANO for c in s):
        return None
    total = 0
    for i, c in enumerate(s):
        v = ROMANO[c]
        total += -v if i + 1 < len(s) and ROMANO[s[i + 1]] > v else v
    return total


ART_NUM = r"\d{1,2}(?:\.\d{3})|\d{1,4}"
ART_ITEM = rf"(?:{ART_NUM})\s*(?:[ºo°])?(?:\s*-\s*[A-Z]\b)?"
# Cabeça: art./arts./artigo/artigos + lista "421, 421-A e 422" + complementos (§, inciso, alínea)
COMPL = (r"(?:\s*,?\s*(?:§§?\s*\d+\s*[ºo°]?|par[aá]grafo\s+[uú]nico|caput|"
         r"(?:incisos?|inc\.)\s+(?-i:[IVXLC]+)|(?-i:[IVXLC]+)(?=\W)|"
         r"(?:al[ií]neas?|al\.)\s+[\"“”']?[a-z][\"“”']?|[\"“”'][a-z][\"“”']|(?:(?<=[IVXLC], )|(?<=\b[a-z] e ))[a-z](?=[\s,;.)]|$)(?![ \t]*(?:\d|arts?\.|artigos?|§|/))|"
         r"(?:e|ou)\s+(?=(?-i:[IVXLC])+\W|[\"“”']?[a-z]\W|§)))")
CITACAO = re.compile(
    rf"\b(?P<cab>arts?\.|artigos?)\s*(?P<corpo>{ART_ITEM}(?:{COMPL})*(?:\s*,?\s*(?:\b(?:e|ou|a|c/c(?:\s+(?:o|os|a|as))?)\b)?\s*(?:(?:arts?\.|artigos?)\s*)?{ART_ITEM}(?:{COMPL})*)*)",
    re.I)
JANELA = 60  # caracteres entre o fim do dispositivo e o diploma ("..., todos do CPC")


TOK = re.compile(
    r"(?P<par>(?P<pp>§§?)\s*(?P<pn>\d+))|(?P<pu>par[aá]grafo\s+[uú]nico)|"
    r"(?P<num>(?:\d{1,2}\.\d{3}|\d{1,4}))\s*[ºo°]?(?:\s*-\s*(?P<letra>[A-Z])\b)?|"
    r"(?:(?:incisos?|inc\.)\s+)?\b(?P<inc>(?-i:[IVXLC]+))\b(?![\.\w])|"
    r"(?:al[ií]neas?|al\.)\s+[\"“”']?(?P<ali>[a-z])\b[\"“”']?|[\"“”'](?P<ali2>[a-z])[\"“”']|(?:(?<=[IVXLC], )|(?<=\b[a-z] e ))(?P<ali3>[a-z])(?=[\s,;.)]|$)(?![ \t]*(?:\d|arts?\.|artigos?|§|/))",
    re.I)


def _ids(corpo: str) -> list[str]:
    """'121, § 2º, IV' -> ['art121_par2_inc4']; '421, 421-A e 422' -> três artigos;
    '§§ 1º e 2º' -> dois parágrafos. Converte para os tokens do espelho e usa a mesma regra."""
    toks, ultimo = [], None
    for m in TOK.finditer(corpo):
        if m.group("par"):
            toks.append(f"PAR:{m.group('pn')}")
            ultimo = "PARS" if m.group("pp") == "§§" else "PAR"
        elif m.group("pu"):
            toks.append("PAR:ÚNICO"); ultimo = "PAR"
        elif m.group("num"):
            n = m.group("num").replace(".", "")
            if ultimo == "PARS":          # "§§ 1º e 2º": número solto depois de §§ é outro parágrafo
                toks.append(f"PAR:{n}")
            else:
                toks.append(f"ART:{n}{(m.group('letra') or '').upper()}"); ultimo = "ART"
        elif m.group("inc"):
            r = _romano(m.group("inc"))
            if r:
                toks.append(f"INC:{r}"); ultimo = "INC"
        elif m.group("ali") or m.group("ali2") or m.group("ali3"):
            toks.append(f"LET:{(m.group('ali') or m.group('ali2') or m.group('ali3')).upper()}"); ultimo = "LET"
    return dispositivos(" ".join(toks))


@dataclass
class Citacao:
    chave: str
    dispositivo: str
    inicio: int
    trecho: str


def _normaliza(t: str) -> str:
    t = unicodedata.normalize("NFC", t)
    t = re.sub(r"[ \t ]+", " ", t)
    t = re.sub(r"(\d[ºo°]?)(d[oae]s?\s)", r"\1 \2", t)  # 567do CPP
    t = re.sub(r"\b(d[oae]s?|n[oa]s?)(arts?\.|artigos?\b)", r"\1 \2", t, flags=re.I)  # doart.
    return re.sub(r",(?=d[oae]s?\s)", ", ", t)  # caput,do CPC


def extrair(texto: str) -> tuple[list[Citacao], int]:
    """-> (citações atribuídas a um diploma, quantas citações ficaram sem diploma)."""
    texto = _normaliza(texto)
    dips = diplomas(texto)
    out, sem, pendentes = [], 0, []
    for m in CITACAO.finditer(texto):
        ids = _ids(m.group("corpo"))
        if not ids:
            continue
        fim = m.end()
        # 1) diploma logo depois: "art. 121 do CP", "arts. 33 e 41, ambos da Lei 11.343/2006"
        depois = next((d for d in dips if fim <= d[0] <= fim + JANELA
                       and re.fullmatch(r"[\s,]*(?:(?:todos|ambos|c/c|combinados?|e\s+seguintes|e\s+ss\.|e)[\s,]*)*(?:d[oae]s?\s+|,\s*)?(?:(?:mesm[oa]|referid[oa]|citad[oa]|novo|atual|vigente)\s+)?",
                                        texto[fim:d[0]], re.I)), None)
        # 2) diploma logo antes: "CC, arts. 421 e 422", "Lei 11.343/2006, art. 33"
        antes = next((d for d in reversed(dips) if d[1] <= m.start() and m.start() - d[1] <= 4
                      and re.fullmatch(r"[\s,(]*", texto[d[1]:m.start()])), None)
        alvo = depois or antes
        if not alvo:
            pendentes.append((m, ids))
            continue
        # citações sem diploma logo antes, ligadas por c/c / e / vírgula, herdam este diploma
        while pendentes and re.fullmatch(r"[\s,;]*(?:c/c|combinad[oa] com|e|bem como)?[\s,]*(?:[oa]s?\s+)?",
                                         texto[pendentes[-1][0].end():m.start()], re.I):
            pm, pids = pendentes.pop()
            out += [Citacao(alvo[2], i, pm.start(), texto[pm.start():alvo[1]].replace("\n", " ")[:200]) for i in pids]
        trecho = texto[max(0, m.start() - 10):max(fim, alvo[1]) + 5].replace("\n", " ")
        out += [Citacao(alvo[2], i, m.start(), trecho) for i in ids]
        sem += len(pendentes)
        pendentes = []
    return out, sem + len(pendentes)
