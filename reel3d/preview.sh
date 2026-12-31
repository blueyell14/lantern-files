#!/usr/bin/env bash
# Small, fast pictures of a 3D script, to check before it is approved. Nothing is posted and no voice is needed.
#   bash reel3d/preview.sh scripts/<id>.json          -> one picture per shot
#   bash reel3d/preview.sh scripts/<id>.json strip    -> three per shot (start, middle, end)
#   bash reel3d/preview.sh scripts/<id>.json 0-0 5,7  -> only shots 5 and 7, three pictures each
# Then look at work/<id>-3d/preview.png
set -euo pipefail
cd "$(dirname "$0")/.."; f=$1; what=${2:-shots}; only=${3:-}; id=$(basename "$f" .json); w=work/$id-3d; venv=${LANTERN_VENV:-$HOME/.lantern3d}
if [ ! -x "$venv/bin/python" ]; then
  python3.13 -m venv "$venv" 2>/dev/null || { pip install -q uv; uv venv -q --seed --python 3.13 "$venv"; }
  "$venv/bin/pip" install -q bpy==5.3.1 numpy pillow scipy soundfile pocketsphinx
  "$venv/bin/python" -c "import bpy" 2>/dev/null || (apt-get update -q; apt-get install -yq libxi6 libxkbcommon0 libsm6 libice6 libgl1 libegl1 libxfixes3 libxxf86vm1 libxrender1) >/dev/null
fi
"$venv/bin/python" reel3d/prepare.py "$f" --draft
rm -rf "$w/pv"; n=$(nproc)
for i in $(seq 0 $((n-1))); do "$venv/bin/python" reel3d/director.py "$f" "$what" ${only:+--only $only} --part "$i" "$n" --out "$w/pv" > "$w/pv$i.log" 2>&1 & done; wait || true
grep -hv CUEW "$w"/pv*.log | grep -E "Error|cannot find|no mark|line [0-9]+, in" && { echo "PREVIEW FAILED: fix the errors above"; exit 1; } || true
"$venv/bin/python" - "$w" <<'PY'
import sys, json, glob, os; from PIL import Image, ImageDraw
w = sys.argv[1]; S = json.load(open(w+'/tl.json'))['shots']; fs = sorted(glob.glob(w+'/pv/*.png')); k = 6; W, H = 270, 480
c = Image.new('RGB', (W*min(k, len(fs)), (H+22)*-(-len(fs)//k))); d = ImageDraw.Draw(c)
for i, f in enumerate(fs):
    n = int(os.path.basename(f)[:5]); s = next((j for j, x in enumerate(S, 1) if round(x['start']*30) <= n < round(x['end']*30)), len(S)); x, y = W*(i % k), (H+22)*(i//k); im = Image.open(f).convert('RGB').point(lambda v: int(255*(v/255)**.86)); c.paste(im, (x, y+22)); h = im.convert('L').histogram(); dark = sum(h[:21])/sum(h)
    if dark > .95: print(f'TOO DARK: shot {s} is {dark:.0%} black, so the quality check would block the video. Raise cam.fill or change the mood.')
    d.text((x+4, y+5), f"shot {s} | {n/30:.1f} s | {S[s-1]['place']}", fill='white')
c.save(w+'/preview.png'); print('look at', w+'/preview.png', c.size)
PY
