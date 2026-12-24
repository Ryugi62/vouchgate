import pathlib, subprocess, sys
R = pathlib.Path(__file__).resolve().parents[1]

def test_console_builds_offline_page_with_all_five_rows():
    p = subprocess.run([sys.executable, "-I", str(R/"console/build_console.py")], capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    html = (R/"console/index.html").read_text()
    for key in ("Condition 1", "Condition 2", "Condition 3", "Condition 4", "Condition 5", "3.77%", "71.4%", "8 refusal receipts"):
        assert key in html, key
    assert "http" not in html.split("<body>")[1]   # 외부 요청·키·로그인 0 — 파일 하나로 열림
