"""The morning brief out loud: always a pop-up first, and a spoken question always says where to
answer it.

Build 69: the owner reported the PC asking questions with nothing on screen and nowhere to answer.
Build 70: the owner said talking any time is fine — so 'any time' is the default and the
mornings-only window is an option.
"""
import time

from bravo import morning
from tests.test_web import web  # noqa: F401  (reuse the live-server fixture)

BRIEF = ("Good morning. Here's your brief.\n\nNothing new overnight.\n\n"
         "To chase today: 2 new leads to pitch.\n\n"
         "Question for you: What's something you believe that most people around you don't?")


def _at(hh, mm):
    lt = time.localtime()
    return time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, hh, mm, 0, 0, 0, -1))


def test_question_is_found_for_the_phone():
    assert morning.question_of(BRIEF).startswith("What's something you believe")
    assert morning.question_of("no question here") == ""


def test_spoken_question_always_says_where_to_answer():
    s = morning.spoken(BRIEF)
    assert "Today's question: What's something you believe" in s
    assert "Answer in the Brief tab on your phone" in s
    assert "2 new leads" in s and s.endswith("The full brief is in the Brief tab.")
    assert len(morning.spoken(BRIEF * 20)) <= 380
    assert "question" not in morning.spoken("Good morning.\n\nQuiet night.").lower()


def test_talks_any_time_by_default(monkeypatch):
    monkeypatch.setenv("BRAVO_MORNING_AT", "07:30")
    monkeypatch.setenv("BRAVO_MORNING_SPEAK", "on")
    monkeypatch.delenv("BRAVO_SPEAK_WHEN", raising=False)
    assert morning.speak_when() == "anytime"
    assert morning.may_speak(_at(23, 33)) and morning.may_speak(_at(7, 45))
    monkeypatch.setenv("BRAVO_MORNING_SPEAK", "off")
    assert not morning.may_speak(_at(7, 45))                 # the on/off switch still rules


def test_mornings_only_option(monkeypatch):
    monkeypatch.setenv("BRAVO_MORNING_AT", "07:30")
    monkeypatch.setenv("BRAVO_MORNING_SPEAK", "on")
    monkeypatch.setenv("BRAVO_SPEAK_WHEN", "morning")
    assert morning.may_speak(_at(7, 45))
    assert morning.may_speak(_at(10, 30))
    assert not morning.may_speak(_at(10, 31))
    assert not morning.may_speak(_at(23, 33))       # the owner's case: PC switched on late
    assert not morning.may_speak(_at(7, 0))
    monkeypatch.setenv("BRAVO_MORNING_SPEAK", "off")
    assert not morning.may_speak(_at(7, 45))


def _tick(settings, store, monkeypatch, can_speak):
    from bravo import pc
    from bravo.web import Jobs
    calls = []
    monkeypatch.setattr(pc, "act", lambda a, arg="", **k: calls.append((a, arg)) or "")
    monkeypatch.setattr(morning, "due", lambda st: True)
    monkeypatch.setattr(morning, "may_speak", lambda now=None: can_speak)
    Jobs(settings).morning_tick(store)
    return calls


def test_late_night_brief_is_silent(settings, store, monkeypatch):
    calls = _tick(settings, store, monkeypatch, can_speak=False)
    assert not any(a == "speak" for a, _ in calls)
    assert morning.latest(store)            # still made — readable in the Brief tab


def test_spoken_brief_pops_up_first_and_points_to_the_brief_tab(settings, store, monkeypatch):
    calls = _tick(settings, store, monkeypatch, can_speak=True)
    acts = [a for a, _ in calls]
    assert "speak" in acts and "notify" in acts[:acts.index("speak")]   # pop-up before sound
    said = next(arg for a, arg in calls if a == "speak")
    assert "Question for you" not in said and "Brief tab" in said


def test_answer_goes_to_about_me(web, settings):
    from bravo import persona
    web("/api/morning", {"go": 1})
    assert web("/api/morning/answer", {"answer": "   "})["ok"] is False
    r = web("/api/morning/answer", {"answer": "Small builders can win with good websites."})
    assert r["ok"]
    web("/api/morning/answer", {"answer": "Second thought."})
    ctx = persona.owner_context(settings)
    assert "Small builders can win" in ctx and "Second thought." in ctx
    assert ctx.count("## My answers to BRAVO's questions") == 1
    assert "Q (" in ctx


def test_speak_when_setting_from_the_phone(web, monkeypatch):
    monkeypatch.setenv("BRAVO_SPEAK_WHEN", "anytime")
    web("/api/morning/set", {"speak_when": "morning"})
    assert morning.speak_when() == "morning"
    web("/api/morning/set", {"speak_when": "nonsense"})
    assert morning.speak_when() == "anytime"


def test_spoken_date_reads_naturally():
    import time as _t
    from bravo import morning as m
    lt = _t.strptime("2026-12-08", "%Y-%m-%d")
    assert m.spoken_date(lt) == "Tuesday, December 8th"
    for d, want in ((1, "1st"), (2, "2nd"), (3, "3rd"), (11, "11th"), (12, "12th"), (13, "13th"),
                    (21, "21st"), (22, "22nd"), (23, "23rd"), (31, "31st")):
        assert m._ordinal(d) == want


def test_long_line_does_not_silence_security_approvals_or_money():
    long = "Overnight I had 3 thoughts. The latest: " + "; ".join(["a long musing about drywall estimates"] * 8) + "."
    t = ("Good morning. It's Saturday, December 19th.\n\n" + long +
         "\n\nSecurity: odd login. Details in PC, Security watch.\n\n2 things waiting for your OK in Approvals."
         "\n\nTo chase today: no reply yet from Ace Plumbing after 3+ days — send a follow-up.\n\nQuestion for you: Q?")
    s = morning.spoken(t)
    assert len(s) <= 380
    assert s.index("Good morning") < s.index("Security") < s.index("waiting for your OK") < s.index("To chase")
    assert "after 3 days or more" in s and "3+" not in s
    assert "drywall" not in s          # the long line is the one left out
