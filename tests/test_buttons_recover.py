"""Build 288: a button that greys itself out while it talks to the PC stayed dead when the PC didn't answer —
"💵 Paid" said "try again once it's back" but couldn't be tapped again (checked old vs new in Playwright).
Every such button now comes back on a failure: Paid, ✅ Done, Snooze, Stop, Update, Set up brain."""
import re

from bravo import web as webmod


def test_no_button_left_dead():
    js = webmod.PAGE
    # "X.disabled=true;await api(…)" with nothing to undo it on failure — the build-288 bug
    bad = re.findall(r"\b(\w+)\.disabled=true;(?:const \w+=)?await api\(", js)
    assert not bad, bad


def test_the_fixed_ones():
    js = webmod.PAGE
    for v in ("st", "ok", "zz", "pd", "main"):
        assert re.search(rf"\b{v}\.disabled=true;try\{{await api\(.*?\}}finally\{{{v}\.disabled=false;\}}", js), v
    assert 'catch(e){x.disabled=false;throw e;}' in js and 'catch(e){f.disabled=false;throw e;}' in js
    assert 'catch(e){$("brainbtn").disabled=false;throw e;}' in js
