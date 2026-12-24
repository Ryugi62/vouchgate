# VouchGate — Devpost story

## Inspiration
Agents earn more autonomy when a checker says PASS. But the checker can be wrong, and nobody budgets the checker. An agent reports "refund sent", the checker agrees, and the error silently widens that agent's permissions.

## What it does
VouchGate is a ledger for agent autonomy that also budgets the verifier. A sample of PASS verdicts is re-checked later; if a verifier's false-pass rate exceeds its budget, it loses the right to approve, and every promotion it approved is rolled back retroactively. Payments over the current level's limit are refused before execution, with a receipt.

## How we built it
Pure Python domain functions (replay, approvals, payment authorization, append-only event log, guardrails) with no I/O, driven by tests first. Experiments replay real-model and injected-failure event streams and write result files; an offline console reads those files, and a browser copy of the same rules lets judges paste their own event log. The demo video is silent and captioned. It opens with one recording of the live agents that is not cut or sped up; its terminal frames are rendered from the actual output of demo/live_flow.py. The experiments replay recorded verdicts and call no model.

The live run does call models. A worker agent (Gemini 3.5 Flash-Lite) reads refund tickets and calls tools, a checker (the verifier agent, Gemini 3.1 Flash-Lite) judges each refund, an audit re-reads the billing record, and the same ledger code raises or withdraws the worker's permission during the run.

## Challenges we ran into
Fault injection (33 fault kinds) found a real defect: non-numeric and non-positive payment amounts slipped past the limit check. We added an invalid_amount refusal and kept the test. A torn last line in the log after a crash is now skipped on load instead of breaking replay.

## Accomplishments that we're proud of
- Human approvals 71.4% lower than a fixed-limit + human-approval baseline on a real-model stream (experiments/out-e7.txt).
- 33 fault kinds, 0 invariant violations, 0 crashes (experiments/out-e12-faults.txt).
- Every number in the README has a one-line reproduce command, and 93 tests check that the numbers match the files.

## What we learned
A verifier is part of the attack surface. Measuring its false-pass rate needs ground truth from audits, so the audit sample, not the verifier, is the source of trust.

## What's next
A hosted ledger with audit sampling. There is no paying customer and no external users yet; the next step is a pilot on a live multi-agent workflow and measuring its real false-pass rate.

## Architecture and setup
Agent action and verifier verdict → append-only event log (malformed events are quarantined, a torn last line is skipped) → ledger (promote on verified wins, audit the verifier, revoke over budget, roll back its promotions) → payment check (refuse before execution, with a receipt) and guardrails (field masking, tenant isolation, prompt hash only).

- **Model and tool integration:** the ledger accepts PASS/FAIL verdicts from any verifier, code or LLM. In our experiments Anthropic Claude sub-agents were worker and verifier; the live run uses Gemini function calling and structured output.
- **Run it:** clone the repository, then `pip install pytest python-pptx && python3 -m pytest -q tests` and `python3 demo/live_flow.py`. No keys and no network; the tests use a fake model. Two of the tests check the video and need FFmpeg.
- **Run the agents live:** open https://vouchgate.vercel.app and press "Run with a faulty tool". Six refund tickets go through the agents in about 40 seconds (longer when the free model quota is busy), and you see the limit go from $0 to $50 and back. The faulty tool returns an outdated price for one order, on purpose; the other button is a healthy run. No login or key needed. If the free quota stops a run, the page says so and plays a saved run, labelled as a recording. From a terminal: `curl -N -X POST -d '{"fault": true}' https://vouchgate.vercel.app/api/run`.
- **Try the ledger rules:** open https://vouchgate.vercel.app/console/, press Run ledger, or paste your own events. Unreadable lines are skipped, malformed events are quarantined, and the page shows how many. This console is a static page that runs the rules in your browser.

## Limits
- All wrong answers in the experiments were injected on purpose. No naturally occurring false pass from a real model has been observed yet: 0 / 78 audited PASS, 95% upper bound 3.77%.
- In the live run the outdated price is injected into the tool and marked in the output. The models are not told, and their answers are not scripted.
- Worker and verifier were the same model family, so correlated errors are not measured.
- The 71.4% is one exploratory setting; across 6 settings the range is 62.9% to 77.1%. On the rollback stream it was 40.0%.
- Orders and payment requests are synthetic; no real payment is made.

## Credits
pytest, python-pptx, Pillow, FFmpeg, Node.js, the Gemini API and Vercel are listed with licenses in CREDITS.md. Code, tests and documentation were written with Anthropic Claude Code during the submission window.
