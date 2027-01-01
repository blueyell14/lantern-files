# The 3D look (every new video since 2026-12-31)
The owner approved this look and voice ("this is perfect"). It must feel like a film the Lantern Man guides you through,
never a slideshow: someone or something moves in every shot. The working example is `reel3d/examples/flannan-3d.json`.
Blender draws it for free on GitHub. You only write the shots.

## How to write a 3D script
Same file as before (lines, say, pause, hush, cue, ambience...) with `"look": "3d"` at the top, and these shots instead of `scene`:
```json
{"place": "forest", "mood": "night", "cam": {"move": "push", "on": "keeper", "size": "waist", "angle": 15},
 "keeper": {"do": "raise", "at": "centre", "when": "door"},
 "people": [{"look": "figure", "at": [1.5, 6], "to": [0.6, 3]}],
 "props": [{"prop": "door", "at": [0, 4], "open": 0, "opens": 1, "when": "opens", "glow": 3}]}
```
- **Modern-day opening:** when a story is set in the past, open today and let him lead the way back: a first shot with `"era": "now"`
  and `"phone": true` (the viewer's phone filming the place), then a shot with `"travel": [2026, 1900]` (one per video, 2-3.5 s, give
  that line `"pause"` 1.5-2.3 so the years have time to run; the place must be outdoors). Use the real current year.
  **Skip it when the story doesn't need it** (fiction set today, what-ifs, space). Line 1 is still the creepiest moment.
- **The Lantern Man is the guide:** he appears in 2 to 6 shots, speaking to the viewer, leading, pointing, reacting. He ends the video
  (`blowout` is the usual goodbye). Not in every shot: the story needs room.
- **Cuts:** 10-16 shots in a short video, each 1.2-4.7 s (4.8 is the hard limit). A line's shots share its time equally; `"on": "word"` on
  the second or later shot cuts exactly on that word.
- `"cover": {"shot": 3, "moment": 0.5}` picks the cover picture (moment is 0-1 through that shot). Choose the creepiest clear one.

## Shot keys
| Key | Values |
|---|---|
| place | see the table below |
| mood | outdoors: night (default), mist, storm, dusk, day. Indoors: lamp (warm), cold (moonlight), dark |
| era | then (default) or now: shows today's cars, solar panels, street lamps where a place has them |
| cam.move | push, pull, orbit, left, right, rise, fall, follow (moves with a walker), still |
| cam.size | face, waist, full, wide, far |
| cam.on | keeper, people (all), person1, person2..., a prop's name, a mark or focus of the place, or [x, y, z] |
| cam.angle | degrees around the subject. 0 = in front, 90 = from the right, 180 = behind. Also: dist, height, aim, lens, fill (0-2, front light) |
| keeper | do: stand, walk (needs "to"), beckon, raise (lantern up), point / look (need "target"), lookback, blowout. Plus at, to, face ("camera", degrees or a target), when, "mood": "grave" |
| people | look: sailor, sailor2, captain, man, woman, child, old man, modern man, modern woman, hiker, villager, scientist, figure (a shadow with pale eyes). do: stand, walk, sit, kneel, point, count, wave, hold, reach, row, scared, sit scared, lie. Plus at, to, turn, face, look_to, when, appear / vanish (true, at "when") |
| props | barrel, bell (ring), book, boulder (size), bowls (count), campfire, candle, car (lights), chair, clock (hour), crate, door (open, opens, glow), footprints (reach, walk_in), house, lamppost, lantern, letter, mailbox, mirror, orb (colour, glow), phone (stand), pillar, radio, sign, table, tablelamp, telescope, tent, tv, well. Plus at, to, turn, scale, lift, when, appear / vanish |
| travel, phone, weather | [later year, earlier year]; true; rain or snow |
| place_options | see below |

Positions are a mark's name or [x, y] in metres: x to the right, y away from the camera. People are about 1.8 m tall; the Lantern Man 1.9 m.
"when" is a word of that line: the action starts as it is said.

| Place | Marks (stand here) and focus points (look here) | place_options |
|---|---|---|
| lighthouse | centre, near, far, door | lamp (true/false) |
| deck (ship's deck) | centre, rail, mast, door | |
| lifeboat (open sea) | bow, stern, seat1 to seat7 (use do: sit or row) | |
| ghostship (seen from a rowing boat) | bow, seat1 to seat7; focus: ship | lamp, ship_turn, torn (ragged sails; true at night, mist and storm, false at dusk and day) |
| cabin (old room) | centre, table, door, bunk, clock; focus: the same | door 0-1, clock_stopped |
| forest | centre, near, far, edge | ground: leaves, grass, snow, dirt; trees: bare, pine, mixed |
| house (lonely farmhouse) | centre, near, porch, side, door, window; focus: door, window | ground: grass, snow; lit: list of lit windows 0-4; door 0-1 |
| street (city) | centre, near, far, pavement, corner | lights (false = blackout) |
| plain | centre, near, far | ground: sand, salt (cracked mud), dirt, grass, snow; rocks |
| shore | centre, near, far, water | ground: sand, snow, dirt |
| cliff (sea ledge) | centre, edge, steps (keep the camera angle between -10 and 40) | rails, bent |
| village (thatched, long ago) | centre, near, far, door, well | ground, lit |
| bedroom (modern) | centre, foot, bed, door, hall, window; focus: bed, door, window | sleeper, door 0-1 |
| hall (long corridor) | centre, near, far, end; focus: door | lights_out 0-3, door 0-1 |
| map (table with a map) | centre, side (behind the table); focus: map | route: [[x, y], ...] from -1 to 1. The coastline is invented, so never call it a real place |
| space | focus: earth, moon | rings, land / sea / dry colours, clouds 0-1, moon false |
| moon (on the Moon) | centre, far; focus: earth | rings |

Table height is `"lift": 0.81` for a small prop on the cabin table, 0.55 for the bedroom nightstand at [-0.42, 2.25].

## Always look before you commit
`bash reel3d/preview.sh scripts/<id>.json` makes one small picture per shot (about 2 minutes; the first time it installs Blender).
Open `work/<id>-3d/preview.png` and check **every** picture. Fix and run again:
`bash reel3d/preview.sh scripts/<id>.json x 5,7` shows only shots 5 and 7, three moments each, so you can see the movement.
- Is the thing the narrator names in the picture, big enough for a phone, and not hidden behind something?
- Is anyone cut off, inside a wall, floating or facing the wrong way? Is it too dark to read (raise cam.fill)? The preview prints TOO DARK for shots the quality check would block.
- Subject in the upper 60% of the picture: captions sit at about 70% of the height, the hook text at 25-40% in the first 2.4 s.
- Do two neighbouring shots look alike? Change the size and the angle.
- Does it say anything the facts don't? (Clothes, dates, number of people.)

## When no place or prop fits
Add `reel3d/stories/<id>.py` beside the script. It can define a new place or prop, or animate a shot by hand:
```python
from world import *
def bench(o): r = P_('bench'); box(1.6, .4, .06, wood(), parent=r, loc=(0, 0, .45)); return r
PROPS['bench'] = bench
def shot7(s):                       # s.P = the place, s.people, s.props, s.L = the Lantern Man
    b = ball(.2, mat('red', (.6, .02, .02), .3), loc=(0, 3, 1))
    def after(t, u): b.location = (0, 3, 1 + u)      # u runs 0-1 through the shot
    return after
SHOTS = {7: shot7}
```
Look at `world.py` for how the others are made. A good new place or prop can move into `world.py` as `place_x` / `prop_x`.
Keep the style: rounded, simple, soft light, dark blue nights with warm lantern light. No gore.

## What happens after "checked"
render3d.yml: `prepare.py` (Alan's recording, made slightly higher and smoother, plus timings) → `director.py` on 20 machines →
`finish.py` (captions, years, sound, the same quality check as before) → draft release → Buffer. About 30-35 minutes for 40 s of video.
To test a script without posting: put its path in `reel3d/TEST`, push a `claude/` branch, and find the video in the draft release `test-<id>`.
