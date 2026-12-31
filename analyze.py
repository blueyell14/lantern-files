"""Summarises analytics.csv into insights.md. Compares only groups with 3+ posts."""
import csv
from statistics import median
rows = [r for r in csv.DictReader(open("analytics.csv")) if r.get("views")]
out = [f"# Insights from {len(rows)} logged posts", ""]
metrics = ["views", "avg_watch_s", "retention_pct", "completion_pct", "shares", "saves", "follows"]
for field in ("category", "hook_type", "length", "look"):
    groups = {}
    for r in rows:
        key = ("under 45s" if float(r["duration_s"]) < 45 else "45s+") if field == "length" and r["duration_s"] else r.get(field)
        if key: groups.setdefault(key, []).append(r)
    ready = {k: v for k, v in groups.items() if len(v) >= 3}
    if len(ready) < 2:
        out.append(f"- {field}: not enough data to compare (need 3+ posts in at least 2 groups)."); continue
    for k, v in ready.items():
        stats = [f"median {m} {median(float(r[m]) for r in v if r[m]):g}" for m in metrics if any(r[m] for r in v)]
        out.append(f"- {field} = {k} ({len(v)} posts): " + ", ".join(stats))
out += ["", "Small samples are hints, not proof."]
open("insights.md", "w").write("\n".join(out) + "\n"); print("\n".join(out))
