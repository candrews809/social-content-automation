"""Weekly performance pull: every sent post with its metrics, to CSV, plus a summary.

Usage: python3 buffer/pull_metrics.py OUT.csv [--since YYYY-MM-DD]
Env:   BUFFER_ORG_ID, CHANNELS="TikTok=<id>,Instagram=<id>,Pinterest=<id>"
Prints per-platform post counts, total and average views (or impressions),
the top posts since the given date, and how many posts are still queued or in error.
Read-only.
"""
import collections
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from buffer_client import list_posts  # noqa: E402


def views(r):
    for k in ("views", "Views", "impressions", "Impressions"):
        if r.get(k) not in (None, ""):
            return float(r[k])
    return 0.0


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    out = sys.argv[1]
    since = sys.argv[sys.argv.index("--since") + 1] if "--since" in sys.argv else ""
    org = os.environ["BUFFER_ORG_ID"]
    name = dict(reversed(x.split("=", 1)) for x in os.environ["CHANNELS"].split(","))
    ch = list(name)

    sent = list_posts(org, ch, ["sent"], "id channelId sentAt dueAt text metrics { type name value }")
    rows = []
    for n in sent:
        m = {(x.get("type") or x.get("name")): x["value"] for x in (n.get("metrics") or [])}
        rows.append(dict(date=(n.get("sentAt") or n.get("dueAt") or "")[:16],
                         platform=name.get(n["channelId"], n["channelId"]),
                         hook=(n.get("text") or "").split("\n")[0][:70], **m, id=n["id"]))
    keys = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys or ["date"])
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} sent posts to {out}")

    for plat in name.values():
        pr = [r for r in rows if r["platform"] == plat and r["date"] >= since]
        tot = sum(views(r) for r in pr)
        print(f"{plat}: posts={len(pr)} views={tot:.0f} avg={tot / len(pr) if pr else 0:.0f}")
        for r in sorted(pr, key=lambda r: -views(r))[:3]:
            print(f"   {views(r):>8.0f}  {r['date']}  {r['hook']}")

    for st in ("scheduled", "error"):
        c = collections.Counter(name.get(p["channelId"]) for p in list_posts(org, ch, [st]))
        print(st.upper(), dict(c))


if __name__ == "__main__":
    main()
