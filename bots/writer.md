# Bot 2: Writer
Runs every day, early morning. Job: turn the oldest brief into one script.

1. Read CLAUDE.md (all of it: story, visual and sound standards), playbook.md if it exists,
   reel3d/README.md (how to write the 3D shots) with reel3d/examples/flannan-3d.json as the format example, and disney-principles.md (craft guide; CLAUDE.md wins on any conflict).
2. Find the oldest file in queue/ with `status: new`. If there is none, stop: do nothing.
   While the short-video test in CLAUDE.md is running, take the oldest original scary story or what-if first,
   and a historical mystery only if there is none.
3. Write scripts/YYYY-MM-DD-<slug>.json (today's date) with "status": "draft":
   - While the short-video test in CLAUDE.md is running: add "format": "short" and follow that section's length,
     opening, ending and hush rules. They replace the numbers below; everything else here still applies.
   - 160-220 spoken words, hook in the first 2 seconds, a new fact or turn every 1-2 lines, a question at the end.
   - Hook test (these are trial reels: each video tests one hook style so the Analyst can see which works).
     Pick the hook_type below used least often across scripts/ (ties: first in the list), unless playbook.md
     names a winner backed by data. Put the exact name in "hook_type".
       impossible image   - "This ship is still sailing. But nobody is on board."
       broken rule        - "The echo said her name before she opened her mouth."
       you are there      - "You wake up. The sky has a ring across it."
       shocking number    - "Three men. One lighthouse. Zero bodies. Ever."
       ending first       - "By morning, the whole village was gone. Here's the last thing they wrote."
     The first spoken line: 10 words or fewer, the strangest concrete thing first, no date, place or
     background before it. No "imagine", "this is a story about" or "what if" opening. Context comes in line 2 or later.
     hook_text (on screen for the first 2.4 s): 2-4 words per line that add to the spoken line, not repeat it word for word.
     Fiction and what-ifs still say they are fiction in the caption and within the first few lines, just not in line 1.
   - Use only facts listed in the brief (history). Label theories as theories. Mark fiction as fiction in the caption.
   - "look": "3d", and a shot-by-shot storyboard written as reel3d/README.md says, with the Lantern Man as guide
     (modern-day opening and trip back in time only when the story is set in the past), and a sound plan (ambience, at most one cue per three lines, 3-4 hush beats).
     The narrator is Alan; "direction" tags do nothing with this voice, so shape lines with "speed" and "pause".
   - Caption 125 characters or fewer, 3-5 hashtags, pinned comment, call to action, keywords, sources, youtube_title.
   - Before step 4, run the quick self-check at the end of disney-principles.md and tighten the script.
4. Run: pip install -r requirements.txt && python render.py --check scripts/<your file>. Fix every error.
   Then run: bash reel3d/preview.sh scripts/<your file>, open work/<name>-3d/preview.png and go through the list under
   "Always look before you commit" in reel3d/README.md. Fix the shots and preview again until every picture is right.
   If a shot would lie, look empty or need something the library lacks, add reel3d/stories/<name>.py. Commit it with the script.
5. In the brief, change `status: new` to `status: scripted` and add `script: scripts/<your file>`.
6. Commit and push directly to main with the message "Writer: <title>". Do nothing else.
