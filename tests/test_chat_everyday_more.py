"""Build 226: "remind me in 20 minutes to …", timers, honest no-alarm reply, "move Bob Smith to won"."""
import pytest

from bravo import leadchat, todochat


@pytest.mark.parametrize("s,add", [
    ("remind me in 20 minutes to check the oven", "Check the oven in 20 minutes"),
    ("remind me tomorrow to call Bob Smith", "Call Bob Smith tomorrow"),
    ("remind me at 3 to call the supplier", "Call the supplier at 3"),
    ("remind me to call the supplier", "Call the supplier"),
])
def test_remind_when_first(s, add):
    assert todochat.parse(s) == {"add": add}


def test_timer_and_alarm(store):
    out = todochat.run(todochat.parse("set a timer for 10 minutes"), store)
    assert "Timer is up (10 minutes)" in out and store.todos()[0]["due"]
    for s in ("wake me up at 6", "set an alarm for 6am", "wake me"):
        said = todochat.run(todochat.parse(s), store)
        assert "can't wake you" in said and "Clock app" in said
    assert len(store.todos()) == 1


def test_move_lead_to_status(store):
    store.add_lead("Bob Smith", "")
    for s in ("move Bob Smith to won", "put Bob Smith in lost"):
        assert todochat.parse(s) is None or todochat.parse(s).get("loose") is None
        assert leadchat.parse(s, store.leads())["status"] in ("won", "lost")
    assert todochat.parse("move the supplier call to friday")["when"] == "friday"
