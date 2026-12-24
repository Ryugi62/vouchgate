# Architecture summary

## System design
`domain/ledger.py` (replay, approvals) · `domain/payment.py` (authorize) · `domain/eventlog.py` (append-only log) · `domain/guardrails.py` (masking, tenants, zero retention) — pure functions, no I/O, no network. `experiments/` produce result files; `console/build_console.py` renders them offline, and `console/ledger.js` runs the same replay rules in the browser for pasted event logs.

## Model and tool integrations
- The ledger is model-agnostic: it consumes `verdict_pass` from any verifier (a code checker or an LLM judge) and `truth_pass` from audits. The replay experiments and the console call no model; the live run does.
- Live run: `agent/run.py` drives a worker agent (Gemini 3.5 Flash-Lite, function calling with `lookup_order` and `issue_refund`) and a verifier agent (Gemini 3.1 Flash-Lite, structured PASS/FAIL output). `agent/gemini.py` is the only file that talks to the network; `api/run.py` streams the events; `home/live.js` reads them on the opening page (`index.html`). State is the append-only event list of that run, replayed by `domain/ledger.py`.
- Experiments e2–e6 used Anthropic Claude sub-agents as worker and verifier; their raw outputs are kept in `experiments/` (see CREDITS.md).
- Payment execution is out of scope: `domain/payment.py` returns allow/refuse plus a receipt that a payment tool would check before running.
- Tools: Node.js runs `console/ledger.js` in tests; FFmpeg and Pillow build the demo video.

## Error and edge-case handling
- Live run: a rate-limited or busy model is replaced by the other one, then retried after a short wait; when that fails the stream ends with a reason code. An unreadable verifier answer counts as FAIL. A worker that does not finish, or names another order, pays nothing.
- Payment amount that is not a positive number (string, None, bool, NaN, 0 or less): refused with reason `invalid_amount` before any limit check.
- Payment above the current level's limit: refused with reason `over_limit` and a receipt; nothing is executed.
- Malformed event (missing or wrong-typed field): quarantine — kept out of the ledger and counted.
- Crash mid-write: a torn last line in the log is skipped on load; earlier events still replay.
- Verifier over its false-pass budget: revoke its approval rights and roll back every promotion it approved.
- 33 injected fault kinds, 0 invariant violations: `experiments/out-e12-faults.txt`.

## How to test or run
`python3 -m pytest -q tests`
`python3 demo/live_flow.py`
`python3 experiments/e12_fault_injection.py`
`python3 console/build_console.py`
`python3 docs/build_video.py`
Then open `console/index.html` in a browser (offline).

## Diagram
```
agent/run.py: worker agent --tools--> refund --> verifier agent --> audit re-reads billing record
        |
        v
agent action / verifier verdict
        |
        v
domain/eventlog.py  -- append-only log, validate, quarantine malformed, skip torn last line
        |
        v
domain/ledger.py    -- replay: promote on verified wins, audit verifier, revoke over budget,
        |               roll back every promotion the revoked verifier approved
        +--> domain/payment.py    -- refuse over-limit or invalid amounts before execution (receipt)
        +--> domain/guardrails.py -- mask fields, isolate tenants, keep prompt hash only
        v
experiments/*.py -> experiments/out-*.txt -> console/index.html (offline) and README tables
```

## Metric definitions (identical to README)
- **Verifier false-pass rate** = audited PASS verdicts whose ground truth is FAIL ÷ all audited PASS verdicts, reported with a one-sided 95% upper bound.
- **Human-approval reduction** = 1 − (human approvals under the budget ledger ÷ human approvals under the fixed-limit + human-approval baseline), on the same event stream.

## Judging criteria → where to look in this repo
| Axis | Files |
|---|---|
| Technical Architecture & Engineering Depth (35%) | `agent/run.py` (live worker and verifier agents, tool loop) · `domain/ledger.py` (replay, revoke, retroactive rollback) · `domain/payment.py` (pre-execution refusal) · `domain/eventlog.py` (append-only log, quarantine) · `tests/test_ledger.py` · `tests/test_faults.py` · `experiments/verify_red_green.py` · `experiments/out-e12-faults.txt` |
| Innovation & Originality (25%) | `README.md` (How this differs) · `docs/citations.md` |
| Real-World Utility & Scalability (25%) | `experiments/out-e7.txt` · `experiments/out-e9.txt` · `experiments/out-e8-receipts.jsonl` |
| Execution & Demo Clarity (15%) | `index.html` · `home/live.js` · `console/index.html` · `docs/video-script.md` |
