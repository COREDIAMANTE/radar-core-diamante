"""Regressões dos indicadores, sem rede."""
import datetime as dt
import unittest
import coletar_indicadores_2026 as m

CORTE = dt.date(2026, 12, 1)


class IndicadoresTest(unittest.TestCase):
    def ear(self):
        return [{"ear_data": "2026-11-29", "id_subsistema": s,
                 "ear_verif_subsistema_percentual": "57.20"} for s in ("SE", "S ", "NE", "N ")]

    def cvu(self):
        return [{"dat_iniciosemana": "2026-11-28", "dat_fimsemana": "2026-12-04",
                 "num_revisao": "0", "cod_usinaplanejamento": str(c),
                 "nom_usina": m.NOMES[c], "val_cvu": "400.25"} for c in m.CODIGOS.values()]

    def pld(self):
        return [{"DIA": (CORTE - dt.timedelta(days=i)).strftime("%d/%m/%Y"),
                 "SUBMERCADO": s, "PLD_MEDIA_DIA": "57.31"}
                for i in range(8) for s in m.PLD_SUBS]

    def test_ear_completo_e_sem_futuro(self):
        rows = self.ear() + [{"ear_data": "2026-12-02", "id_subsistema": "SE",
                              "ear_verif_subsistema_percentual": "99"}]
        self.assertEqual(m.resumo("ear", rows, CORTE)["data"], "2026-11-29")
        with self.assertRaises(ValueError):
            m.resumo("ear", self.ear()[:-1], CORTE)
        with self.assertRaises(ValueError):
            m.resumo("ear", self.ear() + self.ear()[:1], CORTE)

    def test_cmo_referencia_semanal(self):
        rows = [{"din_instante": "2026-12-04", "id_subsistema": s,
                 "val_cmomediasemanal": "8.48"} for s in m.SUBS]
        self.assertEqual(m.resumo("cmo", rows, CORTE)["data"], "2026-12-04")

    def test_cvu_sete_usinas(self):
        result = m.resumo("cvu", self.cvu(), CORTE)
        self.assertTrue(result["semana_vigente_no_corte"])
        self.assertEqual(len(result["dados"]), 7)
        self.assertIn(163, {x["codigo"] for x in result["dados"]})

    def test_cvu_rejeita_mistura_e_codigo_incompativel(self):
        rows = self.cvu()
        with self.assertRaises(ValueError):
            m.resumo("cvu", rows[:-1], CORTE)
        with self.assertRaises(ValueError):
            m.resumo("cvu", rows + [dict(rows[0], num_revisao="1")], CORTE)
        rows[0]["nom_usina"] = "OUTRA USINA"
        with self.assertRaises(ValueError):
            m.resumo("cvu", rows, CORTE)

    def test_pld_media_e_duplicatas(self):
        rows = self.pld()
        self.assertAlmostEqual(m.resumo("pld", rows, CORTE)["media_7_dias_anteriores"], 57.31)
        self.assertIsNone(m.resumo("pld", rows + [rows[-1]], CORTE)["media_7_dias_anteriores"])
        self.assertIsNone(m.resumo("pld", rows[:-1], CORTE)["media_7_dias_anteriores"])

    def test_competencias_na_virada(self):
        self.assertEqual(m.anos_necessarios(dt.date(2027, 1, 5)), [2026, 2027])
        self.assertEqual(m.anos_necessarios(dt.date(2027, 2, 1)), [2027])
        self.assertEqual(m.fonte_anual("pld", 2026), m.FONTES["pld"])

    def test_valores_invalidos(self):
        for value in ("NaN", "inf", "-1", "101"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                m.numero(value, 0, 100)


if __name__ == "__main__":
    unittest.main()
