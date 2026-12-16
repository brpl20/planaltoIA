import unittest

from stj_refs import dispositivos, parse

EXEMPLO = """LEG:FED SUM:****** ANO:****
*****  SUM(STJ)    SÚMULA DO SUPERIOR TRIBUNAL DE JUSTIÇA
        SUM:000083 SUM:000182,LEG:FED DEL:002848 ANO:1940
*****  CP-40    CÓDIGO PENAL
        ART:00065 INC:00003 LET:D,LEG:FED CFB:****** ANO:1988
*****  CF-1988    CONSTITUIÇÃO FEDERAL DE 1988
        ART:00105 INC:00003 LET:A LET:C,LEG:FED RGI:****** ANO:1989
*****  RISTJ-89    REGIMENTO INTERNO DO SUPERIOR TRIBUNAL DE JUSTIÇA
        ART:0257A PAR:00001,LEG:FED DEL:003689 ANO:1941
*****  CPP-41    CÓDIGO DE PROCESSO PENAL
        ART:00654 PAR:00002
(CONFISSÃO - PARCIAL OU QUALIFICADA - ATENUAÇÃO DA PENA)
   STJ - <<HC 350956>>-SC,
         <<AgRg no AREsp 1637220>>-SP"""


class TestParse(unittest.TestCase):
    def test_blocos_e_chaves(self):
        refs = parse(EXEMPLO)
        self.assertEqual([r.chave for r in refs],
                         ["FED SUM * *", "FED DEL 2848 1940", "FED CFB * 1988", "FED RGI * 1989", "FED DEL 3689 1941"])
        self.assertEqual(refs[1].sigla, "CP-40")
        self.assertEqual(refs[1].nome, "CÓDIGO PENAL")

    def test_dispositivos(self):
        d = {r.chave: r.dispositivos for r in parse(EXEMPLO)}
        self.assertEqual(d["FED SUM * *"], ["sum83", "sum182"])
        self.assertEqual(d["FED DEL 2848 1940"], ["art65_cpt_inc3_ali4"])
        self.assertEqual(d["FED CFB * 1988"], ["art105_cpt_inc3_ali1", "art105_cpt_inc3_ali3"])
        self.assertEqual(d["FED RGI * 1989"], ["art257-1_par1"])
        self.assertEqual(d["FED DEL 3689 1941"], ["art654_par2"])

    def test_norma_sem_dispositivo(self):
        r = parse("LEG:FED LEI:013105 ANO:2015\n*****  CPC-15    CÓDIGO DE PROCESSO CIVIL DE 2015")[0]
        self.assertEqual((r.chave, r.dispositivos), ("FED LEI 13105 2015", []))

    def test_estadual_com_uf(self):
        r = parse("LEG:EST LEI:010261 ANO:1999 UF:SP\n        ART:00001")[0]
        self.assertEqual((r.chave, r.dispositivos), ("EST LEI 10261 1999 SP", ["art1"]))

    def test_sem_referencias(self):
        self.assertEqual(parse(None), [])
        self.assertEqual(parse("[]"), [])


class TestDispositivos(unittest.TestCase):
    def test_artigo_inteiro(self):
        self.assertEqual(dispositivos("ART:01022"), ["art1022"])

    def test_paragrafo_unico(self):
        self.assertEqual(dispositivos("ART:00009 PAR:ÚNICO"), ["art9_par1u"])

    def test_inciso_de_paragrafo(self):
        self.assertEqual(dispositivos("ART:00121 PAR:00002 INC:00004"), ["art121_par2_inc4"])

    def test_linha_quebrada_continua_o_artigo_anterior(self):
        # "...ART:00573\n INC:00001 ART:00574": o INC pertence ao 573.
        self.assertEqual(dispositivos("ART:00573\n        INC:00001 ART:00574"), ["art573_cpt_inc1", "art574"])

    def test_irmaos_em_niveis_diferentes(self):
        self.assertEqual(dispositivos("ART:00005 INC:00035 INC:00055 PAR:00002"),
                         ["art5_cpt_inc35", "art5_cpt_inc55", "art5_par2"])

    def test_sem_repeticao(self):
        self.assertEqual(dispositivos("ART:00001 ART:00001"), ["art1"])


if __name__ == "__main__":
    unittest.main()
