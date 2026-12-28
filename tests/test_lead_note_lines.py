"""Build 234: lead cards show the dated notes as lines (first + latest 2, then "Show all N notes")."""
import re
import subprocess

from bravo import web as webmod


def test_card_uses_leadnote():
    assert 'if(d.note)c.appendChild(leadNote(d.note));' in webmod.PAGE


def test_leadnote_in_node():
    js = re.search(r"function linkify\(box,text\)\{.*?function leadNote\(note\)\{.*?return w;\}", webmod.PAGE, re.S).group(0)
    stub = """function el(t,c,x){const o={tag:t,className:c,textContent:x||"",style:{},kids:[],
      append(...k){this.kids.push(...k)},remove(){this.gone=true}};return o;}"""
    run = stub + js + """
    const a=leadNote("one\\ntwo");console.log(JSON.stringify(a.textContent));
    const b=leadNote("first\\nl2\\nl3\\nl4\\nl5");console.log(JSON.stringify(b.kids[0].textContent),b.kids[1].textContent);
    b.kids[1].onclick();console.log(JSON.stringify(b.kids[0].textContent));"""
    out = subprocess.run(["node", "-e", run], capture_output=True, text=True, timeout=20).stdout.split("\n")
    assert out[0] == '"one\\ntwo"'
    assert out[1] == '"first\\n…\\nl4\\nl5" Show all 5 notes'
    assert out[2] == '"first\\nl2\\nl3\\nl4\\nl5"'
