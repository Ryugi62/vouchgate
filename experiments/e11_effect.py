"""e11(12/17): effect estimate. effect (USD/month) = N x r x (m/60) x c.
r is measured (stream B range over 6 ledger settings, experiments/out-e9.txt); N, m, c are assumptions with no
external source, so the low case sets N = 0 (a team that routes no actions through the ledger saves nothing)."""
import pathlib, re
H = pathlib.Path(__file__).resolve().parent
e9 = (H/"out-e9.txt").read_text()
lo, hi = [float(x.rstrip('%'))/100 for x in re.search(r"^B range over \d+ settings: ([\d.]+%) \.\. ([\d.]+%)", e9, re.M).groups()]
base_r = float(re.search(r"^B promote_after=5 min_audits=10: reduction ([\d.]+)%", e9, re.M).group(1))/100
cases = {"low": dict(N=0, r=lo, m=1, c=30), "base": dict(N=1000, r=base_r, m=2, c=50), "high": dict(N=5000, r=hi, m=5, c=80)}
for name, v in cases.items():
    eff = v["N"] * v["r"] * v["m"] / 60 * v["c"]
    print(f"{name}: N={v['N']} actions/month x r={v['r']*100:.1f}% x m={v['m']} min x c={v['c']} USD/h = {eff:.0f} USD/month")
