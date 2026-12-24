"""sc-0003: a pricing section states who pays, how much and per what unit, labelled as proposed (no customer yet),
and the hosted price per action stays below the base-case saving per action computed from the effect file."""
import pathlib, re
R = pathlib.Path(__file__).resolve().parents[1]


def test_pricing_names_payer_amount_unit_and_stays_below_saving():
    readme = (R/"README.md").read_text()
    assert "## Pricing (proposed)" in readme
    sec = readme.split("## Pricing (proposed)")[1].split("\n## ")[0]
    assert "pays" in sec and "per action" in sec and "no paying customer yet" in sec
    price = float(re.search(r"([\d.]+) USD per action", sec).group(1))
    free = int(re.search(r"first ([\d,]+) actions/month free", sec).group(1).replace(",", ""))
    out = (R/"experiments/out-e11-effect.txt").read_text()
    n, usd = re.search(r"^base: N=(\d+) .*= (\d+) USD/month", out, re.M).groups()
    saving = int(usd) / int(n)
    assert 0 < price < saving / 10, (price, saving)
    assert f"{saving:.2f} USD" in sec and free > 0


def test_roi_counts_only_our_share_and_is_recomputed():
    """sc-0001: ROI uses only the share the ledger changes (approvals removed vs the fixed-limit baseline),
    recomputed from the effect file and the stated price, with the currency conversion rate stated."""
    sec = (R/"README.md").read_text().split("## Pricing (proposed)")[1].split("\n## ")[0]
    out = (R/"experiments/out-e11-effect.txt").read_text()
    n, usd = re.search(r"^base: N=(\d+) .*= (\d+) USD/month", out, re.M).groups()
    saving = int(usd) / int(n)
    price = float(re.search(r"([\d.]+) USD per action", sec).group(1))
    rate = int(re.search(r"([\d,]+) KRW/USD", sec).group(1).replace(",", ""))
    roi_line = next(l for l in sec.splitlines() if l.startswith("**ROI (our share only)"))
    assert f"net {saving - price:.2f} USD" in roi_line
    assert f"ROI {(saving - price) / price:.1f}x" in roi_line
    assert f"{round(saving * rate):,} KRW" in roi_line and "fixed-limit baseline" in roi_line
