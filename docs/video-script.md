# Demo video script (2–4 min, captions in English, no face/voice)

## 0:00–0:10 Problem
A verifier that wrongly says PASS silently widens an agent's permissions.

## Caption: metric definitions (identical to README)
- **Verifier false-pass rate** = audited PASS verdicts whose ground truth is FAIL ÷ all audited PASS verdicts, reported with a one-sided 95% upper bound.
- **Human-approval reduction** = 1 − (human approvals under the budget ledger ÷ human approvals under the fixed-limit + human-approval baseline), on the same event stream.

## 0:10–0:55 Real agents on the live page
One recording of https://vouchgate.vercel.app with the faulty tool, not cut and not sped up (docs/live-run.mp4, marks in docs/live-run.json), then two paused frames of the same run.

## 0:55–1:39 Metric definitions, then the ledger on a fixed event list (demo/live_flow.py)
1. A loose verifier passes injected wrong answers.
2. The audit sample catches it → verifier revoked.
3. The promotion it approved is rolled back.
4. An over-limit payment is refused before execution — receipt shown.

## 1:39–2:24 Numbers (console/index.html)

## Bar for this video (set from a winner sample before recording)
Sample: GitLab AI Hackathon 2026 grand prize LORE (judge quote: "This feels like a product, not a hackathon project") and DocSync (hands off to a human when not confident).
| Bar | Pass rule for this video |
|---|---|
| It visibly runs | live agents on screen right after the intro (≤ 0:15), rollback → refusal receipt by 1:30 |
| Failure-catching is visible | the audit that revokes the verifier and the human hand-off rows (`experiments/out-e10-trace-A.jsonl`) are shown, not described |
| Product, not demo | first 15 s say who uses it (teams running multi-agent tool workflows) and why |
| Length / visibility | 2:00–4:00, Unlisted, captions only |
