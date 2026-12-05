"""Gym Rats product slideshow, 1080x1920 (TikTok / Instagram / story).
Same look as the brand's approved Pinterest pins:
black bands, Impact, white text, yellow shop CTA, fade transitions.

Usage:
  python3 -I build_product_slideshow.py OUT.mp4 "HOOK TEXT" IMG1 "PRICE LINE 1" [IMG2 "PRICE LINE 2" ...]
  e.g. ... out.mp4 "GYM FITS THAT HIT" beanie.jpg "BEANIE  -  29.99" deadlift.jpg "DEADLIFT TEE  -  34.99"

Rules: Gym Rats products only. No ':' or apostrophes in text (they break drawtext).
Text sits inside the TikTok/IG safe zone (clear of top 250px and bottom 420px).
A silent AAC track is included so every platform accepts the upload.
Brand rule: product images sit on a COLORED background, never white. Each slide's
mockup is cut out with rembg (shape-aware background removal, so white shirts survive
and no shadow halo is left) and composited onto a rotating brand color.
"""
import os, subprocess, sys, tempfile
import imageio_ffmpeg
from PIL import Image
from rembg import new_session, remove

FF = imageio_ffmpeg.get_ffmpeg_exe()
FONT = "/System/Library/Fonts/Supplemental/Impact.ttf"
SLIDE, FADE = 3.0, 0.6
# CTA line: TikTok/IG default is link in bio. Pinterest pins link straight to the
# listing, so run with GR_CTA='SHOP ON ETSY  -  TAP THE PIN' there.
CTA = os.environ.get("GR_CTA", "SHOP GYM RATS ON ETSY  -  LINK IN BIO")
assert ":" not in CTA and "'" not in CTA, "bad char in GR_CTA"
COLORS = [(255, 196, 0), (196, 30, 58), (30, 90, 200), (40, 140, 80), (120, 60, 170)]
_SESSION = None


def recolor(src, color, dst):
    global _SESSION
    if _SESSION is None:
        _SESSION = new_session("isnet-general-use")
    im = Image.open(src).convert("RGB")
    cut = remove(im, session=_SESSION, post_process_mask=True).convert("RGBA")
    bg = Image.new("RGBA", im.size, color + (255,))
    Image.alpha_composite(bg, cut).convert("RGB").save(dst, quality=95)
    return dst


out_path, hook = sys.argv[1], sys.argv[2]
pairs = sys.argv[3:]
assert pairs and len(pairs) % 2 == 0, "need IMG LABEL pairs"
slides = [(pairs[i], pairs[i + 1]) for i in range(0, len(pairs), 2)]
for img, _ in slides:
    assert os.path.exists(img), f"missing {img}"
for t in [hook] + [l for _, l in slides]:
    assert ":" not in t and "'" not in t, f"bad char in text: {t}"

tmp = tempfile.mkdtemp(prefix="gr_slides_")
slides = [(recolor(img, COLORS[i % len(COLORS)], os.path.join(tmp, f"{i}.jpg")), lab)
          for i, (img, lab) in enumerate(slides)]

cmd = [FF, "-y", "-loglevel", "error"]
for img, _ in slides:
    cmd += ["-loop", "1", "-t", str(SLIDE), "-i", img]
n = len(slides)
total = SLIDE * n - FADE * (n - 1)
cmd += ["-f", "lavfi", "-t", f"{total:.2f}", "-i", "anullsrc=r=44100:cl=stereo"]

parts = []
for i, (_, label) in enumerate(slides):
    parts.append(
        f"[{i}:v]scale=1000:1000:force_original_aspect_ratio=decrease,"
        f"pad=1000:1000:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,"
        f"pad=1080:1920:40:400:color=black,"
        f"drawtext=fontfile={FONT}:text='{hook}':fontsize=78:fontcolor=white:"
        f"x=(w-text_w)/2:y=280,"
        f"drawtext=fontfile={FONT}:text='{label}':expansion=none:fontsize=64:fontcolor=white:"
        f"x=(w-text_w)/2:y=1420,"
        f"drawtext=fontfile={FONT}:text='{CTA}':fontsize=40:"
        f"fontcolor=0xFFC400:x=(w-text_w)/2:y=1505,format=yuv420p,fps=30[s{i}]"
    )
last, offset = "s0", 0.0
for i in range(1, n):
    offset += SLIDE - FADE
    parts.append(f"[{last}][s{i}]xfade=transition=fade:duration={FADE}:offset={offset:.2f}[x{i}]")
    last = f"x{i}"

cmd += ["-filter_complex", ";".join(parts), "-map", f"[{last}]", "-map", f"{n}:a",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
        "-movflags", "+faststart", out_path]
subprocess.run(cmd, check=True)
print(out_path)
