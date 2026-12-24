# VouchGate — verifier-budgeted agent autonomy: tool-use reliability when the checker can be wrong

An agent reports "refund sent", its checker says PASS, and the checker is wrong; VouchGate later catches the checker in an audit, strips its right to approve, and every promotion it approved is rolled back. For teams running multi-agent tool workflows that touch money or data: explicit guardrails that also budget the verifier, and every refused action leaves a receipt.

**Quickstart (no keys, no network):** `pip install pytest python-pptx && python3 -m pytest -q tests` → 93 tests green (two of them check the video and need FFmpeg on PATH; tests that run the browser rules are skipped without Node.js); then open `console/index.html`, or the same page live: https://vouchgate.vercel.app/console/. Everything runs on the Python standard library only; only the live run calls a model.

**Live agents:** open https://vouchgate.vercel.app and press "Run with a faulty tool". A worker agent reads six refund tickets and calls tools, a verifier agent (the page calls it the checker) judges each refund, an audit re-reads the billing record, and VouchGate raises or withdraws the worker's permission while you watch. No login or key. See "Live agent run" below.

**Money (base case):** 1,000 actions/month × 71.4% fewer human approvals (measured on a real-model replay, experiments/out-e7.txt) × 2 min ÷ 60 × 50 USD/h ≈ 1,190 USD/month saved. Volume, minutes and wage are assumptions, so the low case 0 is possible; formula and ranges in "Effect estimate" below.

Agents earn wider permissions from verified successes. The verifier that grants "success" also has an error budget: a sample of its PASS verdicts is re-checked later (deterministic re-run / real state lookup). If its false-pass rate exceeds the budget, it loses the right to approve permission increases, and every promotion it approved is rolled back retroactively. Payments over the current limit are refused before execution.

## Core metrics (same definitions in README, video captions, architecture notes)
- **Verifier false-pass rate** = audited PASS verdicts whose ground truth is FAIL ÷ all audited PASS verdicts, reported with a one-sided 95% upper bound.
- **Human-approval reduction** = 1 − (human approvals under the budget ledger ÷ human approvals under the fixed-limit + human-approval baseline), on the same event stream.

## How this differs from existing tools
Prior-art search (Google Patents, 2 queries on 2026-12-17, top 10 each): the two closest applications are listed below and their full texts mention neither a verifier error budget nor retroactive rollback; the other 18 results were screened by title only.
| Name | What it does | What we add |
|---|---|---|
| TrustRail ([Lightningbolt935/TrustRail](https://github.com/Lightningbolt935/TrustRail), Razorpay AI Buildathon 2026) | deterministic trust score expands/contracts an agent's spending authority | the verifier that produces the score is itself budgeted and can be revoked |
| earned-autonomy ([shivansh193](https://github.com/shivansh193/earned-autonomy), [WhyShanky](https://github.com/WhyShanky/earned-autonomy)) | reviewer misses demote the reviewer | promotions the revoked verifier approved are rolled back retroactively |
| AWS "Trust in Depth at work" ([AWS ML blog, 2026-12-16](https://aws.amazon.com/blogs/machine-learning/trust-in-depth-at-work-let-agents-do-more-on-your-terms/)) | Scope/Know/Bound/Observe: rules enforced outside the agent, actions tied to agent identity | tiers move from audited evidence; measured human-approval reduction |
| US20250259041A1 (patent application, "AI agent decision platform with deontic reasoning") | obligations / permissions / prohibitions for adjustable autonomy, audit trail | no verifier error budget; no retroactive rollback of promotions (full text: 0 hits for "retroactiv", "verifier") |
| US20260058997A1 (patent application, MCP gateway for generative AI) | gateway intercepts tool calls and applies allow/deny policy | policy is static per tool; no budget on the checker, no rollback of granted permissions (0 hits for "retroactiv") |

## Results (all numbers read from files in `experiments/`; open `console/index.html` offline)

![Replay console opened offline: conditions 1-5 with the output file behind each number](docs/console.jpg)

The same page has an input box: paste your own event stream (one JSON event per line) and the ledger rules run in the browser, offline. `console/ledger.js` is checked against `domain/ledger.py` on all fault streams by `tests/test_console_input.py`. ![Console input box after running the sample stream: promotion, verifier revoked, 1 retroactive rollback](docs/console-input.jpg)

| Claim | Value | Label | Evidence |
|---|---|---|---|
| Retroactive rollback fires on a replayed event stream | 1 rollback | synthetic injected errors · code verifier | experiments/out-e5.txt |
| Real-model verifier false-pass rate | 0 / 78 audited PASS, 95% upper bound 3.77% | real-model verifier · synthetic injected errors | experiments/out-e6.txt |
| Human approvals vs fixed-limit baseline | −71.4% (real-model stream), −40.0% (rollback stream) | replay | experiments/out-e7.txt |
| Over-limit payments refused before execution | 8 refusal receipts / 9 requests | synthetic payment requests | experiments/out-e8-receipts.jsonl |

**Simulation note:** every wrong answer above was injected on purpose; naturally occurring real-model false passes observed so far: 0. Limitation: worker and verifier are the same model family, so correlated errors are not measured.

**Small-sample note:** the injected-error catch rate is 100% on small samples (E2 15/15, E6 12/12, pooled 27/27). With n=27 and no misses, the one-sided 95% lower bound on the true catch rate is only 89.5% (12/12 alone: 77.9%), so 100% is not a claim. The larger-sample metric on the same verifier is the false-pass rate: 0 / 78 audited PASS, upper bound 3.77%. The payment result (8 refusals / 9 requests) is also a small sample (n=9) of synthetic requests.

## Live agent run
![The live page during a real run: the checker approved a wrong refund, so it is revoked and the agent's limit is back to $0](docs/live.jpg)

The opening page (`index.html`, built by `home/build_home.py`) runs this from two buttons: a tool we broke on purpose, and a healthy one. If the free model quota stops a run, the page says so and plays a run recorded on 2026-12-24, labelled as a recording. The same run from a terminal: `curl -N -X POST -d '{"fault": true}' https://vouchgate.vercel.app/api/run`.

`POST https://vouchgate.vercel.app/api/run` streams one JSON event per line (about 40 seconds; longer when the free model quota is busy). No login and no key for the visitor.
1. **Worker agent** (Gemini 3.5 Flash-Lite) gets a customer message, calls `lookup_order`, works out the refund under the policy and calls `issue_refund`.
2. **VouchGate** checks the amount against the worker's current level before anything runs: level 0 = $0, level 1 = $50. Over the limit it returns a refusal receipt and the case goes to a human.
3. **Verifier agent** (Gemini 3.1 Flash-Lite) sees the same tool results and answers PASS or FAIL.
4. **Audit** re-reads the billing record. The run audits every PASS so that it fits in one sitting; production would sample.
5. **Ledger** (`domain/ledger.py`, unchanged) promotes, or revokes the verifier and rolls back the promotions it approved.

`{"fault": false}` is a healthy run. `{"fault": true}` makes the lookup tool return an outdated price for one order (injected on purpose, marked `"injected": true`). The models are not told; what they answer is up to them. Two runs recorded from the live address on 2026-12-24 are in `agent/recorded/`: in the healthy one the worker kept level 1; in the other the verifier passed the wrong refund, the audit caught it, and the permission was rolled back.
Orders and customers are synthetic and no real payment is made. If the free quota runs out, the stream ends with `{"type": "error", "reason": "rate_limited"}`.

## Before / after (same event streams)
Same actions, same verifier verdicts; only the permission rule changes. Before = fixed limit + a human approves every action. After = verifier-budgeted ledger.
| Stream | Actions | Human approvals before | Human approvals after | Over-limit autonomous runs after |
|---|---|---|---|---|
| B (real-model verifier) | 105 | 105 | 30 | 0 |
| A (rollback stream) | 45 | 45 | 27 | 0 |
Every hand-off to a human is visible per action in `experiments/out-e10-trace-A.jsonl` (`python3 experiments/e10_trace.py`): an action runs autonomously only when the agent's current level ≥ the level the action needs; otherwise it is handed to a human — including right after a revoked verifier's promotions are rolled back.

## Current-practice baseline (measured)
How agent work is closed today, from the author's own multi-agent operation log (snapshot taken 2026-11-25, before the build window; counts only, no code reused): of 2,219 closed agent tasks, 2,017 were closed on the agent's own completion notice (90.9%); of 202 later graded, 38 had not met their goal (18.8%). The graded sample was not drawn at random. These are not the same tasks as the replay streams above, so the numbers are not compared one to one; they show why the fixed-limit + human-approval baseline is the cautious version of current practice, and what a checker that is never audited lets through.

## Effect estimate (assumption-labelled)
effect (USD/month) = `N` × `r` × (`m` / 60) × `c` — only `r` is measured; the other three are assumptions with no external source, so the low case is 0.
| Symbol | Meaning | Low / base / high | Source |
|---|---|---|---|
| `N` | actions per month routed through the ledger | 0 / 1,000 / 5,000 | assumption (no customer data yet) |
| `r` | share of human approvals removed | 62.9% / 71.4% / 77.1% | measured, stream B over 6 settings — experiments/out-e9.txt |
| `m` | minutes a human spends per approval | 1 / 2 / 5 | assumption |
| `c` | loaded cost of that human per hour (USD) | 30 / 50 / 80 | assumption |
Result (`python3 experiments/e11_effect.py` → experiments/out-e11-effect.txt): low 0 USD/month · base 1190 USD/month · high 25700 USD/month. Not a measured saving — no external user has run it yet.

## Pricing (proposed)
Who pays: the platform or ops team that runs the agent fleet. Open core (this repository, self-hosted) is free. Hosted ledger with audit sampling and receipts: 0.02 USD per action routed through the ledger, first 1,000 actions/month free. Why this level: the base-case saving above is 1,190 USD for 1,000 actions, i.e. 1.19 USD per action, so the price is under 2% of it. Status: proposed, no paying customer yet.

**ROI (our share only):** counts only the human approvals the ledger removes versus the fixed-limit baseline (not agent vs human). Per paid action: saving 1.19 USD − price 0.02 USD = net 1.17 USD, ROI 58.5x; payback is the first paid action. At an assumed rate of 1,470 KRW/USD the saving is 1,749 KRW per action. Same assumptions as the base case above.

## Exploratory results (not confirmatory)
The ledger knobs behind the human-approval numbers (`promote_after`, `min_audits`) were chosen while exploring, not fixed in advance: stream A used 3 / 5, stream B used 5 / 10. Re-running both streams over the same 6-setting grid (`promote_after` ∈ {3, 5, 8} × `min_audits` ∈ {5, 10}, `verifier_budget` 0.10; `experiments/e9_knob_sensitivity.py`):
- Stream B (real-model verifier, 105 actions): human approvals −62.9% .. −77.1% across all 6 settings — the −71.4% headline sits inside this range.
- Stream A (rollback stream, 45 actions): −8.9% .. −53.3% — the −40.0% figure depends on the knob choice and should be read as one exploratory setting, not a stable effect.
- Over-limit autonomous executions: 0 in all 12 runs (guaranteed by the ledger rule, so not independent evidence).

## Guardrails (one line in `guardrails.json`)
| Setting | What it does | Test |
|---|---|---|
| `mask_fields` | selective data masking: listed receipt fields become `***`, the rest stay readable | tests/test_guardrails.py::test_selective_data_masking_hides_only_listed_fields |
| `tenant_key` | tenant isolation: each tenant is replayed alone, so a verifier caught in tenant A cannot roll back tenant B | tests/test_guardrails.py::test_tenant_isolation_one_tenant_cannot_change_another |
| `zero_retention` | zero-retention prompt flow: only the SHA-256 of the prompt is stored | tests/test_guardrails.py::test_zero_retention_keeps_hash_not_prompt |

## Reproduce each number
| Number | One-line command | Output file it reads or writes |
|---|---|---|
| 1 rollback | `python3 experiments/e5_lazy_verifier_replay.py` | experiments/out-e5.txt |
| 0 / 78 audited PASS, upper bound 3.77% | `python3 experiments/e6_score.py` | experiments/out-e6.txt |
| −71.4% / −40.0% human approvals | `python3 experiments/e7_approvals.py` | experiments/out-e7.txt |
| 8 refusal receipts / 9 requests | `python3 experiments/e8_payment_receipts.py` | experiments/out-e8-receipts.jsonl |
| per-action hand-off trace (stream A) | `python3 experiments/e10_trace.py` | experiments/out-e10-trace-A.jsonl |
| effect estimate scenarios (assumptions) | `python3 experiments/e11_effect.py` | experiments/out-e11-effect.txt |
| knob sensitivity ranges (exploratory) | `python3 experiments/e9_knob_sensitivity.py` | experiments/out-e9.txt |
| 33 fault kinds, 0 invariant violations, 0 crashes | `python3 experiments/e12_fault_injection.py` | experiments/out-e12-faults.txt |
| mutant without rollback is caught | `python3 experiments/verify_red_green.py` | experiments/verify-red-green-20261224.log |
| 93 tests, numbers above match the files | `python3 -m pytest -q tests` | tests/test_claims.py |
| Demo video: one uncut run of the live agents, from the click to the refusal receipt by 0:28 of 2:22; 3 identical builds | `python3 docs/build_video.py` | tests/test_video.py |
| Scale: per-action decisions in one pass — 20,000 actions under 1 s (prefix re-replay took ~28 s) | `python3 -m pytest -q tests/test_approvals_scale.py` | tests/test_approvals_scale.py |

## Roadmap (build window 2026-12-01 → 2026-12-31)
| Milestone | Date (KST) | Resources | Target (number) | Status |
|---|---|---|---|---|
| M1 SPEC with numeric success conditions | 2026-12-20 | 1 developer, local machine | 6 conditions written | done 12-17 |
| M2 End-to-end replay recording + retroactive rollback measured | 2026-12-27 | 1 developer, free-tier model judges | ≥1 rollback, ≥75 audited PASS | done 12-17 (1 rollback, 78 audited PASS) |
| M3 Public console + 2–4 min video + submission review | 2026-12-30 20:00 | 1 developer | 9 tests green, human approvals ≥40% lower, 0 over-limit autonomous executions | tests 93/93 · −71.4% / −40.0% · 0 — console and live agent run public 12-24 |

## Built during the submission window
All code in this repository was written between 2026-12-17 and 2026-12-24 (inside the 2026-12-01 → 2026-12-31 window). Pre-window experiments: none reused — line overlap with the author's older code base is 2.5% (28 boilerplate lines; `experiments/overlap_check.py`, `experiments/out-overlap.txt`). All headline numbers come from runs on 2026-12-17. On 2026-12-24 only documentation, one video caption, two hard-coded local paths in `experiments/` and the mutant check script (it no longer matched the refactored ledger) were edited before publishing; no feature was added to them. Added the same day: the live agent run (`agent/`, `api/run.py`), the opening page that runs it (`home/`, `index.html`), a new demo video that starts with a recorded live run, and the browser console now skips torn lines and quarantines malformed events like `domain/eventlog.py`.

## Run
```
python3 -m pytest -q tests        # 93 tests
python3 experiments/verify_red_green.py   # mutant without rollback is caught
python3 console/build_console.py  # rebuild offline console
python3 home/build_home.py        # rebuild the opening page
```
