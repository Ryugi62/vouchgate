"""POST /api/run {"fault": true|false} -> one JSON event per line, streamed while the agents work. Standard-library WSGI.
The visitor can only choose the fault switch, so the model key cannot be used for anything else."""
import json, os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from agent.gemini import Gemini, ModelUnavailable
from agent.run import run


def make_model():
    return Gemini(os.environ["GEMINI_API_KEY"])


def _stream(fault):
    try:
        for e in run(make_model(), fault=fault):
            yield (json.dumps(e) + "\n").encode()
    except ModelUnavailable as e:
        yield (json.dumps({"type": "error", "reason": str(e)}) + "\n").encode()
    except Exception:                        # details stay on the server
        yield (json.dumps({"type": "error", "reason": "internal_error"}) + "\n").encode()


def app(environ, start_response):
    def refuse(status):
        start_response(status, [("Content-Type", "application/json")])
        return [b'{"error": "send POST with {\\"fault\\": true or false}"}']
    if environ["REQUEST_METHOD"] != "POST":
        return refuse("405 Method Not Allowed")
    try:
        body = json.loads(environ["wsgi.input"].read(min(int(environ.get("CONTENT_LENGTH") or 0), 200)))
        fault = body["fault"]
        assert isinstance(fault, bool)
    except (ValueError, KeyError, TypeError, AssertionError):
        return refuse("400 Bad Request")
    start_response("200 OK", [("Content-Type", "application/x-ndjson"), ("Cache-Control", "no-store"), ("X-Accel-Buffering", "no")])
    return _stream(fault)
