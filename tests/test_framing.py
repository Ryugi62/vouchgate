"""sc-0047 / sc-0063 / sc-0010: README title and first paragraph quote the host's own words, name the user and the
proof device; architecture maps every judging axis to existing files, with the 35% axis covered by >=2 files."""
import pathlib, re
R = pathlib.Path(__file__).resolve().parents[1]

def test_title_and_first_paragraph_target_host_words_user_and_receipt():
    lines = (R/"README.md").read_text().splitlines()
    title, first = lines[0], next(l for l in lines[1:] if l.strip())
    assert "tool-use reliability" in title.lower()
    for w in ("explicit guardrails", "teams running", "receipt"):
        assert w in first.lower(), w

def test_architecture_maps_every_judging_axis_to_existing_files():
    arch = (R/"docs/architecture.md").read_text()
    sec = arch.split("## Judging criteria")[1].split("\n## ")[0]
    rows = {m.group(1): m.group(2) for m in re.finditer(r"^\| ([A-Z][^|]+?) \(\d+%\) \| (.+)$", sec, re.M)}
    assert len(rows) == 4, rows.keys()
    for axis, rest in rows.items():
        paths = re.findall(r"`([\w./-]+\.(?:py|md|html|txt|jsonl))`", rest)
        assert paths and all((R/p).exists() for p in paths), (axis, paths)
    tech = next(v for k, v in rows.items() if k.startswith("Technical"))
    assert len(re.findall(r"`[\w./-]+\.(?:py|md|html|txt|jsonl)`", tech)) >= 2

def test_comparison_table_is_on_first_page_with_three_urls():
    """sc-0005: >=3 named existing tools with URLs, within the first ~2 pages (first 30 lines) of README."""
    lines = (R/"README.md").read_text().splitlines()
    idx = next(i for i, l in enumerate(lines) if l.startswith("## How this differs"))
    assert idx < 30, idx
    sec = "\n".join(lines[idx:]).split("\n## ", 1)[0]
    urls = set(re.findall(r"https://[^\s)|]+", sec))
    assert len(urls) >= 3, urls


def test_first_screen_has_who_why_install_and_test_count():
    """LORE bar: first screen states who/why, a one-line install+run, and the test count."""
    import subprocess, sys
    lines = (R/"README.md").read_text().splitlines()[:8]
    quick = [l for l in lines if l.startswith("**Quickstart")]
    assert quick, "no Quickstart line in first 8 lines"
    q = quick[0]
    assert "pip install pytest" in q and "python3 -m pytest -q tests" in q
    n = int(re.search(r"(\d+) tests", q).group(1))
    out = subprocess.run([sys.executable, "-m", "pytest", "-q", "--collect-only", str(R/"tests")],
                         capture_output=True, text=True, cwd=R).stdout
    assert f"{n} tests collected" in out, out[-200:]


def test_title_names_the_product_and_first_line_opens_with_a_scene():
    """sc-0090: 2025-2026 winners title as <short name> + plain descriptor and open with one concrete action;
    our first line starts with the moment the checker is wrong, before the explanation."""
    lines = (R/"README.md").read_text().splitlines()
    m = re.match(r"^# (\w+) — (.+)$", lines[0])
    assert m and len(m.group(1)) <= 10, lines[0]
    first = next(l for l in lines[1:] if l.strip())
    scene, _, rest = first.partition("For teams running")
    assert rest, "scene must come before the audience sentence"
    assert '"' in scene and "PASS" in scene and "rolled back" in scene


def test_product_name_avoids_known_collisions():
    """Name check 2026-12-17: 'ClawBack' is taken by an agent-rollback repo and a PyPI package; the product name must not reuse it."""
    lines = (R/"README.md").read_text().splitlines()
    name = re.match(r"^# (\w+) — ", lines[0]).group(1)
    assert name.lower() not in {"clawback", "budgetgate", "verigate", "recant"}, name
    assert "ClawBack" not in (R/"README.md").read_text() and "ClawBack" not in (R/"docs/build_deck.py").read_text()
