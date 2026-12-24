"""sc-0007 / sc-0152: every headline number in README, console and SPEC is recomputed from the
experiment output files, the README test count equals the collected test count, and every
Results row has a one-line reproduce command that exists on disk."""
import json, pathlib, re, subprocess, sys
R = pathlib.Path(__file__).resolve().parents[1]; X = R/"experiments"

def truth():
    e5 = (X/"out-e5.txt").read_text(); e6 = (X/"out-e6.txt").read_text(); e7 = (X/"out-e7.txt").read_text()
    rc = [json.loads(l) for l in (X/"out-e8-receipts.jsonl").read_text().splitlines()]
    n = int(re.search(r"합계 감사 통과 (\d+)", e6).group(1)); fp = int(re.search(r"합계 감사 통과 \d+ · 잘못 통과 (\d+)", e6).group(1))
    rb = re.search(r"rollbacks (\d+)", e5).group(1)
    return {"rollback": f"{rb} rollback",
            "fp": f"{fp} / {n} audited PASS", "upper": re.search(r"상한 ([\d.]+%)", e6).group(1),
            "red_b": re.search(r"B\(.*?감소율 ([\d.]+%)", e7).group(1), "red_a": re.search(r"A\(.*?감소율 ([\d.]+%)", e7).group(1),
            "pay": f"{sum(not r['allowed'] for r in rc)} refusal receipts / {len(rc)} requests"}

def collected():
    out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", str(R/"tests")],
                         capture_output=True, text=True, cwd=R).stdout
    return int(re.search(r"(\d+) tests? collected", out).group(1))

def test_readme_numbers_match_experiment_outputs():
    t = truth(); readme = (R/"README.md").read_text()
    for k, v in t.items():
        assert v in readme, (k, v)

def test_console_and_spec_numbers_match():
    t = truth(); spec = (R/"SPEC.md").read_text()
    subprocess.run([sys.executable, str(R/"console/build_console.py")], check=True, capture_output=True)
    html = (R/"console/index.html").read_text()
    for v in (t["upper"], t["red_a"], t["red_b"]):
        assert v in spec and v in html, v

def test_readme_test_count_equals_collected():
    readme = (R/"README.md").read_text(); n = collected()
    claims = re.findall(r"#\s*(\d+) tests|tests (\d+)/(\d+)", readme)
    assert claims, "README must state the test count"
    for c in claims:
        assert all(int(x) == n for x in c if x), (c, n)

def test_every_results_number_has_existing_reproduce_command():
    readme = (R/"README.md").read_text()
    sec = readme.split("## Reproduce each number")[1].split("\n## ")[0]
    rows = [l for l in sec.splitlines() if l.startswith("| ") and "`" in l]
    assert len(rows) >= 5
    for l in rows:
        cmd = re.search(r"`([^`]+)`", l).group(1)
        script = [p for p in cmd.split() if p.endswith(".py") or p == "tests"][0]
        assert (R/script).exists(), cmd

def test_knob_choice_is_marked_exploratory_with_sensitivity_ranges():
    """sc-0158: knob values were picked during exploration, so README must say so and show the e9 ranges."""
    import re as _re
    e9 = (X/"out-e9.txt").read_text(); readme = (R/"README.md").read_text()
    sec = readme.split("## Exploratory results")[1].split("\n## ")[0]
    for name in ("A", "B"):
        lo, hi = _re.search(rf"^{name} range over \d+ settings: ([\d.]+%) \.\. ([\d.]+%)", e9, _re.M).groups()
        assert lo in sec and hi in sec, (name, lo, hi)
    assert "experiments/e9_knob_sensitivity.py" in readme

def _code_lines(p):
    return [s for s in (l.strip() for l in p.read_text(errors="ignore").splitlines()) if s and not s.startswith("#") and len(s) > 20]

def test_overlap_claim_is_fresh_and_matches_readme():
    """sc-0166: the overlap figure must come from a run over the current repo, and README must quote it."""
    out = (X/"out-overlap.txt").read_text(); readme = (R/"README.md").read_text()
    n_file = int(re.search(r"repo 코드 줄 (\d+)", out).group(1))
    n_now = sum(len(_code_lines(f)) for d in ("domain", "agent", "api", "console", "home", "tests") for f in (R/d).glob("*.py"))
    assert n_file == n_now, (n_file, n_now)
    rate = re.search(r"일치율 ([\d.]+%)", out).group(1); hits = int(re.search(r"일치 (\d+) ·", out).group(1))
    assert f"line overlap with the author's older code base is {rate} ({hits} boilerplate lines" in readme

def test_small_sample_bounds_are_computed_not_typed():
    readme = (R/"README.md").read_text()
    for n in (27, 12):
        assert f"{(0.05 ** (1 / n)) * 100:.1f}%" in readme, n

def test_spec_internal_test_count_matches_collected():
    """sc-0020: internal meta (SPEC) must state the same test count as the real run."""
    spec = (R/"SPEC.md").read_text(); n = collected()
    m = re.search(r"currently (\d+) passed", spec)
    assert m and int(m.group(1)) == n, (m and m.group(1), n)
