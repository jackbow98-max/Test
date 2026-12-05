"""Waist trainer before/after edit: split-screen hook, before -> flash swap -> after, split-screen outro. Silent."""
import subprocess, sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "source2.mp4"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("before_after.mp4")
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
W, H = 1080, 1920
GRADE = "eq=contrast=1.05:saturation=1.03"

# Source is 720x1280. Split halves crop a 270x960 strip per person (scaled 2x -> 540x1920).
STRIP_W, STRIP_H, STRIP_Y = 226, 804, 190

# kind "solo": (start, end, zoom, focus_y, label, flash)
# kind "split": (start, end, before_x, after_x)  -> before shown LEFT, after RIGHT (x = person centre, fraction of width)
SEGMENTS = [
    ("split", 9.00, 10.00, 0.75, 0.27),         # HOOK: payoff first
    ("solo", 0.05, 1.35, 1.10, 0.45, "BEFORE", False),
    ("solo", 1.50, 2.04, 1.20, 0.49, "BEFORE", False),
    ("solo", 2.04, 2.62, 1.20, 0.49, "AFTER", True),   # the swap: same pose, trainer on
    ("solo", 3.70, 4.55, 1.25, 0.46, "AFTER", False),
    ("solo", 5.45, 6.20, 1.10, 0.50, "AFTER", False),
    ("solo", 6.55, 7.25, 1.10, 0.48, "AFTER", False),
    ("split", 10.25, 11.00, 0.79, 0.29),
    ("split", 11.60, 12.30, 0.75, 0.29),
    ("split", 13.75, 15.00, 0.73, 0.25),        # end on the front comparison
]


def label(text, cx):
    return (f"drawtext=fontfile={FONT}:text={text}:fontsize=68:fontcolor=black:"
            f"box=1:boxcolor=white:boxborderw=22:x={cx}-text_w/2:y=175")


parts, labels = [], []
for i, seg in enumerate(SEGMENTS):
    kind, s, e = seg[0], seg[1], seg[2]
    trim = f"trim=start={s}:end={e},setpts=PTS-STARTPTS"
    if kind == "solo":
        _, _, _, z, fy, text, flash = seg
        crop = (f"crop=w=iw/{z}:h=ih/{z}:x=(iw-iw/{z})/2:"
                f"y=max(0\\,min(ih-ih/{z}\\,ih*{fy}-ih/{z}/2))")
        chain = f"[0:v]{trim},{crop},scale={W}:{H}:flags=lanczos,setsar=1,{GRADE},unsharp=5:5:0.5"
        if flash:
            chain += ",fade=t=in:st=0:d=0.17:color=white"
        chain += f",{label(text, W // 2)}[v{i}]"
        parts.append(chain)
    else:
        _, _, _, bx, ax = seg
        for side, x in (("b", bx), ("a", ax)):
            px = int(round(x * 720 - STRIP_W / 2))
            parts.append(f"[0:v]{trim},crop={STRIP_W}:{STRIP_H}:{px}:{STRIP_Y},"
                         f"scale={W // 2}:{H}:flags=lanczos,setsar=1[{side}{i}]")
        parts.append(
            f"[b{i}][a{i}]hstack=2,{GRADE},unsharp=5:5:0.5,"
            f"drawbox=x={W // 2 - 3}:y=0:w=6:h={H}:color=white:t=fill,"
            f"{label('BEFORE', W // 4)},{label('AFTER', 3 * W // 4)}[v{i}]")
    labels.append(f"[v{i}]")

fc = ";".join(parts) + f";{''.join(labels)}concat=n={len(SEGMENTS)}:v=1:a=0,fps=30,format=yuv420p[v]"
cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(SRC),
       "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
       "-filter_complex", fc, "-map", "[v]", "-map", "1:a", "-shortest",
       "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-profile:v", "high",
       "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(OUT)]
subprocess.run(cmd, check=True)
print("total:", round(sum(sg[2] - sg[1] for sg in SEGMENTS), 2), "s")
