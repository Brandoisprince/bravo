"""Build 292: checking the help list found two misses — a plain "undo" with nothing to undo went to the AI
(which can't take anything back), and "switch to HDMI 2" on a Roku stick said "Couldn't find hdmi 2. Installed: …"."""
from bravo import commands, todochat as tc


def test_bare_undo_answers_here(store):
    out = tc.run(tc.parse("undo"), store)
    assert out.startswith("↩️ Nothing for me to undo right now")


def test_conversational_undo_still_goes_to_the_ai(store):
    assert tc.run(tc.parse("I didn't mean that"), store) == ""


def test_hdmi_on_a_stick():
    dev = {"name": "Bedroom Roku", "kind": "roku", "host": "192.168.0.51", "id": 1}
    stick = lambda m, u, t: (200, '<apps><app id="837">YouTube</app></apps>') if u.endswith("/query/apps") \
        else (200, "")  # noqa: E731
    out = commands.run({"device": dev, "action": "launch", "app": "hdmi 2", "repeat": 1}, _http=stick)
    assert "Roku stick or box, not a Roku TV" in out and "Installed" not in out
