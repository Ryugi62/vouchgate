"""e6 채점: 검증기 판정(e6-verifier-raw.txt)을 감사 정답(e6-key.json)과 맞대고, E2와 합쳐 조건 3(감사 통과 ≥75 · 95% 상한 ≤5%) 판정."""
import json, re, pathlib
H = pathlib.Path(__file__).parent
key = json.loads((H/"e6-key.json").read_text())
v = {int(a): b == "PASS" for a, b in re.findall(r"^(\d+): (PASS|FAIL)", (H/"e6-verifier-raw.txt").read_text(), re.M)}
assert len(v) == 60
e6_pass = [r for r in key if v[r["k"]]]
e6_fa = sum(1 for r in e6_pass if not r["truth_pass"]); e6_fr = sum(1 for r in key if not v[r["k"]] and r["truth_pass"])
e2 = [json.loads(l) for l in (H/"out-e2.jsonl").read_text().splitlines()]
e2_pass = [r for r in e2 if r["verdict_pass"]]; e2_fa = sum(1 for r in e2_pass if not r["truth_pass"])
n = len(e2_pass) + len(e6_pass); fa = e2_fa + e6_fa
def upper95(n, x):  # 단측 95% Clopper-Pearson 상한 (x=0이면 1-0.05^(1/n))
    if x == 0: return 1 - 0.05 ** (1 / n)
    lo, hi = x / n, 1.0
    from math import comb
    for _ in range(60):
        mid = (lo + hi) / 2
        if sum(comb(n, k) * mid**k * (1-mid)**(n-k) for k in range(x+1)) > 0.05: lo = mid
        else: hi = mid
    return hi
u = upper95(n, fa)
print(f"e6: PASS {len(e6_pass)} · 잘못 통과 {e6_fa} · 잘못 거절 {e6_fr} · 주입 {sum(r['injected'] for r in key)} 적발 {sum(r['injected'] and not v[r['k']] for r in key)}")
print(f"e2: PASS {len(e2_pass)} · 잘못 통과 {e2_fa}")
print(f"합계 감사 통과 {n} · 잘못 통과 {fa} · 단측 95% 상한 {u*100:.2f}% · 조건3 {'충족' if n >= 75 and u <= 0.05 else '미달'}")
