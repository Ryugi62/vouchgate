"""Technical depth: >=30 named fault kinds are injected and every safety invariant holds; malformed input is
quarantined instead of crashing; the append-only log recovers after a torn write; the architecture has a diagram."""
import json, math, pathlib, subprocess, sys, re
from domain.payment import authorize
from domain.eventlog import append, load, split
from domain.ledger import replay
R = pathlib.Path(__file__).resolve().parents[1]; X = R/"experiments"
LIMITS = {0: 0, 1: 50_000, 2: 300_000}


def test_fault_injection_30_kinds_zero_violations_recomputed():
    out = subprocess.run([sys.executable, str(X/"e12_fault_injection.py")], capture_output=True, text=True, check=True).stdout
    assert out == (X/"out-e12-faults.txt").read_text()
    kinds = re.findall(r"^fault (\S+) .* violations=(\d+)$", out, re.M)
    assert len(kinds) >= 30 and len({k for k, _ in kinds}) == len(kinds)
    assert all(v == "0" for _, v in kinds)
    assert re.search(r"^total kinds=\d+ violations=0 crashes=0$", out, re.M)


def test_invalid_payment_amounts_are_refused_with_receipt():
    for bad in (-5, 0, "60000", float("nan"), None, True):
        r = authorize(agent="w2", level=2, amount=bad, limits=LIMITS)
        assert r["allowed"] is False and r["receipt"]["reason"] == "invalid_amount", bad
    assert authorize(agent="w2", level=9, amount=10, limits=LIMITS)["allowed"] is False


def test_log_recovers_after_torn_last_line(tmp_path):
    p = tmp_path/"ledger.jsonl"
    ev = [{"i": k, "agent": "w", "verifier": "v", "verdict_pass": True, "truth_pass": True} for k in range(6)]
    for e in ev:
        append(p, e)
    with p.open("a") as f:
        f.write('{"i": 6, "agent": "w", "verif')          # crash mid-write
    got, bad = load(p)
    assert bad == 1 and got == ev
    assert replay(got, promote_after=5) == replay(ev, promote_after=5)


def test_malformed_events_are_quarantined_not_crashing():
    ok, bad = split([{"i": 0, "agent": "w", "verifier": "v", "verdict_pass": True},
                     {"i": 1, "agent": "w", "verdict_pass": True},
                     {"i": 2, "agent": "w", "verifier": "v", "verdict_pass": "yes"},
                     {"i": 3, "agent": "w", "verifier": "v", "verdict_pass": True, "audited": True}])
    assert [e["i"] for e in ok] == [0] and len(bad) == 3


def test_architecture_has_a_diagram_naming_every_domain_module():
    arch = (R/"docs/architecture.md").read_text()
    block = arch.split("## Diagram")[1].split("\n## ")[0]
    for mod in ("ledger.py", "payment.py", "guardrails.py", "eventlog.py"):
        assert mod in block, mod
    assert "-->" in block or "->" in block
