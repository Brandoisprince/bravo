"""Build 119: saved estimates/invoices can be opened on the phone — and nothing outside Documents."""
import urllib.error

import pytest

from bravo import docs
from tests.test_web import web  # noqa: F401


def test_view_a_saved_document(web, settings):
    p = docs.save_document(settings, "invoice", "Amount due $500", title="invoice INV-001")
    r = web("/api/documents/view", {"name": p.name})
    assert r["ok"] and "Amount due $500" in r["html"] and "INV-001" in r["html"]


@pytest.mark.parametrize("name", ["../config.json", "..%2Fx.html", "/etc/passwd", "x.txt", "",
                                  "a/b.html", "....html", ".hidden.html"])
def test_nothing_outside_documents(web, settings, name):
    (settings.documents).mkdir(parents=True, exist_ok=True)
    with pytest.raises(urllib.error.HTTPError) as e:
        web("/api/documents/view", {"name": name})
    assert e.value.code == 404


def test_symlink_out_of_folder_refused(settings, tmp_path):
    settings.documents.mkdir(parents=True, exist_ok=True)
    secret = tmp_path / "secret.html"
    secret.write_text("secret")
    (settings.documents / "link.html").symlink_to(secret)
    assert docs.read_document(settings, "link.html") is None


def test_phone_view_is_sandboxed():
    from bravo import web as w
    assert 'f.setAttribute("sandbox","")' in w.PAGE and "viewDoc(d.name)" in w.PAGE


def test_button_rows_wrap_on_a_phone():
    from bravo import web as w
    assert ".row{display:flex;flex-wrap:wrap;" in w.PAGE      # Money tab was 792px wide on an iPhone
    assert 'id="earnkinds" class="row" style="margin-top:8px;flex-wrap:wrap"' in w.PAGE
