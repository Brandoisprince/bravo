"""Build 241: PC tab jump buttons — 📺 TV & devices (straight to the remotes when TVs exist), 🌍 Away, 🛡️ Security."""
from bravo import web as webmod


def test_jump_bar():
    p = webmod.PAGE
    i = p.index('<section id="pc">')
    assert p.index('id="pcjump"') - i < 60  # first thing in the tab
    for target in ("smartcard", "awaycard", "seccard"):
        assert f"onclick=\"pcJump('{target}')\"" in p and f'id="{target}"' in p
    assert 'if(id=="smartcard"&&$("smartlist").childElementCount)id="smartlist";' in p
