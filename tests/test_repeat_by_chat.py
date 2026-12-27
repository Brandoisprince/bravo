"""Build 311: repeating reminders by chat. "stop the invoices reminder" went to the AI (which can't stop anything);
"undo" after deleting one brought it back WITHOUT its repeat; ticking one off didn't say when it comes back."""
import pytest

from bravo import chatfix, todochat as tc


def say(store, q):
    cmd = tc.parse(chatfix.tidy(q) or q)
    return tc.run(cmd, store) if cmd else None


@pytest.fixture
def two(store):
    say(store, "remind me to send invoices every monday")
    say(store, "remind me to order lumber tomorrow")
    return store


@pytest.mark.parametrize("q", ["stop the invoices reminder", "stop reminding me to send invoices",
                               "cancel the monday invoices reminder", "don't repeat send invoices",
                               "stop repeating send invoices", "no more invoices reminders"])
def test_stop(two, q):
    out = say(two, q)
    assert out.startswith("🛑 Stopped “Send invoices” — it won't come back every Monday")
    assert [t["text"] for t in two.todos()] == ["Order lumber"]


def test_undo_keeps_the_repeat(two):
    say(two, "stop the invoices reminder")
    assert say(two, "undo").startswith("↩️ Put “Send invoices” back")
    assert [t["repeat"] for t in two.todos() if t["text"] == "Send invoices"] == ["weekly:0"]


@pytest.mark.parametrize("q", ["skip this week's invoices", "skip the invoices this week"])
def test_skip_one(two, q):
    before = [t for t in two.todos() if t["text"] == "Send invoices"][0]["due"]
    out = say(two, q)
    after = [t for t in two.todos() if t["text"] == "Send invoices"]
    assert out.startswith("⏭ Skipped one") and len(after) == 1
    assert after[0]["due"] - before == pytest.approx(7 * 86400, abs=3600) and after[0]["repeat"] == "weekly:0"


def test_tick_says_next(two):
    assert "🔁 Next one:" in say(two, "sent the invoices")


def test_list(two):
    out = say(two, "what repeats")
    assert out.startswith("🔁 1 repeating:") and "Send invoices — every Monday" in out and "Order lumber" not in out


@pytest.mark.parametrize("q", ["cancel the order", "skip the lumber", "delete the lumber"])
def test_old_meanings_kept(two, q):  # read exactly as before build 311
    plain = tc.parse(q, _plain=True)
    out = say(two, q) or ""
    assert not out.startswith(("🛑", "⏭")) and (plain is not None or not out)


def test_reminder_that_doesnt_repeat_is_answered_here(two):  # never the AI ("Done!" when nothing stopped)
    assert say(two, "stop the lumber reminder").startswith("🔁 I don't have a repeating reminder for “lumber”")
    assert len(two.todos()) == 2


@pytest.mark.parametrize("q", ["stop the tv", "no more coffee"])
def test_not_repeating_falls_through(two, q):
    assert not say(two, q)  # "" / None → TV commands, leads, or the AI, as before
    assert len(two.todos()) == 2
