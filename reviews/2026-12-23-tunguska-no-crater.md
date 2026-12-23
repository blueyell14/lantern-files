# Review: The Explosion That Left No Crater
Verdict: **checked** (2026-12-23)

## Sources (all three opened)
- NASA history: 30 June 1908, about 7:15 am; Evenki herders, "a fireball trailing smoke, then a flash brighter than the Sun";
  trees near the epicenter standing but stripped; 830 square miles, butterfly-shaped, millions of trees down; no expedition
  on site for nearly 20 years, Kulik in 1927; most scientists favor an asteroid; it was "most likely" vaporized.
- NASA Earth Observatory: exploded 4 to 6 miles up; vast majority vaporized; no permanent mark; radial tree fall;
  some researchers link Lake Cheko to a fragment, others dispute it.
- APS News: a farmer 40 miles away, sky "split in two", thrown from his chair; night skies glowed over Asia and Europe for
  several days; Kulik expected a giant meteorite, found no crater, drained a bog and found an old stump.

## Changes
1. Line 1: "are still standing" sounded like today. Now "Right under the explosion, the trees stayed standing."
2. Line 2: put in the past tense to match.
3. Line 11: dropped "all" ("The fallen trees point away"): the sources describe a radial pattern, not every tree.
4. Line 14: "This was never a crater" is now "For Kulik, that rules it out." APS says the stump proved it, but the same article
   reports a 2010 radar study that linked this bog to a piece of ice, so it should not be stated as settled.
5. Line 17: "Most of it turned to vapor. Only the blast hit the forest" is now "Most of it likely turned to vapor. The blast
   flattened the forest." NASA says "most likely", and "only" contradicted the Lake Cheko line.
6. reel/scenes.py, fallmap: moved the label down. "830" and "NO CRATER" were overlapping the channel name on screen.

## Rules and standards
- The asteroid is called the leading theory; Lake Cheko is given as disputed and the buried rock is a dashed outline.
- No gore, living people or recent tragedy. The script never claims nobody was hurt.
- Hook on the strangest image; ends on a real question. No scene+camera repeats in a row. Narrator only at the big question and ending.
- Previewed a still of all 33 shots; labels match the narration.
- One cue (drip, on "drains"), four hush lines with 0.9 s pauses, ambience fits, 4 direction tags.
- Caption ends in a question, 4 hashtags, title under 70 characters.
- `python render.py --check` passes (207 words, 1 cue).
