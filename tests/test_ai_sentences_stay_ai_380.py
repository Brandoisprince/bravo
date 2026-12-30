"""Build 380: after ten builds of new chat shortcuts, a sweep of everyday sentences that are NOT commands — they must
still reach the AI (none may be swallowed by a to-do, lead, money, weather or TV rule). Plus: the brief reads °F aloud."""
import pytest

from bravo import morning
from tests.test_web import web  # noqa: F401

STAY_AI = """how do I price a kitchen remodel
what's a good margin for drywall work
write me an email to a customer who is late
should I hire a helper
what came in handy today was my new drill
I paid my dues
the weather has been crazy lately
what's the best truck for contracting
how do I file taxes as a contractor
tell me a joke
I'm tired
can you help me write a contract
how much should I charge per square foot for tile
is it worth buying a skid steer
my back hurts
explain compound interest
what should I name my business
my wife wants a new deck
my daughter is sick
I'm stressed about money
rename my business
follow the money
delete my account
cancel my netflix subscription
remove the old deck
paid off my truck
bob is interested in buying my truck
my phone number is 555-1234
what did I do wrong
what have I done
is it late
is it too late to start a business
how's the market doing
any tips for estimating
what's on my mind
undo the damage
what came in the mail today
is my flight late""".split("\n")


@pytest.fixture
def seeded(web, store):
    store.add_lead("Ace Plumbing", "")
    store.add_todo("Call Bob")
    store.add_todo("Get paid: Ace Plumbing $4,500 (invoiced Dec 1)", 1.0)
    return web


@pytest.mark.parametrize("text", STAY_AI)
def test_goes_to_the_ai(seeded, text):
    r = seeded("/api/chat", {"text": text})
    assert not r.get("handled"), f"{text!r} was swallowed by a shortcut"


def test_degrees_read_aloud():
    assert morning._say("Weather: clear today, high 65°F, low 45°F. Now: 60°F, wind 9 mph.") == \
        "Weather: clear today, high 65 degrees, low 45 degrees. Now: 60 degrees, wind 9 miles an hour."
