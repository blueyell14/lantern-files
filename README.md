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
