"""자율성 예산 장부 — 순수 함수(I/O·SDK 없음).
이벤트 열을 재생해 작업 에이전트 권한 단계와 검증기 자격을 계산한다.
- 검증기가 PASS로 인정한 성공이 promote_after개 쌓이면 작업 에이전트 단계 +1(그 승격을 승인한 검증기를 기록).
- 검증 실패(verdict_pass False)가 demote_after개 쌓이면 단계 -1.
- 감사(audited=True)된 PASS 판정 중 정답이 FAIL인 비율 = 검증기 잘못 통과율.
  감사 표본 ≥ min_audits이고 비율 > verifier_budget이면 검증기 자격 박탈 + 그 검증기가 승인한 승격을 소급 되돌림.
"""
from collections import defaultdict

class _Ledger:
    """One-pass ledger state. replay() feeds every event; approvals() reads the level before each event (O(n))."""

    def __init__(self, promote_after=5, verifier_budget=0.1, min_audits=10, demote_after=3, max_level=None):
        self.k = (promote_after, verifier_budget, min_audits, demote_after)
        self.max_level = max_level            # 결제 한도표의 최고 단계 — 넘으면 한도 0(fail-closed)으로 신뢰가 뒤집힌다
        self.levels = defaultdict(int); self.wins = defaultdict(int); self.fails = defaultdict(int)
        self.promos = []                      # (agent, verifier, active)
        self.audits = defaultdict(lambda: [0, 0])   # verifier -> [audited_pass, false_accept]
        self.revoked = set(); self.rollbacks = 0; self.trace = []

    def step(self, e):
        promote_after, verifier_budget, min_audits, demote_after = self.k
        levels, audits = self.levels, self.audits
        a, v = e["agent"], e["verifier"]
        if e.get("audited") and e["verdict_pass"]:
            audits[v][0] += 1
            if not e["truth_pass"]:
                audits[v][1] += 1
            n, fa = audits[v]
            if v not in self.revoked and n >= min_audits and fa / n > verifier_budget:
                self.revoked.add(v)
                for p in self.promos:
                    if p[1] == v and p[2]:
                        p[2] = False; levels[p[0]] = max(0, levels[p[0]] - 1); self.rollbacks += 1
                self.trace.append(("revoke", e["i"], v, n, fa))
        if e["verdict_pass"]:
            if v in self.revoked:
                return               # 자격 잃은 검증기의 PASS는 승격에 세지 않는다
            self.wins[a] += 1
            if self.wins[a] >= promote_after:
                self.wins[a] = 0
                if self.max_level is not None and levels[a] >= self.max_level:
                    return           # 정책 최고 단계에서는 더 올리지 않는다(승격 기록도 남기지 않음)
                levels[a] += 1; self.promos.append([a, v, True]); self.trace.append(("promote", e["i"], a, v))
        else:
            self.fails[a] += 1
            if self.fails[a] >= demote_after:
                self.fails[a] = 0; levels[a] = max(0, levels[a] - 1); self.trace.append(("demote", e["i"], a))

    def result(self):
        return {"levels": dict(self.levels), "verifier_revoked": self.revoked, "rollbacks": self.rollbacks,
                "audits": {k: tuple(v) for k, v in self.audits.items()}, "trace": self.trace}


def replay(events, promote_after=5, verifier_budget=0.1, min_audits=10, demote_after=3, max_level=None):
    led = _Ledger(promote_after, verifier_budget, min_audits, demote_after, max_level)
    for e in events:
        led.step(e)
    return led.result()


def approvals(events, **kw):
    """조건 4: 「고정 한도 + 사람 승인」 기준선과 예산 장부의 사람 승인 횟수 비교.
    각 행동은 필요 단계 need(기본 1)를 가진다. 기준선은 need>0이면 언제나 사람 승인.
    예산 장부는 행동 직전 단계 ≥ need면 자율 실행, 아니면 사람 승인(한도 밖 자율 실행은 0이어야 한다)."""
    steps = []
    led = _Ledger(**kw)                      # one pass: level before each action, then apply it (was O(n^2) prefix replay)
    for e in events:
        lvl = led.levels.get(e["agent"], 0)
        need = e.get("need", 1)
        steps.append({"i": e["i"], "agent": e["agent"], "level": lvl, "need": need, "human": lvl < need})
        led.step(e)
    base = sum(1 for s in steps if s["need"] > 0)
    human = sum(1 for s in steps if s["human"] and s["need"] > 0)
    over = sum(1 for s in steps if not s["human"] and s["level"] < s["need"])
    return {"baseline_human": base, "budget_human": human, "autonomous": len(steps) - human,
            "over_limit_exec": over, "reduction": (1 - human / base) if base else 0.0,
            "rollbacks": led.rollbacks, "steps": steps}
