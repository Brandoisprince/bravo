"""Everyday messages meant for the AI must never be caught by a no-AI chat shortcut (builds 128–129),
and the real shortcut phrases must keep working. Add every new misfire here."""
import pytest

from bravo import carchat, clock, commands, leadchat, todochat

V = [{"id": 1, "name": "Truck"}]
T = [{"id": "d1", "protocol": "roku", "name": "Living Room TV", "host": "192.168.0.50"}]
L = [{"id": 1, "name": "Ace Plumbing", "status": "new"}]

FOR_THE_AI = [
    "write me an estimate for a kitchen remodel", "how much should I charge to hang drywall",
    "my truck needs new tires what brand should I get", "is it worth buying a new truck for the business",
    "how do I get more clients", "turn this list into an email", "remind me what we talked about yesterday",
    "put together a proposal for Ace Plumbing", "mark down the price by 10 percent", "add 10 percent to the estimate",
    "the customer said no to the price, how do I respond", "ace plumbing wants a quote for gutters",
    "turn on the charm in this email", "what should I watch on tv tonight", "what time does home depot close",
    "I won the lottery", "new lead ideas for my business", "show me how to grow my business",
    "help me write a follow up", "my to do list is too long, help me prioritize", "pause and think about this",
    "back to the estimate", "open the door for new clients", "lock in a price with the customer",
    "turn off notifications on my phone", "start a new business plan", "is my truck worth more than 20k",
    "tv commercials for contractors - are they worth it", "volume pricing for drywall", "mute the noise and focus",
    "what's my truck's resale value", "remind me to remind you", "tick off the boxes in this checklist",
    "lead paint rules for old houses", "how do I test for lead paint", "the tv in the waiting room should play what",
    "should I put a tv in the office", "what's on the agenda today", "add a line about warranty to the estimate",
    "I'm done with this project", "done deal!", "mark my words", "todo apps you recommend",
    "what do I have to do to get a contractor license", "I pitched the idea to my wife", "landed the plane",
    "I emailed the customer yesterday", "Ace Plumbing is a good client", "new lead generation ideas",
    "volume of concrete for a 10x10 slab", "turn the estimate into an invoice", "go back to the previous answer",
    "play devil's advocate on my pricing", "louder colors for the logo?",
    # build 153: general car questions and TV complaints
    "what's the tire pressure for a F-150", "check engine light meaning P0420", "fuel level sensor replacement cost",
    "how much fuel is left in the budget", "odometer rollback laws", "my tv volume is stuck at 10",
    "the tv keeps turning off by itself", "Ace Plumbing is $500 cheaper than the other guy",
    "is Ace Plumbing worth $4,500", "what channel is the game on", "scratch that",
]


@pytest.mark.parametrize("text", FOR_THE_AI)
def test_goes_to_the_ai(text, store):
    assert todochat.parse(text) is None or todochat.run(todochat.parse(text), store) == ""
    assert leadchat.parse(text, L) is None
    assert carchat.parse(text, V) is None
    assert not clock.answer(text) and not clock.help_answer(text)
    assert commands.parse(text, T) is None


SHORTCUTS = [
    ("turn off the tv", "tv"), ("tv volume up 3", "tv"), ("play youtube on the tv", "tv"), ("is the tv on", "tv"),
    ("is my truck locked", "car"), ("where did I park my truck", "car"),
    ("remind me to call the supplier", "todo"), ("todo: pick up permits", "todo"), ("done: call the supplier", "todo"),
    ("new lead: Ace Plumbing — no website", "lead"), ("lead: Bay Builders", "lead"), ("Ace Plumbing replied", "lead"),
    ("what time is it", "clock"), ("help", "clock"),
]


@pytest.mark.parametrize("text,kind", SHORTCUTS)
def test_real_shortcuts_still_work(text, kind):
    got = {"tv": lambda: commands.parse(text, T), "car": lambda: carchat.parse(text, V),
           "todo": lambda: todochat.parse(text), "lead": lambda: leadchat.parse(text, L),
           "clock": lambda: clock.answer(text) or clock.help_answer(text)}[kind]()
    assert got
