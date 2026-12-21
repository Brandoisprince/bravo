"""Build 152: if the phone screen fails to start, it shows why (never a silent white page)."""
import re

from bravo import web


def test_early_guard_runs_first_and_is_quiet_when_started():
    p = web.PAGE
    assert p.index('<script id="early">') < p.index("<script>")
    assert "BRAVO's screen didn't start properly." in p
    main = re.search(r"<script>(.*?)</script>", p, re.S).group(1)
    assert main.rstrip().endswith("window.BRAVO_STARTED=true;  // the early-warning script stays quiet")


def test_early_guard_is_plain_old_javascript():
    early = re.search(r'<script id="early">(.*?)</script>', web.PAGE, re.S).group(1)
    for modern in ("=>", "const ", "let ", "`", "?.", "??", "class "):
        assert modern not in early, modern
