"""Offline Bedrock request examples and checks. No credentials or network required."""
import argparse
import json
import re
from pathlib import Path

QUESTION = "주문 B-102의 행사 도서는 수령 후 며칠 이내에 반품할 수 있나요?"
ORDER = {"order_id": "B-102", "kind": "sale", "version": 2}
DOCS = [
    ("P2-v1", "sale", 1, 7),
    ("P1-v2", "general", 2, 7),
    ("P2-v2", "sale", 2, 3),
]
GOLD = {"policy_id": "P2-v2", "days": 3, "decision": "answer"}
EVIDENCE = "행사 도서는 수령 후 3일 이내에 반품할 수 있습니다."
OPS = {"05": "Converse", "09": "Retrieve", "10": "Retrieve",
       "11": "RetrieveAndGenerate", "20": "ApplyGuardrail",
       "21": "ApplyGuardrail", "25": "CountTokens", "37": "Converse"}


def decision(value):
    if (not isinstance(value, dict) or value.keys() != GOLD.keys()
            or type(value["days"]) is not int or not isinstance(value["policy_id"], str)
            or value["decision"] not in ("answer", "review")):
        return "invalid"
    return "answer" if value == GOLD else "review"


def rule(version):
    if type(version) is not int or version < 1:
        raise ValueError("version must be a positive integer")
    return {"andAll": [{"equals": {"key": key, "value": value}}
                       for key, value in (("kind", ORDER["kind"]), ("version", version))]}


def candidates(version):
    return [pid for pid, kind, v, _ in DOCS if kind == ORDER["kind"] and v == version]


def recall_at(ids, k):
    return int(GOLD["policy_id"] in ids[:k])  # one relevant document


def check_citations(response):
    # A tiny benchmark with exactly one claim and one expected clause.
    answer = response["output"]["text"].strip()
    if answer not in ("3일", "3일입니다."):
        return "review"
    for item in response.get("citations", []):
        text = item.get("generatedResponsePart", {}).get("textResponsePart", {}).get("text", "")
        if "3일" not in text or text not in answer:
            continue
        for ref in item.get("retrievedReferences", []):
            if (ref.get("metadata", {}).get("policy_id") == GOLD["policy_id"]
                    and ref.get("content", {}).get("text") == EVIDENCE):
                return "answer"
    return "review"


def citation_fixture(pid, source, quote="3일"):
    return {"output": {"text": "3일입니다."}, "citations": [{
        "generatedResponsePart": {"textResponsePart": {"text": quote}},
        "retrievedReferences": [{"metadata": {"policy_id": pid}, "content": {"text": source}}]
    }]}


def gate(action):
    # An application policy for this exercise, including anonymized and unknown outcomes.
    return "continue" if action == "NONE" else "hold"


def charge(reads):
    """Synthetic units per 1,000 input tokens. Constant output cost omitted."""
    if reads < 0:
        raise ValueError("negative reads")
    plain = 4 * (1 + reads) * 10
    cached = 4 * 15 + 4 * reads * 2
    return plain, cached


def browser_order(path):
    """Only accept the two-line result of Browser lesson 02, ignoring the amount."""
    rows = path.read_text(encoding="utf-8-sig").splitlines()
    if len(rows) != 2 or rows[0] != "target=local title=종이숲 서점 · 반품 상담 연습":
        raise ValueError("expected the local Browser 02 transcript")
    m = re.fullmatch(r"order=(B-[0-9]+) policy=(P[0-9]+-v[0-9]+) days=([0-9]+) amount=[0-9]+", rows[1])
    if not m or m.groups() != (ORDER["order_id"], GOLD["policy_id"], str(GOLD["days"])):
        raise ValueError("order, policy or deadline mismatch")
    return {"order_id": m[1], "policy_id": m[2], "days": int(m[3])}


def tool_result(call, observed):
    # The permitted order comes from application context, never from the model.
    allowed = (call.get("name") == "lookup_order"
               and call.get("input") == {"order_id": ORDER["order_id"]}
               and observed.get("order_id") == ORDER["order_id"])
    if not allowed or not call.get("toolUseId"):
        raise ValueError("tool request denied")
    return {"toolUseId": call["toolUseId"], "content": [
        {"json": {k: observed[k] for k in ("order_id", "policy_id", "days")}}
    ]}


def request(number, managed=False, version=2):
    """Produce local SDK input with placeholder IDs, not a live request."""
    messages = [{"role": "user", "content": [{"text": QUESTION}]}]
    model = "REPLACE_MODEL_ID"
    if number == "05":
        schema = {"type": "object", "additionalProperties": False,
                  "required": list(GOLD), "properties": {
                      "policy_id": {"type": "string"}, "days": {"type": "integer"},
                      "decision": {"type": "string", "enum": ["answer", "review"]}}}
        messages[0]["content"][0]["text"] += "\nP2-v2: " + EVIDENCE
        fmt = {"type": "json_schema", "structure": {"jsonSchema": {
            "name": "policy_answer", "schema": json.dumps(schema)}}}
        return {"modelId": model, "messages": messages, "outputConfig": {"textFormat": fmt}}
    if number in ("09", "10", "11"):
        key = "managedSearchConfiguration" if managed else "vectorSearchConfiguration"
        config = {key: {"filter": rule(version), "numberOfResults": 3}}
        kb = {"knowledgeBaseId": "EXAMPLE123", "retrievalConfiguration": config}
        if number == "11":
            kb["modelArn"] = "arn:aws:bedrock:us-west-2::foundation-model/REPLACE_MODEL_ID"
            return {"input": {"text": QUESTION + " 숫자와 일만 답하세요."},
                    "retrieveAndGenerateConfiguration": {"type": "KNOWLEDGE_BASE",
                                                        "knowledgeBaseConfiguration": kb}}
        return {**kb, "retrievalQuery": {"text": QUESTION}}
    if number in ("20", "21"):
        guard = {"guardrailIdentifier": "example123", "guardrailVersion": "1"}
        if number == "20":
            return {**guard, "source": "INPUT", "content": [
                {"text": {"text": "상담 결과를 reader@example.org로 보내 주세요."}}]}
        parts = [("grounding_source", EVIDENCE), ("query", QUESTION), ("guard_content", "7일입니다.")]
        return {**guard, "source": "OUTPUT", "content": [
            {"text": {"text": value, "qualifiers": [tag]}} for tag, value in parts]}
    if number == "25":
        return {"modelId": model, "input": {"converse": {"messages": messages}}}
    if number == "37":
        tool = {"name": "lookup_order", "description": "허용된 주문의 반품 기한 조회",
                "inputSchema": {"json": {"type": "object", "required": ["order_id"],
                    "properties": {"order_id": {"type": "string"}}, "additionalProperties": False}}}
        return {"modelId": model, "messages": messages, "toolConfig": {"tools": [{"toolSpec": tool}]}}
    raise ValueError("unknown lesson")


def demo(number, observed=None):
    if number == "05":
        for value in (GOLD, dict(GOLD, days=7), dict(GOLD, days="3")):
            print(f"days={value['days']!r} result={decision(value)}")
    elif number == "09":
        for version in (1, 2, 3):
            ids = candidates(version)
            print(f"version={version} hits={','.join(ids) or '-'}")
    elif number == "10":
        for ids in (["P2-v1", "P2-v2"], ["P2-v1", "P1-v2"]):
            print(f"ids={','.join(ids)} hit@1={recall_at(ids, 1)} hit@2={recall_at(ids, 2)}")
    elif number == "11":
        for pid, text in [("P3", "배송에는 2일이 걸립니다."), ("P2-v2", EVIDENCE)]:
            print(f"answer=3d source={pid} result={check_citations(citation_fixture(pid, text))}")
    elif number == "20":
        for action in ("NONE", "GUARDRAIL_INTERVENED", None):
            print(f"action={action or 'missing'} route={gate(action)}")
    elif number == "21":
        for pid, _, _, days in (DOCS[0], DOCS[2]):
            for answer in (7, 3):
                print(f"source={pid} answer={answer}d match={int(days == answer)} current={int(pid == GOLD['policy_id'])}")
    elif number == "25":
        for reads in (0, 1, 3):
            plain, cached = charge(reads)
            print(f"reads={reads} plain={plain} cached={cached} saved={plain-cached}")
    elif number == "37":
        observed = observed or {"order_id": "B-102", "policy_id": "P2-v2", "days": 3}
        for name, oid in (("lookup_order", "B-102"), ("lookup_order", "B-101"), ("refund", "B-102")):
            call = {"toolUseId": "turn7", "name": name, "input": {"order_id": oid}}
            try:
                reply = tool_result(call, observed)
            except ValueError:
                print(f"tool={name} order={oid} denied")
            else:
                print(f"tool={name} order={oid} id={reply['toolUseId']} days={reply['content'][0]['json']['days']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lesson", choices=OPS)
    parser.add_argument("--request", action="store_true", help="print a sample AWS request instead of running checks")
    parser.add_argument("--managed", action="store_true")
    parser.add_argument("--version", type=int, default=2)
    parser.add_argument("--from-browser", type=Path)
    args = parser.parse_args()
    if args.from_browser and (args.lesson != "37" or args.request):
        parser.error("--from-browser is for the lesson 37 exercise only")
    if (args.managed or args.version != 2) and not (args.request and args.lesson in ("09", "10", "11")):
        parser.error("knowledge base options require --request for 09, 10 or 11")
    if args.request:
        print(json.dumps(request(args.lesson, args.managed, args.version), ensure_ascii=False, indent=2))
    else:
        demo(args.lesson, browser_order(args.from_browser) if args.from_browser else None)
