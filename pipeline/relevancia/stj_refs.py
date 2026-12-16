"""Parser do campo `referencias` dos espelhos de acórdãos do STJ.

Formato (um bloco por norma, separados por vírgula antes de `LEG:`):

    LEG:FED DEL:002848 ANO:1940
    *****  CP-40    CÓDIGO PENAL
            ART:00065 INC:00003 LET:D
            ART:00121 PAR:00002 INC:00004

Os dispositivos formam um fluxo de tokens: cada ART (ou SUM) abre um dispositivo novo;
PAR/INC/LET/ITEM/NUM descem na hierarquia; um token no mesmo nível ou acima de outro já
usado fecha o dispositivo atual e abre um irmão (`LET:A LET:C` = duas alíneas).
Saída do dispositivo no padrão de id do LexML/normas.leg.br: art65_cpt_inc3_ali4, art1022_par1u.
"""
import re
from dataclasses import dataclass, field

CABECALHO = re.compile(r"^LEG:([A-Z]+) ([A-Z]+):([0-9*]+) ANO:([0-9*]{4})(?: UF:([A-Z]{2}))?")
NOME = re.compile(r"^\*{5}\s+(\S+)\s+(.+)$", re.M)
TOKEN = re.compile(r"\b(ART|SUM|PAR|INC|LET|ITEM|NUM):([0-9A-ZÚ]+)\b")
NIVEL = {"ART": 0, "SUM": 0, "PAR": 1, "INC": 2, "LET": 3, "ITEM": 4, "NUM": 4}


@dataclass
class Referencia:
    esfera: str            # FED, EST, MUN, INT
    tipo: str              # LEI, DEL, LCP, CFB, SUM, RGI...
    numero: str | None     # sem zeros à esquerda; None quando o STJ manda ******
    ano: str | None
    uf: str | None = None
    sigla: str = ""        # CPC-15, CP-40...
    nome: str = ""
    dispositivos: list[str] = field(default_factory=list)  # vazio = norma citada sem dispositivo

    @property
    def chave(self) -> str:
        """Chave estável da norma no vocabulário do STJ: 'FED LEI 13105 2015'."""
        partes = [self.esfera, self.tipo, self.numero or "*", self.ano or "*"]
        return " ".join(partes + ([self.uf] if self.uf else []))


def _sem_zeros(v: str) -> str:
    return v.lstrip("0") or "0"


def _segmento(nivel: str, valor: str) -> str:
    if nivel == "ART":
        m = re.fullmatch(r"0*(\d+)([A-Z]?)", valor)
        if not m:
            return f"art{valor.lower()}"
        n, letra = m.groups()
        return f"art{n}" + (f"-{ord(letra) - 64}" if letra else "")
    if nivel == "SUM":
        return f"sum{_sem_zeros(valor)}"
    if nivel == "PAR":
        return "par1u" if valor.startswith("ÚNICO") or valor == "UNICO" else f"par{_sem_zeros(valor)}"
    if nivel == "INC":
        return f"inc{_sem_zeros(valor)}"
    if nivel == "LET":
        return f"ali{ord(valor[0]) - 64}" if valor.isalpha() else f"ali{_sem_zeros(valor)}"
    return f"ite{_sem_zeros(valor)}"  # ITEM, NUM


def _para_id(caminho: list[tuple[str, str]]) -> str:
    segs = [_segmento(n, v) for n, v in caminho]
    niveis = [n for n, _ in caminho]
    # Inciso/alínea direto no artigo pertencem ao caput: art65_cpt_inc3.
    if niveis[0] == "ART" and len(niveis) > 1 and niveis[1] in ("INC", "LET", "ITEM", "NUM"):
        segs.insert(1, "cpt")
    return "_".join(segs)


def dispositivos(texto: str) -> list[str]:
    """Fluxo de tokens -> ids de dispositivo (só as folhas, sem repetição, na ordem)."""
    saida, atual = [], []

    def fecha():
        if atual and atual[0][0] in ("ART", "SUM"):
            i = _para_id(atual)
            if i not in saida:
                saida.append(i)

    for nivel, valor in TOKEN.findall(texto):
        n = NIVEL[nivel]
        if n == 0:
            fecha()
            atual = [(nivel, valor)]
        elif atual and NIVEL[atual[-1][0]] < n:
            atual.append((nivel, valor))
        else:
            fecha()
            atual = [p for p in atual if NIVEL[p[0]] < n] + [(nivel, valor)]
    fecha()
    return saida


def parse(referencias: str | None) -> list[Referencia]:
    if not referencias:
        return []
    out = []
    for bloco in re.split(r"(?:^|,)(?=LEG:[A-Z]+ [A-Z]+:)", referencias):
        m = CABECALHO.match(bloco)
        if not m:
            continue
        esfera, tipo, num, ano, uf = m.groups()
        # A seção de jurisprudência citada começa numa linha "(...)" seguida de "<<...>>"; cortar
        # em "\n   STJ - " / "\n   STF - " evita ler tokens de lá (na prática não há, mas é barato).
        corpo = re.split(r"\n\s+ST[JF] - ", bloco[m.end():])[0]
        nome = NOME.search(corpo)
        out.append(Referencia(
            esfera=esfera, tipo=tipo,
            numero=None if "*" in num else _sem_zeros(num),
            ano=None if "*" in ano else ano, uf=uf,
            sigla=nome.group(1) if nome else "",
            nome=re.sub(r"\s+", " ", nome.group(2)).strip() if nome else "",
            dispositivos=dispositivos(corpo),
        ))
    return out
