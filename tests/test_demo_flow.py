"""Live demo flow (video 0:15-1:30): loose verifier passes wrong answers -> audit revokes it ->
its promotion is rolled back -> an over-limit payment is refused before execution, with a receipt."""
import json, pathlib, subprocess, sys
R = pathlib.Path(__file__).resolve().parent.parent


def run():
    p = subprocess.run([sys.executable, str(R / "demo" / "live_flow.py")], capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    return p.stdout.splitlines()


def test_flow_order_revoke_rollback_refusal():
    out = run()
    idx = {k: next(i for i, l in enumerate(out) if l.startswith(k)) for k in ("PROMOTE", "WRONG-PASS", "REVOKE", "ROLLBACK", "REFUSED")}
    assert idx["PROMOTE"] < idx["WRONG-PASS"] < idx["REVOKE"] < idx["ROLLBACK"] < idx["REFUSED"]
    receipt = json.loads(out[idx["REFUSED"]].split(" ", 1)[1])
    assert receipt["reason"] == "over_limit" and receipt["level"] == 0 and receipt["amount"] > receipt["limit"]


def test_flow_is_deterministic_three_runs():
    assert run() == run() == run()
