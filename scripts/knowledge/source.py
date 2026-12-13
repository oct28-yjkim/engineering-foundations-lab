"""편집한 관계와 자동 추출한 검색 후보를 분리한다."""
from collections import defaultdict
from datetime import date
from graphlib import TopologicalSorter
import posixpath
import re
import unicodedata
from urllib.parse import urlsplit

import yaml
from lab.common import ROOT

SOURCE = ROOT / "knowledge"
BASE = "https://oct28-yjkim.github.io/engineering-foundations-lab/"
REPO = "https://github.com/oct28-yjkim/engineering-foundations-lab/"
ROLES = {"explains": "설명", "applies": "적용", "practices": "연습",
         "compares": "비교", "followUp": "이어서 읽기"}


def require(ok, message):
    if not ok:
        raise ValueError(f"knowledge: {message}")


class StrictLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        result = super().construct_mapping(node, deep=deep)
        require(len(result) == len(node.value), f"YAML 키 중복 {node.start_mark}")
        return result


def load(name):
    with (SOURCE / name).open(encoding="utf-8") as stream:
        return yaml.load(stream, Loader=StrictLoader)


def fields(row, required, optional=""):
    require(isinstance(row, dict), "항목은 키와 값으로 작성하세요.")
    missing = set(required.split()) - row.keys()
    extra = row.keys() - set((required + " " + optional).split())
    require(not missing and not extra, f"누락 {missing}, 미등록 필드 {extra}")
    for key, value in row.items():
        if key not in {"aliases", "requires", "check", "limitSource"}:
            require(isinstance(value, str) and value.strip(), f"{key}에는 문자열이 필요합니다.")


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def page(path):
    return BASE + (path[:-9] if path.endswith("/README.md") else path.removesuffix(".md") + "/")


def read_concepts():
    concepts = load("concepts.yaml")
    mappings = load("mappings.yaml")
    ids, terms = {}, defaultdict(list)
    for c in concepts:
        fields(c, "id label aliases question boundary", "requires limitSource reference")
        key = c["id"]
        require(re.fullmatch(r"[a-z][a-z0-9]*(?:[.-][a-z0-9]+)*", key) and key not in ids, key)
        for name in ("aliases", "requires"):
            values = c.get(name, [])
            require(isinstance(values, list) and all(isinstance(v, str) and v.strip() for v in values), key)
        ids[key] = c.get("requires", [])
        for word in [c["label"], *c["aliases"]]:
            group = terms[normalize(word)]
            require(key not in group, f"{key} 안에서 이름 중복 {word}")
            group.append(key)
    require(ids and ids.keys() == mappings.keys(), "개념 ID와 경로 ID가 다릅니다.")
    for key, parents in ids.items():
        require(set(parents) <= ids.keys() and len(set(parents)) == len(parents), f"선행 개념 오류 {key}")
    tuple(TopologicalSorter(ids).static_order())  # 순환 시 CycleError
    return concepts, mappings, dict(terms)


def paths(catalog, revision):
    concepts, mappings, terms = read_concepts()
    allowed = {x["file"]: x["title"] for x in catalog["lessons"]}
    for p in (ROOT / "managed-cloud/shared/service-map").glob("*.md"):
        if p.name != "README.md":
            allowed[p.relative_to(ROOT).as_posix()] = p.read_text(encoding="utf-8").splitlines()[0].lstrip("# ")
    labs = {x["key"] for x in catalog["labs"]}
    blob = REPO + "blob/" + revision + "/"

    def anchor(file, fragment):
        lines = (ROOT / file).read_text(encoding="utf-8").splitlines()
        hits = [i for i, line in enumerate(lines, 1) if fragment in line]
        require(len(hits) == 1, f"{file}에서 '{fragment}'에 해당하는 행 {len(hits)}개")
        return f"{blob}{file}#L{hits[0]}"

    def lab_source(file, code=False):
        folder, sep, name = file.rpartition("/labs/")
        allowed_file = re.fullmatch(r"[\w-]+\.py", name) if code else name in {"validation.md", "lab.yaml"}
        require(sep and folder in labs and allowed_file and (ROOT / file).is_file(), f"실습 경로 오류 {file}")
        return folder

    for concept in concepts:
        key = concept["id"]
        if "limitSource" in concept:
            ref = concept["limitSource"]
            fields(ref, "source match")
            lab_source(ref["source"])
            concept["limitSource"] = anchor(ref["source"], ref["match"])
        if "reference" in concept:
            url = urlsplit(concept["reference"])
            require(url.scheme == "https" and url.hostname and not url.username and not url.password, key)
        steps, seen = [], set()
        for row in mappings[key]:
            fields(row, "role doc match point", "check")
            doc, role = row["doc"], row["role"]
            require(doc in allowed and role in ROLES and (doc, role) not in seen, f"{key}: {doc}, {role}")
            seen.add((doc, role))
            if "reference" in concept:
                require(concept["reference"] in (ROOT / doc).read_text(encoding="utf-8"), f"{doc} 인용 누락")
            step = dict(role=role, title=allowed[doc], url=page(doc), point=row["point"],
                        source=anchor(doc, row["match"]))
            if "check" in row:
                proof = row["check"]
                fields(proof, "scope asOf result source match", "code")
                date.fromisoformat(proof["asOf"])
                course = lab_source(proof["source"])
                require(proof["source"].endswith("/validation.md") and doc.startswith(course + "/"),
                        f"{doc}의 실행 근거를 확인하세요.")
                record = {k: proof[k] for k in ("scope", "asOf", "result")}
                record["source"] = anchor(proof["source"], proof["match"])
                if "code" in proof:
                    require(lab_source(proof["code"], code=True) == course, "실습 코드의 과정 불일치")
                    record["code"] = blob + proof["code"]
                step["check"] = record
            steps.append(step)
        require(any(s["role"] == "explains" for s in steps), f"{key}의 설명 글이 없습니다.")
        concept["steps"] = steps
    return dict(version=1, concepts=concepts, lookup=terms)


def tables(path):
    """현재 강의와 사전의 파이프 표만 읽고 예제 코드 안의 표는 건너뛴다."""
    header, fence = [], ""
    for line in path.read_text(encoding="utf-8").splitlines():
        marker = re.match(r"^ {0,3}([~]{3,}|[\x60]{3,})", line)
        if fence:
            if marker and marker[1].startswith(fence):
                fence = ""
            continue
        if marker:
            fence, header = marker[1], []
        elif not line.startswith("|"):
            header = []
        else:
            cells = [s.strip() for s in re.split(r"(?<!\\)\|", line.strip("| "))]
            if not header:
                header = cells
            elif cells[0].strip("-: "):
                yield header, cells


def candidates(catalog):
    result = {row["file"]: set() for row in catalog["lessons"]}
    for category in catalog["cats"]:
        for p in (ROOT / category).rglob("glossary.md"):
            for head, cells in tables(p):
                if head != ["용어", "영문", "쉬운 말", "강의"] or len(cells) != 4:
                    continue
                for target in re.findall(r"\]\(([^)#]+\.md)(?:#[^)]*)?\)", cells[-1]):
                    path = posixpath.normpath(posixpath.join(p.parent.relative_to(ROOT).as_posix(), target))
                    if path in result:
                        result[path].update(s for s in cells[:2] if s and s != "—")
    for path, names in result.items():
        for head, cells in tables(ROOT / path):
            if head[0] == "용어":
                names.add(cells[0])
    return result
