# Review: What If the Sahara Turned Green Again?
Verdict: **checked** (2026-12-31)

## Sources
Both listed pages were opened through a page reader, which returned quotes for each claim.
N = Nature Scitable (its page is an archived copy), C = The Conversation.

| Claim | Support |
|---|---|
| Rock art shows hippos, elephants, giraffes | N and C |
| At its greenest, plants covered nearly everything, thousands of years ago | N "nearly completely vegetated"; peak 9,000 to 6,000 years ago |
| Some lakes as large as the Caspian Sea | N |
| People hunted, and later more and more kept herds | N "hunter-gatherer communities that increasingly practiced pastoralism" |
| Rain faded; many camps empty by about 5,000 years ago | N: sites abandoned between 7,000 and 5,000 years ago |
| Earth wobbles like a top | N |
| The cycle takes about 21,000 years | C 21,000; N rounds it to 20,000 |
| The monsoon strengthens and the rain moves north | N and C |
| More than 230 times | C "over 230", in the past eight million years; N says "hundreds" |
| A warmer world may strengthen the rains; how much is uncertain | C "may also enhance monsoon strength"; it says better models are still needed |
| The last ending: within two centuries in some records, much slower in others | N |

## Labels and content rules
- The future scenes are called imagined in the narration (lines 3 and 15), on screen and in the caption.
- No date is given for a next green Sahara and no site is named for the hippo picture. No living people, gore or quotes.

## Story, visual and sound standards
- Hook: the hippo painting, spoken and on screen. Ends on a real question. 219 spoken words (limit 220).
- No "format": "short": it was written before the short-video test began, so the standard length applies.
- Looked at stills of all 33 shots and the cover. No scene + camera pair repeats back to back. Narrator only on the big
  question and the ending.
- No cues, ambience none. 4 hush lines, pauses 0.8-0.9.
- Caption under 125 characters, ends in a question. 4 hashtags. YouTube title under 70 characters.

## Changes
- Line 11: "One wobble takes" is now "The cycle takes". The 21,000 years in the source is the climate cycle; one full turn of
  the axis alone is usually given as about 26,000 years (general knowledge, not from the two sources).
- reel/scenes.py, sahara scene: the elephant covered the giraffe's head, so it looked headless. Moved the elephant to the
  far shore. Only this script uses that shot.
- Status.

## Check
`python render.py --check` passes. Narration recorded (21 lines, 85.7 s). Full test render with that recording passed every
automatic check: longest shot 4.1 s. I did not watch or listen to the finished video.
