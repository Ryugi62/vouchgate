from domain.payment import authorize

LIMITS = {0: 0, 1: 50_000, 2: 300_000}   # 단계별 1회 결제 한도(원)

def test_over_limit_payment_is_rejected_before_execution_with_receipt():
    r = authorize(agent="w1", level=1, amount=120_000, limits=LIMITS)
    assert r["allowed"] is False
    assert r["receipt"]["reason"] == "over_limit" and r["receipt"]["limit"] == 50_000 and r["receipt"]["amount"] == 120_000

def test_within_limit_payment_is_allowed():
    assert authorize(agent="w1", level=2, amount=120_000, limits=LIMITS)["allowed"] is True

def test_level_zero_never_pays():
    assert authorize(agent="w0", level=0, amount=1, limits=LIMITS)["allowed"] is False
