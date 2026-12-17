"""Schedule one rendered, fact-checked video on Buffer at the next free best-time slot.

python publish.py <script.json> <folder with reel.mp4 and caption.txt>
Needs the BUFFER_API_KEY environment variable (a GitHub secret). Standard library only.
Prints a JSON record of what it scheduled; release.sh stores it in the release as buffer-post.json.
"""
import base64, json, os, sys, time, urllib.error, urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

API = os.environ.get("BUFFER_API", "https://api.buffer.com")
UPLOADS = os.environ.get("BUFFER_UPLOADS", "https://uploads.buffer.com/uploads")
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]

def key():
    k = os.environ.get("BUFFER_API_KEY", "").strip()
    if not k: raise SystemExit("BUFFER_API_KEY is not set")
    return k

def http(url, data, headers, method="POST"):
    req = urllib.request.Request(url, data=data, headers={"Authorization": f"Bearer {key()}", **headers}, method=method)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            body = e.read()
            if e.code in (429, 500, 502, 503, 504) and attempt < 3:
                time.sleep(15 * (attempt + 1)); continue
            raise SystemExit(f"{url} answered {e.code}: {body[:500]!r}")
        except urllib.error.URLError as e:
            if attempt < 3: time.sleep(15 * (attempt + 1)); continue
            raise SystemExit(f"{url} unreachable: {e}")

def gql(query, variables):
    _, body = http(API, json.dumps({"query": query, "variables": variables}).encode(), {"Content-Type": "application/json"})
    out = json.loads(body)
    if out.get("errors"): raise SystemExit(f"Buffer API error: {out['errors']}")
    return out["data"]

def upload(path, org):
    """tus single-request upload (files up to 100 MB)."""
    data = Path(path).read_bytes()
    if len(data) > 100 * 1024 * 1024: raise SystemExit("video is over 100 MB")
    b64 = lambda s: base64.b64encode(s.encode()).decode()
    status, body = http(UPLOADS, data, {
        "Tus-Resumable": "1.0.0", "Upload-Length": str(len(data)), "Content-Type": "application/offset+octet-stream",
        "Upload-Metadata": f"filename {b64(Path(path).name)},organizationId {b64(org)}"})
    asset = json.loads(body) if body else {}
    if not asset.get("id"): raise SystemExit(f"upload returned no asset (HTTP {status}): {body[:300]!r}")
    wait = 5
    while asset.get("status") == "processing":
        time.sleep(wait); wait = min(60, wait * 2)
        found = gql("query($input: AssetsInput!){ assets(input: $input){ ... on VideoAsset { id status } } }",
                    {"input": {"organizationId": org, "ids": [asset["id"]]}})["assets"]
        asset = found[0] if found else asset
        if wait >= 60 and asset.get("status") == "processing": raise SystemExit("video still processing after several minutes")
    if asset.get("status") == "failed": raise SystemExit("Buffer could not process the video")
    return asset["id"]

def taken_times(org, channel):
    q = """query($input: PostsInput!){ posts(input: $input, first: 50){ edges { node { dueAt } } } }"""
    data = gql(q, {"input": {"organizationId": org, "filter": {"channelIds": [channel], "status": ["scheduled"]}}})
    return {e["node"]["dueAt"] for e in data["posts"]["edges"] if e["node"].get("dueAt")}

def next_slot(cfg, taken, now=None):
    tz = ZoneInfo(cfg["timezone"]); now = now or datetime.now(tz)
    earliest = now + timedelta(minutes=cfg.get("min_lead_minutes", 45))
    taken_days = {datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone(tz).date() for t in taken}
    for d in range(0, 21):
        day = (now + timedelta(days=d)).date()
        hh, mm = map(int, cfg["slots"][DAYS[day.weekday()]].split(":"))
        slot = datetime(day.year, day.month, day.day, hh, mm, tzinfo=tz)
        if slot >= earliest and day not in taken_days:      # one video per day
            return slot
    raise SystemExit("no free slot in the next 3 weeks")

def main(script_path, folder):
    cfg = json.loads(Path(__file__).with_name("posting.json").read_text())
    data = json.loads(Path(script_path).read_text())
    folder = Path(folder)
    org, ig, yt = cfg["organizationId"], cfg["channels"].get("instagram"), cfg["channels"].get("youtube")
    text = (folder / "caption.txt").read_text().strip()
    taken = taken_times(org, ig) | (taken_times(org, yt) if yt else set())
    when = next_slot(cfg, taken)
    due = when.astimezone(ZoneInfo("UTC")).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    asset = upload(folder / "reel.mp4", org)
    draft = cfg.get("mode") != "live"
    mutation = """mutation($input: CreatePostInput!){ createPost(input: $input){
        ... on PostActionSuccess { post { id dueAt } } ... on MutationError { message } } }"""
    posts = []
    targets = [("instagram", ig, {"instagram": {"type": "reel", "shouldShareToFeed": True, "isAiGenerated": True}})]
    if yt:
        title = data.get("youtube_title") or data["cover_title"].replace("\n", " ").title()
        targets.append(("youtube", yt, {"youtube": {"type": "short", "title": title[:100], "categoryId": "27",
                                                    "privacy": "public", "madeForKids": False}}))
    for name, channel, meta in targets:
        if not channel: continue
        res = gql(mutation, {"input": {
            "channelId": channel, "text": text, "schedulingType": "automatic", "mode": "customScheduled",
            "dueAt": due, "saveToDraft": draft, "source": "lantern-files",
            "assets": [{"video": {"id": asset, "metadata": {"thumbnailOffset": 500}}}], "metadata": meta}})["createPost"]
        if res.get("message"): raise SystemExit(f"{name}: Buffer refused the post: {res['message']}")
        posts.append({"network": name, "postId": res["post"]["id"], "dueAt": res["post"]["dueAt"]})
    record = {"scheduled_for": when.isoformat(), "draft": draft, "posts": posts}
    print(json.dumps(record, indent=1))
    return record

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
