"""e9(12/17): sensitivity of E7 to ledger knobs. The knob values in E7 (stream A: promote_after=3,
min_audits=5; stream B: promote_after=5, min_audits=10) were chosen during exploration, not pre-registered.
This re-runs both streams over a fixed grid so the headline is not tied to one hand-picked setting."""
import pathlib, runpy, sys, io, contextlib
H = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent))
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path(str(H/"e7_approvals.py"))
from domain.ledger import approvals
A, B = g["A"], g["B"]
grid = [(p, m) for p in (3, 5, 8) for m in (5, 10)]
for name, evs in (("A", A), ("B", B)):
    vals = []
    for p, m in grid:
        r = approvals(evs, promote_after=p, verifier_budget=0.10, min_audits=m, demote_after=3)
        vals.append(r["reduction"] * 100)
        print(f"{name} promote_after={p} min_audits={m}: reduction {r['reduction']*100:.1f}% · over-limit autonomous {r['over_limit_exec']} · rollbacks {r['rollbacks']}")
    print(f"{name} range over {len(grid)} settings: {min(vals):.1f}% .. {max(vals):.1f}%")
