# VouchGate — Devpost story

## Inspiration
Agents earn more autonomy when a checker says PASS. But the checker can be wrong, and nobody budgets the checker. An agent reports "refund sent", the checker agrees, and the error silently widens that agent's permissions.

## What it does
VouchGate is a ledger for agent autonomy that also budgets the verifier. A sample of PASS verdicts is re-checked later; if a verifier's false-pass rate exceeds its budget, it loses the right to approve, and every promotion it approved is rolled back retroactively. Payments over the current level's limit are refused before execution, with a receipt.

## How we built it
Pure Python domain functions (replay, approvals, payment authorization, append-only event log, guardrails) with no I/O, driven by tests first. Experiments replay real-model and injected-failure event streams and write result files; an offline console reads those files, and a browser copy of the same rules lets judges paste their own event log. The demo video is silent and captioned; its terminal frames are rendered from the actual output of demo/live_flow.py. No model is called at runtime: VouchGate is the permission layer around agents, and the experiments replay recorded verdicts.

## Challenges we ran into
Fault injection (33 fault kinds) found a real defect: non-numeric and non-positive payment amounts slipped past the limit check. We added an invalid_amount refusal and kept the test. A torn last line in the log after a crash is now skipped on load instead of breaking replay.

## Accomplishments that we're proud of
- Human approvals 71.4% lower than a fixed-limit + human-approval baseline on a real-model stream (experiments/out-e7.txt).
- 33 fault kinds, 0 invariant violations, 0 crashes (experiments/out-e12-faults.txt).
- Every number in the README has a one-line reproduce command, and 67 tests check that the numbers match the files.

## What we learned
A verifier is part of the attack surface. Measuring its false-pass rate needs ground truth from audits, so the audit sample, not the verifier, is the source of trust.

## What's next
A hosted ledger with audit sampling. There is no paying customer and no external users yet; the next step is a pilot on a live multi-agent workflow and measuring its real false-pass rate.
