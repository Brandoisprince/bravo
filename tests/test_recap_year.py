"""Build 185: the weekly recap shows the running total won this calendar year."""
import time

from bravo import recap

NOW = time.mktime((2026, 12, 22, 9, 0, 0, 0, 0, -1))
DAY = 86400


def lead(status, value=0, updated=NOW, created=NOW - 90 * DAY, name="X"):
    return {"status": status, "value": value, "updated": updated, "created": created, "name": name}


def test_year_total_counts_only_this_year():
    leads = [lead("won", 4500, NOW - 2 * DAY),                      # this week
             lead("won", 12000, NOW - 60 * DAY),                   # October
             lead("won", 8000, time.mktime((2025, 12, 1, 9, 0, 0, 0, 0, -1)))]  # last year
    r = recap.summarize(leads, NOW)
    assert r["won_year"] == 2 and r["won_year_usd"] == 16500
    assert "📅 $16,500 in 2 jobs won so far in 2026." in r["lines"]
    assert "💵 $4,500 in jobs won this week." in r["lines"]


def test_no_year_line_when_it_would_repeat_the_week():
    r = recap.summarize([lead("won", 4500, NOW - 2 * DAY)], NOW)
    assert not any(l.startswith("📅") for l in r["lines"])


def test_wins_without_prices_still_count():
    r = recap.summarize([lead("won", 0, NOW - 30 * DAY), lead("won", 0, NOW - 40 * DAY)], NOW)
    assert "📅 2 jobs won so far in 2026." in r["lines"]


def test_new_year_resets():
    jan2 = time.mktime((2027, 1, 2, 9, 0, 0, 0, 0, -1))
    r = recap.summarize([lead("won", 4500, NOW)], jan2)
    assert r["won_year"] == 0 and not any(l.startswith("📅") for l in r["lines"])
