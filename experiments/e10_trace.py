"""e10(12/17): per-action trace for stream A (E7) — each action is either run autonomously (agent level >= need)
or handed to a human (level < need, e.g. after a revoked verifier's promotions were rolled back)."""
import io, contextlib, json, pathlib, runpy, sys
H = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent))
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path(str(H/"e7_approvals.py"))
from domain.ledger import approvals
r = approvals(g["A"], promote_after=3, verifier_budget=0.10, min_audits=5, demote_after=3)
with open(H/"out-e10-trace-A.jsonl", "w") as f:
    for s in r["steps"]:
        f.write(json.dumps({"i": s["i"], "agent": s["agent"], "level": s["level"], "need": s["need"],
                            "decision": "handed_to_human" if s["human"] else "autonomous"}) + "\n")
print(f"stream A: {len(r['steps'])} actions · handed_to_human {r['budget_human']} · autonomous {r['autonomous']} · rollbacks {r['rollbacks']}")
