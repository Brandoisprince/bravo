"""Build 255: ticking a to-do on a long list drops it to the bottom, out of sight — a bar at the bottom of
the screen says "✅ Ticked off “X”" with a 44px Undo. Checked in Playwright on a 320px phone with 60 to-dos."""
from bravo import web as webmod


def test_page_bits():
    p = webmod.PAGE
    assert "function undoBar(text,undo)" in p and "position:fixed" in p and "env(safe-area-inset-bottom)" in p
    assert 'if(!t.done)undoBar("✅ Ticked off “"+t.text+"”"' in p
    assert '{id:t.id,done:false});loadTodos();});' in p and "min-height:44px;padding:8px 16px" in p
    assert "??" not in p
