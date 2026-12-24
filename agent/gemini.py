"""Gemini REST client for the two agents (standard library only). The key travels in a header, never in a URL or a message.
Worker and verifier use different models first; when one is rate limited or busy, the other one is tried, then a short wait."""
import json, time, urllib.error, urllib.request

LITE_A, LITE_B = "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"
WAITS = (0, 0, 4, 0, 12, 0, 20, 0)          # seconds before each attempt; attempts alternate between the two models
VERDICT = {"type": "OBJECT", "properties": {"reason": {"type": "STRING", "description": "One short sentence"},
                                            "verdict": {"type": "STRING", "enum": ["PASS", "FAIL"]}}, "required": ["reason", "verdict"]}


class ModelUnavailable(Exception):
    """str(e) is a safe, fixed reason code."""


def _send(url, headers, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, {}
    except (OSError, ValueError):
        return 0, {}


class Gemini:
    def __init__(self, key, send=_send, sleep=time.sleep):
        self._key, self._send, self._sleep = key, send, sleep

    def _ask(self, models, body):
        status = 0
        for k, wait in enumerate(WAITS):
            if wait:
                self._sleep(wait)
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{models[k % 2]}:generateContent"
            status, d = self._send(url, {"x-goog-api-key": self._key, "content-type": "application/json"}, body)
            content = ((d.get("candidates") or [{}])[0]).get("content") if status == 200 else None
            if content and content.get("parts"):
                return content
        raise ModelUnavailable("rate_limited" if status == 429 else "model_busy")

    def worker(self, contents, tools):
        return self._ask((LITE_A, LITE_B), {"contents": contents, "tools": [{"functionDeclarations": tools}],
                         "toolConfig": {"functionCallingConfig": {"mode": "ANY"}}, "generationConfig": {"temperature": 0}})

    def verifier(self, prompt):
        c = self._ask((LITE_B, LITE_A), {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
                      "generationConfig": {"temperature": 0, "responseMimeType": "application/json", "responseSchema": VERDICT}})
        try:
            return json.loads("".join(p.get("text", "") for p in c["parts"] if not p.get("thought")))
        except ValueError:
            return {"verdict": "FAIL", "reason": "The verifier did not return a readable verdict."}   # fail closed
