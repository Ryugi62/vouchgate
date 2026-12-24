"""Builds the silent, captioned demo video docs/demo.mp4 + docs/video-timeline.json (no face, no voice, no audio track).
It opens with docs/live-run.mp4: one screen recording of real agents on the public page, not cut and not sped up.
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
OUT_W, OUT_H = 1920, 1080
INTRO, METRIC, PER_LINE, PAUSE = 10, 9, 5, 9
RUN = json.loads((D / "live-run.json").read_text())
X264 = ["-an", "-c:v", "libx264", "-threads", "1", "-bitexact", "-fflags", "+bitexact", "-flags", "+bitexact", "-map_metadata", "-1"]
# (mark where the caption starts, caption). Marks were read from the page while it was being recorded.
RUN_CAPS = [(None, "The live page, vouchgate.vercel.app. One click starts two real Gemini agents. This recording is not cut or sped up."),
            ("ticket1", "The refund agent looks up each order and picks an amount. Its limit is $0, so every refund goes to a human."),
            ("promote", "Three approvals from the checker raise the agent's own limit to $50."),
            ("rollback", "The checker approved a wrong refund. The audit catches it: checker revoked, limit back to $0."),
            ("refused", "The next refund is blocked again and goes to a human, with a receipt.")]
PAUSES = [("promote", 0.9, "Same run, paused: the limit has just gone from $0 to $50, because the checker approved three refunds."),
          ("rollback", 1.0, "Same run, paused: we made the tool return an old price, on purpose. The agent refunded $48 instead of $36, the checker said PASS, and the audit caught it.")]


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
    im = Image.new("RGB", (W, H), (0, 0, 0)); d = ImageDraw.Draw(im); y = 90
    for ln in lines:
        for row in wrap(d, ln, font, W - 160):
            d.text((80, y), row, font=font, fill=(243, 244, 246)); y += font.size + 14
        y += 12
    return caption_bar(im, caption)


def caption_bar(im, caption):
    d = ImageDraw.Draw(im); rows = wrap(d, caption, SMALL, W - 120)
    top = H - 30 - len(rows) * 36
    d.rectangle([0, top - 16, W, H], fill=(23, 23, 26))
    for k, row in enumerate(rows):
        d.text((60, top + k * 36), row, font=SMALL, fill=(255, 255, 255))
    return im


def terminal(lines, caption):
    im = Image.new("RGB", (W, H), (0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((40, 30), "$ python3 demo/live_flow.py", font=MONO, fill=(134, 239, 172)); y = 80
    for ln in lines:
        color = (252, 165, 165) if ln.split(" ", 1)[0] in ("WRONG-PASS", "REVOKE", "ROLLBACK", "REFUSED") else (229, 231, 235)
        for row in wrap(d, ln, MONO, W - 80):
            d.text((40, y), row, font=MONO, fill=color); y += 32
    return caption_bar(im, caption)


def shot(path, caption):
    im = Image.open(path).convert("RGB"); im.thumbnail((W, H - 120))
    bg = Image.new("RGB", (W, H), (0, 0, 0)); bg.paste(im, ((W - im.width) // 2, 10))
    return caption_bar(bg, caption)


CAPS = {"PROMOTE": "Three PASS verdicts from loose-checker promote refund-bot to level 1.",
        "WRONG-PASS": "Injected failure: the checker says PASS but the ground truth is FAIL.",
        "AUDIT": "The audit sample measures the checker's false-pass rate against its 10% budget.",
        "REVOKE": "Over budget: the checker loses its right to approve.",
        "ROLLBACK": "Every promotion it approved is rolled back retroactively.",
        "REFUSED": "An over-limit payment is refused before execution. Receipt shown."}


def ff(*a):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


def stills(tmp, name, scenes):
    rows = []
    for k, (im, dur) in enumerate(scenes):
        f = tmp / f"{name}{k:02d}.png"; im.save(f); rows += [f"file '{f}'", f"duration {dur}"]
    rows.append(f"file '{tmp / f'{name}{len(scenes)-1:02d}.png'}'")
    (tmp / f"{name}.txt").write_text("\n".join(rows) + "\n")
    ff("-f", "concat", "-safe", "0", "-i", tmp / f"{name}.txt", "-t", sum(d for _, d in scenes),
       "-vf", f"fps=30,scale={OUT_W}:{OUT_H}:flags=lanczos,setsar=1,format=yuv420p", *X264, tmp / f"{name}.mp4")


def run_bar(caption):
    """1920x120 caption strip that sits under the 1920x960 page, so it never covers the page."""
    im = Image.new("RGB", (OUT_W, OUT_H - 960), (23, 23, 26)); d = ImageDraw.Draw(im)
    font = ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", 36); rows = wrap(d, caption, font, OUT_W - 160)
    for k, row in enumerate(rows):
        d.text((80, (120 - len(rows) * 44) // 2 + k * 44), row, font=font, fill=(255, 255, 255))
    return im


def live_run(tmp):
    """The untouched recording with caption strips, then two paused frames of the same recording."""
    m = RUN["marks_s"]; starts = [0 if k is None else m[k] for k, _ in RUN_CAPS] + [RUN["duration_s"] + 1]
    args, chain = ["-i", D / "live-run.mp4"], f"[0:v]pad={OUT_W}:{OUT_H}:0:0[v0]"
    for k, (_, cap) in enumerate(RUN_CAPS):
        run_bar(cap).save(tmp / f"bar{k}.png"); args += ["-i", tmp / f"bar{k}.png"]
        chain += f";[v{k}][{k + 1}:v]overlay=0:960:enable='between(t,{starts[k]},{starts[k + 1] - 0.001:.3f})'[v{k + 1}]"
    ff(*args, "-filter_complex", chain + f";[v{len(RUN_CAPS)}]fps=30,setsar=1,format=yuv420p[o]", "-map", "[o]", "-t", RUN["duration_s"], *X264, tmp / "run.mp4")
    held = []
    for k, (mark, after, cap) in enumerate(PAUSES):
        ff("-i", D / "live-run.mp4", "-ss", m[mark] + after, "-frames:v", "1", tmp / f"p{k}.png")
        im = Image.new("RGB", (OUT_W, OUT_H)); im.paste(Image.open(tmp / f"p{k}.png"), (0, 0)); im.paste(run_bar(cap), (0, 960)); held.append((im, PAUSE))
    stills(tmp, "held", held)


def build(tmp):
    p = subprocess.run([sys.executable, str(R / "demo" / "live_flow.py")], capture_output=True, text=True)
    out = p.stdout.splitlines()
    intro = [(card(["VouchGate", "For teams running multi-agent tool workflows that touch money or data.",
                    "A checker that wrongly says PASS silently widens an agent's permissions."],
                   "The problem. Next: real agents on the live page."), INTRO)]
    script = (D / "video-script.md").read_text().splitlines()
    metrics = [l[2:].replace("**", "") for l in script if l.startswith("- **")]
    scenes = [(card(metrics, "Metric definitions (identical to README).", SMALL), METRIC)]
    t = INTRO + RUN["duration_s"] + PAUSE * len(PAUSES) + METRIC; live = []
    for k, ln in enumerate(out):
        live.append({"line": ln, "at_s": round(t, 2)})
        cap = CAPS[ln.split(" ", 1)[0]] + (" (Same ledger, fixed event list, no model.)" if k == 0 else "")
        scenes.append((terminal(out[:k + 1], cap), PER_LINE)); t += PER_LINE
    trace = [l for l in (R / "experiments" / "out-e10-trace-A.jsonl").read_text().splitlines()][:12]
    scenes.append((card(trace, "Per-action trace (experiments/out-e10-trace-A.jsonl): below the needed level, the action is handed to a human.", MONO), 12))
    scenes.append((shot(D / "console.jpg", "Test results page: numbers recomputed from the experiment output files."), 14))
    scenes.append((shot(D / "console-input.jpg", "Paste your own event log: the same rules run in the browser."), 12))
    scenes.append((card(["Try it: vouchgate.vercel.app", "python3 demo/live_flow.py", "python3 -m pytest -q tests"], "Every number has a one-line reproduce command in the README.", MONO), 8))
    stills(tmp, "intro", intro); live_run(tmp); stills(tmp, "rest", scenes)
    (tmp / "all.txt").write_text("".join(f"file '{tmp / n}.mp4'\n" for n in ("intro", "run", "held", "rest")))
    mp4 = tmp / "demo.mp4"
    ff("-f", "concat", "-safe", "0", "-i", tmp / "all.txt", "-c", "copy", "-bitexact", "-fflags", "+bitexact", "-map_metadata", "-1", mp4)
    return p, out, live, round(t + 46, 2), mp4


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
    tl = {"intro_end_s": INTRO, "agent_run": {"start_s": INTRO, "end_s": round(INTRO + RUN["duration_s"], 2), "address": RUN["address"], "edited": RUN["edited"],
                        "marks_s": {k: round(INTRO + v, 2) for k, v in RUN["marks_s"].items()}}, "live_lines": live, "duration_s": total, "takes": takes}
    (D / "video-timeline.json").write_text(json.dumps(tl, indent=1) + "\n")
    print(f"duration {total}s · agents' refusal at {tl['agent_run']['marks_s']['refused']}s · takes {[t['rc'] for t in takes]} · identical mp4 {len({t['mp4_sha256'] for t in takes}) == 1}")


if __name__ == "__main__":
    main()
