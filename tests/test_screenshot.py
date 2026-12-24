from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_readme_shows_console_screenshot_in_first_screen():
    readme = (ROOT / "README.md").read_text(encoding="utf-8").splitlines()
    img = ROOT / "docs" / "console.jpg"
    assert img.exists() and img.read_bytes()[:2] == b"\xff\xd8"
    hits = [i for i, l in enumerate(readme) if "docs/console.jpg" in l and l.startswith("![")]
    assert hits and hits[0] < 40
