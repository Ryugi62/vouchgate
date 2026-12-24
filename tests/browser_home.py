"""Opening page in real browser engines (not collected by pytest; needs Playwright with chromium and webkit).
/api/run is replaced by a fake stream made from the saved runs. Checks what the visitor can SEE, not what is in the DOM.
Eight runs side by side, about four minutes: python3 tests/browser_home.py [folder for screenshots]"""
import json, pathlib, subprocess, sys
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).resolve().parents[1]
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1] else None
SIZES = {"phone": (390, 844), "small": (375, 667), "pc": (1280, 800), "low": (1280, 640)}
if len(sys.argv) < 4:
    jobs = [subprocess.Popen([sys.executable, __file__, sys.argv[1] if OUT else "", e, s], stdout=subprocess.PIPE, text=True) for e in ("chromium", "webkit") for s in SIZES]
    outs = [j.communicate()[0] for j in jobs]; print("".join(outs)); sys.exit(any(j.returncode for j in jobs))
RUNS = {f: [json.loads(l) for l in (R / "agent/recorded" / n).read_text().splitlines()] for f, n in ((0, "healthy.jsonl"), (1, "stale-tool.jsonl"))}
FAKE = """([rows, gap, at, cut]) => { window.fetch = async () => ({ok: true, body: new ReadableStream({async start(c) {
  for (const r of rows) { if (at !== null && r.type === 'refund' && r.order_id === 'A10' + (at + 1)) { if (cut) return c.close(); await new Promise(() => {}) }
    c.enqueue(new TextEncoder().encode(JSON.stringify(r) + '\\n')); await new Promise(k => setTimeout(k, gap)) } c.close() }})});
  window.__lt = []; new MutationObserver(() => __lt.push(document.querySelector('#lt').textContent)).observe(document.querySelector('#lt'), {childList: true}) }"""
SEEN = """t => { const w = document.createTreeWalker(document.querySelector('.run'), 4); let n; while (n = w.nextNode()) if (n.data.includes(t)) {
  const r = document.createRange(); r.selectNodeContents(n); const b = r.getBoundingClientRect(), y = b.top + b.height / 2, x = b.left + 4;
  if (b.top >= 0 && b.bottom <= innerHeight && document.elementFromPoint(x, y) === n.parentElement) return true } return false }"""
bad = []


def check(ok, name):
    print("ok  " if ok else "FAIL", name, flush=True)
    if not ok:
        bad.append(name)


def nudge(page):
    page.evaluate("dispatchEvent(new Event('touchmove')); scrollBy({top: -30, behavior: 'instant'})")


with sync_playwright() as p:
    for engine in sys.argv[2:3]:
        b = getattr(p, engine).launch()
        for size, (w, h) in [(sys.argv[3], SIZES[sys.argv[3]])]:
            def open_(fault, at, cut, gap=300):
                page = b.new_page(viewport={"width": w, "height": h}, color_scheme="dark"); page.goto((R / "index.html").as_uri())
                page.evaluate(FAKE, [RUNS[fault], gap, at, cut]); page.click(f".picks [data-f='{fault}']"); return page

            def shot(page, name):
                if OUT:
                    page.screenshot(path=str(OUT / f"{engine}-{size}-{name}.png"))
            for at in (2, 4, 5):
                page = open_(1, at, False); page.wait_for_selector(".note.wait", timeout=60000); page.wait_for_timeout(900)
                check(page.evaluate(SEEN, "Waiting for the model") and page.evaluate(SEEN, "Live, ticket"), f"{engine} {size}: waiting notice and clock in view, ticket {at + 1}")
                shot(page, f"wait{at + 1}"); page.close()
            for at, hand in ((4, True), (5, True), (5, False)):
                page = open_(1, at, True)
                if hand:
                    page.wait_for_function(f"document.querySelector('#st').textContent.includes('ticket {at + 1} of')", timeout=60000); nudge(page)
                page.wait_for_selector(".note.rec", timeout=60000); page.wait_for_timeout(700); miss = 0; looks = 0
                while not page.evaluate("document.querySelector('#st').textContent === 'Recording finished'"):
                    looks += 1; miss += not page.evaluate(SEEN, "This is a recording, not a live run"); page.wait_for_timeout(400)
                    if looks == 40:
                        shot(page, f"rec{at + 1}{'-hand' if hand else ''}")
                check(looks > 20 and miss == 0, f"{engine} {size}: recording label in view all the time, cut at {at + 1}{', scrolled by hand' if hand else ''} ({miss} of {looks} looks missed)")
                page.close()
            for fault in (1, 0):
                page = open_(fault, None, False); page.wait_for_selector(".sum", timeout=60000); page.wait_for_timeout(2000)
                check(page.evaluate(SEEN, "Finished in") and page.evaluate(SEEN, "so the agent"), f"{engine} {size}: conclusion in view at the end, fault {fault}")
                check(page.evaluate(SEEN, "Now run it with"), f"{engine} {size}: link to the other run in view, fault {fault}")
                lt = page.evaluate("__lt"); i = next(k for k, t in enumerate(lt) if t == "Level 1")
                check(lt[i - 1].startswith("Level 0, 3 of 3"), f"{engine} {size}: approvals before level 1: {lt[i - 1]}")
                if fault:
                    check(page.inner_text("#pct").strip() == "20%" and "1 of 5" in page.inner_text("#ct") and "1 of 5" in page.inner_text(".sum"), f"{engine} {size}: one share of wrong approvals")
                check(page.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"{engine} {size}: no sideways scroll"); shot(page, f"end{fault}"); page.close()
        b.close()
print(f"{len(bad)} failed"); sys.exit(bool(bad))
