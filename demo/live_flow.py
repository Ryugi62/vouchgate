"""Live demo flow for the video (0:15-1:30). Every line is printed from the real domain functions.
python3 demo/live_flow.py"""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from domain.ledger import replay
from domain.payment import authorize

LIMITS = {0: 0, 1: 50}                     # USD per payment by autonomy level
KW = dict(promote_after=3, verifier_budget=0.10, min_audits=5, demote_after=3, max_level=max(LIMITS))
A, V = "refund-bot", "loose-checker"
events = []


def step(verdict, truth, audited):
    e = {"i": len(events), "agent": A, "verifier": V, "verdict_pass": verdict, "truth_pass": truth, "audited": audited}
    events.append(e)
    return replay(events, **KW)


r = None
for _ in range(3):                         # three PASSes -> level 1, approved by loose-checker
    r = step(True, True, False)
print(f"PROMOTE {A} -> level {r['levels'][A]} (approved by {V})")
for k, truth in enumerate([False, True, False, True, True]):   # audit sample: 2 of 5 PASS verdicts are wrong
    r = step(True, truth, True)
    if not truth:
        print(f"WRONG-PASS event {len(events)-1}: {V} said PASS, ground truth FAIL")
n, fa = r["audits"][V]
print(f"AUDIT {V}: {fa}/{n} audited PASS were wrong = {fa/n:.0%} > budget {KW['verifier_budget']:.0%}")
assert V in r["verifier_revoked"]
print(f"REVOKE {V} loses approval rights")
n = r['rollbacks']; print(f"ROLLBACK {n} promotion{'s' if n != 1 else ''} approved by {V}: {A} level now {r['levels'][A]}")
pay = authorize(A, r["levels"][A], 120, LIMITS)
assert not pay["allowed"]
print("REFUSED " + json.dumps(pay["receipt"], sort_keys=True))
