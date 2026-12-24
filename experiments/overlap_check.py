"""sc-0122: 빌드 창 전 코드와의 일치율 — 이 저장소 domain·agent·api·console·home·tests 코드 줄(공백·주석 제외) 중
빌드 창(12/01) 전부터 있던 작성자의 옛 파이썬 코드(환경 변수 OLD_CODE_DIR)에 같은 줄이 있는 비율. 짧은 줄(≤20자: import·return 등 흔한 줄)은 제외."""
import os, pathlib, sys
R = pathlib.Path(__file__).resolve().parents[1]
def lines(p):
    out = []
    for l in p.read_text(errors="ignore").splitlines():
        s = l.strip()
        if s and not s.startswith("#") and len(s) > 20: out.append(s)
    return out
mine = [l for d in ("domain", "agent", "api", "console", "home", "tests") for f in (R/d).glob("*.py") for l in lines(f)]
old = set()
for f in pathlib.Path(os.environ["OLD_CODE_DIR"]).rglob("*.py"):
    try: old.update(lines(f))
    except Exception: pass
hit = [l for l in mine if l in old]
rate = len(hit) / len(mine) if mine else 0
print(f"repo 코드 줄 {len(mine)} · 옛 코드 줄 집합 {len(old)} · 일치 {len(hit)} · 일치율 {rate*100:.1f}% · 판정 {'≤10% 통과' if rate <= 0.10 else '초과'}")
for l in hit[:10]: print("  일치:", l[:90])
sys.exit(0 if rate <= 0.10 else 1)
