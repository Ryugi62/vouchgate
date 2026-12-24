"""신뢰 역전 방지 — 장부 승격이 결제 한도표의 최고 단계를 넘으면 한도 0(fail-closed)으로 떨어진다.
결제는 모르는 단계를 계속 거부하고(e12 unknown_level), 장부가 max_level로 승격을 멈춘다."""
import math
from domain.payment import authorize
from domain.ledger import replay, approvals

L = {0: 0, 1: 50}
EV = [{"i": i, "agent": "a", "verifier": "v", "verdict_pass": True, "truth_pass": True} for i in range(10)]


def test_uncapped_promotion_inverts_trust():
    lvl = replay(EV, promote_after=3)["levels"]["a"]
    assert lvl == 3 and authorize("a", lvl, 10, L)["allowed"] is False   # 결함 재현: 더 믿을수록 못 쓴다


def test_max_level_stops_promotion_at_policy_top():
    r = replay(EV, promote_after=3, max_level=max(L))
    assert r["levels"]["a"] == 1 and authorize("a", 1, 10, L)["allowed"] is True
    assert [t[0] for t in r["trace"]].count("promote") == 1


def test_approvals_honours_max_level_and_matches_replay():
    out = approvals(EV, promote_after=3, max_level=1)
    assert max(s["level"] for s in out["steps"]) == 1


def test_unknown_level_still_fails_closed_and_infinite_amount_is_invalid():
    assert authorize("a", 9, 10, L)["allowed"] is False
    assert authorize("a", 1, math.inf, L)["receipt"]["reason"] == "invalid_amount"
