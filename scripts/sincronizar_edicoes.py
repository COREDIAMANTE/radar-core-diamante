#!/usr/bin/env python3
"""Gera a navegação das edições a partir dos arquivos existentes."""
from datetime import date
from html import escape
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
MONTHS = "jan fev mar abr mai jun jul ago set out nov dez".split()
BASE = "https://corediamante.github.io/radar-core-diamante/"
MENU = re.compile(r'<nav class="edition-menu"[^>]*>.*?</nav>', re.S)
REGULAR = re.compile(r"\d{4}-\d{2}-\d{2}\.html\Z")


def sync(root=ROOT):
    root = Path(root)
    main = root / "index.html"
    main_html = main.read_text(encoding="utf-8")
    archives = sorted(
        (p for p in (root / "edicoes").glob("*.html") if REGULAR.fullmatch(p.name)),
        reverse=True,
    )
    pages = [main, *archives]
    dates = {p: date.fromisoformat(p.stem) for p in archives}
    revision = re.search(r'core-(\d{4})(\d{2})(\d{2})-edicao-(\d+)', main_html)
    if revision:
        current_date = date(*map(int, revision.groups()[:3]))
        version = "".join(revision.groups()[:3]) + "-nav" + revision[4]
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
        updated = MENU.sub(lambda _: menu, html)
        prepared.append((page, html, updated))
    for page, old, updated in prepared:
        if updated != old:
            page.write_text(updated, encoding="utf-8")
    print(f"Seletor sincronizado: {len(pages)} edições em cada página regular.")


if __name__ == "__main__":
    sync()
