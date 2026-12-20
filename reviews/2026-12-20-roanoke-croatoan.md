# Review: The Colony That Vanished, Leaving One Word
Verdict: **checked** (2026-12-20)

## Sources opened
- https://home.nps.gov/fora/learn/historyculture/1587-the-lost-colony.htm: 118 men, women and children; Virginia Dare
  born August 18th; "the first English-born child in the Americas" (image caption); White left for England August 29th;
  a colonist letter calls him "John White, Governor of the planters in Virginia".
- https://www.dncr.nc.gov/blog/2016/08/18/origins-lost-colony-mystery: war with Spain; 1588 attempt "ended when pirates
  stole all his supplies"; return August 18, 1590; granddaughter born "exactly three years earlier"; the agreement to
  carve a message if they moved, plus a Maltese cross if the move was forced.
- https://www.nps.gov/fora/learn/historyculture/1590-voyage.htm: landing August 18, 1590, "no signs of life"; "CRO"
  carved into a tree and "CROATOAN" into a palisade; "no signs of a struggle or of the colonists leaving in haste";
  a storm forced White back to England.
- https://nps.gov/fora/learn/historyculture/major-theories-of-the-lost-colony.htm: relocation to Croatoan
  (present-day Hatteras) theory; period artifacts on Hatteras, none definitively linked; "On a map created by John
  White, there is a patch covering a fort-like symbol" about 50 miles inland; inland finds not definitively linked and
  possibly traded; "no one has definitively proven what happened".
- Added https://home.nps.gov/fora/forkids/voyage2.htm: "the houses themselves had been taken down"; Croatoan "is now part
  of the island we call Hatteras"; "no bones or bodies or graves were found".
- Added https://www.nationalgeographic.com/magazine/article/lost-colony-roanoke-history-theories-croatoan: CROATOAN found
  "without any cross or sign of distress"; Croatoan a barrier island to the south, now part of Hatteras.

The four original sources did not support three lines ("No graves", "houses taken apart", "White found no cross",
"today's Hatteras"). I found and opened the two pages above, which do, and added them to "sources".

## Changes
- Line 9: "The houses had been taken apart, not destroyed." -> "The houses had been taken down." ("not destroyed" is not
  in any source; "taken down" is the source's wording.)
- Line 17: "they joined the Croatoan people" -> "they went to Croatoan". The sources describe the theory as relocating
  to Croatoan, not joining the people; "English-era objects" -> "Objects from that era" to match "artifacts from the time
  of the Lost Colony".
- Caption: removed the trailing emoji so it ends in a question (101 characters).
- Added the two source URLs above.

## Labels and content rules
- Theories are called theories ("Theory one / Theory two"), with "none are proven theirs", "may have come through
  trade" and "Nobody has ever proven what happened". No living people, no gore, not a recent tragedy (1587-1590).
- On-screen words checked: CROATOAN, C R O, VIRGINIA DARE, JOHN WHITE / GOVERNOR, "18 August 1590 / Her 3rd birthday",
  NO CROSS, map labels ROANOKE / MAINLAND / CROATOAN (HATTERAS) / ATLANTIC, 1. CROATOAN / 2. INLAND. All match sources.

## Story and craft
- Hook: spoken "You sail back. Everyone's gone. One carved word remains." over the lit CROATOAN carving, with
  "THE LOST / COLONY" on screen in the first shot.
- A new fact every line; ends on a real question (island or inland?) with the narrator. Narrator only on "So where did
  they go?" and the ending. 218 spoken words, pace 1.1.
- Disney self-check: the carving is the brightest thing in the hook; "The plan... If forced out, add a cross" sets up
  the "no cross" reveal; hush beats with the longest pauses on the reveals; every shot shows what is said.
- Rendered one still of all 36 shots: pictures match the narration; no scene+camera pair repeats back to back.
  New scenes settlement, carving and coastmap are in reel/scenes.py and registered in SCENES.

## Sound
- Ambience: wind at the empty settlement, none on maps/narrator, sea on the return voyage, storm (with shake) only on
  the storm shots, forest for the inland line.
- 1 cue ("steps" on "walked", implied by the line). Hush on 4 lines (7, 11, 14, 20), pauses 0.9-1.0.
- No per-shot sfx, no banned sounds, no music requests.

## Format
- YouTube title 52 characters. Caption 101 characters, ends in a question. 4 hashtags.

## Check
`python render.py --check scripts/2026-12-20-roanoke-croatoan.json` passes (218 words, 1 story cue, limit 7).
The full video was not rendered here; timing and audio are left to the automatic QC.
