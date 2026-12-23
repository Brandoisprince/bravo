"""Build 223: Mind-tab buttons that need a brain (Think now, Scan now, Marathon start, evolve personality) say so
and open the brain setup, instead of queueing work that quietly fails (or "Reviewing…" forever).
Checked in a real browser too: with no brain each one lands on the brain tab and calls nothing."""
from bravo import web as webmod


def test_guards():
    p = webmod.PAGE
    assert "function needBrain(){if(!noBrain)return false;" in p
    for fn in ("async function scanNow(){if(needBrain())return;", "async function evolveNow(){if(needBrain())return;",
               "async function thinkNow(){if(needBrain())return;",
               'async function marathon(){const on=$("marbtn").textContent.includes("Stop");if(!on&&needBrain())return;'):
        assert fn in p, fn
