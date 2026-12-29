#!/usr/bin/env python3
"""Gera a navegação das edições a partir dos arquivos existentes."""
from datetime import date
import json
from html import escape
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
MONTHS = "jan fev mar abr mai jun jul ago set out nov dez".split()
BASE = "https://corediamante.github.io/radar-core-diamante/"
MENU = re.compile(r'<nav class="edition-menu"[^>]*>.*?</nav>', re.S)
REGULAR = re.compile(r"\d{4}-\d{2}-\d{2}\.html\Z")



# A capa pertence ao portal, não à edição semanal. Reconstrói a versão publicada
# a partir do componente canônico, inclusive quando uma edição nova é gerada.
PORTAL_BODY = re.compile(r'<!-- CORE PORTAL:[\s\S]*?</nav></div>\s*')
PORTAL_HEAD = re.compile(r'<link rel="stylesheet" href="[^"]*core-portal\.css(?:\?[^"]*)?">\s*<script>[\s\S]*?</script>\s*')
HOME_LINK = re.compile(r'<a\b[^>]*class="[^"]*\bcore-home-link\b[^"]*"[^>]*>.*?</a>', re.S)
ATOS_HEADER = re.compile(r'<a\b[^>]*href="[^"]*atos\.html"[^>]*>\s*Atos do dia\s*</a>', re.I)

BRAND = re.compile(r'<div>\s*<div class="brand-name">[^<]*</div>\s*<div class="brand-sub">[^<]*</div>\s*</div>')
BRAND_HTML = "<div class=\"core-header-brand\"><img class=\"core-header-logo\" src=\"https://corediamante.github.io/radar-core-diamante/assets/core-white.png\" alt=\"CORE - Comercialização e Regulação\" width=\"220\" height=\"145\" decoding=\"async\"></div>"

def normalize_shell(html, current, shell):
    html = PORTAL_BODY.sub("", html)
    html = PORTAL_HEAD.sub("", html)
    if 'id="core-portal"' in html or 'core-portal-mode' in html:
        raise ValueError("Estrutura de capa duplicada ou não reconhecida")
    html = re.sub(r'<!-- CORE MODULE NAV -->[\s\S]*?<!-- /CORE MODULE NAV -->\s*', "", html)
    html = re.sub(r'<link rel="stylesheet" href="[^"]*core-modules\.css(?:\?[^"]*)?">\s*<script defer src="[^"]*core-modules\.js(?:\?[^"]*)?"></script>\s*', "", html)
    if current and "core-portal.css" not in html:
        html = html.replace("</head>", '<link rel="stylesheet" href="' + BASE + 'assets/core-portal.css?v=9">\n</head>', 1)
    if "</head>" not in html or not re.search(r"<body\b[^>]*>", html):
        raise ValueError("Edição sem head/body")
    html = html.replace("</head>", shell["head"] + "\n</head>", 1)
    html = re.sub(r"<body\b[^>]*>", lambda m: m[0] + "\n" + shell["body"] + "\n", html, count=1)
    # O menu lateral é a navegação principal; não recriar o botão de retorno.
    html = HOME_LINK.sub("", html)
    if 'class="core-header-brand"' not in html:
        html, count = BRAND.subn(lambda _: BRAND_HTML, html, count=1)
        if count != 1:
            raise ValueError("Identidade visual do cabeçalho ausente")
    # Assinatura institucional IRIS preservada nas próximas edições.
    if 'class="core-iris-brand"' not in html:
        html, count = re.subn(r'<img\b[^>]*class="core-header-logo"[^>]*>', lambda m: m[0] + '<span class="core-iris-brand"><span class="core-iris-name">IRIS</span><span class="core-iris-subtitle">Inteligência Regulatória e Informação Setorial</span></span>', html, count=1)
        if count != 1:
            raise ValueError("Logo CORE ausente para assinatura IRIS")
    # Normaliza também o título da aba para novas edições.
    html = re.sub(r'<title>(?!CORE \| IRIS — )([^<]+)</title>', r'<title>CORE | IRIS — \1</title>', html, count=1)
    # Mantém a nomenclatura atual dos módulos, inclusive em edições geradas a partir de modelos antigos.
    html = html.replace("Horizonte Regulatório", "Horizonte de Atividades").replace("Horizonte · ", "Horizonte de Atividades · ")
    # O atalho Atos do dia deve permanecer ao lado de Edições na edição principal.
    if current and not ATOS_HEADER.search(html):
        html = html.replace('</details><button class="btn"', '</details><a class="btn" href="atos.html">Atos do dia</a><button class="btn"', 1)
    if current:
        html = re.sub(r'<span class="use">\s*Uso interno\s*</span>', "", html, flags=re.I)
    return html

def sync(root=ROOT):
    root = Path(root)
    main = root / "index.html"
    main_html = main.read_text(encoding="utf-8")
    shell = json.loads((root / "scripts" / "portal-shell.json").read_text(encoding="utf-8"))
    archives = sorted(
        (p for p in (root / "edicoes").glob("*.html") if REGULAR.fullmatch(p.name)),
        reverse=True,
    )
    pages = [main, *archives]
    dates = {p: date.fromisoformat(p.stem) for p in archives}
    revision = re.search(r'core-(\d{4})(\d{2})(\d{2})-edicao-(\d+)(-r\d+)?', main_html)
    if revision:
        current_date = date(*map(int, revision.groups()[:3]))
        version = "".join(revision.groups()[:3]) + "-nav" + revision[4] + (revision[5] or "")
    else:
        issue = re.search(r'<div class="issue-row"[^>]*>.*?(\d{2})/(\d{2})/(\d{4})', main_html, re.S)
        if not issue:
            raise ValueError("Data da edição atual não localizada")
        d, m, y = map(int, issue.groups())
        current_date = date(y, m, d)
        version = current_date.strftime("%Y%m%d") + "-nav"
    dates[main] = current_date
    if current_date in (dates[p] for p in archives):
        raise ValueError("Edição atual duplicada no histórico")
    prepared = []
    for page in pages:
        html = page.read_text(encoding="utf-8")
        if len(MENU.findall(html)) != 1:
            raise ValueError(f"Menu ausente ou duplicado: {page.name}")
        items = []
        for dest in pages:
            day = dates[dest]
            label = f"{day.day:02d} {MONTHS[day.month-1]} {day.year}"
            url = BASE + ("" if dest == main else dest.relative_to(root).as_posix()) + "?edicoes=" + version
            active = ' aria-current="page"' if dest == page else ""
            status = "Visualizando" if dest == page else ("Edição atual" if dest == main else "Abrir")
            items.append(f'<a href="{escape(url, quote=True)}"{active}><span>{label}</span><small>{status}</small></a>')
        menu = '<nav class="edition-menu" aria-label="Edições do Radar"><span class="edition-menu-title">EDIÇÕES DISPONÍVEIS</span>' + "".join(items) + "</nav>"
        updated = normalize_shell(MENU.sub(lambda _: menu, html), page == main, shell)
        prepared.append((page, html, updated))
    for page, old, updated in prepared:
        if updated != old:
            page.write_text(updated, encoding="utf-8")
    if revision:
        manifest = root / "assets" / "radar-revision.json"
        manifest.write_text(json.dumps({"revision": revision.group(0)}) + "\n", encoding="utf-8")
    print(f"Seletor sincronizado: {len(pages)} edições em cada página regular.")


if __name__ == "__main__":
    sync()
