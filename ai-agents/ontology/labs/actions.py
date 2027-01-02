#!/usr/bin/env python3
"""온톨로지에 정의된 행동(Action)을 검사하고 실행합니다.

  python3 actions.py reset                                   # 작업 그래프를 원본 데이터로 초기화
  python3 actions.py list                                    # 행동 목록 (data/shop-actions.ttl)
  python3 actions.py run IssueDelayCoupon order=o-1002 amount=5000 --dry-run
  python3 actions.py run IssueDelayCoupon order=o-1002 amount=5000
  python3 actions.py audit                                   # 누가 언제 무엇을 했나 (PROV-O)

실행 순서: 입력 타입 확인 → 실행 조건(ASK) → 사본에 변경(UPDATE) → SHACL 검증 → 저장 + 감사 기록.
하나라도 실패하면 작업 그래프는 바뀌지 않습니다. 작업 파일 위치는 $ONT_STATE (기본 /tmp/ont-lab).
기준일은 $ONT_TODAY (기본 2026-12-05)라서 언제 실행해도 결과가 같습니다.
행동 정의 파일은 $ONT_ACTIONS 로 바꿀 수 있습니다 (기본 data/shop-actions.ttl).
"""
import datetime as dt
import logging
import os
import pathlib
import signal
import shutil
import sys

from rdflib import BNode, Graph, Literal, URIRef
from rdflib.namespace import RDF, RDFS, XSD

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from ont import EX, PREFIXES, PROV, SH, SHOP, load  # noqa: E402

logging.getLogger("rdflib.term").setLevel(logging.CRITICAL)  # 잘못된 숫자 입력 경고는 우리가 직접 안내

DATA = HERE / "data"
STATE = pathlib.Path(os.environ.get("ONT_STATE", "/tmp/ont-lab"))
TODAY = os.environ.get("ONT_TODAY", "2026-12-05")
ACTOR = os.environ.get("ONT_ACTOR", "human:" + os.environ.get("USER", "lab"))


def state_file():
    return STATE / "state.ttl"


def reset():
    STATE.mkdir(parents=True, exist_ok=True)
    shutil.copy(DATA / "shop-data.ttl", state_file())
    (STATE / "audit.ttl").write_text("@prefix prov: <http://www.w3.org/ns/prov#> .\n", encoding="utf-8")
    print(f"초기화: {state_file()}")


def graphs():
    if not state_file().exists():
        reset()
    data = load([state_file()])
    ont = load([DATA / "shop-ontology.ttl"])
    acts = load([os.environ.get("ONT_ACTIONS", DATA / "shop-actions.ttl")])
    return data, ont, acts


def action_defs(acts):
    out = {}
    for a in acts.subjects(RDF.type, SHOP.Action):
        params = []
        for p in acts.objects(a, SHOP.parameter):
            params.append({
                "name": str(acts.value(p, SHOP.paramName)),
                "class": acts.value(p, SHOP.paramClass),
                "datatype": acts.value(p, SHOP.paramDatatype),
            })
        out[a.split("#")[-1]] = {
            "iri": a,
            "label": str(acts.value(a, RDFS.label)),
            "comment": str(acts.value(a, RDFS.comment)),
            "params": sorted(params, key=lambda x: x["name"]),
            "pre": str(acts.value(a, SHOP.precondition)),
            "effect": str(acts.value(a, SHOP.effect)),
        }
    return dict(sorted(out.items()))


def describe_actions():
    _, _, acts = graphs()
    lines = []
    for name, d in action_defs(acts).items():
        ps = ", ".join(f"{p['name']}:{(p['class'] or p['datatype']).n3(acts.namespace_manager)}" for p in d["params"])
        lines.append(f"{name}({ps}) — {d['label']}. {d['comment']}")
    return "\n".join(lines)


def bind_params(d, raw, data, ont):
    """문자열 입력을 RDF 값으로 바꾸고 타입을 확인합니다(스키마 추론 포함). 실패하면 ValueError."""
    from ont import infer
    typed = infer(data + ont, "rdfs")
    out = {}
    for p in d["params"]:
        if p["name"] not in raw:
            raise ValueError(f"입력 누락: {p['name']}")
        v = str(raw[p["name"]])
        if p["class"] is not None:
            node = URIRef(v) if v.startswith("http") else EX[v.removeprefix("ex:")]
            if (node, RDF.type, p["class"]) not in typed:
                raise ValueError(f"{p['name']}={v} 는 {p['class'].n3(data.namespace_manager)} 가 아닙니다")
            out[p["name"]] = node
        else:
            lit = Literal(v, datatype=p["datatype"])
            if lit.ill_typed:
                raise ValueError(f"{p['name']}={v} 는 {p['datatype'].n3(data.namespace_manager)} 형식이 아닙니다")
            out[p["name"]] = lit
    extra = set(raw) - {p["name"] for p in d["params"]}
    if extra:
        raise ValueError(f"알 수 없는 입력: {', '.join(sorted(extra))}")
    return out


def run(name, raw, dry_run=False, actor=ACTOR):
    """행동 하나를 실행하고 (성공 여부, 설명)을 돌려줍니다. 에이전트도 이 함수를 그대로 부릅니다."""
    from pyshacl import validate
    data, ont, acts = graphs()
    defs = action_defs(acts)
    if name not in defs:
        return False, f"없는 행동: {name}. 가능한 행동: {', '.join(defs)}"
    d = defs[name]
    try:
        b = bind_params(d, raw, data, ont)
    except ValueError as e:
        return False, f"입력 거절: {e}"
    b["today"] = Literal(TODAY, datatype=XSD.date)

    if not data.query(d["pre"], initNs=PREFIXES, initBindings=b).askAnswer:
        return False, f"실행 조건 불충족: {d['comment']}"

    work = Graph()
    for k, v in PREFIXES.items():
        work.bind(k, v)
    for t in data:
        work.add(t)
    before = set(work)
    work.update(d["effect"], initNs=PREFIXES, initBindings=b)
    added = [t for t in work if t not in before]
    removed = [t for t in before if t not in work]

    ok, report, _ = validate(work, shacl_graph=load([DATA / "shop-shapes.ttl"]), ont_graph=ont,
                             inference="rdfs", advanced=True)
    diff = [f"  + {' '.join(x.n3(work.namespace_manager) for x in t)}" for t in sorted(added)]
    diff += [f"  - {' '.join(x.n3(work.namespace_manager) for x in t)}" for t in sorted(removed)]
    if not ok:
        msgs = sorted({str(m) for m in report.objects(None, SH.resultMessage)})
        return False, "검증 실패, 저장 안 함:\n" + "\n".join(f"  - {m}" for m in msgs)
    if dry_run:
        return True, "미리보기(저장 안 함):\n" + "\n".join(diff)

    work.serialize(state_file(), format="turtle")
    audit = Graph()
    audit.parse(STATE / "audit.ttl")
    act = BNode()
    audit.add((act, RDF.type, PROV.Activity))
    audit.add((act, PROV.used, d["iri"]))
    audit.add((act, PROV.wasAssociatedWith, Literal(actor)))
    audit.add((act, PROV.startedAtTime, Literal(dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds"), datatype=XSD.dateTime)))
    for k, v in sorted(raw.items()):
        audit.add((act, RDFS.comment, Literal(f"{k}={v}")))
    audit.add((act, SHOP.triplesAdded, Literal(len(added))))
    audit.add((act, SHOP.triplesRemoved, Literal(len(removed))))
    audit.serialize(STATE / "audit.ttl", format="turtle")
    return True, "저장 완료:\n" + "\n".join(diff)


def show_audit():
    g = Graph()
    g.parse(STATE / "audit.ttl")
    q = """SELECT ?t ?who ?act (GROUP_CONCAT(?c; separator=" ") AS ?args) ?add ?del WHERE {
             ?a a prov:Activity ; prov:startedAtTime ?t ; prov:wasAssociatedWith ?who ; prov:used ?act ;
                shop:triplesAdded ?add ; shop:triplesRemoved ?del .
             OPTIONAL { ?a rdfs:comment ?c } } GROUP BY ?t ?who ?act ?add ?del ORDER BY ?t"""
    rows = list(g.query(q, initNs=PREFIXES))
    for t, who, act, args, add, dele in rows:
        print(f"{str(t)[:19]}  {who:<22} {act.split('#')[-1]:<17} {args:<28} +{add} -{dele}")
    print(f"({len(rows)}건)")


def main(argv):
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd = argv[0]
    if cmd == "reset":
        reset()
    elif cmd == "list":
        print(describe_actions())
    elif cmd == "audit":
        show_audit()
    elif cmd == "run":
        name = argv[1]
        raw = dict(x.split("=", 1) for x in argv[2:] if "=" in x)
        ok, msg = run(name, raw, dry_run="--dry-run" in argv)
        print(("성공 " if ok else "거절 ") + msg)
        return 0 if ok else 1
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
