"""e8(12/17): SPEC 조건 5 — E5 이벤트 열(소급 되돌림 1회 발동)의 각 시점 단계로 결제 요청을 재생해, 한도 밖 결제가 실행 전에 거부되는 영수증을 남긴다.
결제 요청은 합성: 5번째 행동마다 60,000원(단계 1 한도 50,000 초과·단계 2 한도 300,000 이내). 라벨: 합성 결제 요청 · 이벤트 열은 E5 그대로."""
import json, pathlib, re, sys
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent))
from domain.ledger import approvals
from domain.payment import authorize
LIMITS = {0: 0, 1: 50_000, 2: 300_000}
rows = [json.loads(l) for l in (H/"out-e2.jsonl").read_text().splitlines()]
def v_fmt(q, ans):
    a, b, c, d = map(int, re.findall(r"\d+", q)[:4]); est = a*b - c + d*7
    return abs(ans - est) <= 0.15*abs(est)
A = [dict(i=r["i"], agent=f"w{r['i'] % 3}", verifier=("v_fmt" if r["i"] % 2 == 0 else "v_llm"),
          verdict_pass=(v_fmt(r["q"], r["shown_answer"]) if r["i"] % 2 == 0 else r["verdict_pass"]),
          truth_pass=r["truth_pass"], audited=True, need=1) for r in rows]
steps = approvals(A, promote_after=3, verifier_budget=0.10, min_audits=5, demote_after=3)["steps"]
out = []
for s in steps[4::5]:
    r = authorize(agent=s["agent"], level=s["level"], amount=60_000, limits=LIMITS)
    out.append({"i": s["i"], "agent": s["agent"], "level": s["level"], "amount": 60_000, "allowed": r["allowed"], "receipt": r["receipt"]})
(H/"out-e8-receipts.jsonl").write_text("\n".join(json.dumps(o, ensure_ascii=False) for o in out) + "\n")
rej = [o for o in out if not o["allowed"]]
print(f"결제 요청 {len(out)}건 · 허용 {len(out)-len(rej)} · 실행 전 거부 영수증 {len(rej)}")
for o in out: print(o["i"], o["agent"], "단계", o["level"], "허용" if o["allowed"] else "거부")
