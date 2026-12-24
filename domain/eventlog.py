"""Append-only event log and input validation (pure checks + plain file append/read, no SDK).
An event must have int i, str agent, str verifier, bool verdict_pass; an audited event also needs bool truth_pass.
Malformed events are quarantined instead of reaching the ledger; a torn last line (crash mid-write) is skipped on load."""
import json


def valid(e):
    if not isinstance(e, dict):
        return False
    if not isinstance(e.get("i"), int) or isinstance(e.get("i"), bool):
        return False
    if not isinstance(e.get("agent"), str) or not isinstance(e.get("verifier"), str):
        return False
    if not isinstance(e.get("verdict_pass"), bool):
        return False
    if e.get("audited") and not isinstance(e.get("truth_pass"), bool):
        return False
    return True


def split(events):
    ok, bad = [], []
    for e in events:
        (ok if valid(e) else bad).append(e)
    return ok, bad


def append(path, e):
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(e, ensure_ascii=False) + "\n")


def load(path):
    events, bad = [], 0
    for line in open(path, encoding="utf-8").read().split("\n"):
        if not line.strip():
            continue
        try:
            e = json.loads(line)
        except json.JSONDecodeError:
            bad += 1
            continue
        if valid(e):
            events.append(e)
        else:
            bad += 1
    return events, bad
