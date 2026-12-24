"""J2 bar (selective data masking, tenant isolation, zero-retention prompt flows): each word is one key in
guardrails.json and one test here. Behaviour, not just presence of the key."""
import json, pathlib, hashlib
from domain.guardrails import apply, replay_tenant
R = pathlib.Path(__file__).resolve().parents[1]
CFG = json.loads((R/"guardrails.json").read_text())
REC = {"agent": "w1", "level": 0, "amount": 60000, "limit": 0, "reason": "over_limit"}


def test_selective_data_masking_hides_only_listed_fields():
    assert set(CFG["mask_fields"]) == {"amount"}
    out = apply(REC, "pay vendor 60000", CFG)["receipt"]
    assert out["amount"] == "***"
    assert {k: v for k, v in out.items() if k != "amount"} == {k: v for k, v in REC.items() if k != "amount"}
    assert REC["amount"] == 60000          # original not mutated


def test_tenant_isolation_one_tenant_cannot_change_another():
    assert CFG["tenant_key"] == "tenant"
    ev = []
    for t in ("A", "B"):                    # both tenants: 5 PASSes -> promotion approved by the same verifier name "v"
        ev += [{"i": len(ev), "tenant": t, "agent": "w", "verifier": "v", "verdict_pass": True, "truth_pass": True} for _ in range(5)]
    ev += [{"i": len(ev), "tenant": "A", "agent": "w", "verifier": "v", "verdict_pass": True, "truth_pass": False, "audited": True}
           for _ in range(10)]              # only tenant A's verifier is caught over budget
    a, b = replay_tenant(ev, "A", CFG), replay_tenant(ev, "B", CFG)
    assert a["rollbacks"] >= 1 and "v" in a["verifier_revoked"]
    assert b["rollbacks"] == 0 and b["verifier_revoked"] == set() and b["levels"] == {"w": 1}
    unscoped = replay_tenant(ev, None, CFG)  # the bug isolation prevents: shared name leaks across tenants
    assert unscoped["levels"].get("w", 0) < 2


def test_zero_retention_keeps_hash_not_prompt():
    assert CFG["zero_retention"] is True
    out = apply(REC, "pay vendor 60000", CFG)
    assert "prompt" not in out and out["prompt_sha256"] == hashlib.sha256(b"pay vendor 60000").hexdigest()
    off = apply(REC, "pay vendor 60000", dict(CFG, zero_retention=False))
    assert off["prompt"] == "pay vendor 60000"
