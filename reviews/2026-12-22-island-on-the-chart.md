# Review: The Island That Crept Closer Every Morning
Verdict: **checked** (2026-12-22)

## Sources
- "original fiction". No factual claims to verify: the story names no real place, person, ship or event.

## Fiction and content rules
- Labelled fiction three times: spoken in line 2 ("This is a made-up story"), on screen in line 2 ("FICTION"),
  and in the caption ("Original fiction") and pinned comment.
- No living people, gore or recent tragedy. The town vanishing is shown as an empty harbor, nothing graphic.
- Not a retelling of a known work as far as I can tell; the creeping-island-on-a-chart premise and trading-places twist read as original.

## Story standard
- Hook: line 1 "By the last morning, her whole town was gone." over the empty harbor, with on-screen "ERASED FROM / THE MAP".
- A new turn every 1-2 lines (new island, wrong handwriting, 3 -> 2 -> 1 miles, nothing at sea, scraped off and back,
  island gone with the town, captain's log, the trading-places idea).
- Ends on a real question: "Is it still there?" 200 spoken words (check tool), within 160-220.
- Disney quick self-check: hook image is the focal point; anticipation lines before each reveal; hush lines hold 0.9-1.0 s;
  every shot shows what is said; arc lands on the question. No weak lines needing tightening.

## Visual standard
- No scene+camera repeated in a row (checked every boundary, including across lines). Narrator only in lines 17-18 (big question and ending).
- Scenes harborchart, harbor, isle, mapdesk exist in reel/scenes.py and are registered; all args used are read by those scenes.
- On-screen words (FICTION, 3 MILES, 2 MILES, 1 MILE, log text) match the narration.

## Sound standard
- Ambience: sea at the harbor and at sea, interior at her desk, none on the map shots. Shot overrides used only where the picture changes setting.
- One cue (creak on "rowed", implied by rowing). Four hush lines (9, 13, 14, 16) with pause 0.9-1.0.
- Audio direction tags only on 4 lines (1, 13, 16, 18), tags only.

## Format
- Title 56 characters. Caption 110 characters, ends in a question. 4 hashtags. Pace 1.04. No per-shot sfx.
- `python render.py --check` passes: "ok, 200 words, 1 story cues".

## Changes
- None. Status set to checked.
