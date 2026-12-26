"""Build 276: everyday ways to ask about open quotes reach the pipeline answer, which now lists them."""
import pytest

from bravo import leadchat as lc


@pytest.mark.parametrize("t", ["what's my pipeline", "whats my pipeline look like", "show me my pipeline", "how's my pipeline",
                               "how much money is out there", "what quotes do I have out", "open quotes",
                               "what jobs am I waiting on", "who am I waiting to hear back from"])
def test_reaches_pipeline(t):
    assert lc.parse(t, []) == {"pipeline": True}


@pytest.mark.parametrize("t", ["is the pipeline clogged", "pipeline repair cost", "how much does a pipeline cost"])
def test_plumbing_questions_dont(t):
    assert (lc.parse(t, []) or {}).get("pipeline") is None


def test_lists_hot_first_then_biggest(store):
    for n in ("Bob Smith", "Ace Plumbing", "Jane Doe"):
        store.add_lead(n)
    lc.run(lc.parse("quoted Bob Smith 12k", store.leads()), store)
    lc.run(lc.parse("quoted Ace Plumbing 4500", store.leads()), store)
    ace = next(d for d in store.leads() if d["name"] == "Ace Plumbing")
    store.set_lead_status(ace["id"], "replied")
    out = lc.run({"pipeline": True}, store)
    lines = out.split("\n")
    assert lines[0].startswith("📇 3 open leads worth $16,500")
    assert lines[1:4] == ["• Ace Plumbing $4,500 — replied 🔥", "• Bob Smith $12,000 — waiting on them",
                          "• Jane Doe — not contacted yet"]
