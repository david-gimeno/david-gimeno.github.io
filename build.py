#!/usr/bin/env python3
"""Rebuild the publication lists from publications.bib.

Usage:  python3 build.py        (no packages to install)

Only the text between the <!-- BUILD:... --> markers in index.html and
publications.html is replaced. Everything else is yours to edit by hand.
"""
import html
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
ME = "Gimeno"  # surname shown in bold
TOPICS = {
    "lipreading": "Lipreading and audio-visual speech",
    "silent": "Silent speech",
    "health": "Speech and health",
    "social": "Memes and social media",
    "education": "Education",
}
SITE_ONLY = {"topic", "selected", "code", "data", "arxiv"}
ACCENTS = {"'": "\u0301", "`": "\u0300", '"': "\u0308", "^": "\u0302", "~": "\u0303", "c": "\u0327", "v": "\u030c"}
SPECIAL = {"\\i": "i", "\\ss": "ß", "\\o": "ø", "\\O": "Ø", "\\l": "ł", "\\L": "Ł", "\\ae": "æ", "\\&": "&", "\\%": "%"}


def plain(text):
    """Turn BibTeX/LaTeX text into normal Unicode."""
    text = re.sub(r"\\i(?![a-zA-Z])", "i", text)

    def accent(m):
        return unicodedata.normalize("NFC", m.group(2) + ACCENTS[m.group(1)])

    text = re.sub(r"\\(['`\"^~])\s*\{?([a-zA-Z])\}?", accent, text)
    text = re.sub(r"\\([cv])\s*\{([a-zA-Z])\}", accent, text)
    for k, v in SPECIAL.items():
        text = re.sub(re.escape(k) + r"(?![a-zA-Z])", v, text)
    text = text.replace("{", "").replace("}", "").replace("--", "–").replace("'", "’")
    return re.sub(r"\s+", " ", text).strip()


def closing(s, i):
    """Index of the brace that closes the one at s[i]."""
    depth = 0
    for j in range(i, len(s)):
        depth += (s[j] == "{") - (s[j] == "}")
        if depth == 0:
            return j
    raise ValueError("Unbalanced braces near: " + s[i:i + 80])


def parse(bib):
    bib = "\n".join(l for l in bib.splitlines() if not l.lstrip().startswith("%"))
    entries = []
    for m in re.finditer(r"@(\w+)\s*\{", bib):
        body = bib[m.end():closing(bib, m.end() - 1)]
        key, _, rest = body.partition(",")
        e = {"kind": m.group(1).lower(), "key": key.strip()}
        pos = 0
        while f := re.compile(r"(\w+)\s*=\s*").search(rest, pos):
            i = f.end()
            if rest[i] == "{":
                j = closing(rest, i)
                val, pos = rest[i + 1:j], j + 1
            elif rest[i] == '"':
                j = rest.index('"', i + 1)
                val, pos = rest[i + 1:j], j + 1
            else:
                val = re.match(r"[^,\n]*", rest[i:]).group()
                pos = i + len(val)
            e[f.group(1).lower()] = val.strip()
        entries.append(e)
    return entries


def authors(raw):
    out = []
    for a in raw.split(" and "):
        a = plain(a)
        if a == "others":
            out.append("et al.")
            continue
        last, _, first = a.partition(", ")
        name = html.escape(f"{first} {last}".strip())
        out.append(f"<b>{name}</b>" if ME in last else name)
    return ", ".join(out)


def label(e):
    if e["kind"] == "phdthesis":
        return "PhD thesis"
    if "arxiv" in e.get("journal", "").lower():
        return "Preprint"
    return "Journal" if e["kind"] == "article" else "Conference"


def venue(e):
    v = html.escape(plain(e.get("journal") or e.get("booktitle") or e.get("school") or e.get("publisher", "")))
    bits = f"<i>{v}</i>"
    if e.get("volume"):
        bits += ", " + plain(e["volume"]) + (f"({plain(e['number'])})" if e.get("number") else "")
    if e.get("pages"):
        p = plain(e["pages"])
        bits += (", pp. " if "–" in p else ", ") + p
    return f"{bits}, {e['year']}"


def bibtex(e):
    skip = SITE_ONLY | {"kind", "key"}
    fields = ",\n".join(f"  {k}={{{v}}}" for k, v in e.items() if k not in skip)
    return html.escape(f"@{e['kind']}{{{e['key']},\n{fields}\n}}", quote=False)


def item(e, tag="h3"):
    links = []
    if e.get("url"):
        links.append(("Paper", e["url"]))
    if e.get("arxiv"):
        links.append(("arXiv", "https://arxiv.org/abs/" + e["arxiv"]))
    if e.get("code"):
        links.append(("Code", e["code"]))
    if e.get("data"):
        links.append(("Dataset", e["data"]))
    a = "".join(f'<a href="{html.escape(u)}">{t}</a>' for t, u in links)
    return (
        f'<li class="pub" data-topic="{e.get("topic", "")}">'
        f'<{tag}>{html.escape(plain(e["title"]), quote=False)}</{tag}>'
        f"<p>{authors(e['author'])}</p>"
        f'<p class="venue"><span class="kind">{label(e)}</span> {venue(e)}</p>'
        f'<div class="links">{a}<details><summary>BibTeX</summary><pre>{bibtex(e)}</pre></details></div></li>'
    )


def inject(page, name, content):
    path = HERE / page
    text = path.read_text(encoding="utf-8")
    pat = re.compile(rf"(<!-- BUILD:{name} -->).*?(<!-- /BUILD:{name} -->)", re.S)
    if not pat.search(text):
        raise SystemExit(f"Marker BUILD:{name} not found in {page}")
    path.write_text(pat.sub(lambda m: f"{m[1]}\n{content}\n{m[2]}", text), encoding="utf-8")


def main():
    pubs = parse((HERE / "publications.bib").read_text(encoding="utf-8"))
    years = sorted({e["year"] for e in pubs}, reverse=True)
    out = []
    for y in years:
        rows = "\n".join(item(e) for e in pubs if e["year"] == y)
        out.append(f'<section class="year"><h2>{y}</h2><ul class="pubs">\n{rows}\n</ul></section>')
    inject("publications.html", "list", "\n".join(out))

    used = [t for t in TOPICS if any(e.get("topic") == t for e in pubs)]
    btn = f'<button type="button" data-f="" aria-pressed="true">All {len(pubs)}</button>'
    for t in used:
        n = sum(e.get("topic") == t for e in pubs)
        btn += f'<button type="button" data-f="{t}" aria-pressed="false">{TOPICS[t]} {n}</button>'
    inject("publications.html", "filters", btn)

    sel = sorted((e for e in pubs if e.get("selected")), key=lambda e: int(e["selected"]))
    inject("index.html", "selected", '<ul class="pubs">\n' + "\n".join(item(e) for e in sel) + "\n</ul>")
    print(f"Done: {len(pubs)} publications, {len(sel)} selected.")


if __name__ == "__main__":
    main()
