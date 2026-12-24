"""Records one real run on the public page, start to finish, into docs/live-run.mp4 + docs/live-run.json.
Every frame Chromium painted is kept at its real time: nothing is cut or sped up. Needs Playwright and FFmpeg.
python3 docs/record_live_run.py            records a new run
python3 docs/record_live_run.py <folder>   encodes frames that were already recorded there"""
import base64, datetime, json, pathlib, subprocess, sys, tempfile, time
D = pathlib.Path(__file__).resolve().parent
URL = "https://vouchgate.vercel.app/"
MARKS = r"""addEventListener('DOMContentLoaded', () => { window.__m = []; const seen = {};
  const mark = k => { if (!seen[k]) { seen[k] = 1; __m.push([k, Date.now() / 1000]); } }, $ = s => document.querySelector(s);
  new MutationObserver(() => { const s = $('#st').textContent, m = s.match(/ticket (\d)/), t = $('#list').textContent, last = $('#t5');
    if (m) mark('ticket' + m[1]);
    if (t.includes('Limit raised')) mark('promote'); if (t.includes('put in by us')) mark('injected');
    if (t.includes('Wrong amount')) mark('audit'); if (t.includes('limit back to')) mark('rollback');
    if (last && last.textContent.includes('Blocked')) mark('refused');
    if ($('.note.wait')) mark('wait'); if ($('.note.rec')) mark('cut'); if (s.startsWith('Finished')) mark('done');
  }).observe(document.body, {subtree: true, childList: true, characterData: true}); })"""


def record(out):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        c = b.new_context(viewport={"width": 1280, "height": 640}, device_scale_factor=1.5, color_scheme="dark")
        page = c.new_page(); page.add_init_script(MARKS); page.goto(URL); page.wait_for_timeout(800)
        cdp = c.new_cdp_session(page); frames = []

        def keep(e):
            cdp.send("Page.screencastFrameAck", {"sessionId": e["sessionId"]})
            f = out / f"{len(frames):05d}.jpg"; f.write_bytes(base64.b64decode(e["data"])); frames.append((f.name, e["metadata"]["timestamp"]))
        cdp.on("Page.screencastFrame", keep)
        cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 95, "maxWidth": 1920, "maxHeight": 960})
        page.wait_for_timeout(4000); click = time.time(); page.click(".pick.main")
        page.wait_for_selector(".sum", timeout=290000); page.wait_for_timeout(5000); end = time.time()
        cdp.send("Page.stopScreencast")
        (out / "meta.json").write_text(json.dumps({"frames": frames, "click": click, "end": end, "marks": page.evaluate("__m")}))
        b.close()


def encode(src):
    m = json.loads((src / "meta.json").read_text()); fr = m["frames"]; t0 = fr[0][1]; rows = []
    for (name, t), nxt in zip(fr, [f[1] for f in fr[1:]] + [m["end"]]):
        rows += [f"file '{src / name}'", f"duration {max(nxt - t, 0.001):.6f}"]
    (src / "list.txt").write_text("\n".join(rows + [f"file '{src / fr[-1][0]}'"]) + "\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(src / "list.txt"), "-an",
                    "-vf", "fps=30,scale=1920:960:flags=lanczos,format=yuv420p", "-c:v", "libx264", "-crf", "16", "-bitexact",
                    "-fflags", "+bitexact", "-flags", "+bitexact", "-map_metadata", "-1", str(D / "live-run.mp4")], check=True)
    info = {"recorded": datetime.date.fromtimestamp(m["click"]).isoformat(), "address": URL, "fault": True, "edited": False,
            "marks_s": {"click": round(m["click"] - t0, 2), **{k: round(t - t0, 2) for k, t in m["marks"]}}, "duration_s": round(m["end"] - t0, 2)}
    (D / "live-run.json").write_text(json.dumps(info, indent=1) + "\n"); print(info)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        encode(pathlib.Path(sys.argv[1]))
    else:
        with tempfile.TemporaryDirectory() as td:
            record(pathlib.Path(td)); encode(pathlib.Path(td))
