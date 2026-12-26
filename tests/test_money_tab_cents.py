"""Build 283: the Money tab rounded every amount with Math.round — a $0.25 balance read "$0 owed" and a
$128,450.75 invoice "$128,451". The page's cash() keeps cents only when there are some."""
import json
import re
import subprocess

from bravo import web as webmod


def test_cash_in_node(tmp_path):
    js = re.search(r"function cash\(v\)\{[^\n]*", webmod.PAGE).group(0)
    f = tmp_path / "t.js"
    f.write_text(js + "\nconsole.log(JSON.stringify([cash(128450.75),cash(4500),cash(0.25),cash(1234.5),cash(null),cash('99.999')]))")
    out = json.loads(subprocess.run(["node", str(f)], capture_output=True, text=True, check=True).stdout)
    assert out == ["$128,450.75", "$4,500", "$0.25", "$1,234.50", "$0", "$100"]


def test_no_money_rounded_on_the_page():
    assert not re.search(r'\$"\+Math\.round\(', webmod.PAGE)
    assert 'x.who+(x.amount?" · "+cash(x.amount):"")' in webmod.PAGE
