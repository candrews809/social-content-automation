"""Read back Buffer posts by id and print status, time, channel and any error.

Usage: python3 buffer/readback.py POST_ID [POST_ID ...]
       python3 buffer/readback.py --file plan.json.created.json
Exit code 1 if any post is in error or missing.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from buffer_client import read_post  # noqa: E402


def main():
    args = sys.argv[1:]
    if not args:
        raise SystemExit(__doc__)
    ids = [r["id"] for r in json.load(open(args[1]))] if args[0] == "--file" else args
    bad = 0
    for pid in ids:
        try:
            p = read_post(pid)
        except RuntimeError as e:
            print(pid, "READ FAILED", e)
            bad += 1
            continue
        if not p:
            print(pid, "NOT FOUND")
            bad += 1
            continue
        err = (p.get("error") or {}).get("message")
        print(p["id"], p["channelId"][-4:], p["status"], p["dueAt"], "error=" + str(err))
        bad += p["status"] == "error"
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
