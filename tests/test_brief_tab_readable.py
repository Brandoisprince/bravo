"""Build 222: Brief tab — '7:30 AM' not '07:30', the 24-hour report without # / - / _ marks, and the
What's new box shows it opens."""
import subprocess

from bravo import web as webmod


def test_page_bits():
    p = webmod.PAGE
    assert '<div id="briefx"></div>' in p and 'mdLite($("briefx"),s.brief);' in p
    assert '" at "+hm12(m.at)' in p and "What's new in BRAVO&nbsp;▸</summary>" in p


def test_hm12_and_mdlite_in_node():
    import re
    js = re.search(r"function hm12\(t\)\{.*?\n\}|function hm12\(t\)\{[^\n]*\n[^\n]*\}", webmod.PAGE, re.S).group(0)
    out = subprocess.run(["node", "-e", js + ';console.log([hm12("07:30"),hm12("18:05"),hm12("00:00"),hm12("12:15"),hm12("x")].join("|"))'],
                         capture_output=True, text=True, timeout=20).stdout.strip()
    assert out == "7:30 AM|6:05 PM|12:00 AM|12:15 PM|x"
