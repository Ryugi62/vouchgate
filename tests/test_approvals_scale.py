"""Scalability: approvals() decides each action from the level *before* that action. The first version re-replayed the
whole prefix for every action (O(n^2): 2,000 events took 0.31 s, 100,000 would take minutes). The ledger must give the
identical decisions in one pass."""
import random, time
from domain.ledger import approvals, replay

KW = dict(promote_after=3, verifier_budget=0.10, min_audits=5, demote_after=3)


def stream(n, seed):
    r = random.Random(seed)
    return [{"i": i, "agent": f"w{i % 5}", "verifier": f"v{i % 3}", "verdict_pass": r.random() < 0.8,
             "truth_pass": r.random() < 0.85, "audited": r.random() < 0.25, "need": r.choice([0, 1, 1, 2])} for i in range(n)]


def reference(events):
    """The original definition, kept as the oracle: level before action k = replay(events[:k])."""
    return [replay(events[:k], **KW)["levels"].get(e["agent"], 0) for k, e in enumerate(events)]


def test_one_pass_matches_prefix_replay_on_random_streams():
    for seed in range(20):
        ev = stream(300, seed)
        assert [s["level"] for s in approvals(ev, **KW)["steps"]] == reference(ev), seed


def test_20000_actions_under_one_second():
    ev = stream(20000, 99)
    t = time.perf_counter(); r = approvals(ev, **KW); dt = time.perf_counter() - t
    assert len(r["steps"]) == 20000 and dt < 1.0, dt
