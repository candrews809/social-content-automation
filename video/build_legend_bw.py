"""Gym Rats Legend Short, reference look (classic B&W edit style) with a product sales layer.

Look: high-contrast B&W, crushed blacks, grain, vignette; ~4:3 footage letterboxed in 9:16.
Pacing: slow 3-4s opening shots, then fast ~0.7s cuts. Last 3s: the product in FULL COLOR
(the only color in the video) with price and shop CTA.
Top bar: hook + small GYM RATS mark. Bottom bar: product cutout + price, the whole video.
Audio: original footage audio, continuous (brand rule: never silent, no sound swap).

Usage:
  python3 -I build_legend_bw.py SRC.mp4 OUT.mp4 "HOOK" PRODUCT_MOCKUP.jpg "LABEL" "PRICE" AUDIO_START \
      "slow=8:3.5,41:3.3,50.5:3.2" "fast=58:2.8:21:0.7"
  slow = start:dur list; fast = first_start:spacing:count:dur
Optional env GR_CROP (ffmpeg crop expr on the source, default center 4:3 that trims corner logos).
"""
import os, subprocess, sys, tempfile
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from rembg import new_session, remove

FF = imageio_ffmpeg.get_ffmpeg_exe()
FONT = "/System/Library/Fonts/Supplemental/Impact.ttf"
W, H = 1080, 1920
VID_W, VID_H = 1080, 810
VID_Y = (H - VID_H) // 2          # 555
END = 3.0
YELLOW = (255, 196, 0)
CTA = os.environ.get("GR_CTA", "SHOP GYM RATS  -  LINK IN BIO")
# Default 4:3 crop for 1920x1080 Olympia broadcasts: clears the corner Olympia/IFBB/NPC logos.
CROP = os.environ.get("GR_CROP", "crop=1240:930:380:75")

src, out, hook, mockup, label, price, a_start, slow_s, fast_s = sys.argv[1:10]
a_start = float(a_start)
slow = [tuple(map(float, p.split(":"))) for p in slow_s.split("=", 1)[1].split(",")]
f0, fsp, fn, fd = fast_s.split("=", 1)[1].split(":")
fast = [(float(f0) + i * float(fsp), float(fd)) for i in range(int(fn))]
shots = slow + fast
body = sum(d for _, d in shots)
total = body + END

tmp = tempfile.mkdtemp(prefix="gr_legend_")
font = lambda s: ImageFont.truetype(FONT, s)


def centered(d, y, text, size, fill):
    f = font(size)
    w = d.textlength(text, font=f)
    d.text(((W - w) / 2, y), text, font=f, fill=fill)


# product cutout (transparent)
cut = remove(Image.open(mockup).convert("RGB"), session=new_session("isnet-general-use"),
             post_process_mask=True).convert("RGBA")
cut = cut.crop(cut.getbbox())

# overlay for the B&W section: bars are transparent where footage shows
ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(ov)
centered(d, 300, "GYM RATS", 34, (255, 255, 255, 170))
centered(d, 345, hook, 96, (255, 255, 255, 255))
# thumbnail stays B&W so the end card is the only color in the video
thumb = cut.copy()
r, g, b, a = thumb.split()
thumb = Image.merge("RGBA", (*[thumb.convert("L")] * 3, a))
thumb.thumbnail((240, 210))
# thin white outline so the grayscale product reads against the black bar
pad = 6
framed = Image.new("RGBA", (thumb.width + 2 * pad, thumb.height + 2 * pad), (0, 0, 0, 0))
framed.paste(thumb, (pad, pad), thumb)
ring = framed.split()[3].filter(ImageFilter.MaxFilter(2 * 3 + 1))
outline = Image.new("RGBA", framed.size, (255, 255, 255, 255))
outline.putalpha(ring)
outline.alpha_composite(framed)
thumb = outline
tx, ty = 110, VID_Y + VID_H + 15            # ~1380
ov.alpha_composite(thumb, (tx + (240 - thumb.width) // 2, ty + (210 - thumb.height) // 2))
d.text((tx + 265, ty + 30), label, font=font(60), fill=(255, 255, 255, 255))
d.text((tx + 265, ty + 108), price + "  -  SHOP ON ETSY", font=font(46), fill=YELLOW + (255,))
ov_path = os.path.join(tmp, "overlay.png")
ov.save(ov_path)

# full-color end card
end = Image.new("RGBA", (W, H), (0, 0, 0, 255))
d = ImageDraw.Draw(end)
panel = Image.new("RGBA", (1000, 1000), YELLOW + (255,))
big = cut.copy()
big.thumbnail((820, 820))
panel.alpha_composite(big, ((1000 - big.width) // 2, (1000 - big.height) // 2))
end.alpha_composite(panel, (40, 400))
centered(d, 280, "WEAR THE GRIND", 78, (255, 255, 255))
centered(d, 1420, label + "  -  " + price, 64, (255, 255, 255))
centered(d, 1505, CTA, 44, YELLOW)
end_path = os.path.join(tmp, "end.png")
end.convert("RGB").save(end_path, quality=95)

n = len(shots)
grade = (f"{CROP},scale={VID_W}:{VID_H},setsar=1,hue=s=0,"
         "eq=contrast=1.3:brightness=0.03:gamma=1.15,curves=all='0/0 0.08/0 0.5/0.55 1/1',"
         "noise=alls=12:allf=t,vignette=PI/6")
parts = [f"[0:v]fps=30,split={n}" + "".join(f"[r{i}]" for i in range(n))]
for i, (s, du) in enumerate(shots):
    parts.append(f"[r{i}]trim=start={s}:duration={du},setpts=PTS-STARTPTS,{grade}[c{i}]")
parts.append("".join(f"[c{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[bw]")
parts.append(f"[bw]pad={W}:{H}:0:{VID_Y}:color=black,format=rgba[bwp]")
parts.append("[bwp][1:v]overlay=0:0,format=yuv420p[main]")
parts.append(f"[2:v]scale={W}:{H},fps=30,format=yuv420p,setsar=1[endv]")
parts.append("[main][endv]concat=n=2:v=1:a=0[v]")
parts.append(f"[0:a]atrim=start={a_start}:duration={total},asetpts=PTS-STARTPTS,"
             f"afade=t=out:st={total - 1:.2f}:d=1[a]")

cmd = [FF, "-y", "-loglevel", "error", "-i", src, "-i", ov_path,
       "-loop", "1", "-t", str(END), "-i", end_path,
       "-filter_complex", ";".join(parts), "-map", "[v]", "-map", "[a]",
       "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out]
subprocess.run(cmd, check=True)
print(out, f"{total:.1f}s")
