"""ElevenLabs narration (optional). Used only when the ELEVENLABS_API_KEY secret and the
ELEVENLABS_VOICE_ID variable are set in GitHub; otherwise render.py uses the free Kokoro voice.

Each line is cached in voice_cache/ by its exact text and settings, so a re-render or a retry
never pays for the same line twice. Any error raises ElevenError and render.py falls back to
Kokoro for the whole video (one voice per video, never mixed)."""
import hashlib, json, os, time, urllib.error, urllib.request
from pathlib import Path
import numpy as np

API = "https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=pcm_24000"
SR = 24000

ALAN = "ezK7D7tSRUv1olFgpHa0"      # the owner's narrator (Dec 2026)

def take_name(say, speed):
    return hashlib.sha1(json.dumps([say, round(speed, 3)]).encode()).hexdigest()[:16]

class ElevenError(RuntimeError):
    pass

class ElevenTTS:
    engine = "elevenlabs"

    def __init__(self, key, voice_id, cache_dir):
        self.key, self.voice = key, voice_id
        # defaults = the settings of the Alan sample blue approved (Dancing Plague, Dec 2026)
        self.model = os.environ.get("ELEVENLABS_MODEL") or "eleven_multilingual_v2"
        self.v3 = self.model.startswith("eleven_v3")
        # eleven_v3 accepts 0.0 (creative), 0.5 (natural) or 1.0 (robust); other models take 0-1
        self.stability = float(os.environ.get("ELEVENLABS_STABILITY") or (0.5 if self.v3 else 0.45))
        self.similarity = float(os.environ.get("ELEVENLABS_SIMILARITY") or 0.8)
        self.cache = Path(cache_dir); self.cache.mkdir(parents=True, exist_ok=True)
        self.chars = 0          # characters actually sent (roughly = credits used)
        self.send_speed = True
        self.takes = None       # folder of finished recordings for the current script, if any
        self.reused = 0

    def label(self):
        return f"ElevenLabs {self.model}, voice {self.voice}"

    def create(self, text, speed=1.0, direction="", before="", after=""):
        """Returns (float32 mono samples, sample rate). direction: audio tags such as "[whispers]",
        used as delivery only (never shown in captions). Only eleven_v3 understands tags; other models
        would read them aloud, so they get the neighbouring lines as context instead."""
        say = f"{direction.strip()} {text}".strip() if self.v3 else text
        speed = float(min(1.2, max(0.7, speed)))
        settings = {"stability": self.stability, "similarity_boost": self.similarity}
        context = {}
        if not self.v3:
            settings["style"] = 0.25
            context = {k: v for k, v in (("previous_text", before), ("next_text", after)) if v}
        # recorded ahead of time by record_voice.py (committed with the script): no key or credits needed
        take = self.takes / (take_name(say, speed) + ".ogg") if self.takes else None
        if take and take.exists():
            import soundfile as sf
            x, sr = sf.read(take, dtype="float32")
            self.reused += 1
            return x, sr
        key = hashlib.sha1(json.dumps([self.model, self.voice, settings, round(speed, 3), say, context]).encode()).hexdigest()
        hit = self.cache / f"{key}.pcm"
        if hit.exists() and hit.stat().st_size > 0:
            pcm = hit.read_bytes()
        else:
            pcm = self._request(say, settings, speed, context)
            hit.write_bytes(pcm)
            self.chars += len(say)
        x = np.frombuffer(pcm, dtype="<i2").astype("float32") / 32768.0
        if len(x) < SR * 0.2: raise ElevenError(f"ElevenLabs returned almost no audio for: {text[:40]}")
        return x, SR

    def _request(self, say, settings, speed, context):
        for attempt in range(3):
            body = dict(settings, **({"speed": speed} if self.send_speed else {}))
            req = urllib.request.Request(
                API.format(voice=self.voice), method="POST",
                data=json.dumps({"text": say, "model_id": self.model, "voice_settings": body, **context}).encode(),
                headers={"xi-api-key": self.key, "Content-Type": "application/json", "Accept": "audio/pcm"})
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    return r.read()
            except urllib.error.HTTPError as e:
                detail = e.read()[:300].decode("utf-8", "replace")
                if e.code in (400, 422) and self.send_speed and "speed" in detail.lower():
                    self.send_speed = False; continue          # model without a speed setting
                if e.code == 429 or e.code >= 500:
                    time.sleep(5 * (attempt + 1)); continue
                # 401 bad key, 402/quota_exceeded out of credits, 404 wrong voice id, ...
                raise ElevenError(f"ElevenLabs HTTP {e.code}: {detail}") from None
            except (urllib.error.URLError, TimeoutError) as e:
                time.sleep(5 * (attempt + 1)); last = e
        raise ElevenError("ElevenLabs did not answer after 3 tries")

def from_env(root):
    # no spaces or line breaks: one pasted along with the key makes every request fail ("Invalid header value")
    key, voice = ("".join((os.environ.get(k) or "").split()) for k in ("ELEVENLABS_API_KEY", "ELEVENLABS_VOICE_ID"))
    # without a key the finished recordings in voice/ still work; a line that has none fails and Kokoro takes over
    return ElevenTTS(key or "none", voice or ALAN, Path(root) / "voice_cache")
