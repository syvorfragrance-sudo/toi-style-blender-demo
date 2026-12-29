#!/usr/bin/env bash
set -euo pipefail
BL=/opt/blender-4.2.3-linux-x64/blender
MODE="${MODE:-smoke}"
SHARDS="${SHARDS:-4}"
DURATION="${DURATION:-60}"
SAMPLES="${SAMPLES:-24}"
RESX="${RESX:-1280}"
RESY="${RESY:-720}"
SHARD="${SHARD:-0}"
SCENE="${SCENE:-scene.py}"
SHOTS="${SHOTS:-shots.json}"
mkdir -p out
if [ "$MODE" = "smoke" ]; then
  if [ -n "${STILLS_FRAMES:-}" ]; then
    ST=$(echo "$STILLS_FRAMES" | cut -d, -f$(( SHARD + 1 )))
  else
    ST=$(( SHARD * 120 + 1 ))
  fi
  echo "smoke stills: $ST"
  "$BL" -b -noaudio --factory-startup -P "$SCENE" -- \
     --samples 16 --resx 960 --resy 540 --stills "$ST" --start 1 --end 1728 --shots "$SHOTS" 2>&1 | tail -25
  cp /tmp/stills/*.png out/ 2>/dev/null || true
else
  FRAMES=$(( DURATION * 24 ))
  PER=$(( FRAMES / SHARDS ))
  START=$(( SHARD * PER + 1 ))
  END=$(( (SHARD + 1) * PER ))
  if [ "$SHARD" -eq $(( SHARDS - 1 )) ]; then END=$FRAMES; fi
  echo "shard $SHARD frames $START-$END of $FRAMES"
  time "$BL" -b -noaudio --factory-startup -P "$SCENE" -o "$PWD/out/frame_####" -F PNG -- \
     --samples "$SAMPLES" --resx "$RESX" --resy "$RESY" --start "$START" --end "$END" \
     --out "$PWD/out/frame_####" --shots "$SHOTS" 2>&1 | tail -15
fi
echo "--- produced:"; ls -la out | head -5; N=$(ls out | wc -l); echo "count=$N"
if [ "$MODE" = "full" ] && [ "$N" -lt 1 ]; then echo "ERROR: no frames written"; exit 1; fi
