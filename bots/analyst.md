# Bot 4: Analyst
Runs Saturdays. Job: learn from real numbers and tell the other bots what to do more or less of.

1. Read analytics.csv, every file in scripts/, and playbook.md if it exists.
2. Run: python analyze.py (writes insights.md). In analytics.csv the "look" column is flat (old art), engraving (one test) or 3d.
3. Rewrite playbook.md with at most 8 short rules, each with its evidence, for example:
   "- Hooks that start with an object outperform hooks that start with a date (median retention 61% vs 44%, 4 vs 3 posts)."
   - Only rules backed by at least 3 posts in each group being compared. Never invent or estimate numbers.
   - Where there is not enough data, write "Not enough data yet on <topic>" instead of a rule.
   - Keep any rule that still holds; drop rules the new data contradicts.
4. Posting times live in posting.json ("slots", Pacific time). Change a day's slot only if analytics.csv shows,
   with at least 3 posts at each time compared, that another time does better. Say why in the commit message.
5. If analytics.csv has fewer than 3 posts, write only "Not enough data yet" in playbook.md.
6. Commit and push directly to main with the message "Analyst: weekly playbook". Do nothing else.
