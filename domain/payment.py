"""결제 실행 전 한도 검사 — 순수 함수. 소급 되돌림은 권한만 거두므로, 되돌릴 수 없는 결제는 여기서 실행 전에 막는다(SPEC 비목표·조건 5).
금액이 숫자가 아니거나(문자열·None·bool·NaN·무한대) 0 이하이면 invalid_amount로 거부한다(장애 주입 e12에서 발견)."""
import math


def authorize(agent, level, amount, limits):
    limit = limits.get(level, 0)
    if isinstance(amount, bool) or not isinstance(amount, (int, float)) or (isinstance(amount, float) and not math.isfinite(amount)) or amount <= 0:
        return {"allowed": False, "receipt": {"agent": agent, "level": level, "amount": amount, "limit": limit, "reason": "invalid_amount"}}
    if amount > limit:
        return {"allowed": False, "receipt": {"agent": agent, "level": level, "amount": amount, "limit": limit, "reason": "over_limit"}}
    return {"allowed": True, "receipt": None}
