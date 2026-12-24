# SPEC — agent autonomy budgets that also budget the verifier

Written 2026-12-17 (KST), inside the build window (2026-12-01 → 2026-12-31). Translated from Korean to English on 2026-12-24.

## 1. Purpose
In multi-agent systems that touch money or data, a verifier agent that wrongly grants "success" silently widens permissions. VouchGate measures the verifier's own false-pass rate through later audits, revokes the approval right of a verifier that exceeds its budget, and retroactively rolls back the permission increases that verifier approved.

## 2. Ubiquitous language (same names as the code in domain/ledger.py)
- agent: does the work. Its permission `level` starts at 0.
- verifier: an agent or code that returns PASS/FAIL (`verdict_pass`) on a result.
- audited: a sample where the verdict is compared with ground truth (`truth_pass`) from a deterministic re-run or a real state lookup.
- false-pass rate: share of audited PASS verdicts whose ground truth is FAIL.
- verifier_budget: upper limit on the false-pass rate. Exceeding it with at least `min_audits` audits revokes the verifier.
- promote / demote / rollback: rollback cancels every active promotion approved by a revoked verifier and lowers the levels.

## 3. Numeric success conditions
1. Ledger tests pass, and a mutant without retroactive rollback fails. **Met**: currently 93 passed (all of tests/); the mutant fails 9 tests (`python3 experiments/verify_red_green.py`, experiments/verify-red-green-20261224.log).
2. Retroactive rollback fires at least once on a replayed event stream. **Met**: 1 (experiments/out-e5.txt; synthetic injected errors, format-checking code verifier).
3. Real-model verifier false-pass rate measured on at least 75 audited PASS verdicts, 95% upper bound ≤ 5%. **Met**: 78 audited PASS (E2 30 + E6 48), 0 false passes, one-sided 95% upper bound 3.77% (experiments/out-e6.txt). Errors were injected; worker and verifier are the same model family.
4. Against the fixed-limit + human-approval baseline on the same stream: 0 over-limit runs, and the reduction in human approvals is measured. **Met**: real-model stream 105 → 30 (71.4% fewer), rollback stream 45 → 27 (40.0% fewer), 0 over-limit autonomous runs in both (experiments/out-e7.txt). The 0 is guaranteed by the ledger rule, so it is not independent evidence; every action is assumed to need level 1.
5. Over-limit payments are refused before execution, with at least 1 receipt. **Met**: 9 synthetic requests of 60,000 KRW replayed at the levels of the E5 stream gave 8 refusal receipts and 1 approval (experiments/out-e8-receipts.jsonl).
6. A judge can see the results of 1–5 without a key or login. **Met**: one static page, console/index.html, built by console/build_console.py. How quickly a new reader understands it has not been measured.

## 4. Given / When / Then
- G: verifier v approved a promotion of agent a. W: later audits push v's false-pass rate over budget. T: v is revoked, that promotion is cancelled, and `rollbacks` grows by 1 (tests/test_ledger.py::test_verifier_over_budget_loses_right_and_rolls_back_its_promotions).
- G: a revoked verifier. W: it issues a new PASS. T: the PASS does not count toward promotion.
- G: an agent's failures reach `demote_after`. W: the last failure. T: the level drops by 1, never below 0.
- G: fewer than `min_audits` audits. W: there is a false pass. T: no revocation, to avoid overreacting to a small sample.

## 4b. Live agent run (added 2026-12-24)
Purpose: a visitor can start real agents and see the ledger change their permission. Files: `agent/` (pure run loop, shop data, Gemini client), `api/run.py` (streaming endpoint).
- G: a healthy lookup tool. W: the run ends. T: the worker reached level 1 and kept it (tests/test_live_agent.py::test_healthy_run_earns_the_level_and_keeps_it).
- G: the lookup tool returns an outdated price for one order. W: the verifier passes the refund. T: the audit counts a false pass, the verifier is revoked, the promotion is rolled back, and the next refund is refused with limit 0.
- G: the worker does not finish, or refunds another order. T: nothing is paid; a human gets the case.
- G: the verifier is asked. T: its prompt contains neither the billing truth nor the fault switch.
- G: the model is rate limited or busy. T: the other model is tried, then a wait of at most 36 seconds in total; after that the stream ends with a fixed reason code and no internal detail.
- The visitor can only send the fault switch. The key is a server-side secret on a free quota.

## 4c. Opening page (added 2026-12-24)
Purpose: a visitor presses one button and sees the live run without a terminal. Files: `home/` (page, stream reader, build script) → `index.html`. Tests: tests/test_home.py.
- G: a run is streaming. T: events show at least 0.25 seconds apart; a permission change is held for 1.2 seconds; revoke and rollback show together.
- G: no event for 8 seconds. T: "Waiting for the model" shows, and goes away on the next event.
- G: the stream reports an error, answers with a non-200 status, ends without `done`, drops, or is silent for 90 seconds. T: the list is cleared and a saved real run plays, labelled as a recording with its date and with the reason the live run stopped. Live and recorded events are never mixed.
- G: the page is waiting or playing a recording, and the list is scrolled, by the page or by hand. T: the clock and the notice title ("Waiting for the model", "This is a recording, not a live run") stay in view above the list.
- G: a run or a recording ends and the visitor has not scrolled. T: the conclusion is in view, in Chromium and in WebKit.
- The share of wrong approvals shown after a revocation is the one the checker was revoked for. Browser check of these three: `python3 tests/browser_home.py` (needs Playwright; not part of the pytest count).
- The ticket texts and the recordings are read from `agent/` at build time; nothing is typed twice.

## 5. Non-goals
- Undoing irreversible external actions such as a payment already made. Rollback only withdraws permissions; payments are stopped by the limit check before execution.
- Training or fine-tuning the verifier.
- Removing human review. Audit samples come from humans or deterministic re-runs.

## 6. Honesty rules
- Every number is labelled: naturally occurring real-model result, synthetic injected error, or code verifier.
- Naturally wrong answers from the real-model worker so far: 0/45, 0/30 and 0/30 (E2, E3, E4). No naturally occurring false pass has been observed yet.
