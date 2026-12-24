"""Build 240: PC card says "63 GB free of 271 GB" (the total had no unit) and "just turned on" instead of "on for 0 h"."""
import re
import subprocess

from bravo import web as webmod


def test_disk_label():
    assert 'Math.round(s.disk_free_gb)+" GB free of "+Math.round(s.disk_total_gb)+" GB"' in webmod.PAGE


def test_upfor_in_node():
    js = re.search(r"function upFor\(h\)\{[^\n]*\}", webmod.PAGE).group(0)
    out = subprocess.run(["node", "-e", js + ';console.log([0,0.4,3.2,47,50,200].map(upFor).join("|"))'],
                         capture_output=True, text=True, timeout=20).stdout.strip()
    assert out == "just turned on|just turned on|on for 3 h|on for 47 h|on for 2 days|on for 8 days"
