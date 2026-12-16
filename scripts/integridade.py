"""Conferência local de proveniência e consistência, sem consultas de rede."""
import csv
import re
from urllib.parse import urlsplit

CLASSES = {"aceita": "accepted", "parcialmente aceita": "partial",
           "não aceita": "rejected", "fora do escopo": "out"}


def https(url):
    parts = urlsplit(url)
    return (parts.scheme == "https" and bool(parts.hostname)
            and parts.username is None and parts.password is None
            and not any(c.isspace() or c == chr(92) for c in url))


def conferir_rac(consulta):
    numeros = set()
    for p in consulta["propostas"]:
        if p.get("status") == "pending":
            if not p.get("item") or p.get("classificacao"):
                raise ValueError("Pendência sem assunto ou já classificada")
            continue
        numero = p.get("numeroRac")
        if type(numero) is not int or numero <= 0 or numero in numeros:
            raise ValueError("Número RAC ausente ou repetido na consulta")
        numeros.add(numero)
        if (consulta.get("fonteAnalise") != "RAC" or not re.match(
                r"^Diamante Geração de Energia\b", consulta.get("agente", ""), re.I)):
            raise ValueError("Conferir tabela oficial e autoria da contribuição")
        ref = p.get("referencia", "")
        if (not p.get("item", "").startswith(f"RAC {numero} | ")
                or not ref.startswith("RAC ") or re.search(r"\bcarta\b", ref, re.I)
                or not re.search(r"\b(linha|p\.)\s*\d+", ref)
                or not all(p.get(k, "").strip() for k in ("proposta", "resposta"))):
            raise ValueError(f"Comparativo sem referência específica ao RAC {numero}")
        status = CLASSES.get(p.get("classificacao", "").casefold())
        if not status or p.get("status") != status:
            raise ValueError(f"Classificação divergente no RAC {numero}")


def conferir_documentos(consulta, root):
    for doc in consulta.get("documentos", []):
        url = doc["url"]
        if https(url):
            continue
        path = (root / url).resolve()
        if not url.startswith("dados/") or not path.is_relative_to(root / "dados") or not path.is_file():
            raise ValueError("Documento local inexistente ou endereço inseguro")
        if path.name == "rac-cp013-2026-diamante.csv":
            with path.open(encoding="utf-8-sig", newline="") as arquivo:
                rows = list(csv.reader(arquivo, delimiter=";"))[1:]
            expected = [[str(p["numeroRac"]), p["item"].split(" | ", 1)[1],
                         p["proposta"], p["classificacao"], p["resposta"], p["referencia"]]
                        for p in consulta["propostas"] if p["status"] != "pending"]
            if rows != expected:
                raise ValueError("Extrato CSV divergente da tabela do painel")
