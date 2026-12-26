"""Build 286: a chat message that never reached the PC (network down / PC asleep) is sent by itself when the PC
answers again — within 2 minutes, only if the box still holds it, and never after a timeout (the PC may have
got that one). Checked in a real browser (Playwright, iPhone SE) during the build."""
import json
import re
import subprocess

from bravo import web as webmod


def test_wiring():
    js = webmod.PAGE
    assert 'if(net&&t)queued={kind:kind,t:t,at:Date.now()}' in js           # only on a network failure
    assert 'sendFail(e,kind,t)' in js
    assert 'offlineShow(false);if(queued)setTimeout(sendQueued,0);' in js  # the moment the PC answers
    assert "I'll send it by myself as soon as it's back" in js


def test_send_queued_rules(tmp_path):
    fn = re.search(r"function sendQueued\(\)\{[^\n]*\n[^\n]*\n", webmod.PAGE).group(0)
    f = tmp_path / "t.js"
    f.write_text("let queued=null;const QUEUE_MS=120000;let sent=[];let box='';const $=()=>({value:box});"
                 "function send(k){sent.push(k);return Promise.resolve();}function toast(){}\n" + fn +
                 "queued={kind:'chat',t:'hi',at:Date.now()};box='hi';sendQueued();"                 # sends
                 "queued={kind:'chat',t:'hi',at:Date.now()-121000};sendQueued();"                    # too old
                 "queued={kind:'chat',t:'hi',at:Date.now()};box='something else';sendQueued();"      # box changed
                 "console.log(JSON.stringify({sent:sent,left:queued}))")
    out = json.loads(subprocess.run(["node", str(f)], capture_output=True, text=True, check=True).stdout)
    assert out == {"sent": ["chat"], "left": None}
