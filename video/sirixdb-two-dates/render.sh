#!/usr/bin/env bash
# Render the film from video/ exactly as it is. Free: no credits.
#   ./render.sh               out/sirixdb-two-dates.mp4 for the website: no captions in the picture,
#                             they come from out/sirixdb-two-dates.en.vtt; and the poster
#   ./render.sh --captions    out/sirixdb-two-dates-captions.mp4, captions in the picture, for other places
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; OUT="$HERE/out"
HF=(npx --yes hyperframes@0.9.42)
mkdir -p "$OUT"
[ -e "$HERE/video/assets/vo-9.wav" ] || python3 "$HERE/tools/voice.py" all
python3 "$HERE/tools/captions.py"
if [ "${1:-}" = "--captions" ]; then
  ( cd "$HERE/video" && "${HF[@]}" render --quality delivery --fps 30 --workers 2 -o "$OUT/sirixdb-two-dates-captions.mp4" )
  exit
fi
CLEAN="$(mktemp -d)"; trap 'rm -rf "$CLEAN"' EXIT
cp -r "$HERE/video/." "$CLEAN"
sed -E -i 's/(<div( [^>]*)? id="cap" )/\1data-hidden="true" /' "$CLEAN/index.html"   # captions off, nothing else changed
( cd "$CLEAN" && "${HF[@]}" render --quality delivery --fps 30 --workers 2 -o "$OUT/sirixdb-two-dates.mp4" )
ffmpeg -y -loglevel error -ss 14.9 -i "$OUT/sirixdb-two-dates.mp4" -frames:v 1 -quality 88 "$OUT/sirixdb-two-dates-poster.webp"
echo "done: $OUT"
