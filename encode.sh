#!/usr/bin/env bash
# Assemble the scripted video: frames + title overlay + end card overlay + optional VO.
set -euo pipefail
W="${RESX:-1280}"; H="${RESY:-720}"; FPS="${FPS:-24}"
TITLE="${TITLE:-assets/script/title_hook.png}"
ENDCARD="${ENDCARD:-assets/script/endcard.png}"
TITLE_IN="${TITLE_IN:-0.2}"; TITLE_OUT="${TITLE_OUT:-2.9}"
END_IN="${END_IN:-47.15}"; DUR="${DURATION:-55.0}"
AUDIO="${AUDIO:-}"
N=$(ls frames | wc -l); echo "frames=$N"
ls frames | sort | head -2; ls frames | sort | tail -2

FC="[1:v]scale=${W}:${H}[t];[2:v]scale=${W}:${H}[e];[0:v][t]overlay=0:0:enable='between(t,${TITLE_IN},${TITLE_OUT})'[v1];[v1][e]overlay=0:0:enable='gte(t,${END_IN})'[v]"

if [ -n "$AUDIO" ] && [ -f "$AUDIO" ]; then
  echo "muxing audio: $AUDIO"
  ffmpeg -y -hide_banner -loglevel warning \
    -framerate "$FPS" -start_number 1 -i frames/frame_%04d.png \
    -i "$TITLE" -i "$ENDCARD" -i "$AUDIO" \
    -filter_complex "$FC;[3:a]loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[a]" \
    -map "[v]" -map "[a]" -c:v libx264 -preset medium -crf 19 -pix_fmt yuv420p \
    -c:a aac -b:a 192k -t "$DUR" -movflags +faststart demo.mp4
else
  echo "no audio -> silent"
  ffmpeg -y -hide_banner -loglevel warning \
    -framerate "$FPS" -start_number 1 -i frames/frame_%04d.png \
    -i "$TITLE" -i "$ENDCARD" \
    -filter_complex "$FC" \
    -map "[v]" -c:v libx264 -preset medium -crf 19 -pix_fmt yuv420p \
    -movflags +faststart demo.mp4
fi
ffprobe -v error -show_entries format=duration,size \
  -show_entries stream=codec_type,width,height,r_frame_rate,nb_frames,sample_rate \
  -of default=nw=1 demo.mp4
