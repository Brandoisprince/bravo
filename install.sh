#!/usr/bin/env bash
# BRAVO one-line installer for Mac / Linux:
#   curl -fsSL https://raw.githubusercontent.com/Brandoisprince/bravo/main/install.sh | bash
set -euo pipefail
command -v python3 >/dev/null || { echo "Install Python 3.10+ first (https://www.python.org/downloads/)"; exit 1; }
tmp="$(mktemp -d)/BRAVO-install-latest.py"
curl -fsSL https://raw.githubusercontent.com/Brandoisprince/bravo/main/updates/BRAVO-install-latest.py -o "$tmp"
python3 "$tmp" "${BRAVO_DIR:-$HOME/bravo}" </dev/tty
