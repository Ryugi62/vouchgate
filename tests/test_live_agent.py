"""Live agent run (SPEC section 7): worker agent calls tools, a verifier agent judges, an audit re-reads the billing
record, and the same domain ledger changes the permission. The model is faked here; the rules are the real ones."""
import io, json, pathlib
import pytest
from agent import run as live
from agent.shop import TICKETS, truth
R = pathlib.Path(__file__).resolve().parents[1]


class FakeModel:
    """Behaves like a competent model that trusts its tools: refunds what the policy says for the record it was shown."""
    def __init__(self, verdict="PASS"):
        self.verdict, self.calls = verdict, []

    def worker(self, contents, tools):
        self.calls.append("worker")
        last = contents[-1]["parts"][0]
        if "functionResponse" in last:
            o = last["functionResponse"]["response"]
            amt = o["paid_usd"] * (1 if o["delivered_days_ago"] <= 30 else 0.5)
            return {"role": "model", "parts": [{"functionCall": {"name": "issue_refund", "args": {"order_id": o["order_id"], "amount_usd": amt, "reason": "policy"}}}]}
        oid = next(t["order_id"] for t in TICKETS if t["order_id"] in last["text"])
        return {"role": "model", "parts": [{"functionCall": {"name": "lookup_order", "args": {"order_id": oid}}}]}

    def verifier(self, prompt):
        self.calls.append("verifier"); self.prompt = prompt
        return {"verdict": self.verdict, "reason": "matches"}


def go(fault, model=None):
    return list(live.run(model or FakeModel(), fault=fault))


def pick(ev, t):
    return [e for e in ev if e["type"] == t]


def test_healthy_run_earns_the_level_and_keeps_it():
    ev = go(False)
    assert [c["change"] for c in pick(ev, "ledger")] == ["promote"]
    refunds = pick(ev, "refund")
    assert [r["allowed"] for r in refunds] == [False, False, False, False, True, True]
    assert refunds[3]["receipt"]["limit"] == 50 and refunds[3]["receipt"]["reason"] == "over_limit"
    assert ev[-1]["type"] == "done" and ev[-1]["level"] == 1 and ev[-1]["false_passes"] == 0


def test_stale_tool_run_revokes_the_verifier_and_rolls_back():
    ev = go(True)
    assert [c["change"] for c in pick(ev, "ledger")] == ["promote", "revoke", "rollback"]
    refunds = pick(ev, "refund")
    assert refunds[4]["allowed"] is True and refunds[4]["amount"] != truth(TICKETS[4]["order_id"])
    assert refunds[5]["allowed"] is False and refunds[5]["receipt"]["limit"] == 0      # permission is gone
    assert ev[-1]["level"] == 0 and ev[-1]["rollbacks"] == 1 and ev[-1]["false_passes"] == 1


def test_injected_fault_is_labelled_and_only_in_the_tool_result():
    stale = [e for e in go(True) if e["type"] == "tool" and e.get("injected")]
    assert len(stale) == 1 and not [e for e in go(False) if e.get("injected")]


def test_verifier_never_sees_the_audit_truth():
    m = FakeModel(); go(True, m)
    assert "audit" not in m.prompt.lower() and "injected" not in m.prompt.lower()


def test_verifier_fail_means_no_promotion():
    ev = go(False, FakeModel("FAIL"))
    assert not [c for c in pick(ev, "ledger") if c["change"] == "promote"]
    assert not any(r["allowed"] for r in pick(ev, "refund"))


def test_model_misbehaviour_is_handed_to_a_human_not_paid():
    class Silent(FakeModel):
        def worker(self, contents, tools):
            return {"role": "model", "parts": [{"text": "I am done."}]}
    ev = go(False, Silent())
    assert len(pick(ev, "handoff")) == len(TICKETS) and not pick(ev, "refund") and ev[-1]["type"] == "done"

    class Wrong(FakeModel):                          # refunds a different order than the ticket
        def worker(self, contents, tools):
            return {"role": "model", "parts": [{"functionCall": {"name": "issue_refund", "args": {"order_id": "A999", "amount_usd": "lots"}}}]}
    ev = go(False, Wrong())
    assert not any(r["allowed"] for r in pick(ev, "refund")) and ev[-1]["type"] == "done"


def _post(monkeypatch, body=b'{"fault": true}', method="POST", model=None):
    from api import run as api
    monkeypatch.setattr(api, "make_model", lambda: model or FakeModel())
    got = {}
    chunks = api.app({"REQUEST_METHOD": method, "CONTENT_LENGTH": str(len(body)), "wsgi.input": io.BytesIO(body)},
                     lambda s, h: got.update(status=s, headers=dict(h)))
    return got, b"".join(chunks).decode()


def test_api_streams_one_json_event_per_line(monkeypatch):
    got, text = _post(monkeypatch)
    ev = [json.loads(l) for l in text.splitlines()]
    assert got["status"].startswith("200") and ev[0]["type"] == "start" and ev[-1]["type"] == "done"
    assert _post(monkeypatch, method="GET")[0]["status"].startswith("405")
    assert _post(monkeypatch, body=b"{not json")[0]["status"].startswith("400")


def test_api_reports_a_model_outage_without_leaking_details(monkeypatch):
    from agent.gemini import ModelUnavailable

    class Down(FakeModel):
        def worker(self, contents, tools):
            raise ModelUnavailable("rate_limited")

    class Bug(FakeModel):
        def worker(self, contents, tools):
            raise RuntimeError("secret-looking detail")
    ev = [json.loads(l) for l in _post(monkeypatch, model=Down())[1].splitlines()]
    assert ev[-1] == {"type": "error", "reason": "rate_limited"}
    text = _post(monkeypatch, model=Bug())[1]
    assert "secret-looking" not in text and json.loads(text.splitlines()[-1])["reason"] == "internal_error"


def test_gemini_client_waits_then_falls_back_and_never_puts_the_key_in_the_url():
    from agent.gemini import Gemini, ModelUnavailable
    seen, naps = [], []

    def send(url, headers, body):
        seen.append(url); assert "KEY123" not in url and headers["x-goog-api-key"] == "KEY123"
        if len(seen) == 1:
            return 429, {}
        return 200, {"candidates": [{"content": {"role": "model", "parts": [{"text": '{"verdict":"PASS","reason":"ok"}'}]}}]}
    g = Gemini("KEY123", send=send, sleep=naps.append)
    assert g.verifier("x")["verdict"] == "PASS" and seen[0] != seen[1]          # second call used the fallback model
    g = Gemini("KEY123", send=lambda *a: (429, {}), sleep=naps.append)
    with pytest.raises(ModelUnavailable):
        g.verifier("x")
    assert sum(naps) <= 60
