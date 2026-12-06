# 온톨로지 LAB 공용 함수. 저장소 루트에서:  source ai-agents/ontology/labs/env.sh
# Ubuntu 24.04/26.04, Amazon Linux 2023 공용 (bash)

ONT_LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export ONT_LAB
export ONT_STATE="${ONT_STATE:-/tmp/ont-lab}"
export ONT_TODAY="${ONT_TODAY:-2026-12-05}"
ONT_VENV="${ONT_VENV:-$HOME/.venvs/ontology-lab}"
FUSEKI_VERSION="${FUSEKI_VERSION:-6.3.0}"
FUSEKI_URL="${FUSEKI_URL:-http://127.0.0.1:3030}"
FUSEKI_HOME="${FUSEKI_HOME:-$HOME/.cache/fuseki}"

# 1) 파이썬 가상환경과 라이브러리 (rdflib 7.6.0, owlrl 7.6.2, pyshacl 0.40.2)
ont_setup() {
  python3 -m venv "$ONT_VENV" &&
  "$ONT_VENV/bin/pip" install -q --upgrade pip &&
  "$ONT_VENV/bin/pip" install -q rdflib==7.6.0 owlrl==7.6.2 pyshacl==0.40.2 "anthropic==2.17.0" &&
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
  docker run -d --name fuseki-lab -p 127.0.0.1:3030:3030 \
    -v "$jar:/opt/fuseki.jar:ro" -v fuseki-lab-data:/data \
    eclipse-temurin:21-jre \
    java -Xmx1g -jar /opt/fuseki.jar $store --update /shop >/dev/null &&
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
