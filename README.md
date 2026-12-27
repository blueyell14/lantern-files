# The Lantern Files
script JSON -> GitHub Actions -> draft release with reel.mp4, cover.jpg, caption, pinned comment, sources, QC report.

## Upload (computer, once)
1. Already uploaded by Claude.
2. Already set up.
3. Nothing to delete.
4. Create the four bots as Claude scheduled tasks (see bots/ and the bot team guide).

## Each video (phone)
Releases > open the REVIEW draft > download reel.mp4 and cover.jpg > copy caption.txt > post with the AI label on > pin the comment.
Later, add one row to analytics.csv with the numbers from Instagram Insights.
Re-render a story: Actions > Render Reels > Run workflow > type its id.

## Sound (house style)
Voice first, a quiet steady music bed, ambience only where the setting has a sound, a few story cues and short silences.
Each script sets this per line with "ambience", "cue" and "hush" (see CLAUDE.md). render.py masters the mix to -14 LUFS
and qc_report.md lists the audio checks: voice vs background, a phone-speaker test, sudden jumps, silences, mono, clipping.

## Automatic posting (Buffer)
Fact-checked videos that pass QC are scheduled on Buffer at the next free slot in posting.json (one a day).
Setup once: GitHub repository > Settings > Secrets and variables > Actions > New repository secret,
name BUFFER_API_KEY, value = the key from https://publish.buffer.com/settings/api.
Pause posting: delete that secret, or pause the queue in Buffer. YouTube: add its Buffer channel id to posting.json.

## Premium voice (ElevenLabs, optional)
Without this, videos use the free Kokoro voice. With it, every new video is narrated by your ElevenLabs voice.
Needs a paid ElevenLabs plan (Starter or higher): free-plan audio is not licensed for commercial use.
1. ElevenLabs > Developers > API Keys > create a key with Text to Speech access.
2. GitHub > Settings > Secrets and variables > Actions > Secrets > New repository secret:
   name ELEVENLABS_API_KEY, value = that key.
3. Same page > Variables tab > New repository variable: name ELEVENLABS_VOICE_ID, value = your voice's ID
   (ElevenLabs > My Voices > the voice > ... > Copy voice ID).
Optional variables: ELEVENLABS_STABILITY (0.0 creative, 0.45 default, 1.0 steady),
ELEVENLABS_MODEL (default eleven_multilingual_v2, the settings approved for Alan).
Each line is cached, so re-renders do not spend credits twice. If ElevenLabs fails (no credits, bad key),
that video falls back to the Kokoro voice and the run log shows a warning. To switch back: delete the secret.
Scripts can add "direction" tags per line (see CLAUDE.md) for whispers, pauses and emotion.
