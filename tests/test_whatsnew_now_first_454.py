"""Build 454: "what's new" showed each build's FIRST sentence, which often described the old problem ("… went to the
AI") — it read like the feature had just broken. It now leads with what it does now."""
from bravo import whatsnew


def _one(text: str) -> str:
    return whatsnew._one_line("## Build 1\n- " + text)


def test_leads_with_now():
    assert _one("“Anything I should know?”, “fill me in” and “where do things stand?” went to the AI. Now they give "
                "today's brief.") == "“Anything I should know?” / “fill me in” → now they give today's brief"


def test_dash_now():
    assert _one("Moving to-dos: “buy screws can wait till Friday” went to the AI — now they move it.") == \
        "Moving to-dos: “buy screws can wait till Friday” → now they move it"


def test_later_now_and_quoted_topic():
    out = _one("Truck questions without saying “the truck”: “what's my range?” went to the AI. With a vehicle added "
               "they now read the truck.")
    assert out == "Truck questions without saying “the truck”: “what's my range?” → with a vehicle added they now read the truck"


def test_plain_entry_unchanged():
    assert _one("Truck service log by chat: saves jobs. More text.") == "Truck service log by chat: saves jobs"


def test_recent_never_says_went_to_the_ai_first():
    for b, line in whatsnew.recent(10):
        assert not line.rstrip("…").endswith("went to the AI"), (b, line)
