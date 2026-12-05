# Social Content Automation

Tools I built to run scheduled social media for several small brands (a gym apparel line, a dark fantasy art shop and others) across TikTok, Instagram and Pinterest through the Buffer API. They handle queuing, verification, performance reporting and the vertical videos the posts use.

These tools are consolidated from the daily scripts that ran each brand's calendar, generalized so one tool handles each job for any brand.

## What it does

| Script | Job |
|---|---|
| `buffer/queue_posts.py` | Queues a batch of scheduled posts from a JSON plan. Skips any slot already booked so a re-run never double-posts, refuses any channel on the brand's block list, then reads every created post back and stops at the first mismatch. |
| `buffer/readback.py` | Confirms posts by id: status, scheduled time, channel and any error. Exits non-zero if anything failed, so it can gate a pipeline. |
| `buffer/pull_metrics.py` | Weekly performance pull: every sent post with its metrics to CSV, plus per-platform counts, total and average views, top posts, and how many posts are queued or in error. |
| `buffer/buffer_client.py` | Small Buffer GraphQL client using only the standard library, with paginated post listing, create and read. Each brand can use its own Buffer account via `BUFFER_KEY_ENV`. |
| `video/build_product_slideshow.py` | Renders a 1080x1920 product slideshow with a hook, product images on colored backgrounds, prices and a shop call to action, kept inside the TikTok and Instagram safe zones. |
| `video/build_legend_bw.py` | Renders a high-contrast black-and-white highlight short with grain, vignette and paced cuts, ending on the product in full color with price and call to action. |

## Example

```bash
export BUFFER_API_KEY=...  BUFFER_ORG_ID=...
export BLOCKED_CHANNEL_IDS=id_of_another_brands_channel
python3 buffer/queue_posts.py examples/plan.example.json --dry   # shows free and booked slots
python3 buffer/queue_posts.py my_plan.json                      # create + verify
python3 buffer/readback.py --file my_plan.json.created.json
```

Sample `--dry` output from a live account:

```
#0 1517 2026-12-06T23:00:00.000Z SKIP already booked
#1 1517 2027-01-20T23:00:00.000Z FREE | free slot test
```

## Design choices

- **Idempotent queuing.** Booked slots are checked before every create, so a failed run can be re-run safely.
- **Verify, don't assume.** Every post is read back after it is created. A post counts as done only when the read-back matches.
- **Stop instead of retrying blindly.** The first failure ends the run with the error printed.
- **Brand separation.** A per-brand block list keeps content off the wrong brand's channels.
- **No secrets in code.** Keys, organization id and channel ids all come from environment variables.

## Setup

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt     # only needed for the video builders
cp .env.example .env
```

The Buffer tools need only Python 3.9+.

## Tech

Python, Buffer GraphQL API, ffmpeg, Pillow, rembg (background removal).

## License

All rights reserved. Published for review and portfolio purposes only. See [LICENSE](LICENSE).
