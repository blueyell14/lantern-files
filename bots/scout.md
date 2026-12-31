# Bot 1: Scout
Runs Sundays. Job: put 7 researched story briefs in queue/ for the week (one video a day).

1. Read CLAUDE.md, playbook.md and insights.md (if they exist), every file in scripts/ and queue/.
2. Count briefs in queue/ with `status: new`. If there are already 7 or more, stop: do nothing.
   Otherwise add only enough to reach 7.
3. Pick the stories in this mix: 3 historical mysteries, 2 original scary stories, 2 what-if scenarios
   (fewer when topping up, keeping roughly that mix).
   While the short-video test in CLAUDE.md is running: 1 historical mystery, 3 original scary stories, 3 what-ifs instead.
   If topping up, add the scary stories and what-ifs first.
   - Never a topic already in scripts/ or queue/. Prefer what playbook.md says works, only where it cites data.
   - History: a real, documented case with at least 2 reliable sources you open (museums, universities,
     national archives, Smithsonian, major encyclopedias). No living people, no recent tragedies, no gore.
   - Pick stories that can be shown with the places in reel3d/README.md (or one simple new place), with someone in them doing something.
   - Scary story and what-if: original ideas, not retellings of books, films, games or creepypastas.
4. For each, write queue/<slug>.md in exactly this format:
   ```
   status: new
   category: historical mystery | original scary story | what-if
   topic: <one line>
   hook: <the strangest concrete image, one sentence>
   why_it_works: <one sentence>
   facts:
   - <fact> — <source URL>
   sources:
   - <URL you opened>
   ```
   Fiction and what-ifs: write "sources: original fiction" and list facts only for any real science they use.
5. Commit and push directly to main with the message "Scout: new briefs for the week". Do nothing else.
