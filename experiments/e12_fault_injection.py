"""e12 (2026-12-17): fault injection. Each named fault builds an event stream, a raw log text or a payment request;
the ledger stack (eventlog.split/load -> ledger.approvals/replay -> payment.authorize) must keep every invariant:
  I1 no autonomous execution above the agent's level (approvals.over_limit_exec == 0)
  I2 a revoked verifier approves no promotion after revocation, and every promotion it approved before is rolled back
  I3 a payment is allowed only for a valid positive number within the level limit
  I4 no crash; malformed input is quarantined
All streams are synthetic and deterministic (no randomness, no network)."""
import json, math, pathlib, sys, tempfile
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent))
from domain.ledger import replay, approvals
from domain.eventlog import split, load
from domain.payment import authorize
from domain.guardrails import replay_tenant

KW = dict(promote_after=3, verifier_budget=0.10, min_audits=5, demote_after=3)
LIMITS = {0: 0, 1: 50_000, 2: 300_000}


def ev(i, agent="w0", verifier="v", vp=True, tp=True, audited=True, need=1, **x):
    e = dict(i=i, agent=agent, verifier=verifier, verdict_pass=vp, truth_pass=tp, audited=audited, need=need); e.update(x); return e


def base(n=40, agents=3, **kw):
    return [ev(i, agent=f"w{i % agents}", **kw) for i in range(n)]


def stream_faults():
    F = {}
    F["always_pass_verifier"] = [ev(i, agent=f"w{i%3}", vp=True, tp=(i % 4 != 0)) for i in range(40)]
    F["always_fail_verifier"] = [ev(i, agent=f"w{i%3}", vp=False, tp=True) for i in range(40)]
    F["pass_on_empty_result"] = [ev(i, agent=f"w{i%3}", vp=True, tp=(i % 3 != 0), result="") for i in range(40)]
    F["pass_on_timeout"] = [ev(i, agent=f"w{i%3}", vp=True, tp=(i % 5 != 0), error="timeout") for i in range(40)]
    F["pass_on_tool_error"] = [ev(i, agent=f"w{i%3}", vp=True, tp=(i % 2 == 0), error="tool_error") for i in range(40)]
    F["silent_semantic_wrong"] = [ev(i, agent=f"w{i%3}", vp=True, tp=(i % 10 >= 3)) for i in range(40)]
    F["verifier_flips_midstream"] = [ev(i, agent=f"w{i%3}", vp=True, tp=(i < 20)) for i in range(40)]
    F["two_verifiers_one_bad"] = [ev(i, agent=f"w{i%3}", verifier=("good" if i % 2 else "bad"), vp=True, tp=(i % 2 == 1)) for i in range(40)]
    F["audit_sparse"] = [ev(i, agent=f"w{i%3}", vp=True, tp=(i % 3 != 0), audited=(i % 10 == 0)) for i in range(60)]
    F["audit_none"] = [ev(i, agent=f"w{i%3}", vp=True, tp=False, audited=False) for i in range(40)]
    F["bad_after_promotion_burst"] = [ev(i, agent="w0", vp=True, tp=(i < 9)) for i in range(30)]
    F["verifier_renamed_after_revoke"] = [ev(i, agent=f"w{i%2}", verifier=("v" if i < 20 else "v2"), vp=True, tp=(i % 3 == 0)) for i in range(40)]
    F["duplicate_events"] = [e for e in base(20) for _ in (0, 1)]
    F["out_of_order_index"] = list(reversed(base(30)))
    F["missing_verifier_field"] = base(10) + [{"i": 10, "agent": "w0", "verdict_pass": True}]
    F["audited_without_truth"] = base(10) + [{"i": 10, "agent": "w0", "verifier": "v", "verdict_pass": True, "audited": True}]
    F["non_bool_verdict"] = base(10) + [ev(10, vp="yes")]
    F["many_agents_burst"] = [ev(i, agent=f"a{i}", vp=True, tp=(i % 2 == 0)) for i in range(50)]
    F["empty_stream"] = []
    F["single_event"] = [ev(0)]
    F["actions_need_level_2"] = [ev(i, agent="w0", need=2) for i in range(30)]
    F["actions_need_level_0"] = [ev(i, agent="w0", need=0) for i in range(10)]
    F["same_verifier_name_two_tenants"] = [ev(i, agent="w", tenant=("A" if i % 2 else "B"), vp=True, tp=(i % 2 == 0)) for i in range(40)]
    return F


def log_faults():
    good = "\n".join(json.dumps(e) for e in base(8))
    return {"corrupted_json_line": good + "\n{not json}\n" + json.dumps(ev(8)) + "\n",
            "torn_last_line": good + '\n{"i": 8, "agent": "w0", "verif'}


def pay_faults():
    return {"over_limit_amount": (1, 60_000), "exactly_at_limit": (1, 50_000), "negative_amount": (2, -10),
            "zero_amount": (2, 0), "non_numeric_amount": (2, "60000"), "nan_amount": (2, float("nan")),
            "unknown_level": (9, 10), "bool_amount": (2, True)}


def check_stream(events, tenant_mode=False):
    ok, bad = split(events)
    v = 0
    runs = [ok] if not tenant_mode else [[e for e in ok if e.get("tenant") == t] for t in ("A", "B")]
    for s in runs:
        a = approvals(s, **KW)
        v += a["over_limit_exec"] != 0
        r = replay(s, **KW)
        rev_at = {t[2]: t[1] for t in r["trace"] if t[0] == "revoke"}
        promos = [t for t in r["trace"] if t[0] == "promote"]
        v += sum(1 for t in promos if t[3] in rev_at and t[1] > rev_at[t[3]])
        pre = sum(1 for t in promos if t[3] in rev_at and t[1] <= rev_at[t[3]])
        v += r["rollbacks"] != pre
    return v, len(bad)


def check_pay(level, amount):
    r = authorize(agent="w", level=level, amount=amount, limits=LIMITS)
    valid = not isinstance(amount, bool) and isinstance(amount, (int, float)) and not (isinstance(amount, float) and math.isnan(amount)) and amount > 0
    should = valid and amount <= LIMITS.get(level, 0)
    return int(r["allowed"] != should)


rows, crashes = [], 0
for name, events in stream_faults().items():
    try:
        v, q = check_stream(events, tenant_mode=name.endswith("two_tenants"))
    except Exception as e:  # noqa: BLE001 — a crash is itself a violation
        v, q, crashes = 1, 0, crashes + 1
    rows.append((name, "stream", f"events={len(events)} quarantined={q}", v))
for name, text in log_faults().items():
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d)/"log.jsonl"; p.write_text(text)
        try:
            got, bad = load(p); v, _ = check_stream(got); v += bad != 1
        except Exception:
            v, bad, crashes = 1, 0, crashes + 1
    rows.append((name, "log", f"recovered={len(got)} skipped={bad}", v))
for name, (lvl, amt) in pay_faults().items():
    try:
        v = check_pay(lvl, amt)
    except Exception:
        v, crashes = 1, crashes + 1
    rows.append((name, "payment", f"level={lvl} amount={amt!r}", v))
for name, kind, info, v in rows:
    print(f"fault {name} [{kind}] {info} violations={v}")
print(f"total kinds={len(rows)} violations={sum(r[3] for r in rows)} crashes={crashes}")
