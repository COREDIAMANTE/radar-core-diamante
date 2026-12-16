import json
import unittest
from pathlib import Path
from integridade import conferir_rac, https


class IntegridadeTest(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[1] / "dados/contribuicoes.json"
        self.cp = next(c for c in json.loads(path.read_text(encoding="utf-8"))["consultas"]
                       if c["id"] == "aneel-030-2026")

    def test_duplicata_com_outro_titulo(self):
        p = self.cp["propostas"][0]
        self.cp["propostas"].append(dict(p, item=p["item"] + " (outra redação)"))
        with self.assertRaises(ValueError):
            conferir_rac(self.cp)

    def test_sem_confirmacao(self):
        self.cp["propostas"] = [dict(item="Aguardando tabela", status="pending")]
        conferir_rac(self.cp)

    def test_fonte_e_autoria(self):
        for key, value in [("agente", "Associação"), ("fonteAnalise", "Carta")]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                conferir_rac({**self.cp, key: value})

    def test_referencia_e_classificacao(self):
        p = self.cp["propostas"][0]
        for key, value in [("referencia", "Carta"), ("classificacao", "Aceita e rejeitada")]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                conferir_rac(dict(self.cp, propostas=[{**p, key: value}]))

    def test_urls(self):
        self.assertTrue(https("https://www.gov.br/aneel"))
        for url in ("http://example.org", "https://user@example.org", "javascript:void(0)"):
            self.assertFalse(https(url))
