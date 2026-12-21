#!/usr/bin/env python3
"""온톨로지 LAB 공용 CLI (rdflib · owlrl · pyshacl).

사용 예(코스 폴더 ai-agents/ontology/labs 에서):
  python3 ont.py stats   data/shop-ontology.ttl data/shop-data.ttl
  python3 ont.py query   data/*.ttl -q 'SELECT ?n WHERE { ?p shop:name ?n }'
  python3 ont.py query   data/*.ttl --infer rdfs -f queries/customers.rq
  python3 ont.py infer   data/shop-ontology.ttl data/shop-data.ttl --profile owl --show 10
  python3 ont.py validate data/shop-data.ttl --ontology data/shop-ontology.ttl --shapes data/shop-shapes.ttl
  python3 ont.py update  data/shop-data.ttl -u 'DELETE ... INSERT ... WHERE ...' -o /tmp/out.ttl
  python3 ont.py convert data/shop-data.ttl --to nt

여러 파일은 한 그래프로 합쳐 읽습니다. 질의에는 shop:, ex:, rdf:, rdfs:, owl:, xsd:, sh:, prov: 접두사가 미리 선언됩니다.
"""
import argparse
import signal
import sys
import time
import unicodedata

from rdflib import Graph, Literal, Namespace
from rdflib.namespace import OWL, RDF, RDFS, XSD

SHOP = Namespace("https://example.org/shop#")
EX = Namespace("https://example.org/data/")
SH = Namespace("http://www.w3.org/ns/shacl#")
PROV = Namespace("http://www.w3.org/ns/prov#")
PREFIXES = {"shop": SHOP, "ex": EX, "rdf": RDF, "rdfs": RDFS, "owl": OWL, "xsd": XSD, "sh": SH, "prov": PROV}


def load(paths):
    g = Graph()
    for k, v in PREFIXES.items():
        g.bind(k, v)
    for p in paths:
        try:
            g.parse(p)
        except Exception as e:  # noqa: BLE001  문법 오류를 줄 번호와 함께 짧게 안내
            why = getattr(e, "_why", None) or str(e)
            line = getattr(e, "lines", None)
            where = f" {line + 1}번째 줄 근처" if isinstance(line, int) else ""
            sys.exit(f"파싱 오류: {p}{where}: {why}")
    return g


def infer(g, profile):
    """profile: none | rdfs | owl. 원본 그래프에 추론 결과를 더한 새 그래프를 돌려줍니다."""
    if profile == "none":
        return g
    import owlrl
    out = Graph()
    for k, v in PREFIXES.items():
        out.bind(k, v)
    for t in g:
        out.add(t)
    sem = owlrl.RDFS_Semantics if profile == "rdfs" else owlrl.OWLRL_Semantics
    owlrl.DeductiveClosure(sem, axiomatic_triples=False, datatype_axioms=False).expand(out)
    # OWL RL이 찾은 모순(예: 서로소 클래스에 동시에 속함)은 따로 알려 주고 그래프에서는 뺍니다
    err = Namespace("http://www.daml.org/2002/03/agents/agent-ont#")
    for m in sorted(str(x) for x in out.objects(None, err.error)):
        print(f"[추론 모순] {m}", file=sys.stderr)
    for b in list(out.subjects(RDF.type, err.ErrorMessage)):
        out.remove((b, None, None))
    # 학습에 방해되는 자명한 결과는 지웁니다: 리터럴이 주어인 트리플, x sameAs x, x a owl:Thing
    for t in list(out):
        s, p, o = t
        if isinstance(s, Literal) or (p == OWL.sameAs and s == o) or (p == RDF.type and o in (OWL.Thing, RDFS.Resource)):
            out.remove(t)
    return out


def short(term, g):
    try:
        return term.n3(g.namespace_manager)
    except Exception:  # noqa: BLE001
        return str(term)


def width(text):
    """한글처럼 두 칸을 차지하는 글자를 2로 세어 표 정렬을 맞춥니다."""
    return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in text)


def pad(text, w):
    return text + " " * (w - width(text))


def cell(v, g):
    if v is None:
        return ""
    return str(v) if isinstance(v, Literal) else short(v, g)


def print_rows(res, g):
    if res.type == "ASK":
        print(res.askAnswer)
        return
    if res.type == "CONSTRUCT" or res.type == "DESCRIBE":
        for k, v in PREFIXES.items():
            res.graph.bind(k, v, replace=True)
        print(res.graph.serialize(format="turtle").strip())
        return
    cols = [str(v) for v in res.vars]
    rows = [[cell(r[c], g) for c in cols] for r in res]
    widths = [max([width(c)] + [width(row[i]) for row in rows]) for i, c in enumerate(cols)]
    print(" | ".join(pad(c, w) for c, w in zip(cols, widths)).rstrip())
    print("-+-".join("-" * w for w in widths))
    for row in rows:
        print(" | ".join(pad(v, w) for v, w in zip(row, widths)).rstrip())
    print(f"({len(rows)}행)")


def cmd_stats(a):
    g = load(a.files)
    print(f"트리플 {len(g)}개")
    for label, q in [
        ("클래스", "SELECT (COUNT(DISTINCT ?c) AS ?n) { ?c a owl:Class }"),
        ("관계(ObjectProperty)", "SELECT (COUNT(DISTINCT ?p) AS ?n) { ?p a owl:ObjectProperty }"),
        ("값(DatatypeProperty)", "SELECT (COUNT(DISTINCT ?p) AS ?n) { ?p a owl:DatatypeProperty }"),
        ("타입이 적힌 개체", "SELECT (COUNT(DISTINCT ?s) AS ?n) { ?s a ?c . ?c a owl:Class }"),
    ]:
        print(f"{label}: {list(g.query(q, initNs=PREFIXES))[0][0]}")


def cmd_query(a):
    t = time.perf_counter()  # --time 은 추론 시간까지 포함
    g = infer(load(a.files), a.infer)
    q = open(a.file, encoding="utf-8").read() if a.file else a.q
    try:
        res = g.query(q, initNs=PREFIXES)
        print_rows(res, g)
    except RecursionError:
        sys.exit("질의 실패: 경로식이 너무 깊습니다 (rdflib는 재귀로 경로를 따라가서 약 1,000단계에서 멈춤). "
                 "시작점을 고정하거나 길이를 제한하거나, Fuseki 같은 서버 엔진을 쓰세요.")
    if a.time:
        print(f"시간 {1000 * (time.perf_counter() - t):.1f} ms (읽기·추론·질의), 그래프 {len(g)} 트리플", file=sys.stderr)


def cmd_infer(a):
    g = load(a.files)
    before = set(g)
    t0 = time.perf_counter()
    out = infer(g, a.profile)
    sec = time.perf_counter() - t0
    new = [t for t in out if t not in before]
    print(f"원본 {len(before)} → 추론 후 {len(out)} (+{len(new)}), {sec:.2f}초")
    focus = [t for t in new if (a.all or str(t[0]).startswith(str(EX)))
             and (a.only is None or short(t[1], out) == a.only)]
    focus.sort(key=lambda t: (short(t[1], out), short(t[0], out), short(t[2], out)))
    for s, p, o in focus[: a.show]:
        print(f"  + {short(s, out)} {short(p, out)} {short(o, out)}")
    if a.output:
        out.serialize(a.output, format="turtle")
        print(f"저장: {a.output}")


def cmd_validate(a):
    from pyshacl import validate
    data = load(a.files)
    ont = load(a.ontology) if a.ontology else None
    conforms, report, _ = validate(data, shacl_graph=load([a.shapes]), ont_graph=ont,
                                   inference=a.inference, advanced=True, allow_warnings=True)
    print("통과" if conforms else "위반 있음")
    q = """SELECT ?focus ?path ?msg ?val WHERE {
             ?r a sh:ValidationResult ; sh:focusNode ?focus ; sh:resultMessage ?msg .
             OPTIONAL { ?r sh:resultPath ?path } OPTIONAL { ?r sh:value ?val } }
             ORDER BY ?focus ?path ?msg ?val"""
    for f, p, m, v in report.query(q, initNs=PREFIXES):
        print(f"  - {short(f, data)} {'' if p is None else short(p, data)} : {m}" + ("" if v is None else f" (값 {v})"))
    sys.exit(0 if conforms else 1)


def cmd_update(a):
    g = load(a.files)
    before = len(g)
    u = open(a.file, encoding="utf-8").read() if a.file else a.u
    g.update(u, initNs=PREFIXES)
    print(f"트리플 {before} → {len(g)}")
    if a.output:
        g.serialize(a.output, format="turtle")
        print(f"저장: {a.output}")


def cmd_convert(a):
    g = load(a.files)
    sys.stdout.write(g.serialize(format=a.to))


def main():
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)  # `| head` 로 잘라도 오류 없이 끝나게
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("stats"); s.add_argument("files", nargs="+"); s.set_defaults(fn=cmd_stats)

    s = sub.add_parser("query"); s.add_argument("files", nargs="+")
    s.add_argument("-q"); s.add_argument("-f", "--file")
    s.add_argument("--infer", choices=["none", "rdfs", "owl"], default="none")
    s.add_argument("--time", action="store_true"); s.set_defaults(fn=cmd_query)

    s = sub.add_parser("infer"); s.add_argument("files", nargs="+")
    s.add_argument("--profile", choices=["rdfs", "owl"], default="rdfs")
    s.add_argument("--show", type=int, default=20); s.add_argument("--only", help="이 술어만 표시. 예: rdf:type")
    s.add_argument("--all", action="store_true", help="스키마(shop:·owl:)에 대한 추론도 표시")
    s.add_argument("-o", "--output"); s.set_defaults(fn=cmd_infer)

    s = sub.add_parser("validate"); s.add_argument("files", nargs="+")
    s.add_argument("--shapes", required=True); s.add_argument("--ontology", nargs="*")
    s.add_argument("--inference", choices=["none", "rdfs", "owlrl"], default="rdfs")
    s.set_defaults(fn=cmd_validate)

    s = sub.add_parser("update"); s.add_argument("files", nargs="+")
    s.add_argument("-u"); s.add_argument("-f", "--file"); s.add_argument("-o", "--output")
    s.set_defaults(fn=cmd_update)

    s = sub.add_parser("convert"); s.add_argument("files", nargs="+")
    s.add_argument("--to", default="nt", choices=["nt", "turtle", "xml", "json-ld", "trig"])
    s.set_defaults(fn=cmd_convert)

    a = ap.parse_args()
    if a.cmd in ("query",) and not (a.q or a.file):
        ap.error("-q 또는 -f 가 필요합니다")
    if a.cmd == "update" and not (a.u or a.file):
        ap.error("-u 또는 -f 가 필요합니다")
    a.fn(a)


if __name__ == "__main__":
    main()
