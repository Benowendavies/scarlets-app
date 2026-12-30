#!/bin/bash
# Open the main pages in a real browser and fail if any does not draw. Stops a bad update going live.
cd "$(dirname "$0")/../site" || exit 1
python3 -m http.server 8765 --bind 127.0.0.1 >/dev/null 2>&1 & srv=$!; trap 'kill $srv' EXIT; sleep 1
B=${CHROME:-google-chrome}; bad=0
one(){ out=$(timeout 60 "$B" --headless=new --no-sandbox --disable-gpu --user-data-dir="$(mktemp -d)" --virtual-time-budget=15000 --dump-dom "http://127.0.0.1:8765/index.html#$1" 2>/dev/null)
  if grep -q 'aria-current="page"' <<<"$out" && grep -q "$2" <<<"$out" && ! grep -qE 'id="load"|did not load' <<<"$out"; then echo "ok   $1"; else echo "FAIL $1"; return 1; fi; }
one home 'leading players' || bad=1
one news 'same news from several sites' || bad=1
one matches 'class="m"' || bad=1
one players 'players since 1875' || bad=1
one seasons 'Amateur era' || bad=1
one records 'Head-to-head' || bad=1
exit $bad
