"""sc-0025: the comparison baseline is anchored to measured current practice (an operation log of agent tasks),
with ratios recomputed from the stated counts and clear labels on what it is and is not."""
import pathlib, re
R = pathlib.Path(__file__).resolve().parents[1]


def test_current_practice_baseline_counts_and_ratios():
    readme = (R/"README.md").read_text()
    assert "## Current-practice baseline (measured)" in readme
    sec = readme.split("## Current-practice baseline (measured)")[1].split("\n## ")[0]
    n = lambda s: int(s.replace(",", ""))
    closed, self_closed = map(n, re.search(r"([\d,]+) closed agent tasks, ([\d,]+) were closed on the agent's own completion notice", sec).groups())
    graded, missed = map(n, re.search(r"of ([\d,]+) later graded, ([\d,]+) had not met", sec).groups())
    assert f"{self_closed / closed:.1%}" in sec and f"{missed / graded:.1%}" in sec
    for label in ("before the build window", "not the same tasks", "fixed-limit"):
        assert label in sec, label
