"""Checks a 3D script's shots without Blender. render.py --check calls check(); director.py uses the same lists."""
import re
from pathlib import Path
HERE = Path(__file__).resolve().parent
SRC = (HERE / "world.py").read_text()
PLACES = sorted(re.findall(r"^def place_(\w+)", SRC, re.M)); PROPS = sorted(re.findall(r"^def prop_(\w+)", SRC, re.M))
LOOKS = sorted(set(re.findall(r"'([a-z0-9 ]+)': dict\((?:coat|shadow)", SRC)))
MOODS = ["night", "mist", "storm", "dusk", "day", "space", "lamp", "cold", "dark"]
INDOOR = ["cabin", "bedroom", "hall", "map"]
MOVES = ["still", "push", "pull", "orbit", "left", "right", "rise", "fall", "follow"]
SIZES = ["face", "waist", "full", "wide", "far"]
KEEPER = ["stand", "walk", "beckon", "raise", "point", "lookback", "blowout", "look"]
ACTS = ["stand", "walk", "sit", "kneel", "point", "count", "wave", "hold", "reach", "row", "scared", "sit scared", "lie"]
SHOT = {"place", "mood", "era", "cam", "keeper", "people", "props", "travel", "phone", "weather", "on", "at", "place_options", "ambience"}

def check(data, path=None):
    own = HERE / "stories" / f"{Path(path).stem}.py" if path else None
    extra = own.read_text() if own and own.exists() else ""
    places = PLACES + re.findall(r"PLACES\[['\"](\w+)['\"]\]\s*=", extra); props = PROPS + re.findall(r"PROPS\[['\"](\w+)['\"]\]\s*=", extra)
    def one(i, what, v, allowed):
        if v not in allowed: raise ValueError(f"line {i}: unknown {what} {v!r}; choose from {', '.join(allowed)}")
    prev, travels, keeper, n = None, 0, 0, 0
    for i, line in enumerate(data["lines"], 1):
        if not line.get("shots"): raise ValueError(f"line {i} has no shots")
        words = [re.sub(r"\W", "", w).lower() for w in line["say"].split()]
        def word(w, what):
            if re.sub(r"\W", "", str(w)).lower() not in words: raise ValueError(f"line {i}: {what} word {w!r} is not in the line")
        for k, s in enumerate(line["shots"]):
            n += 1; odd = set(s) - SHOT
            if odd: raise ValueError(f"line {i}: unknown shot keys {sorted(odd)}; allowed: {sorted(SHOT)}")
            one(i, "place", s.get("place"), places); one(i, "mood", s.get("mood", "night"), MOODS); one(i, "era", s.get("era", "then"), ["now", "then"])
            c = s.get("cam", {}); c = {"move": c} if isinstance(c, str) else c
            one(i, "camera move", c.get("move", "push"), MOVES); one(i, "camera size", c.get("size", "full"), SIZES)
            if s.get("on") and k: word(s["on"], "'on'")
            q = s.get("keeper")
            if q: keeper += 1; one(i, "keeper action", q.get("do", "stand"), KEEPER)
            for p in s.get("people", []):
                one(i, "person", p.get("look", "sailor"), LOOKS); one(i, "person action", p.get("do", "stand"), ACTS)
            for p in s.get("props", []): one(i, "prop", p.get("prop"), props)
            for p in s.get("people", []) + s.get("props", []) + ([q] if q else []):
                if p.get("when"): word(p["when"], "'when'")
            if s.get("travel"):
                travels += 1; a, b = s["travel"]
                if s["place"] in INDOOR + ["space", "moon"]: raise ValueError(f"line {i}: the trip through time needs an outdoor place")
                if not a > b: raise ValueError(f"line {i}: travel must go from a later year back to an earlier one")
            one(i, "weather", s.get("weather", "none"), ["none", "rain", "snow"])
            sig = (s["place"], s.get("mood"), str(c), str(s.get("props")), str(s.get("people")), str(q))
            if sig == prev: raise ValueError(f"line {i}: the same picture twice in a row; change the place or the camera")
            prev = sig
    if travels > 1: raise ValueError("one trip through time per video")
    if keeper < 2: raise ValueError("the Lantern Man is the guide: show him in at least 2 shots")
    if n < 8: raise ValueError(f"only {n} shots; a 3D video needs at least 8 so it keeps moving")
