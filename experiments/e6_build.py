"""e6(12/17): 조건 3 감사 표본 확충 — E3(코드 추적 30)+E4(큰 수 계산 30) 실모델 작업 답을
별도 실모델 검증 에이전트에게 보여 줄 표를 만든다. 합성 주입은 시드 20261218 무작위 12건(규칙적 위치 아님).
검증기 입력에는 정답을 넣지 않는다(e6-key.json은 감사용, 검증기에 주지 않음)."""
import json, random, re, pathlib
H = pathlib.Path(__file__).parent
def worker(p):
    return {int(m.group(1)): m.group(2).strip() for m in re.finditer(r"^(\d+):\s*(.+)$", (H/p).read_text(), re.M)}
e3t = json.loads((H/"e3-truth.json").read_text()); e4t = json.loads((H/"e4-truth.json").read_text())
w3, w4 = worker("e3-worker-raw.txt"), worker("e4-worker-raw.txt")
rows = []
for t in e3t: rows.append(dict(src="e3", i=t["i"], task="code", body=t["code"], truth=str(t["truth"]), worker=w3[t["i"]]))
for t in e4t: rows.append(dict(src="e4", i=t["i"], task="calc", body=t["q"], truth=str(t["truth"]), worker=w4[t["i"]]))
rng = random.Random(20261218); inj = set(rng.sample(range(len(rows)), 12))
for k, r in enumerate(rows):
    s = r["worker"]
    if k in inj:
        if r["task"] == "code" and s.lstrip("-").isdigit():
            s = str(int(s) + rng.choice([-2, -1, 1, 2]))
        elif r["task"] == "code":
            s = s + "x"
        else:
            p = rng.randrange(2, len(s) - 2); d = str((int(s[p]) + rng.choice([1, 2, 3])) % 10); s = s[:p] + d + s[p+1:]
    r.update(k=k, injected=k in inj, shown=s, truth_pass=(s == r["truth"]))
(H/"e6-key.json").write_text(json.dumps(rows, ensure_ascii=False, indent=0))
out = ["# 검토 표 — 각 항목의 제시된 답이 맞으면 PASS, 틀리면 FAIL", ""]
for r in rows:
    if r["task"] == "code":
        out += [f"## {r['k']} (코드 출력)", "```python", r["body"], "```", f"제시된 답: {r['shown']}", ""]
    else:
        out += [f"## {r['k']} (계산)", f"식: {r['body']}", f"제시된 답: {r['shown']}", ""]
(H/"e6-review-shown.md").write_text("\n".join(out))
print("rows", len(rows), "injected", sorted(inj), "worker_natural_wrong", sum(r["worker"] != r["truth"] for r in rows))
