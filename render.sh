#!/usr/bin/env bash
set -euo pipefail
BL=/opt/blender-4.2.3-linux-x64/blender
MODE="${MODE:-smoke}"
SHARDS="${SHARDS:-4}"
DURATION="${DURATION:-72}"
SAMPLES="${SAMPLES:-24}"
RESX="${RESX:-1280}"
RESY="${RESY:-720}"
SHARD="${SHARD:-0}"
mkdir -p out
if [ "$MODE" = "smoke" ]; then
  case "$SHARD" in
    0) ST=1 ;; 1) ST=480 ;; 2) ST=960 ;; 3) ST=1500 ;; *) ST=1 ;;
  esac
  echo "smoke stills: $ST"
  "$BL" -b -noaudio --factory-startup -P scene.py -- \
     --samples 16 --resx 960 --resy 540 --stills "$ST" --start 1 --end 1728 2>&1 | tail -25
  cp /tmp/stills/*.png out/ 2>/dev/null || true
else
  FRAMES=$(( DURATION * 24 ))
  PER=$(( FRAMES / SHARDS ))
  START=$(( SHARD * PER + 1 ))
  END=$(( (SHARD + 1) * PER ))
  if [ "$SHARD" -eq $(( SHARDS - 1 )) ]; then END=$FRAMES; fi
  echo "shard $SHARD frames $START-$END of $FRAMES"
  time "$BL" -b -noaudio --factory-startup -P scene.py -o "$PWD/out/frame_####" -F PNG -- \
     --samples "$SAMPLES" --resx "$RESX" --resy "$RESY" --start "$START" --end "$END" 2>&1 | tail -15
fi
echo "--- produced:"; ls -la out | head -5; ls out | wc -l
