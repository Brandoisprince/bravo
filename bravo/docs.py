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
.foot{{margin-top:40px;padding-top:12px;border-top:1px solid #e3e6ea;color:#8b949e;font-size:12px}}
@media print{{body{{margin:0;max-width:none}}.foot{{display:none}}}}
</style></head><body>
<div class="doc">{body}</div>
<div class="foot">Prepared with BRAVO · {stamp}</div>
</body></html>
"""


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
    page = _TEMPLATE.format(title=html.escape(title or kind),
                            body=html.escape((text or "").strip()),
                            stamp=time.strftime("%d %b %Y"))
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
