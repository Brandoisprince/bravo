"""Build 177: To-do buttons are thumb-sized and stay on one line on a small iPhone."""
from bravo import web


def test_tick_and_due_buttons_are_44px():
    js = web.PAGE
    assert 'chk.style.cssText="padding:6px 10px;min-width:44px;min-height:44px"' in js
    assert 'db.style.cssText="padding:6px 10px;min-width:44px;min-height:44px"' in js


def test_action_row_is_short_and_one_line():
    js = web.PAGE
    assert '"📺 Show"' in js and '"🤖 Do it"' in js and "📺 Show on PC" not in js
    assert 'act.style.flexWrap="nowrap"' in js and 'b.style.minHeight="44px"' in js
