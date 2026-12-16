"""Resolve as URNs pendentes (normas que só apareceram no texto) nos bancos de relevância.

Uso: python3 resolver_urns.py   (usa o cache do Senado em dados/relevancia/cache_senado)
"""
from carregar_stj import DADOS, abrir, resolver_urns
from urn import Senado

if __name__ == "__main__":
    senado = Senado(DADOS / "cache_senado")
    for nome in ("relevancia.sqlite", "relevancia_djen.sqlite"):
        if (DADOS / nome).exists():
            print(nome, resolver_urns(abrir(DADOS / nome), senado))
