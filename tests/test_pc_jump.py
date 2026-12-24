"""Build 241: PC tab jump buttons — 📺 TV & devices (straight to the remotes when TVs exist), 🌍 Away, 🛡️ Security."""
from bravo import web as webmod


def test_jump_bar():
    p = webmod.PAGE
    i = p.index('<section id="pc">')
    assert p.index('id="pcjump"') - i < 60  # first thing in the tab
    for target in ("smartcard", "awaycard", "seccard"):
        assert (f"onclick=\"pcJump('{target}')\"" in p or f"onclick=\"pcJumpSettled('{target}')\"" in p) and f'id="{target}"' in p
    assert 'if(id=="smartcard"&&$("smartlist").childElementCount)id="smartlist";' in p



def test_remote_words_open_the_remote():  # build 242
    import re
    import subprocess
    rx = re.search(r"const WANT_REMOTE=(/.*?/i);", webmod.PAGE).group(1)
    yes = ["remote", "open the remote", "Show me the remote please", "tv remote", "where's the remote?",
           "I lost the remote", "I can't find my remote", "remote control"]
    no = ["what's a remote job", "the remote job pays well", "remote start my truck", "is remote work worth it"]
    js = f"const R={rx};console.log(JSON.stringify([{','.join(repr(t) for t in yes + no)}].map(t=>R.test(t))))"
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=20).stdout.strip()
    assert out == str([True] * len(yes) + [False] * len(no)).replace("True", "true").replace("False", "false").replace(" ", "")
    p = webmod.PAGE
    assert "await smartLoad();pcJumpSettled(\"smartcard\");" in p
    assert '["touchstart","wheel","keydown"]' in p  # stops re-aiming once the owner scrolls
