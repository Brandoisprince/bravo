"""Build 259: the To-do tab shows "💵 Still owes you $2,500" under "Call Bob Smith" — same rule as the brief."""
from bravo import web as webmod
from tests.test_web import no_proxy, web  # noqa: F401


def test_api_adds_owes(web, store):  # noqa: F811
    store.add_todo("Get paid: Bob Smith $4,500 (invoiced Dec 1)")
    store.add_todo("Call Bob Smith about the deck")
    store.add_todo("Order drywall")
    done = store.add_todo("Text Bob Smith the photos")
    store.complete_todo(done)
    by = {t["text"]: t for t in web("/api/todos")["todos"]}
    assert by["Call Bob Smith about the deck"]["owes"] == "still owes you $4,500"
    assert "owes" not in by["Order drywall"] and "owes" not in by["Get paid: Bob Smith $4,500 (invoiced Dec 1)"]
    assert "owes" not in by["Text Bob Smith the photos"]  # ticked off — no nudge


def test_page():
    p = webmod.PAGE
    assert 'if(t.owes){const ow=el("div",null,"💵 "+t.owes.charAt(0).toUpperCase()+t.owes.slice(1))' in p
