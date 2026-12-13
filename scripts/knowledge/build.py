"""Pages와 같은 카탈로그를 사용해 공개 경로와 검증된 그래프를 생성한다."""
from datetime import datetime, timezone
import hashlib
import json
import os
import re
import subprocess

from rdflib import Graph, Literal, Namespace, RDF, RDFS, SKOS, URIRef, XSD
from pyshacl import validate

from .source import BASE, REPO, ROLES, ROOT, SOURCE, candidates, page, paths, require

HOME = BASE + "knowledge/"
PUBLIC = HOME + "v1/"
K = Namespace(PUBLIC + "ontology.ttl#")
DIST = ROOT / "dist/knowledge/v1"
DOWNLOADS = {
    "manifest.json": "배포 버전, 파일 크기, SHA-256",
    "concepts.json": "개념과 별칭, 추천 순서, 실습 근거",
    "ontology.ttl": "클래스와 관계 정의",
    "knowledge-graph.ttl": "학습 지식 그래프 · Turtle",
    "knowledge.jsonld": "같은 그래프 · JSON-LD",
    "validation-report.json": "검사 결과와 근거 링크 보완 대상",
}


def revision():
    sha = os.environ.get("GITHUB_SHA")
    if not sha:
        try:
            sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                          stderr=subprocess.DEVNULL, text=True).strip()
        except (OSError, subprocess.CalledProcessError):
            require(not os.getenv("GITHUB_ACTIONS"), "배포 커밋이 필요합니다.")
            return "main"  # Git 기록 없는 소스 압축본으로 로컬 미리보기
    require(re.fullmatch("[0-9a-f]{40}", sha), "올바르지 않은 커밋 ID")
    return sha


def concept_id(key):
    return URIRef(HOME + "#" + key)


def build_graph(data, catalog, terms, sha):
    graph = Graph()
    graph.bind("k", K)
    graph.bind("skos", SKOS)
    blob = REPO + "blob/" + sha + "/"

    def add(subject, prop, obj):
        graph.add((subject, prop, obj))

    def label(node, value):
        add(node, RDFS.label, Literal(value, lang="ko"))

    labs, routes = {}, {}
    for lab in catalog["labs"]:
        node = labs[lab["key"]] = URIRef(blob + lab["key"] + "/labs/lab.yaml")
        add(node, RDF.type, K.Lab)
        label(node, lab["title"])
        add(node, K.labLevel, Literal(lab["level"], lang="ko"))
    for route in catalog["routes"]:
        node = routes[route["key"]] = URIRef(page(route["entry"]))
        add(node, RDF.type, K.Route)
        label(node, route["title"])
        add(node, K.question, Literal(route["question"], lang="ko"))
        if route["lab"]:
            add(node, K.usesLab, labs[route["lab"]])
    for lesson in catalog["lessons"]:
        file = lesson["file"]
        node = URIRef(page(file))
        add(node, RDF.type, K.Lesson)
        add(node, RDF.type, K.Document)
        label(node, lesson["title"])
        add(node, K.source, URIRef(blob + file))
        if lesson["key"] in routes:
            add(node, K.inRoute, routes[lesson["key"]])
        for term in sorted(terms[file]):
            add(node, K.candidateTerm, Literal(term))

    for c in data["concepts"]:
        topic = concept_id(c["id"])
        add(topic, RDF.type, SKOS.Concept)
        add(topic, SKOS.prefLabel, Literal(c["label"], lang="ko"))
        for alias in c["aliases"]:
            add(topic, SKOS.altLabel, Literal(alias))
        for parent in c.get("requires", []):
            add(topic, K.requiresConcept, concept_id(parent))
        add(topic, K.question, Literal(c["question"], lang="ko"))
        add(topic, K.boundary, Literal(c["boundary"], lang="ko"))
        if "limitSource" in c:
            add(topic, K.limitSource, URIRef(c["limitSource"]))
        for position, step in enumerate(c["steps"], 1):
            node = URIRef(PUBLIC + f"knowledge-graph.ttl#{c['id']}-{position}")
            role, doc = K[step["role"]], URIRef(step["url"])
            add(doc, RDF.type, K.Document)
            label(doc, step["title"])
            add(doc, role, topic)
            if "reference" in c:
                add(doc, K.cites, URIRef(c["reference"]))
            add(topic, K.step, node)
            add(node, RDF.type, K.Step)
            add(node, K.document, doc)
            add(node, K.role, role)
            add(node, K.position, Literal(position))
            add(node, K.point, Literal(step["point"], lang="ko"))
            add(node, K.source, URIRef(step["source"]))
            if proof := step.get("check"):
                evidence = URIRef(str(node) + "-evidence")
                add(node, K.evidence, evidence)
                add(evidence, RDF.type, K.Evidence)
                add(evidence, K.source, URIRef(proof["source"]))
                add(evidence, K.scope, Literal(proof["scope"], lang="ko"))
                add(evidence, K.observedOn, Literal(proof["asOf"], datatype=XSD.date))
                add(evidence, K.result, Literal(proof["result"], lang="ko"))
                if "code" in proof:
                    add(evidence, K.code, URIRef(proof["code"]))
    return graph


def verify(graph, ontology, data):
    # RDF 어휘 누락과 출력 형식 간 정보 유실도 배포 전에 확인한다.
    for prop in set(graph.predicates()):
        if str(prop).startswith(str(K)):
            require((prop, RDF.type, RDF.Property) in ontology, f"속성 정의 누락 {prop}")
    for cls in set(graph.objects(None, RDF.type)):
        if str(cls).startswith(str(K)):
            require((cls, RDF.type, RDFS.Class) in ontology, f"클래스 정의 누락 {cls}")
    shapes = Graph().parse(SOURCE / "shapes.ttl", format="turtle")
    conforms, _, report = validate(graph, shacl_graph=shapes, inference="none")
    require(conforms, report)
    query = (SOURCE / "queries/path.rq").read_text(encoding="utf-8")
    results = list(graph.query(query))
    require(len(results) == sum(len(c["steps"]) for c in data["concepts"]), "학습 경로 질의 결과 불일치")
    for name, fmt in (("knowledge-graph.ttl", "turtle"), ("knowledge.jsonld", "json-ld")):
        graph.serialize(destination=DIST / name, format=fmt, encoding="utf-8")
        restored = Graph().parse(DIST / name, format=fmt)
        # 이 데이터에는 익명 노드가 없어 각 트리플을 직접 대조할 수 있다.
        require(len(graph) == len(restored) and all(t in restored for t in graph), f"{name} 재검사 실패")


def landing(data):
    names = {c["id"]: c["label"] for c in data["concepts"]}
    lines = []
    for c in data["concepts"]:
        lines.extend([f'<a id="{c["id"]}"></a>', "", "## " + c["label"], "",
                      "**" + c["question"] + "**", ""])
        if c.get("requires"):
            lines.extend(["먼저 읽기 · " + " · ".join(f"[{names[k]}](#{k})" for k in c["requires"]), ""])
        for step in c["steps"]:
            title = step["title"].replace("[", r"\[").replace("]", r"\]")
            link = "../" + step["url"].removeprefix(BASE).rstrip("/") + ".md"
            lines.append(f"- **{ROLES[step['role']]}** · [{title}]({link})  ")
            lines.append("  " + step["point"])
            if proof := step.get("check"):
                lines[-1] += "  "
                links = f"[실습 결과]({proof['source']})"
                if "code" in proof:
                    links += f" · [코드]({proof['code']})"
                lines.append(f"  {links} · {proof['scope']} · {proof['asOf']}  ")
                lines.append("  " + proof["result"])
        lines.extend(["", "**적용 범위**　" + c["boundary"], ""])
        if "limitSource" in c:
            lines.extend([f"[검증 범위 확인]({c['limitSource']})", ""])
        if "reference" in c:
            lines.extend([f"[공식 문서]({c['reference']})", ""])
    downloads = "\n".join(f"- [{title}](v1/{name})" for name, title in DOWNLOADS.items())
    template = (SOURCE / "index.md").read_text(encoding="utf-8")
    require("<!-- paths -->" in template and "<!-- downloads -->" in template, "목록 삽입 위치 누락")
    return template.replace("<!-- paths -->", "\n".join(lines)).replace("<!-- downloads -->", downloads)


def publish(out, catalog):
    sha = revision()
    data = paths(catalog, sha)
    terms = candidates(catalog)
    graph = build_graph(data, catalog, terms, sha)
    DIST.mkdir(parents=True, exist_ok=True)
    ontology = Graph().parse(SOURCE / "ontology.ttl", format="turtle")
    verify(graph, ontology, data)

    def save(name, obj):
        (DIST / name).write_bytes((json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode())

    missing = sorted(x["key"] for x in catalog["labs"] if x["measured"] and not x["evidence"])
    counts = dict(concepts=len(data["concepts"]), steps=sum(len(x["steps"]) for x in data["concepts"]),
                  lessons=len(terms), lessonsWithCandidateTerms=sum(bool(x) for x in terms.values()),
                  routes=len(catalog["routes"]), labs=len(catalog["labs"]), triples=len(graph))
    save("concepts.json", data)
    save("validation-report.json", dict(conforms=True, sourceCommit=sha, counts=counts,
         checks=["sources", "prerequisites", "SHACL", "SPARQL", "Turtle", "JSON-LD"],
         measuredLabsWithoutEvidenceLink=missing))
    (DIST / "ontology.ttl").write_bytes((SOURCE / "ontology.ttl").read_bytes())
    files = {}
    for name in DOWNLOADS:
        if name != "manifest.json":
            raw = (DIST / name).read_bytes()
            files[name] = dict(url=PUBLIC + name, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    save("manifest.json", dict(version=1, sourceCommit=sha, generatedAt=datetime.now(timezone.utc).isoformat(),
                               counts=counts, files=files))
    public = out / "knowledge"
    (public / "v1").mkdir(parents=True, exist_ok=True)
    (public / "index.md").write_text(landing(data), encoding="utf-8")
    for name in DOWNLOADS:  # dist에 남은 임시 파일과 관리용 원본은 공개하지 않는다.
        (public / "v1" / name).write_bytes((DIST / name).read_bytes())
    print(f"지식 그래프 검증 완료 {counts} · 실측 근거 링크 보완 {len(missing)}개")
