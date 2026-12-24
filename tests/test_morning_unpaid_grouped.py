"""Build 217: several unpaid invoices → a total first, and "(3 days late)" said once when it's the same."""
import time

from bravo import morning


def at(y, m, d, h, mi=0):
    return time.mktime((y, m, d, h, mi, 0, 0, 0, -1))


NOW = at(2026, 12, 23, 7)


def inv(i, who, amt, due):
    return {"id": i, "who": who, "amount": amt, "due": due}


def test_one():
    assert morning._unpaid_line([inv(1, "Bob Smith", 4500, at(2026, 12, 22, 9))], NOW).startswith(
        "Unpaid: Bob Smith $4,500 (1 day late). Say")


def test_same_lateness_said_once():
    line = morning._unpaid_line([inv(1, "Ace", 9800, at(2026, 12, 20, 9)), inv(2, "Zed Co", 1200, at(2026, 12, 20, 9))], NOW)
    assert line.startswith("Unpaid: $11,000 from 2 customers, all 3 days late — Ace $9,800; Zed Co $1,200.")
    assert line.count("late") == 1


def test_mixed_lateness_and_overflow():
    xs = [inv(i, f"C{i}", 100 * i, at(2026, 12, 23 - i, 9)) for i in range(1, 7)]
    line = morning._unpaid_line(xs, NOW)
    # build 237: most overdue first (the one to chase), so the overflow drops the newest
    assert line.startswith("Unpaid: $2,100 from 6 customers — C6 $600 (6 days late); C5 $500 (5 days late);")
    assert "; and 2 more." in line


def test_no_amounts():
    line = morning._unpaid_line([inv(1, "Ace", None, at(2026, 12, 20, 9)), inv(2, "Zed", None, at(2026, 12, 20, 9))], NOW)
    assert line.startswith("Unpaid: 2 customers, all 3 days late — Ace; Zed.")
