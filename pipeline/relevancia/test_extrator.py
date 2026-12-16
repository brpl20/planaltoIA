import unittest

from extrator import extrair

CPC, CP, CC, CF = "FED LEI 13105 2015", "FED DEL 2848 1940", "FED LEI 10406 2002", "FED CFB * 1988"


def cits(texto):
    return [(c.chave, c.dispositivo) for c in extrair(texto)[0]]


class TestExtrator(unittest.TestCase):
    def test_variantes_do_mesmo_dispositivo(self):
        for t in ("art. 121 do CP", "Art. 121 do Código Penal", "artigo 121 do Código Penal",
                  "ART. 121 DO CÓDIGO PENAL", "CP, art. 121"):
            self.assertEqual(cits(t), [(CP, "art121")], t)

    def test_paragrafo_inciso_alinea(self):
        self.assertEqual(cits("art. 121, § 2º, IV, do CP"), [(CP, "art121_par2_inc4")])
        self.assertEqual(cits("art. 5º, XXXV, da CF"), [(CF, "art5_cpt_inc35")])
        self.assertEqual(cits('artigo 105, inciso III, alíneas "a" e "c", da Constituição Federal'),
                         [(CF, "art105_cpt_inc3_ali1"), (CF, "art105_cpt_inc3_ali3")])
        self.assertEqual(cits("art. 105, III, a e c, da CF"),
                         [(CF, "art105_cpt_inc3_ali1"), (CF, "art105_cpt_inc3_ali3")])
        self.assertEqual(cits("art. 1.022, parágrafo único, do CPC"), [(CPC, "art1022_par1u")])

    def test_listas(self):
        self.assertEqual(cits("arts. 421, 421-A e 422 do Código Civil"),
                         [(CC, "art421"), (CC, "art421-1"), (CC, "art422")])
        self.assertEqual(cits("art. 85, §§ 2º e 11, do CPC"), [(CPC, "art85_par2"), (CPC, "art85_par11")])
        self.assertEqual(cits("arts. 489, § 1º, IV, e 1.022 do CPC"), [(CPC, "art489_par1_inc4"), (CPC, "art1022")])

    def test_diploma_compartilhado_por_cc(self):
        self.assertEqual(cits("art. 994, VIII, c/c os arts. 1.003, § 5º, 1.042, caput, e 219, caput, todos do CPC/2015"),
                         [(CPC, "art994_cpt_inc8"), (CPC, "art1003_par5"), (CPC, "art1042"), (CPC, "art219")])

    def test_lei_numerada(self):
        for t in ("art. 41 da Lei nº 11.343/2006", "art. 41 da Lei n. 11.343, de 23 de agosto de 2006",
                  "art. 41 da Lei 11.343/06", "art. 41 da Lei de Drogas"):
            self.assertEqual(cits(t), [("FED LEI 11343 2006", "art41")], t)
        self.assertEqual(cits("art. 3º da Lei Complementar 118/2005"), [("FED LCP 118 2005", "art3")])
        self.assertEqual(cits("art. 10-A, § 2º, da Lei nº 10.522/2002"), [("FED LEI 10522 2002", "art10-1_par2")])

    def test_codigos_antigos(self):
        self.assertEqual(cits("art. 1.015 do CPC/73"), [("FED LEI 5869 1973", "art1015")])
        self.assertEqual(cits("art. 177 do CC/1916"), [("FED LEI 3071 1916", "art177")])

    def test_texto_sujo_do_pdf(self):
        self.assertEqual(cits("nos termos doart. 219, caput,do CPC"), [(CPC, "art219")])
        self.assertEqual(cits("artigo 567do CPP"), [("FED DEL 3689 1941", "art567")])

    def test_sem_diploma_nao_atribui(self):
        c, sem = extrair("Art. 41. O indiciado ou acusado que colaborar")
        self.assertEqual((c, sem), ([], 1))
        self.assertEqual(cits("cf. art. 5º da lei"), [])  # 'cf.' (confira) não é a Constituição

    def test_lei_estadual_nao_vira_federal(self):
        for t in ("art. 2º da Lei Estadual nº 6.374/89", "art. 2º da Lei paulista nº 6.374/1989",
                  "art. 2º da Lei 6.374/1989, do Estado de São Paulo"):
            self.assertEqual(cits(t), [("LOC LEI 6374 1989", "art2")], t)

    def test_regimento_interno(self):
        self.assertEqual(cits("art. 253, parágrafo único, inciso I, do Regimento Interno desta Corte"),
                         [("FED RGI * 1989", "art253_par1u_inc1")])


if __name__ == "__main__":
    unittest.main()
