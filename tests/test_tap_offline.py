"""Build 287: when the PC drops mid-tap.
- A failed Undo used to vanish with the bar, so a deleted to-do or lead was gone for good: the bar now comes back
  ("⚠ Undo didn't reach your PC — tap Undo again") and keeps the same undo, so a second tap restores it.
- The "that didn't go through" note now shows only right after a real tap; a background refresh failing stays quiet
  (the "can't reach your PC" banner covers that).
Both checked in a real browser (Playwright, iPhone SE) during the build."""
from bravo import web as webmod


def test_undo_retry():
    js = webmod.PAGE
    assert 'try{await undo();}' in js
    assert 'undoBar("⚠ Undo didn\'t reach your PC — tap Undo again",undo)' in js


def test_only_after_a_real_tap():
    js = webmod.PAGE
    assert js.count('addEventListener("unhandledrejection"') == 1  # one net, not two
    assert 'if(ev.isTrusted)lastTap=Date.now()' in js
    assert '&&Date.now()-lastTap>130000){e.preventDefault();return;}' in js
