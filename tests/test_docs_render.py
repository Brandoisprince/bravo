"""Saved documents: AI markdown prints cleanly, nothing unsafe gets through, no overwrites."""
from bravo import docs


def test_plain_text_stays_plain():
    h, md = docs.render("Hi Joe,\nThanks for the call.\n\nTotal: $1,200")
    assert not md and "Hi Joe," in h and "<" not in h.replace("&lt;", "")


def test_markdown_estimate_becomes_clean_html():
    text = ("# Estimate\n**Client:** Joe's Roofing\n\n| Item | Cost |\n|---|---|\n| Gutters | $800 |\n"
            "| Labor | $400 |\n\n- Includes cleanup\n- 1 year warranty\n---\nThanks!")
    h, md = docs.render(text)
    assert md
    assert "<h1>Estimate</h1>" in h and "<b>Client:</b> Joe&#x27;s Roofing" in h
    assert "<th>Item</th><th>Cost</th>" in h and "<td>Gutters</td><td>$800</td>" in h
    assert "|---|" not in h and "<ul><li>Includes cleanup</li><li>1 year warranty</li></ul>" in h
    assert "<hr>" in h and "**" not in h


def test_no_html_injection():
    h, _ = docs.render("# Hi <script>alert(1)</script>\n**<img src=x onerror=alert(1)>**\n| <b>x</b> | y |")
    assert "<script>" not in h and "<img" not in h and "&lt;script&gt;" in h
    assert "<b>x</b>" not in h


def test_same_second_saves_do_not_overwrite(settings, monkeypatch):
    monkeypatch.setattr(docs.time, "strftime", lambda f, *a: "2026-12-18_090000" if "%H" in f else "18 Dec 2026")
    a = docs.save_document(settings, "estimate", "first")
    b = docs.save_document(settings, "estimate", "second")
    assert a != b and "first" in a.read_text() and "second" in b.read_text()
    assert 'class="doc md"' in docs.save_document(settings, "invoice", "**Total:** $5").read_text()
