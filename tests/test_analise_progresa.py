import unittest

import numpy as np
import pandas as pd

from analise_progresa import (
    CARACTERISTICAS, balanceamento, construir_coorte, estimar_efeitos,
    icc_e_tamanho, teste_permutacao as permutar,
)


class TestAnaliseProgresa(unittest.TestCase):
    def test_coorte_usa_base_e_preserva_perda(self):
        linhas = [
            # A segunda criança não aparece em 1998; a terceira não era elegível em 1997.
            (10, 97, "pobre", 7, 1, 1), (10, 98, "pobre", 8, 1, 2),
            (11, 97, "pobre", 12, 0, 4), (12, 97, "no pobre", 9, 1, 3),
            (12, 98, "pobre", 10, 1, 4),
        ]
        painel = pd.DataFrame(linhas, columns=["folnum", "year", "poor", "age", "sc", "grc"])
        painel = painel.assign(village=1, T=1, hohedu=3, fam_n=5, dist_sec=1, indig=0)
        coorte = construir_coorte(painel).set_index("folnum")
        self.assertEqual(list(coorte.index), [10, 11])
        self.assertEqual((coorte.loc[10, "grc_97"], coorte.loc[10, "grc"]), (1, 2))
        self.assertEqual(coorte.loc[10, "age_97"], 7)
        self.assertTrue(pd.isna(coorte.loc[11, "sc"]))
        self.assertEqual(coorte.loc[11, "sc_97"], 0)

    def test_inferencia_usa_o_denominador_do_desfecho_e_da_formula(self):
        rng = np.random.default_rng(7)
        vilas = np.repeat(np.arange(16), 5)
        dados = pd.DataFrame({"village": vilas, "T": vilas % 2, "grc": rng.normal(size=80)})
        for v in ("grc", *CARACTERISTICAS):
            dados[f"{v}_97"] = rng.normal(size=80)
        dados.loc[0, "grc"] = np.nan
        dados.loc[1, "age_97"] = np.nan
        esperado = dados.groupby("T")["grc"].mean().diff().iloc[-1]
        modelos = estimar_efeitos(dados, "grc")
        self.assertEqual(modelos["crianças"].tolist(), [79, 78, 78])
        self.assertAlmostEqual(modelos.iloc[0]["efeito"], esperado)
        tabela = balanceamento(dados, ["age_97", "grc_97"])
        self.assertEqual(tabela.loc["age_97", "N controle"], 39)
        self.assertEqual(tabela.loc["grc_97", "N controle"], 40)
        observado, nulos, p = permutar(dados, "grc", 99, 123)
        self.assertAlmostEqual(observado, esperado)
        np.testing.assert_array_equal(nulos, permutar(dados, "grc", 99, 123)[1])
        self.assertGreaterEqual(p, 1 / 100)

    def test_icc_unitaria_quando_nao_ha_variacao_interna(self):
        dados = pd.DataFrame({"village": [1, 1, 2, 2, 2], "grc_97": [1, 1, 4, 4, 4]})
        rho, media, cv = icc_e_tamanho(dados, "grc_97")
        self.assertAlmostEqual(rho, 1)
        self.assertEqual(media, 2.5)
        self.assertAlmostEqual(cv, 0.2)


if __name__ == "__main__":
    unittest.main()
