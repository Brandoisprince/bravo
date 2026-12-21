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


_INV_LOCK = __import__("threading").Lock()
INV_SETTING = "invoice_last_number"


def claim_invoice_number(settings: Settings, store) -> int:
    """Hand out the next invoice number and REMEMBER it, so a number is never reused — even if an
    old invoice file is deleted, or two invoices are written at the same time."""
    with _INV_LOCK:
        try:
            last = int(store.get_setting(INV_SETTING, "0") or 0)
        except (TypeError, ValueError):
            last = 0
        n = max(last + 1, next_invoice_number(settings))
        store.set_setting(INV_SETTING, str(n))
        return n


def release_invoice_number(store, n: int) -> bool:
    """Give back a number whose invoice was never written (the job failed or was stopped) — only if no
    later invoice took a number since, so numbers stay in order and are never handed out twice."""
    with _INV_LOCK:
        try:
            last = int(store.get_setting(INV_SETTING, "0") or 0)
        except (TypeError, ValueError):
            return False
        if last != n:
            return False
        store.set_setting(INV_SETTING, str(n - 1))
        return True


# ---------- money math check: an AI can add up wrong; a customer must never get a bad total ----------
_AMT = re.compile(r"(-)?\$\s?(-)?([\d,]+(?:\.\d{1,2})?)(?:\s?(k|m|thousand|million)\b)?", re.I)
_SCALE = {"k": 1e3, "thousand": 1e3, "m": 1e6, "million": 1e6}
_RATE = re.compile(r"/\s?(?:hr|hour|h|sq|ft|day|week|month|unit|ea)\b|\bper\b|\beach\b|\bx\s?\$|×", re.I)


def _money(line: str) -> float | None:
    """The line's amount = its LAST dollar figure (a table's line-total column)."""
    hits = _AMT.findall(line)
    if not hits:
        return None
    neg1, neg2, num, scale = hits[-1]
    try:
        v = float(num.replace(",", "")) * _SCALE.get(scale.lower(), 1)  # "$12k" is 12,000, not 12
    except ValueError:
        return None
    return -v if (neg1 or neg2) else v


_TOTAL_WORDS = {"total", "grand", "due", "amount", "balance", "the", "estimated", "estimate", "invoice", "project",
                "job", "cost", "price", "final", "new", "quote", "bid", "usd", "now", "today", "remaining"}


def _is_grand_total(label: str) -> bool:
    """'Total', 'Grand total', 'Total due', 'Balance due' — not 'Total labor' / 'Materials total' (a line item)."""
    head = label.split("$")[0]
    words = re.findall(r"[a-z]+", head)
    if not re.search(r"\b(?:total|amount due|balance due)\b", head):
        return False
    return all(w in _TOTAL_WORDS for w in words)


def check_math(text: str) -> str:
    """'' when the numbers add up (or can't be checked safely); else a plain warning for the OWNER.

    Checks: line items → subtotal, and subtotal ± tax/fees/discount → total. Skips the item check
    when any item line is a rate ('$65/hr', 'per sq ft') — that can't be summed without guessing."""
    items: list[float] = []
    sub = total = None
    adj: list[float] = []
    rate_seen = unsure = False
    for raw in (text or "").splitlines():
        line = raw.strip().strip("|").strip()
        label = re.sub(r"[*_#|`]", " ", line).lower()
        if total is not None:
            break                                  # deposits / payment terms after the total
        if re.search(r"\$\s?[\d,.]+\s*(?:[-–—]|to)\s*\$", line):
            return ""                              # a price RANGE can't be added up — don't guess
        if re.search(r"\b(?:optional|add-?on|upgrade|alternate|not included|excluded|allowance)\b", label):
            unsure = True                          # extras the customer may or may not take
            continue
        amt = _money(line)
        if amt is None:
            if re.search(r"\b(?:tax|discount|fee|fees|surcharge)\b", label):
                unsure = True                      # "Tax (8%)" with no dollar figure: can't check
            continue
        if re.search(r"\bsub ?-?total\b", label):
            sub = amt
        elif _is_grand_total(label):
            total = amt
        elif re.search(r"\b(?:deposit|retainer|payment|paid|credit)\b", label):
            if re.search(r"\b(?:paid|received|already|credit|less)\b", label):
                adj.append(-abs(amt))              # money already in: comes OFF what's still owed
            else:
                unsure = True                      # "Deposit required: $500" isn't a charge or a credit
            continue
        elif re.search(r"\b(?:tax|discount|fee|fees|surcharge)\b", label):
            adj.append(-abs(amt) if "discount" in label else amt)
        elif sub is None:
            if _RATE.search(line) and len(_AMT.findall(line)) == 1:
                rate_seen = True
            items.append(amt)
        else:
            adj.append(-abs(amt) if "discount" in label else amt)
    problems = []
    if sub is not None and len(items) >= 2 and not rate_seen and abs(sum(items) - sub) > 0.01:
        problems.append(f"the line items add up to ${sum(items):,.2f} but the subtotal says ${sub:,.2f}")
    base = sub if sub is not None else (sum(items) if len(items) >= 2 and not rate_seen else None)
    if base is not None and total is not None and not unsure and abs(base + sum(adj) - total) > 0.01:
        if adj:
            a = sum(adj)
            what = "tax/fees" if all(x >= 0 for x in adj) else "payments/discounts" if all(x <= 0 for x in adj) \
                else "tax, fees and payments"
            problems.append(f"{'subtotal' if sub is not None else 'the items'} ${base:,.2f} "
                            f"{'plus' if a >= 0 else 'minus'} {what} ${abs(a):,.2f} = ${base + a:,.2f}, "
                            f"but the total says ${total:,.2f}")
        else:
            problems.append(f"{'the subtotal is' if sub is not None else 'the items add up to'} ${base:,.2f}, "
                            f"but the total says ${total:,.2f}")
    if not problems:
        return ""
    return ("⚠️ Check the math before you send this: " + "; ".join(problems)
            + ". (BRAVO added it up itself — the AI's numbers don't match.)")


_DOC_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,120}\.html$")


def read_document(settings: Settings, name: str) -> str | None:
    """A saved document's page, by its plain file name — only from the Documents folder, nothing else."""
    if not _DOC_NAME.match(name or "") or ".." in name:
        return None
    folder = settings.documents.resolve()
    path = (folder / name).resolve()
    if path.parent != folder or not path.is_file():
        return None
    return path.read_text(encoding="utf-8", errors="replace")[:2_000_000]
