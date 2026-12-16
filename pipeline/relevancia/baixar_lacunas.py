"""Baixa do Planalto as normas citadas que faltam no corpus (triagem/relevancia_lacunas.jsonl).

Os índices do Planalto não listam essas normas (DL 1 a 292 de 1965-67, decretos antigos),
então o scraper Go nunca as viu. Aqui a URL é adivinhada pelos padrões do próprio Planalto
e validada pelo número no cabeçalho da página. Se o Planalto não tem a norma, o texto vem do
site da Câmara (legin, versão atualizada), achado pelo LexML, com sufixo _camara no nome do arquivo.

O Planalto só responde com User-Agent completo de navegador; "Mozilla/5.0" sozinho fica sem resposta.
"""

import http.client
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
BASE = "https://www.planalto.gov.br/ccivil_03/"
SAIDA = RAIZ / "downloads" / "lacunas_html"
INDICE = RAIZ / "downloads" / "lacunas.json"
PAUSA = 1.5
CABECALHOS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "pt-BR,pt;q=0.9",
}
ATOS = [(2004, 2006), (2007, 2010), (2011, 2014), (2015, 2018), (2019, 2022), (2023, 2026)]


def _faixa(ano, faixas):
    for a, b in faixas:
        if a <= ano <= b:
            return f"{a}-{b}"
    return None


def candidatos(tipo, ano, n):
    """URLs prováveis, da mais para a menos comum no índice do Planalto."""
    urls = []
    if tipo == "decreto.lei":
        pastas = ["", "1965-1988/" if ano >= 1965 else "1937-1946/"]
        for p in pastas:
            for nome in (f"Del{n:04d}", f"del{n:04d}", f"Del{n}", f"del{n}"):
                urls.append(f"decreto-lei/{p}{nome}.htm")
    elif tipo == "decreto":
        faixa = _faixa(ano, [(1950, 1969), (1970, 1979), (1980, 1989), (1990, 1994)])
        ato = _faixa(ano, ATOS)
        if ato:
            urls += [f"_ato{ato}/{ano}/decreto/D{n}.htm", f"_ato{ato}/{ano}/decreto/d{n}.htm"]
        if 1995 <= ano <= 2003:
            urls += [f"decreto/{ano}/D{n}.htm", f"decreto/{ano}/d{n}.htm"]
        if faixa:
            urls += [f"decreto/{faixa}/D{n}.htm", f"decreto/{faixa}/d{n}.htm"]
        urls += [f"decreto/Antigos/D{n}.htm", f"decreto/antigos/d{n}.htm", f"decreto/D{n}.htm", f"decreto/d{n}.htm"]
        if ano < 1950:
            urls += [f"decreto/1930-1949/D{n}.htm", f"decreto/1930-1949/d{n}.htm"]
    elif tipo == "lei":
        ato = _faixa(ano, ATOS)
        faixa = _faixa(ano, [(1930, 1949), (1950, 1969), (1970, 1979), (1980, 1988)])
        if ato:
            urls += [f"_ato{ato}/{ano}/lei/L{n}.htm", f"_ato{ato}/{ano}/lei/l{n}.htm"]
        if ano < 1889:
            urls += [f"leis/lim/LIM{n}.htm", f"leis/lim/lim{n}.htm"]
        if faixa:
            urls += [f"leis/{faixa}/L{n}.htm", f"leis/{faixa}/l{n}.htm"]
        urls += [f"leis/L{n}.htm", f"leis/l{n}.htm", f"leis/{ano}/L{n}.htm"]
    elif tipo == "decreto.legislativo":
        urls += [f"congresso/dlg/dlg-{n}-{ano}.htm", f"congresso/DLG/DLG-{n}-{ano}.htm", f"congresso/dlg/DLG{n}-{ano}.htm"]
    return [BASE + u for u in urls]


def numero_no_cabecalho(html, n):
    """O número aparece nos primeiros 4 mil caracteres de texto, com ou sem ponto de milhar."""
    texto = re.sub(r"<[^>]+>", " ", html)
    texto = re.sub(r"\s+", " ", texto)[:4000]
    formas = {str(n), f"{n:,}".replace(",", ".")}
    return any(re.search(rf"(?<![\d.]){re.escape(f)}(?![\d])", texto) for f in formas)


def baixar(url):
    req = urllib.request.Request(url, headers=CABECALHOS)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException):
        return 0, b""


PREFIXO = {"decreto.lei": "Del{:04d}", "decreto": "D{}", "lei": "L{}", "decreto.legislativo": "DLG{}"}


def camara(urn, n):
    """Plano B: texto da Câmara (legin), achado pela página da URN no LexML. Versão atualizada, ou a original.

    O endpoint de texto do normas.leg.br (api/binario) devolve 404; o LexML aponta para a Câmara.
    Devolve (url, bytes) ou None.
    """
    status, corpo = baixar("https://www.lexml.gov.br/urn/" + urn)
    time.sleep(PAUSA)
    if status != 200:
        return None
    links = re.findall(r'href="(https?://www2\.camara\.(?:gov|leg)\.br/legin/[^"]+?)-norma-pe\.html"', corpo.decode("utf-8", "replace"))
    for base in dict.fromkeys(links):
        base = base.replace("camara.gov.br", "camara.leg.br").replace("http://", "https://")
        for sufixo in ("-normaatualizada-pe.html", "-publicacaooriginal-1-pe.html"):
            url = base + sufixo
            status, corpo = baixar(url)
            time.sleep(PAUSA)
            if status == 200 and numero_no_cabecalho(corpo.decode("utf-8", "replace"), n):
                return url, corpo
    return None


def main(minimo=1, so_camara=False):
    lacunas = [json.loads(l) for l in open(RAIZ / "triagem" / "relevancia_lacunas.jsonl")]
    lacunas = [x for x in lacunas if x["total"] >= minimo]
    indice = json.loads(INDICE.read_text()) if INDICE.exists() else []
    feitos = {i["urn"] for p in indice for i in p["itens"]}
    por_tipo = {p["periodo"]: p for p in indice}
    falhas = []
    for x in lacunas:
        urn = x["chave"]
        if urn in feitos:
            continue
        _, _, _, _, tipo, data_num = urn.split(":")
        data, num = data_num.split(";")
        ano, n = int(data[:4]), int(re.sub(r"\D", "", num) or 0)
        achou, status = None, None
        for url in ([] if so_camara else candidatos(tipo, ano, n)):
            status, corpo = baixar(url)
            time.sleep(PAUSA)
            if status == 0:
                print("sem resposta do Planalto; parando", file=sys.stderr)
                break
            if status == 200 and len(corpo) > 2000 and numero_no_cabecalho(corpo.decode("latin-1"), n):
                achou = (url, corpo)
                break
        fonte = "planalto"
        if not achou and status != 0:
            achou = camara(urn, n)
            fonte = "camara"
            if achou:
                achou = (achou[0], achou[1], PREFIXO[tipo].format(n) + "_camara.html")
        if not achou:
            falhas.append(urn)
            print(f"não achou {urn} ({x['total']} processos)", flush=True)
            if status == 0:
                break
            continue
        url, corpo = achou[0], achou[1]
        pasta = SAIDA / tipo
        pasta.mkdir(parents=True, exist_ok=True)
        arquivo = pasta / (achou[2] if len(achou) > 2 else url.rsplit("/", 1)[1])
        arquivo.write_bytes(corpo)
        p = por_tipo.setdefault(tipo, {"periodo": tipo, "url": "", "itens": []})
        p["itens"].append({"numero": str(n), "data": data, "url": url, "titulo": x.get("nome") or "", "urn": urn, "fonte": fonte,
                           "arquivo": str(arquivo.relative_to(RAIZ / "downloads"))})
        INDICE.write_text(json.dumps(list(por_tipo.values()), ensure_ascii=False, indent=1))
        print(f"ok {urn} -> {url} ({fonte})", flush=True)
    print(json.dumps({"baixadas": sum(len(p["itens"]) for p in por_tipo.values()), "nao_achadas": len(falhas)}))


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--so-camara"]
    main(int(args[0]) if args else 1, "--so-camara" in sys.argv)
