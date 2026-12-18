"""Saved money documents — estimates, invoices, ads, proposals — kept as plain files on the PC
so the owner has a paper trail they can open, print, and keep, instead of losing them in chat.
"""
from __future__ import annotations

import html
import re
import time
from pathlib import Path

from .config import Settings

# A clean, print-ready page: open it and File > Print > Save as PDF for a professional document.
_TEMPLATE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<style>
body{{font:15px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
color:#14181f;max-width:760px;margin:40px auto;padding:0 28px}}
.doc{{white-space:pre-wrap;word-wrap:break-word}}
.doc.md{{white-space:normal}}.doc h1,.doc h2,.doc h3{{margin:18px 0 6px;line-height:1.25}}
.doc table{{border-collapse:collapse;width:100%;margin:10px 0}}
.doc td,.doc th{{border:1px solid #d0d7de;padding:6px 10px;text-align:left;vertical-align:top}}
.doc th{{background:#f3f5f7}}.doc p{{margin:8px 0}}.doc ul{{margin:6px 0 6px 22px;padding:0}}
.doc hr{{border:0;border-top:1px solid #e3e6ea;margin:14px 0}}
.foot{{margin-top:40px;padding-top:12px;border-top:1px solid #e3e6ea;color:#8b949e;font-size:12px}}
@media print{{body{{margin:0;max-width:none}}.foot{{display:none}}}}
</style></head><body>
<div class="{cls}">{body}</div>
<div class="foot">Prepared with BRAVO · {stamp}</div>
</body></html>
"""


_MD_HINT = re.compile(r"(?m)^(?:#{1,3} |\s*[-*] |\|.*\|\s*$|-{3,}\s*$)|\*\*[^*\n]+\*\*")


def _inline(t: str) -> str:
    """Escaped text → bold/italic only. Input is already HTML-escaped, so no tags can sneak in."""
    t = re.sub(r"\*\*([^*\n]+)\*\*", r"<b>\1</b>", t)
    return re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"<i>\1</i>", t)


def render(text: str) -> tuple[str, bool]:
    """(html, formatted). Plain text stays plain (pre-wrap). Simple markdown the AI tends to write
    — headings, **bold**, bullet lists, | tables |, --- — becomes clean print-ready HTML.
    Everything is escaped FIRST; only the tags made here are ever emitted."""
    text = (text or "").strip()
    if not _MD_HINT.search(text):
        return html.escape(text), False
    out: list[str] = []
    para: list[str] = []
    lines = html.escape(text).splitlines()

    def flush() -> None:
        if para:
            out.append("<p>" + "<br>".join(_inline(x) for x in para) + "</p>")
            para.clear()
    i = 0
    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln.strip():
            flush(); i += 1; continue
        m = re.match(r"^(#{1,3}) (.+)$", ln)
        if m:
            flush(); n = len(m.group(1)); out.append(f"<h{n}>{_inline(m.group(2))}</h{n}>"); i += 1; continue
        if re.match(r"^\s*(?:-{3,}|\*{3,})\s*$", ln):
            flush(); out.append("<hr>"); i += 1; continue
        if re.match(r"^\s*\|.*\|\s*$", ln):
            flush(); rows = []
            while i < len(lines) and re.match(r"^\s*\|.*\|\s*$", lines[i]):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                    rows.append(cells)
                i += 1
            if rows:
                head = "".join(f"<th>{_inline(c)}</th>" for c in rows[0])
                body = "".join("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in r) + "</tr>" for r in rows[1:])
                out.append(f"<table><tr>{head}</tr>{body}</table>")
            continue
        if re.match(r"^\s*[-*] ", ln):
            flush(); items = []
            while i < len(lines) and re.match(r"^\s*[-*] ", lines[i]):
                items.append("<li>" + _inline(re.sub(r"^\s*[-*] ", "", lines[i])) + "</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue
        para.append(ln); i += 1
    flush()
    return "".join(out), True


def _slug(s: str) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "-", (s or "").strip()).strip("-").lower()
    return s[:40] or "document"


def save_document(settings: Settings, kind: str, text: str, title: str = "") -> Path:
    """Write a deliverable to the owner's Documents folder as a clean, printable page.

    Returns the file path. Open it and print (Save as PDF) for a professional estimate/invoice.
    """
    folder = settings.documents
    folder.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y-%m-%d_%H%M%S")
    name = f"{stamp}_{_slug(title or kind)}.html"
    path = folder / name
    n = 2
    while path.exists():  # two documents in the same second must not overwrite each other
        path = folder / name.replace(".html", f"-{n}.html")
        n += 1
    body, md = render(text)
    page = _TEMPLATE.format(title=html.escape(title or kind), body=body,
                            cls="doc md" if md else "doc", stamp=time.strftime("%d %b %Y"))
    path.write_text(page, encoding="utf-8")
    return path


def list_documents(settings: Settings, limit: int = 50) -> list[dict]:
    """Recent saved documents, newest first: name, when (epoch), size, full path."""
    folder = settings.documents
    if not folder.exists():
        return []
    files = sorted(folder.glob("*.html"), key=lambda p: p.stat().st_mtime, reverse=True)
    out = []
    for p in files[:limit]:
        st = p.stat()
        out.append({"name": p.name, "when": st.st_mtime, "size": st.st_size, "path": str(p)})
    return out


def next_invoice_number(settings: Settings) -> int:
    """1 + how many invoices are already saved — so invoices count up instead of all being INV-001."""
    folder = settings.documents
    if not folder.exists():
        return 1
    return 1 + sum(1 for p in folder.glob("*_invoice*.html"))
