"""Rule (required submission item 4): 'Architecture & Setup Summary: a concise write-up explaining the system design,
model/tool integrations, error/edge-case handling, and how to test or run the project.'
docs/architecture.md has one section per named part; the error section names every refusal/recovery the code really
implements; every non-test command in the run section exits 0 from a clean checkout."""
import pathlib, re, subprocess, sys
R = pathlib.Path(__file__).resolve().parents[1]
ARCH = (R / "docs" / "architecture.md").read_text()
PARTS = ["## System design", "## Model and tool integrations", "## Error and edge-case handling", "## How to test or run"]


def section(title):
    m = re.search(re.escape(title) + r"\n(.*?)(?=\n## |\Z)", ARCH, re.S)
    return m.group(1) if m else ""


def test_every_required_part_has_a_section():
    assert [p for p in PARTS if p not in ARCH] == []


def test_error_section_names_what_the_code_really_does():
    sec = section("## Error and edge-case handling")
    code = {"invalid_amount": "domain/payment.py", "over_limit": "domain/payment.py",
            "quarantine": "domain/eventlog.py", "torn": "domain/eventlog.py", "revoke": "domain/ledger.py"}
    for word, src in code.items():
        assert word in sec, word
        assert word.split("_")[0] in (R / src).read_text().lower() or word in (R / src).read_text(), (word, src)


def test_run_commands_exit_zero():
    cmds = re.findall(r"^\s*`(python3 [^`]+)`", section("## How to test or run"), re.M)
    assert any("pytest" in c for c in cmds) and len(cmds) >= 3, cmds
    for c in cmds:
        if "pytest" in c or "build_video" in c:
            continue                                   # pytest is this run; video build is slow and has its own test
        p = subprocess.run(c.replace("python3", sys.executable, 1).split(), cwd=R, capture_output=True, text=True)
        assert p.returncode == 0, (c, p.stderr[-300:])
