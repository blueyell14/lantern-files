# Review: Dinner Was On The Stove. The Crew Was Gone. (Carroll A. Deering)
Verdict: **checked** (2026-12-29)

## Sources
All four pages were opened through a page reader, which returned quotes for each claim (direct download is blocked here).
N = National Park Service, P = NCpedia, D = NC DNCR blog, W = Wikipedia.

| Claim | Support |
|---|---|
| Dinner on the stove | D and P word for word; N food laid out for a meal; W food being prepared |
| February 1921, off Cape Hatteras; stranded four days before anyone got aboard | N and W aground 31 January, boarded 4 February; D and P "four days later" |
| Five masts, less than two years old, sails still set | N and W; W launched 4 April 1919 |
| Lifeboats and belongings gone | N, P, D, W |
| Ship's log and navigation gear missing | N, W |
| Captain's cabin a mess | D; P "chaos" |
| Sailing home to Virginia from Brazil (map: by way of Barbados) | D and P Newport News from Brazil; W Rio, Barbados, Hampton Roads |
| Passed the Cape Lookout lightship; a man shouted she had lost her anchors | N, W, D |
| He did not act like an officer; crew milling about | N, W |
| Wreck dynamited in March as a danger to ships | N March; W 4 March and the reason; D and P the reason |
| In April a man reported a bottle with a note saying the ship was captured; a hoax he wrote himself | N, W |
| Hoover opened an investigation; five departments took part | N Hoover; W Commerce, Treasury, Justice, Navy, State |
| Mutiny, pirates, rum runners, storm: theories, none proved | W; N the investigation "proved fruitless" |
| No trace of the crew ever found | N |

Sources differ on the lightship date (28 or 29 January); the script only says "a few days", which fits both.
W says mutiny was for a time accepted as the explanation, but also that nothing was proven and no official finding was given.

## Labels and content rules
- Theories are called theories. The faked note's writer is not named. No crew number, gore, living people or invented quotes.

## Story, visual and sound standards
- 205 spoken words. Looked at stills of every shot and the cover. No scene + camera pair repeats back to back.
- Narrator only on the big question and the ending. 2 cues, 4 hush lines with pauses 0.9-1.0.
- Caption 86 characters, ends in a question. 4 hashtags. YouTube title under 70 characters.

## Changes
- Galley shots now use "cold": the stove was drawn burning with steaming pots, but the ship was boarded four days after
  she was found and no source says the food was hot.
- Joined one-word lines (no spoken word changed): "Where's the crew? Gone.", "Mutiny? Pirates?", "Rum runners? A storm?".
  Alan's takes of lines this short crash `level()` in reel/audio.py (line 196), so the video would have lost his voice.
  Writer: avoid one-word lines until that is fixed.

## Check
`python render.py --check` passes. Alan's narration is recorded (77.9 s). A full test render with it passed every automatic
check: longest shot 3.2 s. I looked at frames from it but did not listen to it.
