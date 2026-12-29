#!/usr/bin/env bash
# usage: bash fetch_video.sh <run_id>
set -euo pipefail
RID="${1:-$(cat /tmp/fullrun)}"
T=$(cat /tmp/gh_token)
R=syvorfragrance-sudo/toi-style-blender-demo
OUT=/tmp/vid_$RID
rm -rf "$OUT"; mkdir -p "$OUT"; cd "$OUT"
curl -s -H "Authorization: Bearer $T" "https://api.github.com/repos/$R/actions/runs/$RID/artifacts" \
 | python3 -c "
import json,sys
d=json.load(sys.stdin)
for a in d.get('artifacts',[]):
    if a['name']=='video': print(a['id'],a['name'])
" > list.txt
cat list.txt
while read -r id name; do
  curl -sL -H "Authorization: Bearer $T" "https://api.github.com/repos/$R/actions/artifacts/$id/zip" -o v.zip
  unzip -oq v.zip
done < list.txt
ls -la
ffprobe -v error -show_entries format=duration,size,format_name -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,pix_fmt -of default=nw=1 demo.mp4
mkdir -p /downloads
cp demo.mp4 /downloads/toi-style-demo.mp4
ls -la /downloads/toi-style-demo.mp4
