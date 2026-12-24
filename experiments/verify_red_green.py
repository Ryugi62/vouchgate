"""변형본 검사를 한 번에 판정: 원본 시험은 통과(rc=0)·소급 되돌림을 지운 변형본은 실패(rc≠0)여야 rc=0.
의도된 빨강(변형본 실패)을 별도 명령의 마지막 종료 코드로 남기지 않기 위한 판정기."""
import re, shutil, subprocess, sys, tempfile, pathlib
R = pathlib.Path(__file__).resolve().parents[1]
def run(d):
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"], cwd=d, capture_output=True, text=True)
    return p.returncode, p.stdout.strip().splitlines()[-1]
g_rc, g_tail = run(R)
with tempfile.TemporaryDirectory() as t:
    m = pathlib.Path(t) / "mut"; shutil.copytree(R, m, ignore=shutil.ignore_patterns("__pycache__"))
    f = m / "domain/ledger.py"; s = f.read_text()
    old = "p[2] = False; levels[p[0]] = max(0, levels[p[0]] - 1); self.rollbacks += 1"
    assert old in s, "변형 대상 줄 없음"; f.write_text(s.replace(old, "pass"))
    m_rc, m_tail = run(m)
ok = g_rc == 0 and m_rc != 0
caught = re.search(r"(\d+) failed", m_tail); caught = int(caught.group(1)) if caught else 0
print(f"변형본(소급 되돌림 삭제) 적발: 깨진 시험 {caught}개 · 종료코드 {m_rc}(0이 아니어야 정상)")
print(f"원본: {g_tail} · 종료코드 {g_rc}")
print("VERDICT", "OK — 원본 통과, 변형본은 시험이 잡아냄" if ok else "NG"); sys.exit(0 if ok else 1)
