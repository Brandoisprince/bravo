"""Build 150: phone numbers in chat are tappable; the page never uses syntax older iPhones can't parse."""
import re

from bravo import web


def _script():
    return re.search(r"<script>(.*?)</script>", web.PAGE, re.S).group(1)


def test_phone_numbers_become_tel_links():
    assert 'a.href="tel:"' in _script()


def test_no_regex_lookbehind_anywhere():
    # Safari before iOS 16.4 throws a SyntaxError on (?<= / (?<! — the WHOLE page would go blank (white page)
    assert not re.search(r"\(\?<[=!]", _script())
