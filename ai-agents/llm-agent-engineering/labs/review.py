"""Reviewer gets evidence, not the editor's conversation or write tools."""
import json

from agent import function
from local_model import decode, request_call

VERDICT = function("verdict", "Recommend accept or return to editor.",
                   decision={"type": "string", "enum": ["accept", "return"]})


def handoff(repo):
    return {"rule": repo.issue.rule, "diff": repo.diff(), "tests": repo.run_tests(review=True)}


def second_opinion(packet, model, port):
    messages = [
        {"role": "system", "content": "Check the diff against the rule and tests. Call verdict once."},
        {"role": "user", "content": json.dumps(packet)},
    ]
    response = request_call(model, port, messages, [VERDICT])
    return decode(response, {"verdict": VERDICT["function"]["parameters"]}).args["decision"]


def gate(verified, decision):
    return "ready" if verified and decision == "accept" else "hold"
