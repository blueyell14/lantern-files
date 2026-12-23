"""Makes the illustrations for one script (paid: about $0.025 an image, Replicate FLUX.1 dev).

python make_art.py scripts/<id>.json              only images that do not exist yet
python make_art.py scripts/<id>.json --redo key   replace one image (change its prompt or "seed" first)
Saves art/<id>/<key>.jpg and a contact sheet at out/art/<id>.jpg: LOOK AT THE SHEET before approving.
Needs REPLICATE_API_TOKEN. Hard spending cap: MAX_PAID images per script, counted in art/<id>/log.json."""
import io, json, os, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw
from reel import look
from reel.art import font

ROOT = Path(__file__).parent
MAX_PAID = 36
API = "https://api.replicate.com/v1/models/black-forest-labs/flux-dev/predictions"
STYLE = (", dark medieval woodcut engraving comic illustration, bold black ink outlines, flat cel shading, "
         "limited palette of deep purple, burnt orange, blood red, black and cream")
NO_TEXT = ", no text, no letters"

def get(url, body=None):
    head = {"Authorization": "Bearer " + os.environ["REPLICATE_API_TOKEN"], "User-Agent": "lantern-files/1.0"}
    if body: head.update({"Content-Type": "application/json", "Prefer": "wait"})
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None, headers=head)
    return json.load(urllib.request.urlopen(req, timeout=120))

def make(job):
    key, art, path = job
    prompt = art["prompt"] + STYLE + NO_TEXT
    seed = int(art.get("seed", 7)); err = ""
    for k in range(3):                                      # failed predictions are not charged
        try:
            j = get(API, {"input": {"prompt": prompt, "aspect_ratio": "9:16", "output_format": "png", "seed": seed + 1000 * k,
                                    "num_inference_steps": 28, "guidance": 3.5}})
            while j["status"] not in ("succeeded", "failed", "canceled"):
                time.sleep(2); j = get(j["urls"]["get"])
            if j["status"] == "succeeded":
                url = j["output"][0] if isinstance(j["output"], list) else j["output"]
                req = urllib.request.Request(url, headers={"User-Agent": "lantern-files/1.0"})
                raw = urllib.request.urlopen(req, timeout=120).read()
                Image.open(io.BytesIO(raw)).convert("RGB").save(path, quality=88)
                return key, None
            err = str(j.get("error"))[:200]
        except (urllib.error.URLError, TimeoutError, KeyError) as e:
            err = str(e)[:200]
            if getattr(e, "code", 0) in (401, 402): break
            time.sleep(4 * (k + 1))
    return key, err or "failed"

def sheet(stem, data):
    keys, w, h = list(data["art"]), 300, 533
    cols = 6; rows = -(-len(keys) // cols)
    im = Image.new("RGB", (cols * w, rows * (h + 34)), "black"); d = ImageDraw.Draw(im)
    for i, k in enumerate(keys):
        x, y = i % cols * w, i // cols * (h + 34)
        p = look.art_file(ROOT, stem, k)
        if p.exists():
            pic = Image.open(p).convert("RGB")
            if data["art"][k].get("carve"): pic = look.carve(pic, data["art"][k]["carve"])
            im.paste(pic.resize((w, h)), (x, y))
        d.text((x + 8, y + h + 2), k, font=font(24), fill="white")
    out = ROOT / "out" / "art"; out.mkdir(parents=True, exist_ok=True)
    im.save(out / f"{stem}.jpg", quality=88); print("contact sheet:", out / f"{stem}.jpg")

def main(path, redo):
    data, stem = json.loads(Path(path).read_text()), Path(path).stem
    look.check(ROOT, stem, dict(data, status="draft"))
    unknown = set(redo) - set(data["art"])
    if unknown: raise SystemExit(f"no such art key: {sorted(unknown)}")
    folder = ROOT / "art" / stem; folder.mkdir(parents=True, exist_ok=True)
    logf = folder / "log.json"
    log = json.loads(logf.read_text()) if logf.exists() else {"paid_images": 0}
    todo = [(k, a, look.art_file(ROOT, stem, k)) for k, a in data["art"].items()
            if k in redo or not look.art_file(ROOT, stem, k).exists()]
    if log["paid_images"] + len(todo) > MAX_PAID:
        raise SystemExit(f"spending cap: {log['paid_images']} images already made for this video, {len(todo)} more asked, limit {MAX_PAID}")
    bad = []
    with ThreadPoolExecutor(4) as ex:
        for k, err in ex.map(make, todo):
            print("ok  " if not err else "FAIL", k, err or "", flush=True)
            if err: bad.append(k)
            else: log["paid_images"] += 1
    logf.write_text(json.dumps(log) + "\n")
    print(f"images paid for so far: {log['paid_images']} (about ${log['paid_images'] * .025:.2f})")
    sheet(stem, data)
    if bad: raise SystemExit(f"could not make: {bad}")

if __name__ == "__main__":
    args = sys.argv[1:]
    redo = args[args.index("--redo") + 1:] if "--redo" in args else []
    main(args[0], redo)
