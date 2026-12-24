"""sc-0034: the offline console has an input box where a judge pastes their own event stream and the same
ledger rules run in the browser; the JavaScript rules must match the Python ledger on every fault stream."""
import json, pathlib, runpy, io, contextlib, shutil, subprocess, sys
import pytest
from domain.eventlog import split
from domain.ledger import replay
R = pathlib.Path(__file__).resolve().parents[1]
NODE = shutil.which("node") or str(pathlib.Path.home()/".local/node/bin/node")


def _streams():
    with contextlib.redirect_stdout(io.StringIO()):
        g = runpy.run_path(str(R/"experiments/e12_fault_injection.py"))
    return g["stream_faults"](), g["KW"]


def test_browser_rules_match_python_ledger_on_every_fault_stream():
    if not pathlib.Path(NODE).exists():
        pytest.skip("node not installed")
    streams, kw = _streams()
    cases = {n: split(e)[0] for n, e in streams.items()}
    js = (R/"console/ledger.js").read_text() + "\nconst C=JSON.parse(require('fs').readFileSync(0,'utf8'));const out={};" \
         "for(const [n,ev] of Object.entries(C.cases)){const r=replay(ev,C.kw);out[n]={levels:r.levels,revoked:r.revoked.sort(),rollbacks:r.rollbacks};}" \
         "process.stdout.write(JSON.stringify(out));"
    p = subprocess.run([NODE, "-e", js], input=json.dumps({"cases": cases, "kw": kw}), capture_output=True, text=True, check=True)
    got = json.loads(p.stdout)
    for n, ev in cases.items():
        py = replay(ev, **kw)
        want = {"levels": {k: v for k, v in py["levels"].items()}, "revoked": sorted(py["verifier_revoked"]), "rollbacks": py["rollbacks"]}
        assert got[n] == json.loads(json.dumps(want)), n


def test_console_has_input_box_and_inlines_the_same_rules():
    subprocess.run([sys.executable, "-I", str(R/"console/build_console.py")], check=True, capture_output=True)
    page = (R/"console/index.html").read_text()
    for el in ('id="events-input"', 'id="run-replay"', 'id="replay-result"'):
        assert el in page, el
    assert (R/"console/ledger.js").read_text().strip() in page
    assert "http" not in page.split("<body>")[1]
    if pathlib.Path(NODE).exists():   # the inline script must parse (a raw newline inside a JS string broke it once)
        script = page.split("<script>")[1].split("</script>")[0]
        subprocess.run([NODE, "-e", "new Function(require('fs').readFileSync(0,'utf8'))"], input=script, text=True, check=True, capture_output=True)


def test_browser_rules_honour_max_level_like_python():
    """The Python ledger gained max_level (trust-inversion fix); the browser copy must cap promotion the same way."""
    if not pathlib.Path(NODE).exists():
        pytest.skip("node not installed")
    streams, kw = _streams()
    cases = {n: split(e)[0] for n, e in streams.items()}
    cases["long_clean_run"] = [{"i": i, "agent": "a", "verifier": "v", "verdict_pass": True, "truth_pass": True} for i in range(40)]
    for cap in (0, 1, 2):
        kw2 = dict(kw, max_level=cap)
        js = (R/"console/ledger.js").read_text() + "\nconst C=JSON.parse(require('fs').readFileSync(0,'utf8'));const out={};" \
             "for(const [n,ev] of Object.entries(C.cases)){const r=replay(ev,C.kw);out[n]={levels:r.levels,rollbacks:r.rollbacks};}" \
             "process.stdout.write(JSON.stringify(out));"
        p = subprocess.run([NODE, "-e", js], input=json.dumps({"cases": cases, "kw": kw2}), capture_output=True, text=True, check=True)
        got = json.loads(p.stdout)
        for n, ev in cases.items():
            py = replay(ev, **kw2)
            assert max(py["levels"].values(), default=0) <= cap
            nz = lambda d: {k: v for k, v in d.items() if v}   # Python defaultdict materialises zero keys on read; JS does not
            assert (nz(got[n]["levels"]), got[n]["rollbacks"]) == (nz(py["levels"]), py["rollbacks"]), (cap, n)


def test_console_runs_pasted_streams_with_the_demo_policy_including_max_level():
    """The paste box must use the same knobs as demo/live_flow.py (incl. max_level), else a pasted clean stream
    climbs past the top payment level and shows the trust inversion the ledger now prevents."""
    import re
    subprocess.run([sys.executable, "-I", str(R/"console/build_console.py")], check=True, capture_output=True)
    page = (R/"console/index.html").read_text()
    m = re.search(r"replay\(log\.events, (\{[^}]*\})\)", page)
    assert m, "console must call replay(log.events, {...})"
    opts = dict((k.strip(), float(v)) for k, v in (kv.split(":") for kv in m.group(1).strip("{}").split(",")))
    with contextlib.redirect_stdout(io.StringIO()):
        g = runpy.run_path(str(R/"demo/live_flow.py"))
    assert opts == {k: float(v) for k, v in g["KW"].items()}, (opts, g["KW"])


GOOD = [{"i": k, "agent": "w0", "verifier": "v", "verdict_pass": True, "truth_pass": True, "audited": True} for k in range(4)]


def _browser_load(text):
    js = (R/"console/ledger.js").read_text() + "\nprocess.stdout.write(JSON.stringify(parseLog(require('fs').readFileSync(0,'utf8'))));"
    p = subprocess.run([NODE, "-e", js], input=text, capture_output=True, text=True)
    assert p.returncode == 0, p.stderr[-300:]
    return json.loads(p.stdout)


@pytest.mark.parametrize("extra,torn,quarantined", [
    ("", 0, 0),
    ('{"agent": ', 1, 0),                                                      # crash mid-write
    ('{"i": 9, "verifier": "v", "verdict_pass": true}', 0, 1),                 # no agent
    ('{"i": 9, "agent": "w0", "verdict_pass": true}', 0, 1),                   # no verifier
    ('{"i": 9, "agent": "w0", "verifier": "v", "verdict_pass": "yes"}', 0, 1),  # wrong type
    ('{"i": true, "agent": "w0", "verifier": "v", "verdict_pass": true}', 0, 1),
    ('{"i": 9, "agent": "w0", "verifier": "v", "verdict_pass": true, "audited": true}', 0, 1),  # audit without truth
    ('null\n[1]\n7\n\n{"agent": ', 1, 3),
])
def test_pasted_torn_and_malformed_lines_are_handled_like_the_python_log(tmp_path, extra, torn, quarantined):
    if not pathlib.Path(NODE).exists():
        pytest.skip("node not installed")
    from domain.eventlog import load
    text = "\n".join(map(json.dumps, GOOD)) + "\n" + extra
    f = tmp_path/"log.jsonl"; f.write_text(text)
    events, bad = load(f)
    got = _browser_load(text)
    assert got["events"] == events == GOOD
    assert (got["skipped"], got["quarantined"]) == (torn, quarantined) and torn + quarantined == bad


def test_console_uses_the_tolerant_loader_and_fits_a_phone():
    subprocess.run([sys.executable, "-I", str(R/"console/build_console.py")], check=True, capture_output=True)
    page = (R/"console/index.html").read_text()
    assert "parseLog(document.getElementById" in page
    assert 'name="viewport"' in page and "@media(max-width:600px)" in page
