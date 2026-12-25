#!/usr/bin/env python3
"""Cut the recorded takes into the page's clips and its film. usage: build.py clips [id ...] | build.py film <shape>

Reads tour.json (tour.example.json explains each field) and takes/, and writes out/<id>.mp4 with a poster, out/film-<shape>.mp4 with a poster,
and out/check-<id>.jpg: frames across the result, to look at before it goes on a page. Run cards.mjs before the film.
"""
import json, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
tour, here, out = json.loads(Path("tour.json").read_text()), Path(__file__).parent, Path("out"); out.mkdir(exist_ok=True)
def ff(*a): subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, a)], check=True)
def seconds(p): return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], check=True, capture_output=True, text=True).stdout)
def cut(part, name, width, crf):
    plan = Path(f"{name}.json"); W, H = part.get("size", tour["phone"])
    plan.write_text(json.dumps({"density": 2, "crop": [0, 0, W, H], "width": width, "crf": crf, "keep": [{"from": k[0], "to": k[1], **({"crop": k[2]} if len(k) > 2 else {})} for k in part["keep"]]}))
    subprocess.run([sys.executable, str(here / "cut.py"), f"takes/{part['take']}", str(plan), str(name)], check=True, capture_output=True); plan.unlink()
def report(name):
    file = out / f"{name}.mp4"; long = seconds(file); ff("-i", file, "-vf", f"fps={min(4, 24 / long):.3f},scale=300:-2,tile=8x3", "-frames:v", 1, "-q:v", 4, out / f"check-{name}.jpg")
    print(f"{file} {long:.1f}s {file.stat().st_size // 1000} KB", flush=True)
def clip(name): cut(tour["clips"][name], out / name, 720, 25); report(name)
def film(kind):
    s = tour["shapes"][kind]; (W, H), (x, y, w, h) = s["frame"], s["phone"]; tmp = Path(f"film-{kind}"); tmp.mkdir(exist_ok=True); paper = tour["brand"]["paper"].replace("#", "0x")
    # The picture is one pixel larger than the hole on each side, and stays inside the frame: pad centers a picture that does not fit.
    w2, h2 = w // 2 * 2 + 2, h // 2 * 2 + 2; fit = min(h2, (H - y + 1) // 2 * 2)
    def part(i):
        cut(tour["film"][i], tmp / f"p{i}", 780, 14)
        ff("-i", tmp / f"p{i}.mp4", "-loop", 1, "-framerate", 30, "-i", f"cards/{kind}-{i}.png", "-filter_complex",
           f"[0:v]scale={w2}:{h2}:flags=lanczos,setsar=1,crop={w2}:{fit}:0:0,pad={W}:{H}:{x - 1}:{y - 1}:color={paper},format=yuv444p[v];[1:v]format=rgba,scale=out_color_matrix=bt709[c];[v][c]overlay=0:0:shortest=1:format=yuv444,format=yuv420p,fps=30",
           "-c:v", "libx264", "-preset", "slow", "-crf", 23, "-r", 30, "-g", 60, "-threads", 2, "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-an", tmp / f"s{i}.mp4")
    with ThreadPoolExecutor(3) as pool: list(pool.map(part, range(len(tour["film"]))))
    (tmp / "list.txt").write_text("\n".join(f"file 's{i}.mp4'" for i in range(len(tour["film"])))); name = f"film-{kind}"
    ff("-f", "concat", "-safe", 0, "-i", tmp / "list.txt", "-c", "copy", "-movflags", "+faststart", out / f"{name}.mp4")
    ff("-ss", tour.get("poster", 1), "-i", out / f"{name}.mp4", "-frames:v", 1, "-q:v", 4, out / f"{name}.jpg"); report(name)
if sys.argv[1:2] == ["film"]: film(sys.argv[2])
elif sys.argv[1:2] == ["clips"]:
    with ThreadPoolExecutor(3) as pool: list(pool.map(clip, sys.argv[2:] or tour["clips"]))
else: sys.exit(__doc__)
