"""Optional vLLM client. Connect only to a loopback server, without credentials."""

from http.client import HTTPConnection, HTTPException
import json

from agent import Action, SCHEMAS, TOOLS, context
from workshop import Refused


def decode(payload, schemas=SCHEMAS):
    try:
        choice, = payload["choices"]
        if choice.get("finish_reason") == "length":
            raise Refused("truncated")
        call, = choice["message"]["tool_calls"]
        fn = call["function"]
        cid = call["id"]
        if call["type"] != "function" or not isinstance(cid, str) or not 1 <= len(cid) <= 128:
            raise Refused("invalid-call")
        action = Action(fn["name"], json.loads(fn["arguments"]), cid)
    except Refused:
        raise
    except (KeyError, TypeError, ValueError, AttributeError, RecursionError) as exc:
        raise Refused("invalid-call") from exc
    action.check(schemas)
    return action


def request_call(model, port, messages, tools):
    body = {"model": model, "messages": messages,
            "tools": tools, "tool_choice": "auto", "temperature": 0, "max_tokens": 160}
    conn = HTTPConnection("127.0.0.1", port, timeout=30)
    try:
        conn.request("POST", "/v1/chat/completions", json.dumps(body),
                     {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            raise Refused(f"http-{response.status}")
        raw = response.read(65537)
    except (OSError, HTTPException) as exc:
        raise Refused("connection") from exc
    finally:
        conn.close()
    if len(raw) > 65536:
        raise Refused("response-size")
    try:
        payload = json.loads(raw)
    except (ValueError, RecursionError) as exc:
        raise Refused("invalid-json") from exc
    return payload


def local_policy(issue, model, port=8000):
    def choose(events):
        return decode(request_call(model, port, context(issue, events), TOOLS))
    return choose
