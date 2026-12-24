from domain.ledger import approvals

def ev(i, agent, claimed=True, truth=True, need=1, verifier="v1", audited=False):
    return dict(i=i, agent=agent, verifier=verifier, verdict_pass=claimed, truth_pass=truth, audited=audited, need=need)

def test_baseline_asks_human_for_every_action_over_fixed_limit():
    evs = [ev(k, "w1") for k in range(10)]
    r = approvals(evs, promote_after=5)
    assert r["baseline_human"] == 10
    # 첫 5건은 단계 0이라 사람 승인, 승격 뒤 5건은 자율
    assert r["budget_human"] == 5 and r["autonomous"] == 5
    assert r["over_limit_exec"] == 0
    assert abs(r["reduction"] - 0.5) < 1e-9

def test_rollback_sends_actions_back_to_human():
    evs = [ev(k, "w1") for k in range(5)]                       # w1 승격 (v1 승인)
    evs += [ev(5+k, "w2", truth=False, audited=True) for k in range(3)]   # v1 잘못 통과 감사 → 박탈+소급
    evs += [ev(8+k, "w1") for k in range(4)]                    # 되돌림 뒤 w1 행동은 다시 사람 승인
    r = approvals(evs, promote_after=5, verifier_budget=0.2, min_audits=3)
    assert r["rollbacks"] == 1
    assert all(s["human"] for s in r["steps"] if s["i"] >= 8)
    assert r["over_limit_exec"] == 0
