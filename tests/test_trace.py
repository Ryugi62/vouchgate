"""Winner pattern (DocSync: hand off to a human when not confident) + J2 'measurable improvements':
the per-action trace shows every hand-off to a human, its counts equal E7, and README has a before/after table."""
import json, pathlib, re
R = pathlib.Path(__file__).resolve().parents[1]; X = R/"experiments"

def test_trace_shows_handoffs_and_matches_e7_counts():
    rows = [json.loads(l) for l in (X/"out-e10-trace-A.jsonl").read_text().splitlines()]
    e7 = (X/"out-e7.txt").read_text()
    human = int(re.search(r"A\(.*?예산 장부 사람 승인 (\d+)", e7).group(1)); auto = int(re.search(r"A\(.*?자율 (\d+)", e7).group(1))
    assert sum(r["decision"] == "handed_to_human" for r in rows) == human
    assert sum(r["decision"] == "autonomous" for r in rows) == auto
    assert all(r["decision"] == "handed_to_human" for r in rows if r["level"] < r["need"])

def test_readme_before_after_table_on_same_streams():
    readme = (R/"README.md").read_text()
    sec = readme.split("## Before / after (same event streams)")[1].split("\n## ")[0]
    for v in ("105", "30", "45", "27"):
        assert f"| {v} |" in sec or f" {v} " in sec, v
