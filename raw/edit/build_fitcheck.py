"""Choppy fit-check edit: jump cuts on poses + alternating punch-ins. Silent output."""
import subprocess, sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "source.mp4"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("fitcheck.mp4")

# (start, end, zoom, focus_y)  focus_y = vertical centre of the crop as a fraction of frame height
CUTS = [
    (0.90, 1.60, 1.00, 0.50),   # hook: tight close-up on the trainer
    (3.55, 4.10, 1.00, 0.50),   # step back, full look
    (4.40, 5.10, 1.50, 0.66),   # punch: lifting tee, trainer reveal
    (5.55, 6.10, 1.00, 0.50),
    (6.70, 7.30, 1.25, 0.46),
    (8.00, 8.55, 1.00, 0.50),
    (9.00, 9.55, 1.25, 0.47),   # punch: waist + hips
    (10.25, 10.85, 1.00, 0.50),
    (11.35, 12.05, 1.50, 0.66), # punch: lifting tee again, zip
    (12.50, 13.10, 1.00, 0.50), # tee comes down
    (13.60, 14.15, 1.25, 0.47),
    (15.00, 15.55, 1.00, 0.50),
    (16.50, 17.10, 1.25, 0.47),
    (18.00, 18.60, 1.00, 0.50),
    (19.10, 19.75, 1.20, 0.44), # hair flick, face-weighted
    (20.10, 21.00, 1.00, 0.50), # final side turn, held
]

GRADE = "eq=contrast=1.06:saturation=1.04,curves=master='0/0 0.25/0.23 0.75/0.77 1/1'"
parts, labels = [], []
for i, (s, e, z, fy) in enumerate(CUTS):
    crop = (f"crop=w=iw/{z}:h=ih/{z}:x=(iw-iw/{z})/2:"
            f"y=max(0\\,min(ih-ih/{z}\\,ih*{fy}-ih/{z}/2))")
    parts.append(
        f"[0:v]trim=start={s}:end={e},setpts=PTS-STARTPTS,{crop},"
        f"scale=1080:1920:flags=lanczos,setsar=1,{GRADE},unsharp=5:5:0.6[v{i}]"
    )
    labels.append(f"[v{i}]")
fc = ";".join(parts) + f";{''.join(labels)}concat=n={len(CUTS)}:v=1:a=0,fps=30,format=yuv420p[v]"

cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(SRC),
       "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",  # silent track for platform compatibility
       "-filter_complex", fc, "-map", "[v]", "-map", "1:a", "-shortest",
       "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-profile:v", "high",
       "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(OUT)]
subprocess.run(cmd, check=True)
print("total cut length:", round(sum(e - s for s, e, *_ in CUTS), 2), "s")
