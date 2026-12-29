# The Lantern Files: project rules
Animated mini-documentaries: historical mysteries, original scary stories, what-if scenarios.

## Team workflow
Four bots share this repo: Scout (queue/), Writer (scripts/, status draft), Fact-checker (reviews/, status checked or
rejected), Analyst (playbook.md). Each bot's steps are in bots/<name>.md. Only scripts with "status": "checked" are
rendered, and a rendered video that passes QC is scheduled on Buffer automatically at the next slot in posting.json.
So "checked" means "post this publicly". Status "posted" marks a video already posted by hand (never touch it).
Never edit another bot's files except to change a status as your steps say.

## Never
- Use paid APIs, add keys, buy or sign up for anything, publish or post anything. (The owner set up the optional
  ElevenLabs voice themselves; bots never touch its key, voice id or settings.
  The one paid step the owner approved: the Fact-checker runs record_voice.py once per approved script.)
- Mark your own script checked: only the Fact-checker does that.
- Invent facts, quotes or sources. Label theories and fiction. No gore, recent tragedies, living people or copied works.
- Weaken a quality check to make a video pass.

## Story standard
- Spoken AND on-screen hook in the first 2 seconds, starting on the strangest concrete image.
- A new fact or turn every 1-2 lines. Payoff or real question at the end. No greetings, no filler.
- 160-220 spoken words (45-90 s). Short plain sentences.
- History: every claim must appear in a source you opened; list the URLs.

## Visual standard
- Show what is being said. Each shot under 4.5 s; never the same scene+camera twice in a row.
- The narrator (the Lantern Keeper) appears only for big questions and the ending.
- If no scene fits, add one to reel/scenes.py in the same style, register it in SCENES, and preview it.

## Sound standard (house style; render.py enforces the limits)
- The narration carries the suspense. The voice is always clearly the loudest sound.
- Music: one quiet, steady underscore, generated automatically. Never ask for music changes per scene.
- "ambience" (on a line; it continues until changed): only where the setting really has a sound.
  sea, wind, interior (inside a ship or house), storm, rain, forest, or none. Use none for maps, flashbacks, space.
  A shot can override it with its own "ambience" when the picture changes setting mid-line.
- "cue": at most one per three lines (max 8), at least 6 s apart, only when the story names or implies the sound.
  {"sound": "creak|rope|steps|drip|knock|bell", "at": "start" | "end" | a word from the line}
- "hush": true after the 3-4 biggest lines, with "pause" 0.8-1.0: the music drops away for a beat of near-silence.
- Never: whooshes, impacts, booms, heartbeats, stingers, thunder cracks, or a sound on every cut or caption.
- "shake": true on a shot for a slight camera shake (storms only).

## Script format
Copy scripts/mary-celeste.json. *word* marks an accent word. Cameras: in out left right close rise.
Scenes: sea fogship deck family vanish cabin pantry hold davits pump logbook chart lifeboat narrator theories forest house space.
"youtube_title": under 70 characters, e.g. "The Ghost Ship With No One On Board | Mary Celeste".
Caption: one or two short lines, 125 characters or fewer, ending in a question. 3-5 hashtags. Per-shot "sfx" lists are retired and fail the check.
"pace" speeds or slows the whole narration (1.0 to 1.12).
Voice: every video is narrated by Alan (ElevenLabs, the owner's choice, Dec 2026) with the free Kokoro voice only as a backup.
Alan ignores "direction" tags, so shape the delivery with short sentences, "speed" and "pause" instead. He reads about as fast
as the old voice: stay at or under 220 words.
