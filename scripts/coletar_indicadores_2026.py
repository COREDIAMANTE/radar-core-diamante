#!/usr/bin/env python3
"""Coleta para conferência editorial; nunca altera o HTML publicado."""
import csv
import datetime as dt
import io
import json
import math
import unicodedata
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlencode, urlsplit
from zoneinfo import ZoneInfo

FONTES = {
 "cvu":"https://ons-aws-prod-opendata.s3.amazonaws.com/dataset/cvu_usitermica_se/CVU_USINA_TERMICA_2026.csv",
 "cmo":"https://ons-aws-prod-opendata.s3.amazonaws.com/dataset/cmo_se/CMO_SEMANAL_2026.csv",
 "ear":"https://ons-aws-prod-opendata.s3.amazonaws.com/dataset/ear_subsistema_di/EAR_DIARIO_SUBSISTEMA_2026.csv",
 "pld":"https://pda-download.ccee.org.br/T09SGpnfRN-2ZaeWfHgrMw/content",
}
# Descoberta oficial dos recursos posteriores a 2026; sem inventar URLs.
DATASETS = {"cvu": ("https://dados.ons.org.br", "cvu-usitermica"), "cmo": ("https://dados.ons.org.br", "cmo-semanal"), "ear": ("https://dados.ons.org.br", "ear-diario-por-subsistema"), "pld": ("https://dadosabertos.ccee.org.br", "pld_media_diaria")}

def anos_necessarios(corte):
    return sorted({corte.year, (corte - dt.timedelta(days=8)).year})

def fonte_anual(nome, ano):
    if ano == 2026:
        return FONTES[nome]
    host, dataset = DATASETS[nome]
    req = Request(host + "/api/3/action/package_show?" + urlencode({"id": dataset}), headers={"User-Agent": "RadarCORE/2.0", "Accept": "application/json"})
    with urlopen(req, timeout=32) as response:
        meta = json.load(response)
    if not meta.get("success"):
        raise ValueError("Consulta CKAN sem sucesso")
    resources = [r for r in meta["result"]["resources"] if str(ano) in ((r.get("name") or "") + " " + (r.get("url") or "")) and (r.get("format") or "").upper() == "CSV" and urlsplit(r.get("url") or "").scheme == "https"]
    if not resources:
        raise ValueError(f"Recurso oficial {nome}/{ano} ainda não localizado")
    return max(resources, key=lambda r: (r.get("last_modified") or r.get("created") or "", r["url"]))["url"]

CODIGOS={"Jorge Lacerda A1":26,"Jorge Lacerda A2":27,"Jorge Lacerda B":25,"Jorge Lacerda C":24,"Pecém I":167,"Pecém II":163,"Itaqui":176}

NOMES = {26: "J.LAC. A1", 27: "J.LAC. A2", 25: "J.LACER. B",
         24: "J.LACER. C", 167: "P.PECEM1", 163: "P.PECEM2", 176: "P. ITAQUI"}
SUBS = {"N", "NE", "S", "SE"}
PLD_SUBS = {"NORDESTE", "NORTE", "SUDESTE", "SUL"}
LIMIT = 25_000_000
ROOT = Path(__file__).resolve().parents[1]


def data(valor):
    s = str(valor).strip()[:10]
    try:
        return dt.date.fromisoformat(s)
    except ValueError:
        return dt.datetime.strptime(s, "%d/%m/%Y").date()


def numero(valor, minimo=None, maximo=None):
    x = float(str(valor).strip().replace(",", "."))
    if not math.isfinite(x) or (minimo is not None and x < minimo) or (maximo is not None and x > maximo):
        raise ValueError(f"Valor fora do domínio: {valor}")
    return x


def normalizar(valor):
    return "".join(c for c in unicodedata.normalize("NFKD", str(valor).upper())
                   if c.isalnum() and not unicodedata.combining(c))


def ler(nome, url):
    req = Request(url, headers={"User-Agent": "RadarCORE/2.0", "Accept": "text/csv,*/*"})
    with urlopen(req, timeout=32) as response:
        raw = response.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError("CSV excede limite; arquivo não foi analisado parcialmente")
    txt = raw.decode("utf-8-sig")
    dialect = csv.Sniffer().sniff(txt[:8192], delimiters=";,\t")
    reader = csv.DictReader(io.StringIO(txt), dialect=dialect)
    if not reader.fieldnames or len(reader.fieldnames) < 3 or len(set(reader.fieldnames)) != len(reader.fieldnames):
        raise ValueError("Cabeçalho CSV inválido")
    rows = list(reader)
    if not rows or any(None in row or any(v is None for v in row.values()) for row in rows):
        raise ValueError("CSV vazio ou com linhas truncadas")
    return rows


def grupo_unico(rows, campo, esperados):
    grupo = {}
    for row in rows:
        key = str(row[campo]).strip().upper()
        if key in grupo:
            raise ValueError(f"Registro duplicado: {key}")
        grupo[key] = row
    if set(grupo) != esperados:
        raise ValueError(f"Grupo incompleto ou inesperado: {sorted(grupo)}")
    return grupo


def resumo(nome, rows, corte=None):
    corte = corte or dt.datetime.now(ZoneInfo("America/Sao_Paulo")).date()
    if not rows:
        raise ValueError("Sem registros")
    if nome in ("ear", "cmo"):
        campo, medida = (("ear_data", "ear_verif_subsistema_percentual") if nome == "ear"
                         else ("din_instante", "val_cmomediasemanal"))
        # CMO é uma referência semanal (sexta-feira), não observação diária.
        limite = corte if nome == "ear" else corte + dt.timedelta(days=(4 - corte.weekday()) % 7)
        valid = [(data(x[campo]), x) for x in rows if data(x[campo]) <= limite]
        ultima = max(d for d, _ in valid)
        grupo = grupo_unico((x for d, x in valid if d == ultima), "id_subsistema", SUBS)
        return {"data": ultima.isoformat(), "dados": [
            {"subsistema": s, "valor": str(numero(grupo[s][medida], 0, 100 if nome == "ear" else None))}
            for s in ("SE", "S", "NE", "N")]}
    if nome == "cvu":
        valid = [(data(x["dat_iniciosemana"]), int(x["num_revisao"]), x)
                 for x in rows if data(x["dat_iniciosemana"]) <= corte]
        inicio, revisao = max((d, r) for d, r, _ in valid)
        if revisao < 0:
            raise ValueError("Revisão negativa")
        codes = {str(v) for v in CODIGOS.values()}
        matches = [x for d, r, x in valid if (d, r) == (inicio, revisao)
                   and str(x["cod_usinaplanejamento"]).strip() in codes]
        grupo = grupo_unico(matches, "cod_usinaplanejamento", codes)
        fins = {data(x["dat_fimsemana"]) for x in grupo.values()}
        if len(fins) != 1 or next(iter(fins)) != inicio + dt.timedelta(days=6):
            raise ValueError("CVUs com semanas operativas incompatíveis")
        fim = next(iter(fins))
        result = []
        for nome_ativo, codigo in CODIGOS.items():
            row = grupo[str(codigo)]
            if normalizar(row["nom_usina"]) != normalizar(NOMES[codigo]):
                raise ValueError(f"Nome incompatível com código ONS {codigo}: {row['nom_usina']}")
            result.append({"ativo": nome_ativo, "codigo": codigo, "nome": row["nom_usina"],
                           "valor": str(numero(row["val_cvu"], 0))})
        return {"inicio": inicio.isoformat(), "revisao": revisao, "fim": fim.isoformat(),
                "semana_vigente_no_corte": inicio <= corte <= fim, "dados": result}
    if nome == "pld":
        valid = [(data(x["DIA"]), x) for x in rows if data(x["DIA"]) <= corte]
        ultima = max(d for d, _ in valid)
        dia = grupo_unico((x for d, x in valid if d == ultima), "SUBMERCADO", PLD_SUBS)
        week = [(d, x) for d, x in valid if 1 <= (ultima - d).days <= 7]
        expected = {(ultima - dt.timedelta(days=i), s) for i in range(1, 8) for s in PLD_SUBS}
        actual = {(d, x["SUBMERCADO"].strip().upper()) for d, x in week}
        complete = len(week) == 28 and actual == expected
        avg = sum(numero(x["PLD_MEDIA_DIA"], 0) for _, x in week) / 28 if complete else None
        return {"data": ultima.isoformat(), "media_7_dias_status": "completa" if complete else "incompleta_ou_duplicada",
                "periodo_media": [(ultima - dt.timedelta(days=7)).isoformat(),
                                  (ultima - dt.timedelta(days=1)).isoformat()],
                "dados": [{"submercado": s, "valor": str(numero(dia[s]["PLD_MEDIA_DIA"], 0))}
                          for s in sorted(PLD_SUBS)],
                "media_7_dias_anteriores": round(avg, 4) if avg is not None else None,
                "amostras_media": len(week)}
    raise ValueError(f"Indicador desconhecido: {nome}")


def main():
    out = {"coleta": "GitHub Actions; CSV oficiais; conferência editorial obrigatória",
           "executado_em": dt.datetime.now(ZoneInfo("America/Sao_Paulo")).isoformat()}
    failed = False
    corte = dt.datetime.now(ZoneInfo("America/Sao_Paulo")).date()
    for name in FONTES:
        urls = []
        try:
            rows = []
            for ano in anos_necessarios(corte):
                url = fonte_anual(name, ano)
                if url not in urls:
                    urls.append(url)
                    rows.extend(ler(name, url))
            result = resumo(name, rows, corte)
            out[name] = {"fonte": urls[-1], "fontes": urls, "linhas": len(rows), **result}
            if result.get("media_7_dias_status") == "incompleta_ou_duplicada" or result.get("semana_vigente_no_corte") is False:
                out[name]["alerta"] = "Cobertura insuficiente para atualização; preservar referência anterior"
                failed = True
        except Exception as exc:
            out[name] = {"fontes": urls, "erro": str(exc)[:250]}
            failed = True
    out["status"] = "parcial" if failed else "coleta_conferida_estruturalmente"
    print(json.dumps(out, ensure_ascii=False))
    f = ROOT / "dados/auditoria/indicadores_2026_execucao.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
