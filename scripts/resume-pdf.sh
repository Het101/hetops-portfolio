#!/bin/sh
# Prints /resume/ to Het_Patel_Resume.pdf, so the page and the PDF never drift. Run from the repo root.
set -e
browser="$(command -v google-chrome || command -v chromium || echo '/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')"
port=8931; tmp="$(mktemp -d)"
python -m http.server "$port" --bind 127.0.0.1 >/dev/null 2>&1 & server=$!
trap 'kill $server; rm -rf "$tmp"' EXIT
sleep 1
out="$PWD/Het_Patel_Resume.pdf"; command -v cygpath >/dev/null && { out="$(cygpath -w "$out")"; tmpw="$(cygpath -w "$tmp")"; } || tmpw="$tmp"
"$browser" --headless=new --disable-gpu --user-data-dir="$tmpw" --no-pdf-header-footer --virtual-time-budget=4000 --print-to-pdf="$out" "http://127.0.0.1:$port/resume/" 2>/dev/null
ls -l Het_Patel_Resume.pdf
