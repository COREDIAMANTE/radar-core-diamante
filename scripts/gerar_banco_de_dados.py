#!/usr/bin/env python3
"""Indexa apenas documentos e referências que já integram o acervo publicado."""
import json
import re
import unicodedata
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit, unquote, quote

BASE = "https://corediamante.github.io/radar-core-diamante/"
ROOT = Path(__file__).resolve().parents[1]
FORMATS = re.compile(r"\.(pdf|xlsx|xls|csv|docx|doc|pptx|ppt|zip|odt|ods|txt)(?:$|/)", re.I)
CATEGORIES = ["Consultas públicas e tomadas de subsídios", "Contribuições e RACs", "Atos normativos e decisões", "Leilões", "Relatórios e estudos", "Dados e indicadores de mercado", "Outras referências"]

def normal(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s.lower()) if not unicodedata.combining(c))

def classify(title, url, origin, section):
    t = normal(title + " " + unquote(url) + " " + section)
    if re.search(r"\brac\b|rac[-_]|relatorio de analise de contribuic|contribuic", t) or origin.startswith("Contribuições"):
        return CATEGORIES[1]
    if re.search(r"leil|lrcap|resumo_vendedor|informe.vencedores", t) or "especial-leiloes" in origin:
        return CATEGORIES[3]
    if re.search(r"portaria|resoluc|despacho|decreto|medida.provisoria|legislac|diario.oficial|(^|\W)ren[-_ ]|(^|\W)lei[-_ ]", t):
        return CATEGORIES[2]
    if re.search(r"consulta.publica|tomada.de.subsid|audiencia.publica|(^|\W)cp[-_ ]\d|(^|\W)ts[-_ ]\d", t):
        return CATEGORIES[0]
    if re.search(r"infopld|(^|\W)pld(\W|$)|cvu|(^|\W)cmo(\W|$)|dados.abertos|preco|indicador|mercado", t):
        return CATEGORIES[5]
    if re.search(r"relatorio|estudo|nota.tecnica|(^|\W)pmo(\W|$)|boletim|informe|apresentac", t):
        return CATEGORIES[4]
    if origin.startswith("Atos"):
        return CATEGORIES[2]
    return CATEGORIES[6]

def agency(url, title):
    t = normal((urlsplit(url).hostname or "") + " " + title)
    for key, label in (("aneel", "ANEEL"), ("ccee", "CCEE"), ("ons.org", "ONS"), ("epe.gov", "EPE"), ("gov.br/mme", "MME"), ("anp", "ANP"), ("senado", "Senado Federal"), ("camara", "Câmara dos Deputados"), ("in.gov", "Imprensa Nacional"), ("fazenda", "Ministério da Fazenda")):
        if key in t or key in normal(url):
            return label
    if url.startswith(BASE):
        return "CORE"
    return urlsplit(url).hostname or "Fonte externa"

class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.section = ""
        self.anchor = None
        self.items = []
    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "section":
            self.section = d.get("id", "")
        if tag == "a" and d.get("href"):
            self.anchor = [d["href"], [], self.section]
    def handle_data(self, data):
        if self.anchor:
            self.anchor[1].append(data)
    def handle_endtag(self, tag):
        if tag == "a" and self.anchor:
            raw, parts, section = self.anchor
            self.items.append((raw, " ".join(" ".join(parts).split()), section))
            self.anchor = None
        if tag == "section":
            self.section = ""

def generate(root=ROOT):
    root = Path(root).resolve()
    docs = {}
    def add(raw, label, origin, source_path, section="", direct_only=False, org=""):
        if not isinstance(raw, str) or not raw.strip() or raw.startswith("#"):
            return
        try:
            url = urljoin(BASE + source_path, raw.strip())
            p = urlsplit(url)
        except ValueError:
            return
        if p.scheme != "https" or not p.hostname or p.username or p.password or any(ch.isspace() for ch in p.netloc) or chr(92) in url:
            return
        url = urlunsplit((p.scheme, p.netloc, quote(p.path, safe="/%:@!        if p.scheme != "https" or not p.hostname or p.username or p.password:
            return
'()*+,;=-._~"), quote(p.query, safe="%/?&=:+,;@!        local = p.hostname == "corediamante.github.io" and p.path.startswith("/radar-core-diamante/")
        match = FORMATS.search(unquote(p.path))
        fmt = match.group(1).upper() if match else "LINK"
        if local:
            rel = unquote(p.path.removeprefix("/radar-core-diamante/"))
            file = (root / rel).resolve()
            if not match or not file.is_relative_to(root) or not file.is_file():
                return
        elif direct_only and not match:
            return
        clean = urlunsplit((p.scheme, p.netloc, p.path, p.query, ""))
        filename = unquote(p.path).split("/")
        filename = next((x for x in reversed(filename) if FORMATS.search(x)), "")
        name = " ".join(str(label or "").split())[:280]
        if not name or name.lower() in ("fonte", "ver", "acessar", "download", "fonte: ons", "ons"):
            name = filename or name or p.hostname
        category = classify(name, clean, origin, section)
        entry = docs.get(clean)
        if entry is None:
            entry = docs[clean] = {"titulo": name, "arquivo": filename, "url": clean, "formato": fmt, "categoria": category, "orgao": org or agency(clean, name), "local": local, "origens": [], "referencias": []}
        elif (entry["categoria"] == CATEGORIES[6] and category != CATEGORIES[6]) or (category == CATEGORIES[1] and entry["categoria"] != CATEGORIES[1]):
            entry["categoria"] = category
        if org and entry["orgao"] not in ("CORE", "ANEEL", "CCEE", "ONS", "EPE", "MME", "ANP"):
            entry["orgao"] = org
        if origin not in entry["origens"]:
            entry["origens"].append(origin)
        ref = {"titulo": name, "url": url, "origem": origin}
        if ref not in entry["referencias"]:
            entry["referencias"].append(ref)
    pages = [root / "index.html", root / "atos.html", root / "contribuicoes.html", root / "assets" / "horizonte.html", *sorted((root / "edicoes").glob("*.html"))]
    for page in pages:
        if not page.is_file():
            continue
        rel = page.relative_to(root).as_posix()
        origin = {"index.html": "Radar · Edição atual", "atos.html": "Atos do Dia", "contribuicoes.html": "Contribuições", "assets/horizonte.html": "Horizonte Regulatório"}.get(rel, "Edição · " + page.stem)
        parser = Links()
        parser.feed(page.read_text(encoding="utf-8"))
        for raw, label, section in parser.items:
            add(raw, label, origin, rel, section)
    def read(name):
        f = root / "dados" / name
        return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    for c in read("contribuicoes.json").get("consultas", []):
        for d in c.get("documentos", []):
            add(d.get("url"), d.get("titulo"), "Contribuições · " + c.get("consulta", ""), "contribuicoes.html", org="ANEEL")
    for e in read("horizonte-regulatorio.json").get("eventos", []):
        for field in ("url", "url_oficial"):
            add(e.get(field), e.get("titulo"), "Horizonte Regulatório", "assets/horizonte.html", e.get("tipo", ""), org=e.get("orgao", ""))
    for day, rec in read("atos-aneel.json").get("dias", {}).items():
        for e in rec.get("atos", []):
            for field in ("url", "fonte_complementar"):
                add(e.get(field), e.get("titulo"), "Atos do Dia · " + day, "atos.html", org=e.get("orgao", ""))
    for folder in ("dados", "assets", "edicoes"):
        for file in sorted((root / folder).rglob("*")):
            if file.is_file() and not file.is_symlink() and FORMATS.search(file.name) and file.resolve().is_relative_to(root):
                rel = file.relative_to(root).as_posix()
                add(BASE + quote(rel, safe="/"), file.stem.replace("_", " "), "Arquivo publicado · " + folder, "index.html")
    result = sorted(docs.values(), key=lambda x: (CATEGORIES.index(x["categoria"]), normal(x["titulo"]), x["url"]))
    target = root / "dados" / "banco-de-dados.json"
    target.write_text(json.dumps({"versao": 1, "categorias": CATEGORIES, "documentos": result}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Banco de Dados: {len(result)} documentos e referências indexados.")
    return result

if __name__ == "__main__":
    generate()
()*-._~"), quote(p.fragment, safe="%/?&=:+,;@!        local = p.hostname == "corediamante.github.io" and p.path.startswith("/radar-core-diamante/")
        match = FORMATS.search(unquote(p.path))
        fmt = match.group(1).upper() if match else "LINK"
        if local:
            rel = unquote(p.path.removeprefix("/radar-core-diamante/"))
            file = (root / rel).resolve()
            if not match or not file.is_relative_to(root) or not file.is_file():
                return
        elif direct_only and not match:
            return
        clean = urlunsplit((p.scheme, p.netloc, p.path, p.query, ""))
        filename = unquote(p.path).split("/")
        filename = next((x for x in reversed(filename) if FORMATS.search(x)), "")
        name = " ".join(str(label or "").split())[:280]
        if not name or name.lower() in ("fonte", "ver", "acessar", "download", "fonte: ons", "ons"):
            name = filename or name or p.hostname
        category = classify(name, clean, origin, section)
        entry = docs.get(clean)
        if entry is None:
            entry = docs[clean] = {"titulo": name, "arquivo": filename, "url": clean, "formato": fmt, "categoria": category, "orgao": org or agency(clean, name), "local": local, "origens": [], "referencias": []}
        elif (entry["categoria"] == CATEGORIES[6] and category != CATEGORIES[6]) or (category == CATEGORIES[1] and entry["categoria"] != CATEGORIES[1]):
            entry["categoria"] = category
        if org and entry["orgao"] not in ("CORE", "ANEEL", "CCEE", "ONS", "EPE", "MME", "ANP"):
            entry["orgao"] = org
        if origin not in entry["origens"]:
            entry["origens"].append(origin)
        ref = {"titulo": name, "url": url, "origem": origin}
        if ref not in entry["referencias"]:
            entry["referencias"].append(ref)
    pages = [root / "index.html", root / "atos.html", root / "contribuicoes.html", root / "assets" / "horizonte.html", *sorted((root / "edicoes").glob("*.html"))]
    for page in pages:
        if not page.is_file():
            continue
        rel = page.relative_to(root).as_posix()
        origin = {"index.html": "Radar · Edição atual", "atos.html": "Atos do Dia", "contribuicoes.html": "Contribuições", "assets/horizonte.html": "Horizonte Regulatório"}.get(rel, "Edição · " + page.stem)
        parser = Links()
        parser.feed(page.read_text(encoding="utf-8"))
        for raw, label, section in parser.items:
            add(raw, label, origin, rel, section)
    def read(name):
        f = root / "dados" / name
        return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    for c in read("contribuicoes.json").get("consultas", []):
        for d in c.get("documentos", []):
            add(d.get("url"), d.get("titulo"), "Contribuições · " + c.get("consulta", ""), "contribuicoes.html", org="ANEEL")
    for e in read("horizonte-regulatorio.json").get("eventos", []):
        for field in ("url", "url_oficial"):
            add(e.get(field), e.get("titulo"), "Horizonte Regulatório", "assets/horizonte.html", e.get("tipo", ""), org=e.get("orgao", ""))
    for day, rec in read("atos-aneel.json").get("dias", {}).items():
        for e in rec.get("atos", []):
            for field in ("url", "fonte_complementar"):
                add(e.get(field), e.get("titulo"), "Atos do Dia · " + day, "atos.html", org=e.get("orgao", ""))
    for folder in ("dados", "assets", "edicoes"):
        for file in sorted((root / folder).rglob("*")):
            if file.is_file() and not file.is_symlink() and FORMATS.search(file.name) and file.resolve().is_relative_to(root):
                rel = file.relative_to(root).as_posix()
                add(BASE + quote(rel, safe="/"), file.stem.replace("_", " "), "Arquivo publicado · " + folder, "index.html")
    result = sorted(docs.values(), key=lambda x: (CATEGORIES.index(x["categoria"]), normal(x["titulo"]), x["url"]))
    target = root / "dados" / "banco-de-dados.json"
    target.write_text(json.dumps({"versao": 1, "categorias": CATEGORIES, "documentos": result}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Banco de Dados: {len(result)} documentos e referências indexados.")
    return result

if __name__ == "__main__":
    generate()
()*-._~")))
        p = urlsplit(url)
        local = p.hostname == "corediamante.github.io" and p.path.startswith("/radar-core-diamante/")
        match = FORMATS.search(unquote(p.path))
        fmt = match.group(1).upper() if match else "LINK"
        if local:
            rel = unquote(p.path.removeprefix("/radar-core-diamante/"))
            file = (root / rel).resolve()
            if not match or not file.is_relative_to(root) or not file.is_file():
                return
        elif direct_only and not match:
            return
        clean = urlunsplit((p.scheme, p.netloc, p.path, p.query, ""))
        filename = unquote(p.path).split("/")
        filename = next((x for x in reversed(filename) if FORMATS.search(x)), "")
        name = " ".join(str(label or "").split())[:280]
        if not name or name.lower() in ("fonte", "ver", "acessar", "download", "fonte: ons", "ons"):
            name = filename or name or p.hostname
        category = classify(name, clean, origin, section)
        entry = docs.get(clean)
        if entry is None:
            entry = docs[clean] = {"titulo": name, "arquivo": filename, "url": clean, "formato": fmt, "categoria": category, "orgao": org or agency(clean, name), "local": local, "origens": [], "referencias": []}
        elif (entry["categoria"] == CATEGORIES[6] and category != CATEGORIES[6]) or (category == CATEGORIES[1] and entry["categoria"] != CATEGORIES[1]):
            entry["categoria"] = category
        if org and entry["orgao"] not in ("CORE", "ANEEL", "CCEE", "ONS", "EPE", "MME", "ANP"):
            entry["orgao"] = org
        if origin not in entry["origens"]:
            entry["origens"].append(origin)
        ref = {"titulo": name, "url": url, "origem": origin}
        if ref not in entry["referencias"]:
            entry["referencias"].append(ref)
    pages = [root / "index.html", root / "atos.html", root / "contribuicoes.html", root / "assets" / "horizonte.html", *sorted((root / "edicoes").glob("*.html"))]
    for page in pages:
        if not page.is_file():
            continue
        rel = page.relative_to(root).as_posix()
        origin = {"index.html": "Radar · Edição atual", "atos.html": "Atos do Dia", "contribuicoes.html": "Contribuições", "assets/horizonte.html": "Horizonte Regulatório"}.get(rel, "Edição · " + page.stem)
        parser = Links()
        parser.feed(page.read_text(encoding="utf-8"))
        for raw, label, section in parser.items:
            add(raw, label, origin, rel, section)
    def read(name):
        f = root / "dados" / name
        return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    for c in read("contribuicoes.json").get("consultas", []):
        for d in c.get("documentos", []):
            add(d.get("url"), d.get("titulo"), "Contribuições · " + c.get("consulta", ""), "contribuicoes.html", org="ANEEL")
    for e in read("horizonte-regulatorio.json").get("eventos", []):
        for field in ("url", "url_oficial"):
            add(e.get(field), e.get("titulo"), "Horizonte Regulatório", "assets/horizonte.html", e.get("tipo", ""), org=e.get("orgao", ""))
    for day, rec in read("atos-aneel.json").get("dias", {}).items():
        for e in rec.get("atos", []):
            for field in ("url", "fonte_complementar"):
                add(e.get(field), e.get("titulo"), "Atos do Dia · " + day, "atos.html", org=e.get("orgao", ""))
    for folder in ("dados", "assets", "edicoes"):
        for file in sorted((root / folder).rglob("*")):
            if file.is_file() and not file.is_symlink() and FORMATS.search(file.name) and file.resolve().is_relative_to(root):
                rel = file.relative_to(root).as_posix()
                add(BASE + quote(rel, safe="/"), file.stem.replace("_", " "), "Arquivo publicado · " + folder, "index.html")
    result = sorted(docs.values(), key=lambda x: (CATEGORIES.index(x["categoria"]), normal(x["titulo"]), x["url"]))
    target = root / "dados" / "banco-de-dados.json"
    target.write_text(json.dumps({"versao": 1, "categorias": CATEGORIES, "documentos": result}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Banco de Dados: {len(result)} documentos e referências indexados.")
    return result

if __name__ == "__main__":
    generate()
