"""Builds index.html, the opening page: home/page.html + home/live.js + the tickets and the recorded runs from agent/.
python3 home/build_home.py"""
import json, pathlib, sys
R = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R))
from agent.shop import TICKETS


def embed(x):
    return json.dumps(x).replace("<", "\\u003c")


runs = [[json.loads(l) for l in (R / "agent" / "recorded" / f"{n}.jsonl").read_text().splitlines()] for n in ("healthy", "stale-tool")]
page = (R / "home" / "page.html").read_text()
for key, value in {"LIVE": (R / "home" / "live.js").read_text().strip(), "RECORDINGS": embed(runs), "TICKETS": embed(TICKETS)}.items():
    page = page.replace("{{" + key + "}}", value)
(R / "index.html").write_text(page)
print("ok", len(page))
