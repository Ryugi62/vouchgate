"""Builds the silent, captioned demo video docs/demo.mp4 + docs/video-timeline.json (no face, no voice, no audio track).
Terminal frames are rendered from the real stdout of demo/live_flow.py, captured at build time.
The whole build runs 3 consecutive takes and records rc + hashes of each (bar: 3 uninterrupted runs).
python3 docs/build_video.py"""
import hashlib, json, pathlib, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont
R = pathlib.Path(__file__).resolve().parent.parent
D = R / "docs"
W, H = 1280, 720
MONO = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 22)
SANS = ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", 34)
SMALL = ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", 26)
INTRO, METRIC, PER_LINE = 12, 8, 8


def wrap(d, text, font, width):
    out, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) > width and cur:
            out.append(cur); cur = w
        else:
            cur = t
    return out + [cur]


def card(lines, caption, font=SANS):
    im = Image.new("RGB", (W, H), (17, 24, 39)); d = ImageDraw.Draw(im); y = 90
    for ln in lines:
        for row in wrap(d, ln, font, W - 160):
            d.text((80, y), row, font=font, fill=(243, 244, 246)); y += font.size + 14
        y += 12
    return caption_bar(im, caption)


def caption_bar(im, caption):
    d = ImageDraw.Draw(im); rows = wrap(d, caption, SMALL, W - 120)
    top = H - 30 - len(rows) * 36
    d.rectangle([0, top - 16, W, H], fill=(0, 0, 0))
    for k, row in enumerate(rows):
        d.text((60, top + k * 36), row, font=SMALL, fill=(255, 255, 255))
    return im


def terminal(lines, caption):
    im = Image.new("RGB", (W, H), (12, 12, 12)); d = ImageDraw.Draw(im)
    d.text((40, 30), "$ python3 demo/live_flow.py", font=MONO, fill=(134, 239, 172)); y = 80
    for ln in lines:
        color = (252, 165, 165) if ln.split(" ", 1)[0] in ("WRONG-PASS", "REVOKE", "ROLLBACK", "REFUSED") else (229, 231, 235)
        for row in wrap(d, ln, MONO, W - 80):
            d.text((40, y), row, font=MONO, fill=color); y += 32
    return caption_bar(im, caption)


def shot(path, caption):
    im = Image.open(path).convert("RGB"); im.thumbnail((W, H - 120))
    bg = Image.new("RGB", (W, H), (17, 24, 39)); bg.paste(im, ((W - im.width) // 2, 10))
    return caption_bar(bg, caption)


CAPS = {"PROMOTE": "Three PASS verdicts from loose-checker promote refund-bot to level 1.",
        "WRONG-PASS": "Injected failure: the checker says PASS but the ground truth is FAIL.",
        "AUDIT": "The audit sample measures the checker's false-pass rate against its 10% budget.",
        "REVOKE": "Over budget: the checker loses its right to approve.",
        "ROLLBACK": "Every promotion it approved is rolled back retroactively.",
        "REFUSED": "An over-limit payment is refused before execution. Receipt shown."}


def build(tmp):
    p = subprocess.run([sys.executable, str(R / "demo" / "live_flow.py")], capture_output=True, text=True)
    out = p.stdout.splitlines()
    scenes = [(card(["VouchGate", "For teams running multi-agent tool workflows that touch money or data.",
                     "A checker that wrongly says PASS silently widens an agent's permissions."],
                    "The problem. Silent video with captions; terminal text is the real output of the script."), INTRO)]
    script = (D / "video-script.md").read_text().splitlines()
    metrics = [l[2:].replace("**", "") for l in script if l.startswith("- **")]
    scenes.append((card(metrics, "Metric definitions (identical to README).", SMALL), METRIC))
    t = INTRO + METRIC; live = []
    for k, ln in enumerate(out):
        live.append({"line": ln, "at_s": t})
        scenes.append((terminal(out[:k + 1], CAPS[ln.split(" ", 1)[0]]), PER_LINE)); t += PER_LINE
    trace = [l for l in (R / "experiments" / "out-e10-trace-A.jsonl").read_text().splitlines()][:12]
    scenes.append((card(trace, "Per-action trace (experiments/out-e10-trace-A.jsonl): below the needed level, the action is handed to a human.", MONO), 20))
    scenes.append((shot(D / "console.jpg", "Console: numbers recomputed from the experiment output files."), 22))
    scenes.append((shot(D / "console-input.jpg", "Paste your own event log: the same rules run in the browser."), 20))
    scenes.append((card(["Reproduce:", "python3 demo/live_flow.py", "python3 -m pytest -q tests"], "Every number has a one-line reproduce command in the README.", MONO), 12))
    lst = tmp / "list.txt"; rows = []
    for k, (im, dur) in enumerate(scenes):
        f = tmp / f"s{k:02d}.png"; im.save(f); rows += [f"file '{f}'", f"duration {dur}"]
    rows.append(f"file '{tmp / f's{len(scenes)-1:02d}.png'}'")
    lst.write_text("\n".join(rows) + "\n")
    mp4 = tmp / "demo.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-an",
                    "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-threads", "1", "-bitexact",
                    "-fflags", "+bitexact", "-flags", "+bitexact", "-map_metadata", "-1", str(mp4)], check=True)
    total = sum(d for _, d in scenes)
    return p, out, live, total, mp4


def main():
    takes = []; keep = None
    for n in range(3):
        with tempfile.TemporaryDirectory() as td:
            p, out, live, total, mp4 = build(pathlib.Path(td))
            takes.append({"take": n + 1, "rc": p.returncode,
                          "stdout_sha256": hashlib.sha256(p.stdout.encode()).hexdigest(),
                          "mp4_sha256": hashlib.sha256(mp4.read_bytes()).hexdigest()})
            if n == 2:
                (D / "demo.mp4").write_bytes(mp4.read_bytes()); keep = (live, total)
    live, total = keep
    tl = {"intro_end_s": INTRO, "live_start_s": INTRO + METRIC, "live_lines": live, "duration_s": total, "takes": takes}
    (D / "video-timeline.json").write_text(json.dumps(tl, indent=1) + "\n")
    print(f"duration {total}s · refusal at {live[-1]['at_s']}s · takes {[t['rc'] for t in takes]} · identical mp4 {len({t['mp4_sha256'] for t in takes}) == 1}")


if __name__ == "__main__":
    main()
