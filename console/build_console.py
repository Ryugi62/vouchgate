"""SPEC 조건 6: 키·로그인·네트워크 없이 여는 재생 콘솔(정적 HTML 한 장). 실험 결과 파일에서 숫자를 읽어 표 1개로 보인다."""
import json, pathlib, re, html, runpy, io, contextlib
R = pathlib.Path(__file__).resolve().parents[1]; X = R/"experiments"
with contextlib.redirect_stdout(io.StringIO()):   # one source of truth for the paste box policy: the demo's knobs
    _demo = runpy.run_path(str(R/"demo/live_flow.py"))
KW, LIMITS = _demo["KW"], _demo["LIMITS"]
OPTS = "{" + ", ".join(f"{k}: {v}" for k, v in KW.items()) + "}"
e6 = (X/"out-e6.txt").read_text(); e7 = (X/"out-e7.txt").read_text(); e5 = (X/"out-e5.txt").read_text()
rc = [json.loads(l) for l in (X/"out-e8-receipts.jsonl").read_text().splitlines()]
up = re.search(r"상한 ([\d.]+%)", e6).group(1); n = re.search(r"감사 통과 (\d+)", e6).group(1)
red = re.findall(r"감소율 ([\d.]+%)", e7); rb = re.search(r"rollbacks (\d+)", e5).group(1)
rej = sum(not r["allowed"] for r in rc)
rows = [("Condition 1", "Ledger tests pass; a mutant with retroactive rollback removed is caught by the tests", "experiments/verify-red-green-20261217.log"),
        ("Condition 2", f"Retroactive rollback actually fired {rb} time(s) (synthetic injected wrong answers, code verifier)", "experiments/out-e5.txt"),
        ("Condition 3", f"{n} audited passes, 0 false passes, 95% upper bound {up} (real-model verifier, synthetic injected wrong answers)", "experiments/out-e6.txt"),
        ("Condition 4", f"Human approvals reduced by {red[1]} (real-model run) and {red[0]} (rollback run; exploratory knob setting, range in README)", "experiments/out-e7.txt"),
        ("Condition 5", f"Over-limit payments refused before execution: {rej} refusal receipts out of {len(rc)} requests (synthetic payment requests)", "experiments/out-e8-receipts.jsonl")]
tr = "".join(f"<tr><td>{a}</td><td>{html.escape(b)}</td><td><code>{c}</code></td></tr>" for a, b, c in rows)
js = (R/"console/ledger.js").read_text().strip()
sample = "\n".join(json.dumps(dict(i=k, agent="w0", verifier="v", verdict_pass=True, truth_pass=(k < 4), audited=True)) for k in range(10))
page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Verifier-budget replay console</title>
<style>body{{font-family:-apple-system,sans-serif;margin:32px;color:#191f28}}table{{border-collapse:collapse;width:100%}}td{{border-bottom:1px solid #e5e8eb;padding:12px 8px}}td:first-child{{font-weight:700;white-space:nowrap}}code{{overflow-wrap:anywhere}}textarea{{box-sizing:border-box}}pre{{white-space:pre-wrap;overflow-wrap:anywhere}}@media(max-width:600px){{body{{margin:20px}}td{{display:block;border:0;padding:4px 0}}td:first-child{{padding-top:12px}}td:last-child{{border-bottom:1px solid #e5e8eb;padding-bottom:12px}}}}</style></head>
<body><p><a href="../index.html">Back to the live run</a></p><h1>Autonomy budget that also budgets the verifier — replay results</h1><p>Opens as this single file with no key, login or network. Every number below is read from the experiment output file listed next to it.</p>
<table>{tr}</table><p>Labeling rule: naturally occurring false passes by a real model observed so far: 0.</p>
<h2 id="try">Try your own event stream</h2><p>One JSON event per line: i, agent, verifier, verdict_pass, truth_pass, audited. The same rules as domain/ledger.py run in this page (promote after {KW["promote_after"]} verified wins, verifier budget {KW["verifier_budget"]:.0%}, at least {KW["min_audits"]} audits, levels capped at {KW["max_level"]} = the top payment level, ${LIMITS[KW["max_level"]]} per payment).</p>
<textarea id="events-input" rows="10" style="width:100%;font-family:monospace">{sample}</textarea>
<p><button id="run-replay" type="button">Run ledger</button></p><pre id="replay-result"></pre>
<script>{js}
document.getElementById("run-replay").onclick = function () {{
  var out = document.getElementById("replay-result");
  var log = parseLog(document.getElementById("events-input").value);
  var r = replay(log.events, {OPTS});
  out.textContent = "events read: " + log.events.length + "\\nunreadable lines skipped: " + log.skipped + "\\nmalformed events quarantined: " + log.quarantined + "\\nlevels: " + JSON.stringify(r.levels) + "\\nrevoked verifiers: " + JSON.stringify(r.revoked) + "\\nretroactive rollbacks: " + r.rollbacks + "\\n" + r.trace.map(function (t) {{ return t.join(" "); }}).join("\\n");
}};
</script></body></html>"""
(R/"console/index.html").write_text(page); print("ok", len(page))
