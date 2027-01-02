#!/usr/bin/env python3
"""온톨로지 기반 AI 에이전트 (최소 구현).

에이전트가 쓰는 도구 4개는 모두 온톨로지에서 만들어집니다.
  describe_ontology  : 클래스·관계·속성 설명 (shop-ontology.ttl 에서 생성)
  sparql_select      : 읽기 전용 SPARQL (SELECT/ASK만, 최대 50행, RDFS 추론 포함)
  list_actions       : 행동 목록 (shop-actions.ttl 에서 생성)
  run_action         : 행동 실행. 실제 변경은 사람이 y 를 눌러야 저장 (--yes 로 생략)

  python3 agent.py --demo "배송이 늦은 주문에 5000원 보상 쿠폰을 발급해줘"   # 모델 없이, 정해진 도구 호출로 흐름 보기 (무료)
  python3 agent.py "배송이 늦은 주문에 5000원 보상 쿠폰을 발급해줘"          # Claude API 사용 (유료, 아래 비용 참고)

환경 변수: ONT_MODEL (기본 claude-opus-5-5), ONT_EFFORT (기본 low), ANTHROPIC_API_KEY 또는 `ant auth login`.
"""
import argparse
import json
import os
import pathlib
import signal
import sys
from types import SimpleNamespace as NS

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import actions  # noqa: E402
from ont import PREFIXES, SHOP, cell, infer, load  # noqa: E402
from rdflib.namespace import OWL, RDF, RDFS  # noqa: E402

MODEL = os.environ.get("ONT_MODEL", "claude-opus-5-5")
EFFORT = os.environ.get("ONT_EFFORT", "low")
PRICE = {  # 100만 토큰당 달러 (입력, 출력). 2026-11 기준 Anthropic API 정가
    "claude-opus-5-5": (4.0, 20.0), "claude-sonnet-5-5": (2.0, 10.0), "claude-haiku-5-5": (0.10, 0.50),
}
MAX_ROWS = 50


# ---------------- 도구 구현 ----------------
def describe_ontology():
    g = load([HERE / "data/shop-ontology.ttl"])
    nm = g.namespace_manager
    lines = ["# 클래스 (객체 유형)"]
    for c in sorted(g.subjects(RDF.type, OWL.Class)):
        sup = [s.n3(nm) for s in g.objects(c, RDFS.subClassOf)]
        lab = g.value(c, RDFS.label)
        lines.append(f"- {c.n3(nm)} '{lab}'" + (f" ⊂ {', '.join(sup)}" if sup else ""))
    lines.append("# 관계 (객체 → 객체)")
    for p in sorted(g.subjects(RDF.type, OWL.ObjectProperty)):
        d, r = g.value(p, RDFS.domain), g.value(p, RDFS.range)
        extra = []
        if (p, RDF.type, OWL.TransitiveProperty) in g:
            extra.append("전이적")
        inv = g.value(p, OWL.inverseOf)
        if inv is not None:
            extra.append(f"{inv.n3(nm)}의 역관계")
        lines.append(f"- {p.n3(nm)} '{g.value(p, RDFS.label)}': {d.n3(nm) if d else '?'} → {r.n3(nm) if r else '?'}"
                     + (f" ({', '.join(extra)})" if extra else ""))
    lines.append("# 속성 (객체 → 값)")
    for p in sorted(g.subjects(RDF.type, OWL.DatatypeProperty)):
        r = g.value(p, RDFS.range)
        com = g.value(p, RDFS.comment)
        lines.append(f"- {p.n3(nm)} '{g.value(p, RDFS.label)}': {r.n3(nm) if r else '?'}" + (f" — {com}" if com else ""))
    lines.append("데이터 IRI 접두사는 ex: (https://example.org/data/), 예: ex:o-1002, ex:c-kim")
    return "\n".join(lines)


def sparql_select(query):
    head = " ".join(l for l in query.splitlines() if not l.strip().upper().startswith("PREFIX")).strip().upper()
    if not (head.startswith("SELECT") or head.startswith("ASK")):
        return "거절: 읽기 전용 도구입니다. SELECT 또는 ASK만 쓸 수 있습니다. 변경은 run_action을 쓰세요."
    g = infer(load([actions.state_file(), HERE / "data/shop-ontology.ttl"]), "rdfs")
    try:
        res = g.query(query, initNs=PREFIXES)
    except Exception as e:  # noqa: BLE001  모델에게 오류 문장을 그대로 돌려줘 스스로 고치게 함
        return f"SPARQL 오류: {e}"
    if res.type == "ASK":
        return str(res.askAnswer)
    cols = [str(v) for v in res.vars]
    rows = [[cell(r[c], g) for c in cols] for r in res]
    out = [" | ".join(cols)] + [" | ".join(r) for r in rows[:MAX_ROWS]]
    if len(rows) > MAX_ROWS:
        out.append(f"... {len(rows) - MAX_ROWS}행 생략 (조건을 좁히세요)")
    out.append(f"({len(rows)}행)")
    return "\n".join(out)


def run_action(action, params, dry_run, approve):
    raw = {p["name"]: p["value"] for p in params}
    if not dry_run:
        ok, preview = actions.run(action, raw, dry_run=True, actor="agent")
        if not ok:
            return f"거절 {preview}"
        print(f"\n[승인 요청] {action} {raw}\n{preview}")
        if not approve():
            return "사람이 거절했습니다. 저장하지 않았습니다."
    ok, msg = actions.run(action, raw, dry_run=dry_run, actor=f"agent:{MODEL}")
    return ("성공 " if ok else "거절 ") + msg


TOOLS = [
    {"name": "describe_ontology", "strict": True,
     "description": "업무 온톨로지의 클래스·관계·속성을 설명한다. 질의를 쓰기 전에 먼저 호출한다.",
     "input_schema": {"type": "object", "properties": {}, "required": [], "additionalProperties": False}},
    {"name": "sparql_select", "strict": True,
     "description": "읽기 전용 SPARQL SELECT/ASK. shop:, ex:, rdf:, rdfs:, xsd: 접두사는 이미 선언됨. 하위 클래스·domain/range 추론이 적용된다. 기준일은 2026-12-05.",
     "input_schema": {"type": "object", "properties": {"query": {"type": "string"}},
                      "required": ["query"], "additionalProperties": False}},
    {"name": "list_actions", "strict": True,
     "description": "데이터를 바꿀 수 있는 행동 목록과 입력 형식. 데이터 변경은 행동으로만 가능하다.",
     "input_schema": {"type": "object", "properties": {}, "required": [], "additionalProperties": False}},
    {"name": "run_action", "strict": True,
     "description": "행동을 실행한다. 먼저 dry_run=true 로 미리보기한 뒤 dry_run=false 로 실행한다. 실행 조건·검증에 실패하면 거절 사유를 돌려준다. order 같은 개체 입력은 o-1002 형식.",
     "input_schema": {"type": "object", "properties": {
         "action": {"type": "string"},
         "params": {"type": "array", "items": {"type": "object", "properties": {
             "name": {"type": "string"}, "value": {"type": "string"}},
             "required": ["name", "value"], "additionalProperties": False}},
         "dry_run": {"type": "boolean"}},
         "required": ["action", "params", "dry_run"], "additionalProperties": False}},
]

SYSTEM = """너는 온라인 상점 운영 에이전트다. 사실은 반드시 도구로 확인하고, 추측으로 답하지 않는다.
순서: describe_ontology로 용어를 확인 → sparql_select로 대상을 찾음 → list_actions로 가능한 행동 확인 →
run_action dry_run=true로 미리보기 → dry_run=false로 실행. 행동이 거절되면 사유를 그대로 보고한다.
마지막에 무엇을 확인했고 무엇을 바꿨는지 한국어로 짧게 정리한다."""


def execute(name, args, approve):
    if name == "describe_ontology":
        return describe_ontology()
    if name == "sparql_select":
        return sparql_select(args["query"])
    if name == "list_actions":
        return actions.describe_actions()
    if name == "run_action":
        return run_action(args["action"], args["params"], args["dry_run"], approve)
    return f"없는 도구: {name}"


# ---------------- 에이전트 루프 ----------------
def loop(user_input, call_model, approve, max_turns=12):
    messages = [{"role": "user", "content": user_input}]
    usage = [0, 0]
    for _ in range(max_turns):
        resp = call_model(messages)
        usage[0] += resp.usage.input_tokens
        usage[1] += resp.usage.output_tokens
        if resp.stop_reason == "refusal":
            print("[모델이 요청을 거절했습니다]")
            break
        for b in resp.content:
            if b.type == "text" and b.text.strip():
                print(f"\n[에이전트] {b.text.strip()}")
        if resp.stop_reason != "tool_use":
            break
        messages.append({"role": "assistant", "content": resp.content})
        results = []
        for b in resp.content:
            if b.type != "tool_use":
                continue
            print(f"\n[도구 호출] {b.name} {json.dumps(b.input, ensure_ascii=False)}")
            out = execute(b.name, b.input, approve)
            print("\n".join("  │ " + l for l in out.splitlines()[:25]))
            results.append({"type": "tool_result", "tool_use_id": b.id, "content": out})
        messages.append({"role": "user", "content": results})
    return usage


def claude_caller():
    import anthropic
    client = anthropic.Anthropic()

    def call(messages):
        kwargs = dict(model=MODEL, max_tokens=16000, system=SYSTEM, tools=TOOLS, messages=messages,
                      output_config={"effort": EFFORT})
        if MODEL in ("claude-opus-5-5", "claude-sonnet-5-5"):
            # 안전 분류기가 거절하면 서버가 다른 모델로 다시 시도 (Anthropic 권장 기본값)
            return client.beta.messages.create(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kwargs)
        return client.messages.create(**kwargs)
    return call


def demo_caller(user_input):
    """모델 대신 정해진 순서로 도구를 부르는 가짜 모델. 루프·도구·승인 흐름을 무료로 확인합니다."""
    amount = "".join(ch for ch in user_input if ch.isdigit()) or "5000"
    find = ("SELECT ?order ?customer ?promised WHERE {\n"
            "  ?order a shop:Order ; shop:status \"SHIPPED\" ; shop:placedBy ?customer ; shop:shippedAs ?s .\n"
            "  ?s shop:promisedDate ?promised .\n"
            "  FILTER NOT EXISTS { ?s shop:deliveredDate ?d }\n"
            "  FILTER (?promised < \"2026-12-05\"^^xsd:date) }")
    script = [
        [("text", "먼저 온톨로지에서 주문·배송 용어를 확인합니다."), ("tool", "describe_ontology", {})],
        [("text", "약속 배송일이 지났는데 배송 완료 기록이 없는 주문을 찾습니다."), ("tool", "sparql_select", {"query": find})],
        [("tool", "list_actions", {})],
        [("tool", "run_action", {"action": "IssueDelayCoupon", "params": [{"name": "order", "value": "o-1002"}, {"name": "amount", "value": amount}], "dry_run": True})],
        [("tool", "run_action", {"action": "IssueDelayCoupon", "params": [{"name": "order", "value": "o-1002"}, {"name": "amount", "value": amount}], "dry_run": False})],
        [("text", f"정리: 지연 주문 ex:o-1002(고객 ex:c-lee)를 찾아 {amount}원 쿠폰 발급을 요청했습니다. 결과는 위 도구 응답과 같습니다.")],
    ]
    step = iter(script)

    def call(messages):
        blocks = []
        for i, item in enumerate(next(step)):
            if item[0] == "text":
                blocks.append(NS(type="text", text=item[1]))
            else:
                blocks.append(NS(type="tool_use", id=f"demo_{len(messages)}_{i}", name=item[1], input=item[2]))
        stop = "tool_use" if any(b.type == "tool_use" for b in blocks) else "end_turn"
        return NS(content=blocks, stop_reason=stop, usage=NS(input_tokens=0, output_tokens=0))
    return call


def main():
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)  # `| head` 로 잘라도 오류 없이
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("request", nargs="?")
    ap.add_argument("--describe", action="store_true", help="describe_ontology 도구 결과만 출력")
    ap.add_argument("--sparql", metavar="QUERY", help="sparql_select 도구를 직접 실행")
    ap.add_argument("--tools", action="store_true", help="모델에 보내는 도구 정의(JSON) 출력")
    ap.add_argument("--demo", action="store_true", help="모델 없이 정해진 도구 호출로 실행 (무료)")
    ap.add_argument("--yes", action="store_true", help="실제 변경도 묻지 않고 승인")
    ap.add_argument("--deny", action="store_true", help="실제 변경 요청을 모두 거절 (승인 흐름 확인용)")
    a = ap.parse_args()
    if a.describe:
        print(describe_ontology())
        return
    if a.sparql:
        print(sparql_select(a.sparql))
        return
    if a.tools:
        print(json.dumps(TOOLS, ensure_ascii=False, indent=1))
        return
    if not a.request:
        ap.error("요청 문장이 필요합니다")

    def approve():
        if a.deny:
            print("[사람] 거절 (--deny)")
            return False
        if a.yes:
            print("[사람] 승인 (--yes)")
            return True
        if not sys.stdin.isatty():
            print("[사람] 입력할 터미널이 없어 거절 (승인하려면 --yes)")
            return False
        return input("승인하려면 y: ").strip().lower() == "y"

    caller = demo_caller(a.request) if a.demo else claude_caller()
    inp, out = loop(a.request, caller, approve)
    if not a.demo:
        pi, po = PRICE.get(MODEL, (0, 0))
        print(f"\n[사용량] 입력 {inp:,} 토큰, 출력 {out:,} 토큰 ≈ ${inp / 1e6 * pi + out / 1e6 * po:.4f} ({MODEL})")


if __name__ == "__main__":
    main()
