# Review: The Echo That Answered Before She Called
Verdict: **checked** (2026-12-19)

## Sources
None to open: the script is original fiction ("sources": ["original fiction"]). It makes no factual claims about real
places, people or events. The "don't answer a voice in the woods" idea is a generic folklore motif, not a copied work.

## Labels and content rules
- Fiction is labelled: caption starts "Original fiction:", the pinned comment says "This one is original fiction",
  and the YouTube title ends "| Scary Story".
- No living or real people (Nell is invented), no gore, no recent tragedy. A child's voice is heard calling "hello";
  no harm to a child is shown or described.

## Story standard
- Hook: spoken line 1 ("The echo said her name before she opened her mouth") with "NELL..." on screen and the
  hook text "THE ECHO / CAME FIRST" in the first shot.
- A new turn every line or two (rule set up, then broken, earlier each day, then without her, then in her voice,
  then the loop with the child). Ends on a real question ("would you answer?") with the narrator.
- 180 spoken words (160-220), pace 1.04. Short plain sentences, no greetings or filler.

## Visual standard
- New scenes `echo` and `window` are in reel/scenes.py, registered in SCENES. Rendered one still of all 29 shots:
  every shot shows what is being said; on-screen words (NELL..., 1. YOU CALL / 2. IT ANSWERS, 0.5 SECONDS EARLY /
  1 SECOND EARLY, HELLO?, DON'T ANSWER ME) match the narration.
- No scene + camera pair repeats back to back, including across line boundaries.
- Narrator appears only on the final question.
- Single-shot lines are short (about 3-3.5 s), so shots should stay under 4.5 s; exact timing is left to the render QC.

## Sound standard
- Ambience: forest outdoors, interior on window/bedroom shots (line 9 and 15 override per shot, line 13-14 on the
  line), none on the narrator.
- Cues: 2 ("steps" on "climbing", line 7, and on "walked", line 10). Both implied by the story, three lines apart,
  well over 6 s apart; limit for 17 lines is 5.
- Hush on 4 lines (5, 12, 15, 16) with pauses 0.9, 1.0, 0.9, 0.85.
- No per-shot sfx, no banned sounds, no music requests.

## Script format
- Caption 114 characters, two short sentences, ends in a question. 4 hashtags. YouTube title 54 characters.

## Changes
None. The script already met every rule I checked.

## Check
`python render.py --check scripts/2026-12-19-echo-that-came-early.json` passes (180 words, 2 story cues, limit 5).
The full video was not rendered here; timing and audio are left to the automatic QC.
