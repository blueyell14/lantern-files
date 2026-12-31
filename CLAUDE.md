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

## Short-video test (the owner asked for it on 2026-12-31; it wins over the lengths above and below)
The next 6 videos are short, to see if people watch longer and share more. A test script has "format": "short".
Count the scripts that have it and are not rejected: once there are 6, new scripts go back to the standard length.
- 30-40 s: 75-100 spoken words (aim for 85-95), about 8-11 lines. One idea, one turn, one ending. Cut background, not the scare.
- The first line and first shot are the creepiest moment of the whole story. Any other opening (such as a modern-day
  scene) comes after it and counts toward the 40 s.
- The last line is something a viewer would send to one particular friend: a dare, a choice or an unsettling question
  about their own life. "cta" names that friend ("Send this to whoever would open the door"). Never beg for shares.
- 2 hush beats instead of 3-4. Every other rule stays, including sources and saying what is fiction or imagined.
- Lean toward original scary stories and what-ifs: at least 4 of the 6.
How it is judged: experiments/short-test.md.

## Visual standard (3D since 2026-12-31, the owner's choice)
- Every new script has "look": "3d" and is written the way reel3d/README.md says. Read it before writing or checking a script.
  The old flat scenes are only for videos already posted.
- The Lantern Man guides the viewer: he is in 2 to 6 shots and closes the video. Stories set in the past open today and travel
  back with him; skip the trip when a story doesn't need it.
- Show what is being said, and keep something moving in every shot. Each shot under 4.7 s; never the same picture twice in a row.
- Look at a preview of every shot before committing (reel3d/preview.sh).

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
- No camera shake.

## Script format
Copy reel3d/examples/flannan-3d.json. *word* marks an accent word. Places, people, props and cameras: reel3d/README.md.
"youtube_title": under 70 characters, e.g. "The Ghost Ship With No One On Board | Mary Celeste".
Caption: one or two short lines, 125 characters or fewer, ending in a question. 3-5 hashtags. Per-shot "sfx" lists are retired and fail the check.
"pace" speeds or slows the whole narration (1.0 to 1.12).
Voice: every video is narrated by Alan (ElevenLabs, the owner's choice, Dec 2026) with the free Kokoro voice only as a backup.
Alan ignores "direction" tags, so shape the delivery with short sentences, "speed" and "pause" instead.
The owner asked for him slightly less deep and less raspy: reel3d/voice.py does that to the recording automatically, so never change it. He reads about as fast
as the old voice: stay at or under 220 words.
