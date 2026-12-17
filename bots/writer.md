# Bot 2: Writer
Runs every day, early morning. Job: turn the oldest brief into one script.

1. Read CLAUDE.md (all of it: story, visual and sound standards), playbook.md if it exists,
   and scripts/mary-celeste.json as the format example.
2. Find the oldest file in queue/ with `status: new`. If there is none, stop: do nothing.
3. Write scripts/YYYY-MM-DD-<slug>.json (today's date) with "status": "draft":
   - 160-220 spoken words, hook in the first 2 seconds, a new fact or turn every 1-2 lines, a question at the end.
   - Use only facts listed in the brief (history). Label theories as theories. Mark fiction as fiction in the caption.
   - A shot-by-shot storyboard from the scene list, and a sound plan (ambience, at most one cue per three lines, 3-4 hush beats).
   - Caption 125 characters or fewer, 3-5 hashtags, pinned comment, call to action, keywords, sources, youtube_title.
4. Run: pip install -r requirements.txt && python render.py --check scripts/<your file>. Fix every error.
5. In the brief, change `status: new` to `status: scripted` and add `script: scripts/<your file>`.
6. Commit and push directly to main with the message "Writer: <title>". Do nothing else.
