#!/usr/bin/env bash
# Sjekker at index.php velger riktig delingsbilde for kjente datoer (samme regel som skriptet i index.html).
set -euo pipefail
cd "$(dirname "$0")/.."
check() {
  local day=$1 want=$2 got
  got=$(ADVENT_TODAY=$day php index.php | grep -o 'og-[x0-9]*\.png' | head -1)
  [[ "$got" == "og-$want.png" ]] || { printf 'FEIL %s: ventet og-%s.png, fikk %s\n' "$day" "$want" "$got"; exit 1; }
  printf 'ok %s -> %s\n' "$day" "$got"
}
check 2026-11-28 xx
check 2026-11-29 00
check 2026-12-05 00
check 2026-12-06 01
check 2026-12-13 10
check 2026-12-20 11
check 2026-12-24 11
check 2026-12-25 11
check 2027-01-06 11
check 2027-01-07 xx
check 2027-11-28 00
check 2022-11-27 00
check 2022-12-18 11
for st in xx 00 01 10 11; do [[ -s "og-$st.png" ]] || { echo "mangler og-$st.png"; exit 1; }; done
