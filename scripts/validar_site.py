#!/usr/bin/env python3
"""Validação estática, sem rede, antes da publicação do Radar CORE."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
import json
import re
import sys
import ast
import shutil
import subprocess

from integridade import conferir_rac, conferir_documentos, https

ROOT = Path(__file__).resolve().parents[1]

PAGES = [ROOT / "index.html", ROOT / "atos.html", ROOT / "contribuicoes.html", ROOT / "assets/horizonte.html", ROOT / "assets/banco-de-dados.html", *sorted((ROOT / "edicoes").glob("*.html"))]
ERRORS = []
WARNINGS = []
REGULAR_EDITIONS = sorted((p for p in (ROOT / "edicoes").glob("*.html") if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.html", p.name)), reverse=True)
EXPECTED_MENU = ["/radar-core-diamante/", *("/radar-core-diamante/edicoes/" + p.name for p in REGULAR_EDITIONS)]


class Scan(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = set()
        self.links = []
        self.open_tags = []
        self.priority_cards = 0
        self.priority_icons = 0
        self.priority_kinds = {"core-critical": 0, "core-relevant": 0}
        self.priority_icon_kinds = {"core-critical": 0, "core-relevant": 0}
    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        classes = set(d.get("class", "").split())
        priorities = classes & {"core-critical", "core-relevant"}
        if priorities:
            self.priority_cards += 1
            for kind in priorities:
                self.priority_kinds[kind] += 1
            if len(priorities) != 1:
                ERRORS.append("Card com prioridades conflitantes")
        for kind, label in (("core-critical", "Prioridade alta"), ("core-relevant", "Relevante")):
            if kind + "-icon" in classes:
                self.priority_icons += 1
                self.priority_icon_kinds[kind] += 1
                if d.get("aria-label") != label or d.get("title") != label:
                    ERRORS.append("Ícone de prioridade sem identificação acessível")
        if d.get("id"):
            if d["id"] in self.ids:
                ERRORS.append(f"ID duplicado: {d['id']}")
            self.ids.add(d["id"])
        if tag in ("a", "link", "script", "img"):
            key = "href" if tag in ("a", "link") else "src"
            if d.get(key):
                self.links.append((tag, d[key]))
        if tag == "a" and d.get("target") == "_blank" and "noopener" not in d.get("rel", "").split():
            WARNINGS.append("Link externo com target=_blank sem noopener")
    def error(self, message):
        ERRORS.append(message)

for page in PAGES:
    if not page.is_file():
        ERRORS.append(f"Página ausente: {page}")
        continue
    html = page.read_text(encoding="utf-8")
    parser = Scan()
    try:
        parser.feed(html)
        parser.close()
    except Exception as exc:
        ERRORS.append(f"{page.name}: HTML inválido: {exc}")
    if parser.priority_kinds != parser.priority_icon_kinds:
        ERRORS.append(f"{page.name}: quantidade/tipo de ícones não coincide com cards de prioridade")
    if "<html" not in html.lower() or "</html>" not in html.lower():
        ERRORS.append(f"{page.name}: estrutura HTML incompleta")
    for tag, raw in parser.links:
        if raw.strip().lower().startswith("javascript:"):
            ERRORS.append(f"{page.name}: link executável")
            continue
        if raw.startswith(("#", "mailto:", "tel:", "data:")):
            if raw.startswith("#") and raw[1:] and unquote(raw[1:]) not in parser.ids:
                WARNINGS.append(f"{page.relative_to(ROOT)}: âncora inexistente {raw}")
            continue
        parts = urlsplit(raw)
        if parts.scheme in ("http", "https"):
            if parts.hostname != "corediamante.github.io" or not parts.path.startswith("/radar-core-diamante/"):
                continue
            relative = unquote(parts.path.removeprefix("/radar-core-diamante/")) or "index.html"
            dest = (ROOT / relative).resolve()
            if not dest.is_relative_to(ROOT.resolve()) or not dest.is_file():
                ERRORS.append(f"{page.relative_to(ROOT)}: link do próprio site ausente {raw}")
            continue
        if parts.scheme or raw.startswith("//"):
            WARNINGS.append(f"{page.name}: URL não convencional: {raw}")
            continue
        dest = (page.parent / unquote(parts.path)).resolve()
        if not dest.is_relative_to(ROOT.resolve()) or not dest.is_file():
            ERRORS.append(f"{page.relative_to(ROOT)}: arquivo local ausente {raw}")
    if page.parent.name == "edicoes" and "../assets/core-theme.css" not in html:
        ERRORS.append(f"{page.name}: tema compartilhado ausente")
    if page.name == "index.html" and "assets/core-theme.css" not in html:
        ERRORS.append("index.html: tema compartilhado ausente")
    if page.name == "index.html":
        for section, body in re.findall(r'<section id="([^"]+)"[^>]*>(.*?)</section>', html, re.S):
            if section not in {"capa", "atos"} and re.search(r'class="[^"]*core-(?:critical|relevant)(?:-icon)?\b', body):
                ERRORS.append(f"index.html: ícone de prioridade fora da capa e dos atos ({section})")
        module_nav = re.search(r'<!-- CORE MODULE NAV -->.*?<!-- /CORE MODULE NAV -->', html, re.S)
        if not module_nav or module_nav.group(0).count('class="core-module-link"') != 5:
            ERRORS.append("index.html: navegação deve conter cinco módulos")
        if 'id="core-portal"' in html or 'core-portal-mode' in html:
            ERRORS.append("index.html: capa antiga não deve reaparecer")
        if module_nav and not all(x in module_nav.group(0) for x in ("assets/horizonte.html", "atos.html", "?view=radar#capa", "contribuicoes.html", "assets/banco-de-dados.html")):
            ERRORS.append("index.html: destino de módulo ausente")
        if 'class="btn core-home-link"' in html:
            ERRORS.append("index.html: botão redundante de retorno ao Radar")
        if len(re.findall(r'<article class="highlight\b', html)) != 2:
            ERRORS.append("index.html: a capa deve ter exatamente dois destaques")
    for nav in re.findall(r'<!-- CORE MODULE NAV -->.*?<!-- /CORE MODULE NAV -->', html, re.S):
        if 'especial-leiloes.html' in nav or 'data-module="2"' in nav:
            ERRORS.append(f"{page.name}: Leilões não pode reaparecer na navegação global")
    for header in re.findall(r'<header\b[^>]*>.*?</header>', html, re.S | re.I):
        if re.search(r'<a\b[^>]*class="[^"]*\b(?:core-home-link|radar-return)\b[^"]*"', header, re.I) or re.search(r'>\s*(?:←\s*(?:Início|Radar)|Voltar ao Radar CORE)\s*</a>', header, re.I):
            ERRORS.append(f"{page.name}: botão de retorno redundante no cabeçalho")
    if page.name == "index.html" or page in REGULAR_EDITIONS:
        menu = re.search(r'<nav class="edition-menu"[^>]*>(.*?)</nav>', html, re.S)
        if not menu:
            ERRORS.append(f"{page.name}: seletor de edições ausente")
        else:
            current = re.findall(r'<a href="([^"]+)" aria-current="page"', menu.group(1))
            expected = "/radar-core-diamante/" + ("" if page.name == "index.html" else "edicoes/" + page.name)
            if len(current) != 1 or urlsplit(current[0]).path != expected:
                ERRORS.append(f"{page.name}: menu não identifica a edição visualizada")
            destinations = [urlsplit(url).path for url in re.findall(r'<a href="([^"]+)"', menu.group(1))]
            if destinations != EXPECTED_MENU:
                ERRORS.append(f"{page.name}: menu incompleto, duplicado ou fora da ordem cronológica")

# A geração do acervo deve preceder a validação e a publicação.
try:
    library = json.loads((ROOT / "dados" / "banco-de-dados.json").read_text(encoding="utf-8"))
    if library.get("versao") != 1 or not isinstance(library.get("documentos"), list) or not library["documentos"]:
        raise ValueError("Acervo ausente ou inválido")
    seen_urls = set()
    for doc in library["documentos"]:
        if not doc.get("titulo") or not https(doc["url"]) or doc["url"] in seen_urls or doc["categoria"] not in library["categorias"]:
            raise ValueError("Documento inválido ou duplicado")
        seen_urls.add(doc["url"])
except (OSError, ValueError, KeyError) as exc:
    ERRORS.append(f"Banco de Dados inválido: {exc}")

for data in (ROOT / "dados").glob("*.json"):
    try:
        parsed = json.loads(data.read_text(encoding="utf-8"))
        if data.name == "fontes-radar.json":
            source_ids = [s["id"] for s in parsed["fontes"]]
            evidence_ids = [e["id"] for e in parsed["historico_evidencias"]]
            source_set = set(source_ids)
            if len(source_ids) != len(source_set) or len(evidence_ids) != len(set(evidence_ids)):
                raise ValueError("IDs duplicados no cadastro de fontes ou evidências")
            if any(e["fonte_id"] not in source_set for e in parsed["historico_evidencias"]):
                raise ValueError("Evidência aponta para fonte inexistente")
        if data.name == "horizonte-regulatorio.json":
            from datetime import date
            if parsed.get("schema_version") != 2 or date.fromisoformat(parsed["atualizado_em"]).isoformat() != parsed["atualizado_em"]:
                raise ValueError("Versão ou data de atualização inválida")
            if not isinstance(parsed.get("eventos"), list):
                raise ValueError("Lista de compromissos ausente")
            seen_ids, seen_events = set(), set()
            for event in parsed["eventos"]:
                for field in ("id", "titulo", "orgao", "tipo", "data", "url", "validacao"):
                    if not isinstance(event.get(field), str) or not event[field].strip():
                        raise ValueError(f"Campo obrigatório inválido: {field}")
                if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", event["id"]):
                    raise ValueError("ID de compromisso inválido")
                if date.fromisoformat(event["data"]).isoformat() != event["data"]:
                    raise ValueError("Data de compromisso inválida")
                if event["tipo"] not in {"Consulta pública", "Tomada de subsídios", "Obrigação", "Contrato", "Vigência", "Leilão", "Reunião", "Audiência pública"}:
                    raise ValueError("Tipo de compromisso inválido")
                if event["validacao"] not in {"fonte_institucional", "fonte_secundaria"}:
                    raise ValueError("Proveniência de fonte inválida")
                if event["validacao"] == "fonte_secundaria" and not event.get("nota"):
                    raise ValueError("Fonte secundária sem ressalva")
                if event.get("situacao") not in (None, "prorrogado", "cancelado", "suspenso", "a_confirmar"):
                    raise ValueError("Situação de evento inválida")
                if event.get("situacao") and not event.get("nota"):
                    raise ValueError("Alteração sem nota explicativa")
                if event.get("situacao") in ("prorrogado", "a_confirmar"):
                    if date.fromisoformat(event["data_aviso"]) >= date.fromisoformat(event["data"]):
                        raise ValueError("Prorrogação sem data anterior válida")
                    if event["situacao"] == "prorrogado" and event["validacao"] != "fonte_institucional":
                        raise ValueError("Prorrogação sem confirmação institucional")
                identity = (event["orgao"], event["titulo"], event["data"])
                if event["id"] in seen_ids or identity in seen_events:
                    raise ValueError("Compromisso duplicado")
                seen_ids.add(event["id"])
                seen_events.add(identity)
                for field in ("url", "url_oficial"):
                    if field in event:
                        url = urlsplit(event[field])
                        if url.scheme != "https" or not url.netloc or url.username or url.password:
                            raise ValueError("Link de referência inválido")
            dates = {event["data"] for event in parsed["eventos"]}
            main_html = (ROOT / "index.html").read_text(encoding="utf-8")
            for day in re.findall(r'horizonte\.html\?data=([0-9-]+)', main_html):
                if day not in dates:
                    raise ValueError(f"Atalho do Radar sem evento no Horizonte em {day}")
        if data.name == "contribuicoes.json":
            if parsed.get("versao") != 1 or not isinstance(parsed.get("consultas"), list):
                raise ValueError("Base de contribuições inválida")
            ids = set()
            for consulta in parsed["consultas"]:
                if not consulta.get("id") or consulta["id"] in ids or not consulta.get("consulta") or not consulta.get("titulo"):
                    raise ValueError("Consulta inválida ou duplicada")
                ids.add(consulta["id"])
                conferir_rac(consulta)
                conferir_documentos(consulta, ROOT)
        if data.name == "atos-aneel.json":
            if not isinstance(parsed.get("dias"), dict):
                raise ValueError("Histórico sem mapa de datas")
            seen = set()
            for day, record in parsed["dias"].items():
                from datetime import date
                if date.fromisoformat(day).isoformat() != day or record.get("data") != day:
                    raise ValueError(f"Data de ato inconsistente: {day}")
                acts = record.get("atos")
                if not isinstance(acts, list) or not acts:
                    raise ValueError(f"Data sem atos: {day}")
                for act in acts:
                    url = act.get("url", "")
                    if not act.get("titulo") or not act.get("resumo") or not https(url) or ("fonte_complementar" in act and not https(act["fonte_complementar"])):
                        raise ValueError(f"Ato sem título, resumo ou fonte HTTPS: {day}")
                    identity = (" ".join(act["titulo"].casefold().split()), url.split("#")[0])
                    if identity in seen:
                        raise ValueError(f"Ato duplicado: {act['titulo']}")
                    seen.add(identity)
                    if act.get("data_dou") and act["data_dou"] != day:
                        raise ValueError(f"Data do DOU divergente: {day}")
    except Exception as exc:
        ERRORS.append(f"{data.name}: JSON inválido: {exc}")

# O atalho para a área diária deve permanecer ao lado do seletor de edições.
try:
    index_html = (ROOT / "index.html").read_text(encoding="utf-8")
    if 'class="btn core-atos-link"' not in index_html or not re.search(r'href="[^"]*atos\.html"', index_html):
        ERRORS.append("Atalho Atos do dia ausente do cabeçalho da edição principal")
except OSError as exc:
    ERRORS.append(f"Não foi possível validar Atos do dia no cabeçalho: {exc}")

# Conferir manifesto contra a edição efetivamente empacotada.
try:
    revision = re.search(r'<meta name="radar-edition-revision" content="([^"]+)"', (ROOT / "index.html").read_text(encoding="utf-8"))
    if revision and json.loads((ROOT / "assets/radar-revision.json").read_text(encoding="utf-8"))["revision"] != revision.group(1):
        ERRORS.append("Manifesto de revisão divergente do HTML")
except (OSError, ValueError, KeyError) as exc:
    ERRORS.append(f"Manifesto de revisão inválido: {exc}")

# Sintaxe dos scripts sem executar coletores ou acessar a rede.
for script in (ROOT / "scripts").glob("*.py"):
    try:
        ast.parse(script.read_text(encoding="utf-8"), filename=str(script))
    except (SyntaxError, UnicodeError) as exc:
        ERRORS.append(f"{script.name}: {exc}")

node = shutil.which("node")
if node:
    for page in PAGES:
        if not page.is_file():
            continue
        for index, js in enumerate(re.findall(r"<script>(.*?)</script>", page.read_text(encoding="utf-8"), re.S), 1):
            result = subprocess.run([node, "--check"], input=js, text=True,
                                    capture_output=True, timeout=15)
            if result.returncode:
                ERRORS.append(f"{page.name}: sintaxe inválida no JavaScript inline {index}: {result.stderr[:500]}")
else:
    WARNINGS.append("Node.js indisponível; sintaxe JavaScript não verificada")

# Testes de regressão totalmente locais; falha impede publicação.
tests = subprocess.run([sys.executable, "-m", "unittest", "discover",
                        "-s", str(ROOT / "scripts"), "-p", "test_*.py", "-v"],
                       cwd=ROOT, timeout=30)
if tests.returncode:
    ERRORS.append("Falha nos testes locais de regressão")

print(f"Radar CORE: {len(PAGES)} páginas, {len(ERRORS)} erros, {len(WARNINGS)} alertas")
for message in WARNINGS[:30]:
    print("AVISO:", message)
for message in ERRORS:
    print("ERRO:", message)
sys.exit(1 if ERRORS else 0)
