"""Build 306: on the secure (HTTPS) Tailscale link, the phone keeps a copy of the PAGE so the Home Screen icon opens
with "Can't reach your PC" instead of Safari's white error when the PC is off. Checked in Playwright: PC killed,
page reopened → BRAVO's own warning. Only the page is ever stored — never API answers, money or the key."""
import urllib.request

from bravo import web as webmod
from tests.test_web import BASE, web  # noqa: F401


def test_registered_only_where_iphones_allow_it():
    js = webmod.PAGE
    assert 'navigator.serviceWorker.register("/sw.js")' in js
    assert '(location.protocol=="https:"||location.hostname=="localhost")' in js


def test_only_the_page_is_touched():
    sw = webmod.SW_JS
    assert 'if(r.mode!=="navigate"||r.method!=="GET")return;' in sw  # API calls (fetch) pass straight through
    assert 'if(p!=="/"&&p!=="/index.html")return;' in sw
    assert 'c.put("/",copy)' in sw and sw.count(".put(") == 1  # saved under "/", never the ?k= address


def test_served_without_a_key(web):  # noqa: F811
    with urllib.request.urlopen(BASE[0] + "/sw.js", timeout=5) as r:
        assert "javascript" in r.headers["Content-Type"] and b"bravo-page-v1" in r.read()


def test_page_has_no_secrets_in_it(web):  # noqa: F811
    with urllib.request.urlopen(BASE[0] + "/", timeout=5) as r:
        html = r.read().decode()
    import re
    assert not re.search(r"sk-ant-[A-Za-z0-9_-]{20,}", html)  # the box's placeholder "sk-ant-..." is fine
