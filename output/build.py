import json, subprocess, os, re, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

S = os.path.dirname(os.path.abspath(__file__))
U = "/root/.claude/uploads/2138c992-d4d7-5552-8b9c-1d7df6137998"
OUT = sys.argv[1]
W, H, FPS = 720, 1280, 30
clip = {
    "A": f"{U}/00915574-hf_20261112_170332_567d350f-ffb6-4601-87c2-424fe0de9fd5.mp4",  # mirror belly (before)
    "B": f"{U}/ccb973b5-hf_20261112_170410_b61a3b6c-4cdc-4ddb-9706-a324460586ab.mp4",  # bedroom belly (before)
    "C": f"{U}/6c6f206d-hf_20261116_171320_eef0a88c-ea5a-4454-9608-2c10629f4d0b.mp4",  # kitchen before
    "D": f"{U}/8b790fa9-hf_20261112_171335_b5d1038c-30d7-4b96-b374-29db0551cf03.mp4",  # hooks close-up
    "E": f"{U}/fb988338-hf_20261112_171124_258b9dd5-ce76-49c1-8501-45965f330cd8.mp4",  # wearing trainer
    "F": f"{U}/bbda31d5-hf_20261116_172119_3435a58a-4f3d-4d37-8f68-322d18db11ae.mp4",  # kitchen after
}
VO = f"{S}/vo/take2.mp3"
END = 22.6

# (timeline_start, timeline_end, clip, source_start, zoom)
cuts = [
    (0.00, 1.60, "A", 0.0, 1.00),   # okay so I was literally
    (1.60, 2.60, "C", 2.6, 1.00),   # hiding my stomach
    (2.60, 3.80, "C", 3.8, 1.15),   # in every single photo (punch-in)
    (3.80, 5.30, "B", 0.0, 1.00),   # diets
    (5.30, 6.10, "C", 5.0, 1.00),   # teas (back)
    (6.10, 7.25, "B", 1.8, 1.12),   # crunches
    (7.25, 8.25, "A", 2.2, 1.00),   # nothing.
    (8.25, 9.70, "D", 0.0, 1.00),   # then my friend put me onto
    (9.70, 10.90, "E", 0.0, 1.00),  # this waist trainer
    (10.90, 12.15, "D", 1.6, 1.15), # you hook it in
    (12.15, 13.20, "E", 1.2, 1.00), # it cinches everything
    (13.20, 14.60, "E", 2.4, 1.12), # instantly feel snatched
    (14.60, 15.90, "D", 2.6, 1.00), # I wore it every day
    (15.90, 17.25, "E", 0.4, 1.08), # for a few weeks and
    (17.25, 18.65, "F", 2.0, 1.00), # yeah (reveal)
    (18.65, 20.15, "F", 3.4, 1.00), # this is me now (turn)
    (20.15, 21.40, "F", 5.4, 1.00), # comment snatched (back)
    (21.40, END,   "F", 7.7, 1.06), # send you the link (front)
]

# PiP insets: (start, end, clip, src_start)
pips = [
    (9.70, 17.25, "D", 0.3),   # product close-up while she talks about it
    (17.25, END, "C", 2.6),    # the "before" next to the after
]

FONT_SERIF = f"{S}/fonts/Instru.ttf"
FONT_HAND = f"{S}/fonts/Shante.ttf"
FONT_SANS = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"
FONT_EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"


def shadowed(img, draw_fn, blur=4, alpha=230):
    """Draw text with a soft drop shadow like the reference."""
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(sh), (0, 0, 0, alpha), 2)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    img.alpha_composite(sh)
    draw_fn(ImageDraw.Draw(img), (255, 255, 255, 255), 0)


def text_png(path, items):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for fn in items:
        fn(img)
    img.save(path)


def centered(text, font, cy, spacing=6):
    def f(img):
        def d(dr, fill, off):
            dr.multiline_text((W / 2 + off, cy + off), text, font=font, fill=fill,
                              anchor="mm", align="center", spacing=spacing)
        shadowed(img, d)
    return f


def snap_bar(text, emoji, cy):
    def f(img):
        font = ImageFont.truetype(FONT_SANS, 25)
        ef = ImageFont.truetype(FONT_EMOJI, 109)
        e = Image.new("RGBA", (140, 140), (0, 0, 0, 0))
        ImageDraw.Draw(e).text((0, 0), emoji, font=ef, embedded_color=True)
        e = e.crop(e.getbbox()).resize((28, 28), Image.LANCZOS)
        dr = ImageDraw.Draw(img)
        bar_h = 46
        dr.rectangle([0, cy - bar_h / 2, W, cy + bar_h / 2], fill=(0, 0, 0, 120))
        tw = dr.textlength(text + " ", font=font)
        x0 = (W - tw - 28) / 2
        dr.text((x0, cy), text + " ", font=font, fill="white", anchor="lm")
        img.alpha_composite(e, (int(x0 + tw), int(cy - 14)))
    return f


ov = []  # (png, start, end)
os.makedirs(f"{S}/ov", exist_ok=True)

# 1) Snapchat-style hook bar (persists through the first cuts, like ref)
text_png(f"{S}/ov/hook.png", [snap_bar("she was hiding it in every pic", "\U0001F480", 330)])
ov.append((f"{S}/ov/hook.png", 0.0, 3.8))

# 2) handwritten product label (like "glass hair brush")
hand = ImageFont.truetype(FONT_HAND, 46)
try:
    hand.set_variation_by_axes([0, 0, 0, 700])
except Exception:
    pass
text_png(f"{S}/ov/label.png", [centered("waist trainer", hand, 600)])
ov.append((f"{S}/ov/label.png", 9.70, 14.60))

# 3) CTA in serif (like 'Dm us "Glass" to join the access list')
cta_font = ImageFont.truetype(FONT_SERIF, 50)
text_png(f"{S}/ov/cta.png", [centered('Comment "SNATCHED"\nfor the link', cta_font, 560, spacing=2)])
ov.append((f"{S}/ov/cta.png", 20.15, END))

# 4) word-by-word serif captions synced to the VO
words = json.load(open(f"{S}/vo/words.json"))["take2"]
wf = ImageFont.truetype(FONT_SERIF, 40)
for i, (w, a, b) in enumerate(words):
    w = re.sub(r"[^\w']", "", w)
    if w.lower() == "diet":
        w = "diets"
    nxt = words[i + 1][1] if i + 1 < len(words) else END
    end = min(nxt, b + 0.6) if nxt - b > 0.6 else nxt
    p = f"{S}/ov/w{i:03d}.png"
    text_png(p, [centered(w, wf, 860)])
    ov.append((p, a, end))

# ---------- ffmpeg graph ----------
args = ["ffmpeg", "-y", "-v", "error"]
fc = []
n = 0
seg_labels = []
for (t0, t1, c, ss, z) in cuts:
    d = t1 - t0
    args += ["-ss", f"{ss}", "-t", f"{d + 0.1}", "-i", clip[c]]
    zw, zh = int(W * z) // 2 * 2, int(H * z) // 2 * 2
    fc.append(f"[{n}:v]fps={FPS},scale={zw}:{zh}:force_original_aspect_ratio=increase,"
              f"crop={W}:{H},setsar=1,trim=duration={d:.3f},setpts=PTS-STARTPTS[s{n}]")
    seg_labels.append(f"[s{n}]")
    n += 1
fc.append("".join(seg_labels) + f"concat=n={len(cuts)}:v=1:a=0[base]")
cur = "base"

PW, PH, PX, PY = 170, 250, W - 170 - 28, 70
for k, (t0, t1, c, ss) in enumerate(pips):
    d = t1 - t0
    args += ["-ss", f"{ss}", "-stream_loop", "-1", "-i", clip[c]]
    fc.append(f"[{n}:v]fps={FPS},scale={PW}:{PH}:force_original_aspect_ratio=increase,crop={PW}:{PH},"
              f"trim=duration={d:.3f},setpts=PTS-STARTPTS+{t0}/TB[p{k}]")
    fc.append(f"[{cur}][p{k}]overlay={PX}:{PY}:eof_action=pass:enable='between(t,{t0},{t1})'[v_p{k}]")
    cur = f"v_p{k}"
    n += 1

for k, (p, t0, t1) in enumerate(ov):
    args += ["-loop", "1", "-t", f"{END}", "-i", p]
    fc.append(f"[{cur}][{n}:v]overlay=0:0:enable='between(t,{t0:.3f},{t1:.3f})'[o{k}]")
    cur = f"o{k}"
    n += 1

args += ["-i", VO]
fc.append(f"[{n}:a]apad,atrim=0:{END},loudnorm=I=-14:TP=-1.5:LRA=11[a]")
graph = ";".join(fc)
open(f"{S}/graph.txt", "w").write(graph)
args += ["-filter_complex_script", f"{S}/graph.txt", "-map", f"[{cur}]", "-map", "[a]",
         "-t", f"{END}", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", OUT]
subprocess.run(args, check=True)
print("wrote", OUT)
