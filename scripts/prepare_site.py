#!/usr/bin/env python3
"""GitHub Pages 사이트 빌드용 원본 디렉터리(.site-src/)를 준비합니다.

MkDocs는 저장소 루트를 docs_dir로 직접 쓸 수 없으므로(mkdocs.yml이 docs_dir 안에 있으면 안 됨),
문서와 링크 대상 파일(SQL·YAML·스크립트 등)을 .site-src/로 복사한 뒤 사이드바 순서를 정하는
.pages 파일(mkdocs-awesome-pages-plugin)을 생성합니다. 저장소 원본 파일은 수정하지 않습니다.

사용법: python3 scripts/prepare_site.py && mkdocs build --strict
"""
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, ".site-src")

# 사이트 원본에서 제외할 경로(저장소 루트 기준 첫 구성 요소)와 이름
SKIP_TOP = {".git", ".github", ".site-src", "site", ".venv", "venv", "lab-workspaces", ".lab-status"}
SKIP_NAMES = {"__pycache__", ".terraform", ".terragrunt-cache", ".DS_Store", "mkdocs.yml"}

# 코스 디렉터리 안에서 앞쪽에 둘 항목. 나머지는 이름순.
# 카테고리 안에서는 학습 지도의 과정 순서를 따릅니다.
# 코스 안에서는 오늘 읽을 순서와 실습을 장기 계획보다 먼저 보여 줍니다.
PRIORITY = [
    "README.md", "systems-foundations.md", "experiment-method.md", "lab-contract.md",
    "ai-overview.md", "roadmap.md", "shared", "common", "learning-path.md",
    "environment-choice.md", "environment.md",
    # 서비스 네트워킹: 공통 기초 → 제품 순서 → 확장 → 마무리
    "basics", "envoy", "cilium-gateway", "istio", "extensions",
    "lessons", "labs", "glossary.md", "curriculum.md", "assessment.md", "operations.md",
    "source-reading.md", "project", "reference", "advanced",
]

# 폴더 이름 대신 사이드바에 보일 제목.
# DIR_TITLES는 경로 전체로, NAME_TITLES는 폴더 이름(경로 마지막 부분)으로 찾습니다.
# 없으면 MkDocs가 폴더 이름을 그대로 써서 "Clickhouse", "Llm d"처럼 보이므로 코스마다 등록합니다.
DIR_TITLES = {
    "secrets-management/shared": "Vault·OpenBao 공통 강의",
    "databases/shared": "공통 환경",
    "provisioning/shared": "공통 환경·모듈",
    "managed-cloud/shared": "공통 강의",
    "managed-cloud/shared/service-map": "리소스 대응표",
    "service-network/basics": "공통 기초",
    "service-network/envoy/lessons": "딥다이브 강의",
    "service-network/cilium-gateway/lessons": "딥다이브 강의",
    "service-network/istio/lessons": "딥다이브 강의",
    "service-network/extensions": "프록시 확장",
    "service-network/project": "운영·평가·프로젝트",
    "service-network/reference": "참고 자료",
    "ai-models/math": "수학 기초",
    "ai-models/shared": "논문 실험 공통",
    "ai-inference/common": "추론 공통",
}
NAME_TITLES = {
    "posix-linux": "POSIX·Linux",
    "numa": "NUMA",
    "acceleration": "인프라 하드웨어 가속",
    # 코스
    "clickhouse": "ClickHouse", "duckdb": "DuckDB", "mysql": "MySQL", "neo4j": "Neo4j",
    "postgresql": "PostgreSQL", "kafka": "Kafka", "nats": "NATS", "opensearch": "OpenSearch",
    "qdrant": "Qdrant", "databricks": "Databricks", "spark": "Spark", "hadoop": "Hadoop", "supabase": "Supabase",
    "ebpf": "eBPF", "onprem-monitoring": "온프레미스 모니터링", "sentry": "Sentry", "amplitude": "Amplitude", "openbao": "OpenBao",
    "vault": "Vault", "openstack": "OpenStack", "terraform": "Terraform",
    "terragrunt": "Terragrunt", "envoy": "Envoy", "cilium-gateway": "Cilium Gateway API",
    "istio": "Istio", "mcp": "MCP", "ontology": "온톨로지", "cme295": "CME295 트랜스포머·LLM", "cs336": "CS336 LLM 밑바닥부터", "cs25": "CS25 트랜스포머 연구 강연", "db-internals": "DB 내부 구조(CMU 15-445)", "olap-internals": "OLAP 내부 구조(CMU 15-721)", "gpu-observability": "GPU 관측", "llm-d": "llm-d",
    "vllm": "vLLM", "kubeflow": "Kubeflow", "ml-systems": "ML 시스템",
    "dl-paper-lab": "DL 논문 실험", "llm-paper-lab": "LLM 논문 실험",
    "ml-paper-lab": "ML 논문 실험", "gpu-capacity-planning": "GPU 용량 계획",
    "distributed-training": "분산 학습 인프라", "cloud-gpu-serving": "클라우드 GPU 서빙",
    "aws": "AWS", "gcp": "GCP", "gcp-reliability": "GCP 운영 심화", "azure": "Azure",
    "litellm": "LiteLLM", "benchmarks": "벤치마크", "dl-systems": "DL 시스템(CMU 10-414)",
    "efficient-ai": "효율적 AI (MIT 6.5940)",
    "okta": "Okta", "ceph": "Ceph",
    "linux-monitoring": "Linux 모니터링",
    # 코스 안의 공통 폴더
    "lessons": "강의", "labs": "실습", "advanced": "심화", "shared": "공통",
    "common": "공통", "templates": "양식", "examples": "예제", "references": "참고 자료",
    "validation": "검증 기록", "gpt2": "GPT-2", "llm": "LLM 파이프라인",
}

# 전체 학습 지도의 소제목과 표를 메뉴에도 사용합니다.
CATEGORY_ROW = re.compile(r"^### \[([^\]]+)\]\(([\w.-]+)/(?:operating-systems/)?README\.md\)")
COURSE_ROW = re.compile(r"^\|\s*\[[^\]]+\]\(([\w.-]+)/([\w.-]+)/")


def copy_tree():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    for dirpath, dirnames, filenames in os.walk(ROOT):
        rel = os.path.relpath(dirpath, ROOT)
        if rel == ".":
            dirnames[:] = [d for d in dirnames if d not in SKIP_TOP and d not in SKIP_NAMES]
        else:
            dirnames[:] = [d for d in dirnames if d not in SKIP_NAMES]
        target = os.path.join(OUT, rel)
        os.makedirs(target, exist_ok=True)
        for name in filenames:
            if name in SKIP_NAMES or name.endswith(".pyc"):
                continue
            shutil.copy2(os.path.join(dirpath, name), os.path.join(target, name))


def navigation():
    cats, courses = [], {}
    with open(os.path.join(ROOT, "STUDY_GUIDE.md"), encoding="utf-8") as fh:
        for line in fh:
            m = CATEGORY_ROW.match(line)
            if m:
                name, folder = m.groups()
                if folder in courses:
                    sys.exit(f"중복된 카테고리: {folder}")
                cats.append((name, folder))
                courses[folder] = []
            m = COURSE_ROW.match(line)
            if m:
                folder, course = m.groups()
                if not cats or folder != cats[-1][1]:
                    sys.exit(f"학습 지도에서 과정의 카테고리를 확인하세요: {line.strip()}")
                # GPT-2 등 하위 과정은 상위 폴더에서 한 번만 표시합니다.
                if course not in courses[folder]:
                    courses[folder].append(course)
    expected = {d for d in os.listdir(ROOT) if d not in SKIP_TOP
                and os.path.isfile(os.path.join(ROOT, d, "README.md"))}
    if expected != set(courses):
        sys.exit(f"학습 지도와 카테고리 폴더 불일치: {sorted(expected ^ set(courses))}")
    return cats, courses


def write_pages(directory, lines):
    with open(os.path.join(directory, ".pages"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def order_key(name):
    return (PRIORITY.index(name) if name in PRIORITY else len(PRIORITY), name)


def has_markdown(directory):
    return any(f.endswith(".md") for _, _, files in os.walk(directory) for f in files)


def write_order_files(cats, courses):
    # mkdocs.yml에 지정한 상단 메뉴 뒤에 과정별 목차를 붙입니다.
    root_nav = ["nav:", "  - ..."]
    root_nav += [f"  - {d}" for _, d in cats]
    root_nav.append("  - 설치와 심화 과정: REFERENCE.md")
    write_pages(OUT, root_nav)
    titles = {d: t for t, d in cats}
    for dirpath, dirnames, filenames in os.walk(OUT):
        if dirpath == OUT:
            continue
        rel = os.path.relpath(dirpath, OUT).replace(os.sep, "/")
        dirs = [d for d in dirnames if has_markdown(os.path.join(dirpath, d))]
        entries = sorted(dirs + [f for f in filenames if f.endswith(".md")], key=order_key)
        if rel == "foundations":
            # 같은 폴더의 학습 가이드 문서는 mkdocs.yml에서 별도로 구성합니다.
            entries = ["operating-systems", *courses[rel], "..."]
        elif rel in courses:
            # 공통 준비와 기초는 맨 앞, 벤치마크·참고 자료 등은 과정 뒤에 둡니다.
            before = ["README.md", "ai-overview.md", "roadmap.md", "learning-path.md",
                      "environment.md", "basics", "shared", "common"]
            first = before + courses[rel]
            entries.sort(key=lambda e: first.index(e) if e in first else len(first))
        if not entries:
            continue
        lines = []
        if rel == "foundations/operating-systems":
            # 소개 페이지를 상위 메뉴에 연결해 운영체제가 두 번 표시되지 않게 합니다.
            lines.append("collapse: true")
        if rel in titles:
            lines.append(f"title: {titles[rel]}")
        elif rel in DIR_TITLES:
            lines.append(f"title: {DIR_TITLES[rel]}")
        elif os.path.basename(rel) in NAME_TITLES:
            lines.append(f"title: {NAME_TITLES[os.path.basename(rel)]}")
        lines.append("nav:")
        lines += [f"  - {e}" for e in entries]
        write_pages(dirpath, lines)


def main():
    copy_tree()
    # 사이트 상단에는 이미 저장소 이름이 있으므로 웹용 사본만 메뉴와 같은 제목을 씁니다.
    home = os.path.join(OUT, "README.md")
    with open(home, encoding="utf-8") as fh:
        content = fh.read().replace("# Engineering Foundations Lab\n", "# 시작하기\n", 1)
    with open(home, "w", encoding="utf-8") as fh:
        fh.write(content)
    cats, courses = navigation()
    if not cats:
        sys.exit("STUDY_GUIDE.md에서 카테고리 제목을 찾지 못했습니다.")
    write_order_files(cats, courses)
    from lab.site import write_labs_page  # PyYAML 필요(mkdocs와 함께 설치됨)
    totals = write_labs_page(__import__("pathlib").Path(OUT), cats, courses.get("foundations", []))
    os.makedirs(os.path.join(OUT, "assets"), exist_ok=True)
    shutil.copy2(os.path.join(ROOT, "scripts", "site", "labs.css"), os.path.join(OUT, "assets", "labs.css"))
    print(f"{OUT} 준비 완료: 카테고리 {len(cats)}개, LAB {totals['courses']}개")


if __name__ == "__main__":
    main()
