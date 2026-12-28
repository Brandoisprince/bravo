"""Build 326: a lead added from 🔎 Find businesses showed a long raw Google Maps address and a phone number you
couldn't tap. Leads now show 📞 tap-to-call and short 🗺 Map / 🌐 Site links (text is never turned into HTML)."""
from bravo import web


def test_linkify_in_lead_notes():
    p = web.PAGE
    assert "function linkify(box,text)" in p
    assert 'linkify(box,lines.join("\\n"));return box;' in p
    assert 'a.href="tel:"+m[2].replace(/[^\\d+]/g,"")' in p and '"🗺 Map":"🌐 Site"' in p
    assert "(https?:\\/\\/[^\\s·]+)" in p  # only http(s) links — never javascript: or other schemes
    assert "createTextNode" in p  # everything else stays plain text
