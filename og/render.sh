#!/usr/bin/env bash
# Lager og.png (1200x630) fra og/og.html med Chrome i hodeløs modus.
set -euo pipefail
cd "$(dirname "$0")/.."
chrome=${CHROME:-"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"}
"$chrome" --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1 \
  --window-size=1200,630 --virtual-time-budget=5000 --screenshot="$PWD/og.png" "file://$PWD/og/og.html" 2>/dev/null
printf 'Skrev og.png\n'
