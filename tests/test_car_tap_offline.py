"""Build 289: Car tab when the PC drops mid-command.
- After "are you sure?" → OK, the line said "Sending… checking with the car" and stayed there forever if the PC
  never answered (old vs new checked in Playwright). Now it says plainly that nothing was sent — or, on a timeout,
  that the car MAY have got it and to look at the readings first.
- "Not allowed yet — switch on CONTROL_SUPPORTED_LOCKS" named an internal code; it now names the switch on screen."""
from bravo import automotive as au, web as webmod


def test_sending_line_never_sticks():
    js = webmod.PAGE
    assert "never leave \"Sending…\" up when the PC dropped" in js
    assert "nothing was sent to the car" in js and "the car MAY have got it" in js


def test_permission_message_names_the_switch(store):
    v = au.enroll(store, "Truck", "simulated")
    vid = v["id"] if isinstance(v, dict) else v
    r = au.run_command(store, vid, "unlock", confirm=True)
    assert not r["ok"]
    assert "CONTROL_SUPPORTED" not in r["message"]
    assert "“Control locks”" in r["message"] and "What BRAVO may do with Truck" in r["message"]


def test_labels_match_the_page():
    for code, label in au.PERM_LABEL.items():
        assert f'{code}:"{label}"' in webmod.PAGE
