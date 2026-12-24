"""Local demo video (silent, English captions): docs/demo.mp4 + docs/video-timeline.json.
Bar from docs/video-script.md: intro <= 0:15, then real agents on the live page, rollback -> refusal on screen by 1:30, 2:00-4:00, no audio."""
import json, pathlib, subprocess, sys
R = pathlib.Path(__file__).resolve().parent.parent
T = json.loads((R / "docs" / "video-timeline.json").read_text())


def probe(*a):
    return subprocess.run(["ffprobe", "-v", "error", *a, str(R / "docs" / "demo.mp4")], capture_output=True, text=True).stdout.strip()


def test_bar_timecodes():
    assert T["intro_end_s"] <= 15
    shown = {s["line"].split(" ", 1)[0]: s["at_s"] for s in T["live_lines"]}
    assert shown["REVOKE"] < shown["ROLLBACK"] < shown["REFUSED"]
    a = T["agent_run"]; m = a["marks_s"]
    assert a["start_s"] == T["intro_end_s"] and a["address"].startswith("https://vouchgate.vercel.app") and a["edited"] is False
    assert a["start_s"] < m["click"] < m["promote"] < m["injected"] < m["audit"] <= m["rollback"] < m["refused"] < m["done"] < a["end_s"] <= 90
    assert 120 <= T["duration_s"] <= 240


def test_mp4_matches_timeline_and_is_silent():
    assert abs(float(probe("-show_entries", "format=duration", "-of", "csv=p=0")) - T["duration_s"]) < 1.0
    assert probe("-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0") == ""


def test_video_lines_are_the_real_run_output():
    out = subprocess.run([sys.executable, str(R / "demo" / "live_flow.py")], capture_output=True, text=True).stdout.splitlines()
    assert [s["line"] for s in T["live_lines"]] == out


def test_three_consecutive_takes_identical():
    takes = T["takes"]
    assert len(takes) == 3 and all(t["rc"] == 0 for t in takes)
    assert len({t["stdout_sha256"] for t in takes}) == 1 and len({t["mp4_sha256"] for t in takes}) == 1
