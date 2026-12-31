"""Records Alan's narration for one finished script, so GitHub can build the video without an ElevenLabs key.

python record_voice.py scripts/<id>.json
Run it LAST, after every edit to the spoken lines, "speed" or "pace": a changed line needs a new recording.
Saves voice/<id>/*.ogg (commit them together with the script). Lines already recorded are not paid for again.
In the owner's Claude environment the network adds the real key, so no key is ever needed, read or stored here."""
import json, os, re, sys
from pathlib import Path
import soundfile as sf
import render as R
from reel import audio as A
from reel.eleven import ALAN, ElevenTTS, take_name

class Recorder(ElevenTTS):
    def create(self, text, speed=1.0, **k):
        x, sr = super().create(text, speed=speed, **k)
        name = take_name(text, float(min(1.2, max(0.7, speed)))) + ".ogg"
        self.used.add(name)
        if not (self.takes / name).exists(): sf.write(self.takes / name, x, sr, format="OGG", subtype="VORBIS")
        return x, sr

def main(path):
    path = Path(path)
    tts = Recorder(os.environ.get("ELEVENLABS_API_KEY", "").strip() or "added-by-the-network", ALAN, R.ROOT / "voice_cache")
    tts.takes = R.ROOT / "voice" / path.stem; tts.takes.mkdir(parents=True, exist_ok=True)
    for attempt in range(3):
        data = json.loads(path.read_text()); R.check_script(path, data)
        low, top = R.length_limits(data); limit, aim = top - 1, top - 2.5      # seconds
        tts.used = set()
        voice, _, shots, _ = R.narrate(data, tts); seconds = len(voice) / A.SR
        if seconds <= limit: break
        pace = data.get("pace", 1.0); new = round(min(1.16, pace * seconds / aim), 3)
        if new <= pace or attempt == 2: raise SystemExit(f"narration is {seconds:.1f} s, over the {top} s limit: shorten the script")
        text, n = re.subn(r'("pace"\s*:\s*)[\d.]+', rf"\g<1>{new}", path.read_text(), count=1)
        if not n: raise SystemExit('add "pace": 1.0 to the script, then run this again')
        path.write_text(text); print(f"narration is {seconds:.1f} s; pace {pace} -> {new} (saved in the script)")
    if seconds < low: raise SystemExit(f"narration is {seconds:.1f} s, under the {low} s minimum")
    for i, s in enumerate(shots, 1):
        if s["end"] - s["start"] > 4.75: raise SystemExit(f"shot {i} lasts {s['end'] - s['start']:.1f} s, over the 4.8 s limit: give that line one more shot (the recording is kept)")
    for f in tts.takes.glob("*.ogg"):
        if f.name not in tts.used: f.unlink()          # takes of lines that were rewritten
    print(f"recorded: {len(tts.used)} lines, {seconds:.1f} s, {tts.chars} characters used, in {tts.takes.relative_to(R.ROOT)}/")

if __name__ == "__main__":
    main(sys.argv[1])
