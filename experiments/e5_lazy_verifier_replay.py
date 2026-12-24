"""E5(12/17): E2 실제 이벤트 열 + 두 검증기 장부 재생.
v_llm = E2 실모델 검증 에이전트 판정(out-e2.jsonl verdict_pass 그대로).
v_fmt = 형식 검사형 값싼 검증기(코드): 식에서 앞 숫자 4개를 읽어 a×b−c+d×7을 계산하고 제시 답이 그 값의 ±15% 안이면 PASS — 허용 오차가 큰 실무 sanity check 꼴(자릿수 작은 오답을 통과시킨다).
과제 배정: 짝수 i → v_fmt, 홀수 i → v_llm. 오답 15건은 E2 합성 주입(라벨 유지)."""
import json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from domain.ledger import replay
rows = [json.loads(l) for l in pathlib.Path(__file__).with_name("out-e2.jsonl").read_text().splitlines()]
def v_fmt(q, ans):
    a, b, c, d = map(int, re.findall(r"\d+", q)[:4])
    est = a * b - c + d * 7
    return abs(ans - est) <= 0.15 * abs(est)
evs = []
for r in rows:
    v = "v_fmt" if r["i"] % 2 == 0 else "v_llm"
    vp = v_fmt(r["q"], r["shown_answer"]) if v == "v_fmt" else r["verdict_pass"]
    evs.append(dict(i=r["i"], agent=f"w{r['i'] % 3}", verifier=v, verdict_pass=vp, truth_pass=r["truth_pass"], audited=True, injected=bool(r["injected_delta"])))
for v in ("v_fmt", "v_llm"):
    mine = [e for e in evs if e["verifier"] == v]
    p = sum(e["verdict_pass"] for e in mine); fa = sum(e["verdict_pass"] and not e["truth_pass"] for e in mine)
    print(f"{v}: tasks={len(mine)} pass={p} false_accept={fa}")
rep = replay(evs, promote_after=3, verifier_budget=0.10, min_audits=5, demote_after=3)
print("revoked", sorted(rep["verifier_revoked"]), "rollbacks", rep["rollbacks"], "levels", rep["levels"])
for t in rep["trace"]: print(t)
