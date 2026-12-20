"""Build 151: the phone page must run on older iPhones (ES2017). Skips where node/npm aren't available."""
import importlib.util
import re
from pathlib import Path

import pytest

from bravo import web

spec = importlib.util.spec_from_file_location("check_js", Path(__file__).parents[1] / "release" / "check_js.py")
check_js = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_js)


def _check(src):
    try:
        return check_js.check(src)
    except RuntimeError as e:
        pytest.skip(str(e))


def test_page_parses_as_es2017():
    script = re.search(r"<script>(.*?)</script>", web.PAGE, re.S).group(1)
    assert _check(script) == ""


@pytest.mark.parametrize("bad", ["var r=/(?<!a)b/;", "var x=a?.b;", "var y=a??1;", "a||=1;"])
def test_checker_catches_new_syntax(bad):
    assert _check(bad) != ""
