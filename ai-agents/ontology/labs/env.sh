# 온톨로지 LAB 공용 함수. 저장소 루트에서:  source ai-agents/ontology/labs/env.sh
# Ubuntu 24.04/26.04, Amazon Linux 2023 공용 (bash)

ONT_LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export ONT_LAB
export ONT_STATE="${ONT_STATE:-/tmp/ont-lab}"
export ONT_TODAY="${ONT_TODAY:-2026-12-05}"
ONT_VENV="${ONT_VENV:-$HOME/.venvs/ontology-lab}"
FUSEKI_VERSION="${FUSEKI_VERSION:-${VERSION_JENA_FUSEKI:-6.3.0}}"
FUSEKI_URL="${FUSEKI_URL:-http://127.0.0.1:3030}"
FUSEKI_HOME="${FUSEKI_HOME:-$HOME/.cache/fuseki}"

# 1) 파이썬 가상환경과 라이브러리 (rdflib 7.6.0, owlrl 7.6.2, pyshacl 0.40.2)
ont_setup() {
  if "$ONT_VENV/bin/python3" -c "import importlib.metadata as m, sys; sys.exit(0 if [m.version(p) for p in ('rdflib','owlrl','pyshacl','anthropic')] == ['7.6.0','7.6.2','0.40.2','2.17.0'] else 1)" 2>/dev/null; then
    PATH="$ONT_VENV/bin:$PATH"; echo "이미 설치됨: $ONT_VENV"; return 0
  fi
  python3 -m venv "$ONT_VENV" &&
  "$ONT_VENV/bin/pip" install -q --upgrade pip &&
  "$ONT_VENV/bin/pip" install -q rdflib==7.6.0 owlrl==7.6.2 pyshacl==0.40.2 "anthropic==2.17.0" &&
  PATH="$ONT_VENV/bin:$PATH" &&
  echo "설치 완료: $ONT_VENV"
}
[ -x "$ONT_VENV/bin/python3" ] && PATH="$ONT_VENV/bin:$PATH"

# 2) 자주 쓰는 명령 줄임
ont()     { python3 "$ONT_LAB/ont.py" "$@"; }
act()     { python3 "$ONT_LAB/actions.py" "$@"; }
agent()   { python3 "$ONT_LAB/agent.py" "$@"; }
D="$ONT_LAB/data"
SCHEMA="$D/shop-ontology.ttl"
DATA="$D/shop-data.ttl"
SHAPES="$D/shop-shapes.ttl"

# 3) Apache Jena Fuseki (SPARQL 서버) — Docker로 실행. 공식 jar(Maven Central)를 Java 21 이미지에 올립니다.
fz_up() {   # 사용: fz_up [mem|tdb2]
  local mode="${1:-tdb2}"
  mkdir -p "$FUSEKI_HOME"
  local jar="$FUSEKI_HOME/jena-fuseki-server-$FUSEKI_VERSION.jar"
  [ -s "$jar" ] || curl -fsSLo "$jar" \
    "https://repo1.maven.org/maven2/org/apache/jena/jena-fuseki-server/$FUSEKI_VERSION/jena-fuseki-server-$FUSEKI_VERSION.jar"
  local store="--mem"
  [ "$mode" = tdb2 ] && store="--tdb2 --loc=/data/shop"
  docker volume create --label efl.course=ontology fuseki-lab-data >/dev/null &&
  docker run -d --name fuseki-lab --label efl.course=ontology -p 127.0.0.1:3030:3030 \
    -v "$jar:/opt/fuseki.jar:ro" -v fuseki-lab-data:/data \
    eclipse-temurin:21.0.13.1_2-jre \
    sh -c "mkdir -p /data/shop && exec java -Xmx1g -jar /opt/fuseki.jar $store --update /shop" >/dev/null &&
  for _ in $(seq 30); do curl -sf --noproxy '*' "$FUSEKI_URL/\$/ping" >/dev/null && { echo "Fuseki 준비됨 ($mode)"; return 0; }; sleep 1; done
  echo "Fuseki가 30초 안에 뜨지 않았습니다: docker logs fuseki-lab"; return 1
}
fz_down()  { docker rm -f fuseki-lab >/dev/null 2>&1; echo "Fuseki 중지 (데이터 볼륨 fuseki-lab-data 는 남음)"; }
fz_reset() { fz_down; docker volume rm fuseki-lab-data >/dev/null 2>&1; echo "데이터 볼륨 삭제"; }
fz_load()  {   # 사용: fz_load 파일.ttl [그래프 IRI]  — Graph Store Protocol로 업로드
  local g="${2:-default}" q="default"
  [ "$g" != default ] && q="graph=$g"
  curl -s --noproxy '*' -o /dev/null -w "HTTP %{http_code}\n" -X POST "$FUSEKI_URL/shop/data?$q" \
    -H 'Content-Type: text/turtle' --data-binary @"$1"
}
fzq() {        # 사용: fzq 'SELECT ...'   (결과는 CSV)
  curl -s --noproxy '*' "$FUSEKI_URL/shop/sparql" -H 'Accept: text/csv' \
    --data-urlencode "query=PREFIX shop: <https://example.org/shop#> PREFIX ex: <https://example.org/data/> PREFIX xsd: <http://www.w3.org/2001/XMLSchema#> PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#> $1"
}
fzu() {        # 사용: fzu 'INSERT DATA { ... }'
  curl -s --noproxy '*' -o /dev/null -w "HTTP %{http_code}\n" "$FUSEKI_URL/shop/update" \
    --data-urlencode "update=PREFIX shop: <https://example.org/shop#> PREFIX ex: <https://example.org/data/> PREFIX xsd: <http://www.w3.org/2001/XMLSchema#> $1"
}

# 4) 공통 LAB 함수(foundations/lab-standard.md)
# lab_up: 가상환경 준비(이미 있으면 건너뜀). Fuseki는 03·07강 본문에서 fz_up으로 직접 띄웁니다.
lab_up() {
  ont_setup || { echo "FAIL: 가상환경 설치 실패"; return 1; }
  command -v docker >/dev/null || echo "참고: docker가 없으면 03강 LAB 3-7~3-9, 07강 LAB 7-1(Fuseki)은 실행할 수 없습니다"
  mkdir -p "$ONT_STATE"; echo "준비 완료: $ONT_VENV, 상태 폴더 $ONT_STATE"
}
# lab_down: Fuseki 컨테이너·볼륨(efl.course=ontology 표식)과 상태 폴더 삭제. 가상환경은 남깁니다.
lab_down() {
  if command -v docker >/dev/null; then
    docker ps -aq --filter label=efl.course=ontology | xargs -r docker rm -f >/dev/null
    docker volume ls -q --filter label=efl.course=ontology | xargs -r docker volume rm >/dev/null
    docker volume rm fuseki-lab-data >/dev/null 2>&1
    echo "남은 컨테이너 $(docker ps -aq --filter label=efl.course=ontology | wc -l)개, 볼륨 $(docker volume ls -q --filter label=efl.course=ontology | wc -l)개"
  fi
  rm -rf "$ONT_STATE"; echo "상태 폴더 삭제: $ONT_STATE (가상환경 $ONT_VENV 은 남김)"
}
# lab_check: 추론·검증 한 묶음(rdflib·owlrl·pySHACL)
lab_check() {
  local out
  out=$(ont stats "$SCHEMA" "$DATA" 2>&1) || { echo "FAIL: ont stats 실행 실패"; echo "$out" | tail -3; return 1; }
  out=$(ont validate "$DATA" --ontology "$SCHEMA" --shapes "$SHAPES" 2>&1)
  grep -q "^통과" <<<"$out" || { echo "FAIL: 원본 데이터 SHACL 검증이 통과하지 않음"; echo "$out" | tail -3; return 1; }
  echo "OK: 그래프 적재·SHACL 검증 정상"
}
