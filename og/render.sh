#!/usr/bin/env bash
# Lager og-xx.png (før advent) og og-00.png … og-11.png (1.–4. søndag), 1200x630, fra og/og.html med Chrome.
set -euo pipefail
cd "$(dirname "$0")/.."
chrome=${CHROME:-"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"}
for st in xx 00 01 10 11; do
  "$chrome" --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1 \
    --window-size=1200,630 --virtual-time-budget=5000 --screenshot="$PWD/og-$st.png" "file://$PWD/og/og.html#$st" 2>/dev/null
  printf 'Skrev og-%s.png\n' "$st"
done
