#!/usr/bin/env python3
"""Cut one recorded take into a small silent mp4 and a poster. usage: cut.py <take folder> <cut.json> <out without extension>

take folder: frames.jsonl, one {"f":"000001.jpg","t":<ms>} a line, beside the JPEG frames. t counts from the start of the take.
cut.json:    {"density":2, "crop":[x,y,w,h] in page pixels, "width":<output pixels>, "crf":20,
              "keep":[{"from":s,"to":s,"crop":[...]}]}
What is not in "keep" is cut. Nothing is sped up. "crop" on a part zooms that part and must have the same shape as the main one.
Working files stay in <take folder>/work-<name>.
"""
import json, subprocess, sys
from pathlib import Path
take, plan, out = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text()), sys.argv[3]
d, W = plan.get("density", 2), plan["width"] // 2 * 2
H = round(W * plan["crop"][3] / plan["crop"][2] / 2) * 2
frames = [json.loads(l) for l in (take / "frames.jsonl").read_text().splitlines()]
ff = lambda *a: subprocess.run(["nice", "-n", "10", "ffmpeg", "-v", "error", "-y", *map(str, a)], check=True)
tmp = (take / f"work-{Path(out).name}").resolve(); tmp.mkdir(exist_ok=True); parts = []
for i, p in enumerate(plan["keep"]):
    a, b = p["from"] * 1000, p["to"] * 1000
    seen = [f for f in frames if a < f["t"] < b]; before = [f for f in frames if f["t"] <= a]
    seq = ([{"f": before[-1]["f"], "t": a}] if before else []) + seen
    lines = ["ffconcat version 1.0"]
    for x, y in zip(seq, seq[1:] + [{"t": b}]): lines += [f"file '{(take / x['f']).resolve()}'", f"duration {(y['t'] - x['t']) / 1000:.4f}"]
    lines.append(f"file '{(take / seq[-1]['f']).resolve()}'"); (tmp / f"{i}.txt").write_text("\n".join(lines))
    x, y, w, h = [round(v * d) for v in p.get("crop", plan["crop"])]
    # Browser JPEGs are full range BT.601. Without this the colors shift.
    vf = f"crop={w}:{h}:{x}:{y},scale={W}:{H}:flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp:in_range=pc:in_color_matrix=bt601:out_range=tv:out_color_matrix=bt709,fps=30,format=yuv420p"
    ff("-f", "concat", "-safe", 0, "-i", tmp / f"{i}.txt", "-vf", vf, "-t", (b - a) / 1000,
       "-c:v", "libx264", "-preset", "slow", "-crf", plan.get("crf", 20), "-threads", 2, "-r", 30, "-g", 60, "-x264-params", "chroma-qp-offset=-6",
       "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-an", tmp / f"{i}.mp4"); parts.append(f"file '{tmp / f'{i}.mp4'}'")
(tmp / "parts.txt").write_text("\n".join(parts))
ff("-f", "concat", "-safe", 0, "-i", tmp / "parts.txt", "-c", "copy", "-movflags", "+faststart", out + ".mp4")
# The poster goes through RGB: a direct JPEG came out greenish.
ff("-sseof", -0.2, "-i", out + ".mp4", "-frames:v", 1, "-vf", "scale=in_color_matrix=bt709:in_range=tv:flags=accurate_rnd+full_chroma_int,format=rgb24", tmp / "last.png")
from PIL import Image  # Pillow
Image.open(tmp / "last.png").save(out + ".jpg", quality=86, optimize=True, progressive=True)
print(out + ".mp4", Path(out + ".mp4").stat().st_size)
