# Review: The Telegraph That Ran With No Battery
Verdict: **checked** (2026-12-24)

## Sources (all five opened through a page reader)
- NOAA NESDIS: flash of intense white light seen from the sunspots; 17 hours later the night sky lit up; people read newspapers by it.
- NOAA Research: some operators got shocks; in some cases sparks set paper near the telegraph ablaze.
- Science History Institute: a pair in Boston and Maine talked for two hours with no power source after operators found they could
  disconnect their batteries; gold miners in the Rocky Mountains started breakfast, assuming it was dawn.
- NASA, 2014: the storm tore through Earth's orbit on 23 July 2012 and "Earth wasn't there"; one week earlier it would have been in
  the line of fire (quoted scientist); transformers might take years to repair; city water relies on electric pumps; Quebec, March 1989.
- Royal Academy of Engineering: 15-30 minutes' definitive notice; satellite navigation out for one to three days; transformer
  repair "between weeks and months". The first 60% or so of this report was read word for word; all three claims are in that part.

## Changes
1. Line 4: "The power was coming from the sky" is now "from a storm in space". The Science History article says the current rose
   out of the ground, driven by the solar storm, so "the sky" was wrong.
2. reel/scenes.py, orbitmap: the "1 WEEK EARLIER" shot moved Earth a third of the way round its orbit, which takes months.
   Now Earth stays put and the storm bursts toward it. The dashed ring now marks Earth.

## Rules and standards
- Modern-day part is labelled imagined in the voice, on screen and in the caption; its effects say "could" or "might".
- The two repair estimates are both given, because the sources disagree. No odds are claimed.
- The scientist is not named. No gore or recent tragedy.
- Hook on the strangest image; ends on a real question. No scene+camera repeats in a row. Narrator only at the big question and ending.
- Previewed a still of all 30 shots and the cover; labels match the narration.
- One cue (drip, on "stop"), four hush lines with 0.85-1.0 s pauses, ambience fits, 4 direction tags.
- Caption ends in a question, 4 hashtags, title under 70 characters.
- `python render.py --check` passes (206 words, 1 cue). The full video was not rendered here; QC runs in the render job.
