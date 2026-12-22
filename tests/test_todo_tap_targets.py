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


def test_build_178_lead_buttons_are_one_line_and_44px():
    js = web.PAGE
    assert 'vb.style.cssText="padding:4px 10px;font-size:13px;flex:0 0 auto;min-height:44px;min-width:44px"' in js
    assert '[...row.children].forEach(b=>{b.style.whiteSpace="nowrap";b.style.minHeight="44px"' in js


def test_build_179_chat_box_gets_its_own_row_on_small_phones():
    css = web.PAGE
    assert "@media (max-width:420px){.composer{flex-wrap:wrap}.composer textarea{flex:1 0 100%}" in css
    assert "main{padding-bottom:180px}" in css  # the taller bar mustn't cover the last message


def test_build_180_pc_close_and_ha_buttons_are_44px():
    js = web.PAGE
    assert 'const k=el("button","btn alt","Close");k.style.cssText="padding:4px 12px;min-height:44px;min-width:64px' in js
    assert 'b.style.cssText="flex:1 0 28%;padding:10px 4px;min-height:44px";b.onclick=()=>haDo' in js
    assert 'pcAct("end",String(x.pid),"Close "+x.name+"? Unsaved work in it will be lost.")' in js  # still asks first
