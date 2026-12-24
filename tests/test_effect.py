"""sc-0044: effect = actions x measured reduction x minutes per approval x hourly cost, every symbol has a
source or is labelled an assumption, low case can be 0, and README quotes the computed scenarios."""
import pathlib, re, subprocess, sys
R = pathlib.Path(__file__).resolve().parents[1]; X = R/"experiments"

def test_effect_scenarios_are_recomputed_and_labelled():
    out = subprocess.run([sys.executable, str(X/"e11_effect.py")], capture_output=True, text=True, check=True).stdout
    assert out == (X/"out-e11-effect.txt").read_text()
    rows = dict(re.findall(r"^(low|base|high): .*?= (\d+(?:\.\d+)?) USD/month", out, re.M))
    assert set(rows) == {"low", "base", "high"} and float(rows["low"]) == 0.0
    assert float(rows["low"]) <= float(rows["base"]) <= float(rows["high"])
    readme = (R/"README.md").read_text()
    sec = readme.split("## Effect estimate (assumption-labelled)")[1].split("\n## ")[0]
    for v in rows.values():
        assert v in sec, v
    for sym in ("N", "m", "c"):
        assert re.search(rf"^\| `{sym}` \|.*assumption", sec, re.M), sym
    assert re.search(r"^\| `r` \|.*experiments/out-e9.txt", sec, re.M)


def test_first_screen_turns_one_number_into_usd_with_formula():
    """J1 bar (quantified cost impact): first screen has one money line = base scenario from the file, its formula, and the assumption label."""
    out = (X/"out-e11-effect.txt").read_text()
    base = re.search(r"^base: N=(\d+) .*?r=([\d.]+)% x m=(\d+) min x c=(\d+) USD/h = (\d+) USD/month", out, re.M).groups()
    first = [l for l in (R/"README.md").read_text().splitlines()[:10] if l.startswith("**Money")]
    assert first, "no Money line in first 10 lines"
    m = first[0]
    for v in (f"{int(base[4]):,} USD/month", f"{base[1]}%", f"{int(base[0]):,} actions", f"{base[2]} min", f"{base[3]} USD/h"):
        assert v in m, v
    assert "assumption" in m and "low case 0" in m
