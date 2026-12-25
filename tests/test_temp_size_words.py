"""Build 267: temp files read "1.6 GB" instead of "1635 MB"; a big pile points at 🧹 Clean temp."""
import json
import subprocess

from bravo import pc, web as webmod


def test_size_mb():
    assert pc.size_mb(1635) == "1.6 GB" and pc.size_mb(840) == "840 MB" and pc.size_mb(1000) == "1 GB"
    assert pc.size_mb(12345) == "12.3 GB"


def test_page_helper_in_node(tmp_path):
    import re
    js = re.search(r"function sizeMB\(mb\)\{.*?\}\n", webmod.PAGE).group(0)
    f = tmp_path / "t.js"
    f.write_text(js + "console.log(JSON.stringify([sizeMB(1635),sizeMB(840),sizeMB(1000),sizeMB(null)]))")
    out = json.loads(subprocess.run(["node", str(f)], capture_output=True, text=True, check=True).stdout)
    assert out == ["1.6 GB", "840 MB", "1 GB", "0 MB"]
    assert '(s.temp_mb>=2000?" — 🧹 Clean temp below clears the old ones":"")' in webmod.PAGE
