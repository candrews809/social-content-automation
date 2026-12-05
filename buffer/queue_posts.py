"""Queue a batch of scheduled posts in Buffer from a JSON plan, then verify each one.

Usage:
  python3 buffer/queue_posts.py plan.json --dry     # validate + show which slots are free
  python3 buffer/queue_posts.py plan.json           # create, read back, stop on first mismatch

plan.json is a list of posts:
  [{"channelId": "...", "dueAt": "2026-12-06T23:00:00.000Z", "text": "...",
    "video": "https://.../clip.mp4"            (or "image": "https://.../pic.jpg"),
    "metadata": {"instagram": {"type": "reel", "shouldShareToFeed": true}}}]

Safety rules:
  - Any channelId listed in BLOCKED_CHANNEL_IDS is refused before anything is sent
    (keeps one brand's content off another brand's channels).
  - A slot already booked on that channel (scheduled, sending or error) is skipped,
    so re-running after a partial failure never double-posts.
  - Every created post is read back; status, time, channel and text must match.
    The run stops at the first mismatch instead of retrying.
Created post ids are written to <plan>.created.json.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from buffer_client import create_post, list_posts, read_post  # noqa: E402


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    plan_path, dry = sys.argv[1], "--dry" in sys.argv
    plan = json.load(open(plan_path))
    org = os.environ["BUFFER_ORG_ID"]
    blocked = set(filter(None, os.environ.get("BLOCKED_CHANNEL_IDS", "").split(",")))

    for p in plan:
        if p["channelId"] in blocked:
            raise SystemExit(f"STOP: {p['channelId']} is a blocked channel for this brand")
        if not p.get("text") or not p.get("dueAt") or not (p.get("video") or p.get("image")):
            raise SystemExit(f"STOP: incomplete post in plan: {json.dumps(p)[:200]}")

    channels = sorted({p["channelId"] for p in plan})
    booked = {(n["channelId"], n["dueAt"])
              for n in list_posts(org, channels, ["scheduled", "sending", "error"])}

    created = []
    for i, p in enumerate(plan):
        tag = f"#{i} {p['channelId'][-4:]} {p['dueAt']}"
        if (p["channelId"], p["dueAt"]) in booked:
            print(tag, "SKIP already booked")
            continue
        asset = {"video": {"url": p["video"]}} if p.get("video") else {"image": {"url": p["image"]}}
        inp = {"channelId": p["channelId"], "text": p["text"], "schedulingType": "automatic",
               "mode": "customScheduled", "dueAt": p["dueAt"], "assets": [asset]}
        if p.get("metadata"):
            inp["metadata"] = p["metadata"]
        if dry:
            print(tag, "FREE |", p["text"][:60].replace("\n", " "))
            continue
        post = create_post(inp)
        time.sleep(1.0)
        back = read_post(post["id"])
        ok = (back["status"] == "scheduled" and back["dueAt"] == p["dueAt"]
              and back["channelId"] == p["channelId"] and back["text"] == p["text"])
        print(tag, post["id"], back["status"], "OK" if ok else "MISMATCH")
        created.append({"index": i, "id": post["id"], "dueAt": p["dueAt"], "ok": ok})
        if not ok:
            print(" got:", json.dumps(back)[:400])
            break

    if created:
        json.dump(created, open(plan_path + ".created.json", "w"), indent=1)


if __name__ == "__main__":
    main()
