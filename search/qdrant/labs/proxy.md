# LAB 7-6. Qdrant 앞에 읽기·쓰기 프록시를 따로 둘까?

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 읽기·쓰기 요청의 경로 → 각 요청이 도달한 노드와 응답

1. **Skydive에 요청** “이 문서에서 ‘읽기·쓰기 요청의 경로’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** 준비 조건을 확인하고 아래 절차에서 한 단계만 선택하세요. 시작 상태를 기록하고 실습 환경에서 그 단계만 직접 수행하세요.
3. **결과 확인** **각 요청이 도달한 노드와 응답**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[07강 분산](../lessons/07-distributed.md) · [LAB 목록](README.md) · [실행 코드](proxy/run.py) · [Compose 설정](proxy/compose.yaml)

검색 서비스는 읽기만 하고 수집기는 벡터를 갱신한다. 두 서비스가 동일한 Qdrant 클러스터를 쓸 때 어디에서 요청을 나눌까? 먼저 같은 요청을 네 경로로 보내고, 그다음 데이터 노드와 프록시를 차례로 멈춰 본다.

**출발점은 공용 로드 밸런서(LB) 한 개다.** 일반 Qdrant 피어는 읽기와 쓰기를 모두 받아 담당 샤드로 전달한다. 운영에서 공용 진입점을 이중화하면 특정 피어 하나에 접속이 묶이는 문제를 줄일 수 있다. 읽기와 쓰기에 서로 다른 권한, 요청량 한도, 대기열, 배포 주기가 필요하면 프록시를 분리할 이유가 생긴다. 관리형 Qdrant Cloud는 클러스터 엔드포인트에 이미 LB가 있다. [공식 배포 가이드](https://qdrant.tech/documentation/scaling/distributed_deployment/#deploy-behind-a-load-balancer) · [복제본 동작](https://qdrant.tech/documentation/scaling/horizontal-scaling/)

## 1. 준비와 실행

리포 루트에서 Docker Compose v2와 Python 3.9 이상을 사용한다. WSL2 Ubuntu에서는 같은 배포판 안에서 Docker와 Python을 실행한다. 표준 라이브러리만 쓴다. 첫 이미지 다운로드 시간은 별도이며 실습용 컨테이너 6개의 메모리 한도 합계는 3.375 GiB다.

```bash
python3 search/qdrant/labs/proxy/run.py
```

이 명령 하나로 기동, 정상 비교, 장애, 복구, 검산, 정리를 진행한다. 직접 요청을 보내려면 대신 아래 명령으로 시작한다.

```bash
python3 search/qdrant/labs/proxy/run.py --pause
```

- 07강의 [3노드 Compose](../compose.cluster.yaml)를 읽어 매번 새 프로젝트와 볼륨을 만든다. 기존 07강이 16343~16345 포트를 쓰고 있다면 그 실습을 먼저 정상 종료한다. 16343~16350 중 하나라도 사용할 수 없으면 시작 전에 멈춘다.
- `--pause`는 정상 상태와 피어 한 대가 정지한 상태에서 각각 기다린다. 다른 터미널에서 아래 명령을 실행한 뒤 원래 터미널에서 Enter를 누른다. 실습용 데이터가 바뀌지 않게 예제와 같은 ID와 값을 사용한다.
- 완료하거나 Ctrl+C로 종료하면 이번 프로젝트의 컨테이너, 네트워크, 볼륨을 정리한다. 기존 07강의 `lab_down`을 호출할 필요가 없다. 강제 종료 시에는 출력 첫 줄의 `efl-qd-proxy-…` 프로젝트 이름을 확인한 후 해당 리소스만 정리한다.

## 2. 네 가지 경로

**그림 7-6. 논리 구조: 직접 접속과 공용·전용 프록시, API 라우터**

```mermaid
flowchart LR
    C["클라이언트"]
    C -->|"직접 접속"| Q["Qdrant 피어 1 · 2 · 3"]
    C -->|"16346"| LB["공용 LB"]
    LB --> Q
    C -->|"16347"| R["READ 프록시"]
    C -->|"16348"| W["WRITE 프록시"]
    C -->|"16350"| E["API 라우터"]
    E -->|"조회 · 검색"| R
    E -->|"등록 · 삭제"| W
    R --> Q
    W --> Q
```

| 방식 | 클라이언트가 선택하는 주소 | 요청을 나누는 위치 |
| --- | --- | --- |
| 직접 접속 | 16343, 16344, 16345 중 한 곳 | 고정한 피어가 모든 요청을 접수 |
| 공용 LB | 16346 | 하나의 풀에서 정상 피어에 순환 배분 |
| 두 주소 | 읽기 16347, 쓰기 16348 | 앱이 프록시를 고르고 각 프록시가 피어를 선택 |
| 한 주소와 API 라우팅 | 16350 | 앞단이 메서드와 경로로 프록시를 선택하고 해당 프록시가 피어를 선택 |

그림의 공용 LB와 API 라우터는 `edge` 컨테이너의 서로 다른 포트다. `reader`와 `writer`는 각각 독립 컨테이너다. 세 프록시 모두 같은 Qdrant 피어 세 대를 사용한다. 16349는 관측 전용이다. 호스트에서는 모두 `127.0.0.1`로 접근한다.

| 컬렉션 | 샤드 수 | RF | 쓰기 성공에 필요한 사본 수(WCF) | 실습 목적 |
| --- | ---: | ---: | ---: | --- |
| `lab_a` | 3 | 2 | 1 | 전체 검색과 진입 피어의 분산 관찰 |
| `lab_b` | 1 | 2 | 2 | 사본이 없는 피어를 통한 요청과 쓰기 조건 미달 확인 |

각 노드에 B 사본이 있는지 먼저 예측한다. 러너는 세 피어의 `local_shards`를 모아 B 사본이 없는 한 곳을 찾는다. 그곳으로 ID 7을 쓰고 검색한다. 성공하면 요청을 받은 피어와 데이터를 보관한 피어가 다를 수 있다는 증거다. 배치 번호는 매번 달라진다.

## 3. 경로를 정하는 규칙

실습에서 허용한 경로만 표에 적었다. `C`는 `lab_a` 또는 `lab_b`다.

| 요청 | 선택한 프록시 | 동작 |
| --- | --- | --- |
| `POST /collections/C/points/query` | reader | 벡터 검색 |
| `POST /collections/C/points` | reader | ID로 포인트 조회 |
| `PUT /collections/C/points?wait=true` | writer | 포인트 등록·갱신 |
| `POST /collections/C/points/delete?wait=true` | writer | 포인트 삭제 |
| 그 밖의 데이터·관리 API | 차단 | HTTP 403 |

`POST`만 보고 분류하면 검색과 삭제를 구분할 수 없다. [edge.cfg](proxy/edge.cfg)의 `use_backend`가 메서드와 정확한 경로를 함께 검사한다. [read.cfg](proxy/read.cfg)와 [write.cfg](proxy/write.cfg)도 각자 허용하는 API를 다시 확인한다. 쿼리 문자열은 경로 매칭에서 분리되어 Qdrant로 전달된다.

[공통 HAProxy 설정](proxy/haproxy.cfg)은 Qdrant의 `GET /readyz`가 HTTP 200인지 확인한다. 연속 두 번 실패하면 제외하고 두 번 성공하면 복귀시킨다. 게이트웨이는 각 프록시의 `/_lab/ready`도 확인한다. `retries 0`으로 프록시의 자동 재전송을 끈다. [HAProxy 3.2 설정 문서](https://docs.haproxy.org/3.2/configuration.html)

### 첫 번째 멈춤에서 직접 확인

두 번째 터미널에서 다음 명령을 실행한다. 합성 포인트의 벡터는 `[ID, 1]`이고 쿼리는 `[1, 0]`이다. 내적 점수가 ID와 같으므로 정상 상태의 상위 세 개는 3, 2, 1이다.

```bash
base=http://127.0.0.1
path=/collections/lab_a/points
query='{"query":[1,0],"limit":3,"params":{"exact":true}}'
for port in 16346 16347 16348 16350; do
  echo "port $port"
  curl --noproxy '*' -siS "$base:$port$path/query" \
    -H 'Content-Type: application/json' -d "$query"
  echo
done
```

16346, 16347, 16350은 200이고 쓰기 전용인 16348은 403이다. `X-Lab-Peer`는 요청을 처음 받은 Qdrant 피어다. `X-Lab-Route`는 reader 또는 writer를 거쳤을 때만 붙는다. 분산 검색에 참여한 전체 피어 목록은 이 헤더에 나오지 않는다.

```bash
body='{"points":[{"id":1,"vector":[1,1],"payload":{"seq":1}}]}'
for port in 16347 16348 16350; do
  echo "port $port"
  curl --noproxy '*' -siS -X PUT "$base:$port$path?wait=true" \
    -H 'Content-Type: application/json' -d "$body"
  echo
done
```

이번에는 16347만 403이다. 자동 실험에서는 ID 55를 추가하고, 라우터를 통해 `POST` 검색으로 확인한 뒤 `POST` 삭제와 `POST` 재조회까지 검증한다. 읽기 전용 포트로 같은 삭제 요청을 보내면 403이 나와야 한다.

### 두 번째 멈춤에서 직접 확인

첫 터미널에서 Enter를 한 번 누른 뒤 두 번째 안내가 나올 때까지 기다린다. 둘째 터미널에서 다시 조회한다.

```bash
curl --noproxy '*' -sS 'http://127.0.0.1:16349/stats;csv' |
  awk -F, '$1=="peers" && $2 ~ /^qdrant/ {print $2, $18}'
curl --noproxy '*' -siS 'http://127.0.0.1:16350/collections/lab_a/points/query' \
  -H 'Content-Type: application/json' -d '{"query":[1,0],"limit":3,"params":{"exact":true}}'
```

피어 둘은 UP이고 하나는 DOWN이다. 검색은 새 ID 99를 포함해 99, 3, 2를 반환한다. Enter를 누르면 복구 후 reader와 writer를 차례로 정지하고 다시 시작한다.

## 4. 기대 결과와 해석

러너는 경로마다 쓰기 12건과 검색 12건을 순서대로 보낸다. 매번 새 HTTP 연결을 사용하며 같은 ID 1을 같은 값으로 갱신한다. 아래는 한 번의 관측 예다. 피어 순서는 달라질 수 있다.

| 실험 | 피어별 읽기 접수 | 피어별 쓰기 접수 | 해석 |
| --- | --- | --- | --- |
| 직접 접속 | 0 / 12 / 0 | 0 / 12 / 0 | 요청 조정 작업이 한 곳에 집중 |
| 공용 LB | 4 / 4 / 4 | 4 / 4 / 4 | 공용 주소로도 진입 요청 분산 |
| READ·WRITE 분리 | 4 / 4 / 4 | 4 / 4 / 4 | 주소별 허용 API를 다르게 운영 |
| API 라우팅 | 4 / 4 / 4 | 4 / 4 / 4 | 앱은 한 주소만 사용 |
| 두 번째 피어 정지 후 분리 경로 | 6 / 0 / 6 | 6 / 0 / 6 | 헬스 체크 반영 후 정상 피어만 선택 |

같은 ID로 쓰면 12개의 요청이 서로 다른 진입 피어를 거쳐도 같은 샤드의 복제본으로 모인다. **접수 건수가 균등해도 실제 디스크 쓰기와 CPU 사용량은 다를 수 있다.** 검색 대상 샤드의 수, 실제 사본 배치, 로컬 사본 우선 선택, 인덱싱 작업을 따로 관측해야 한다. [읽기 복제본 선택](https://github.com/qdrant/qdrant/blob/6ab21cac18ebb6f4ae29102c7f8f5cc11affd5de/lib/collection/src/shards/replica_set/execute_read_operation.rs#L155-L298) · [쓰기 전달과 성공 조건](https://github.com/qdrant/qdrant/blob/6ab21cac18ebb6f4ae29102c7f8f5cc11affd5de/lib/collection/src/shards/replica_set/update.rs#L345-L491)

## 5. 어느 계층의 장애인가?

| 멈춘 대상 | 확인할 결과 | 복구 검산 |
| --- | --- | --- |
| B 사본을 가진 피어 한 대 | 해당 주소 직접 연결 실패. B의 기존 ID 7 검색 성공. A의 ID 99 쓰기 성공. B는 WCF 2를 채울 수 없어 정상 피어가 쓰기 오류 반환 | 기존 사본 A 6개와 B 2개가 Active인지 확인한다. 같은 ID 9와 같은 값을 B에 다시 전송하고 `consistency=all`로 벡터와 페이로드를 검산한다. |
| READ 프록시 | 16350 검색은 503. 같은 주소로 ID 101 쓰기는 200. 공용 16346으로 검색 성공 | reader 복귀 후 16350에서 101, 99, 3 확인 |
| WRITE 프록시 | 16350 쓰기는 503. 같은 주소로 검색은 200. ID 102가 조회되지 않음을 확인 | writer 복귀 후 ID 102를 쓰고 102, 101, 99 확인 |

403은 실습 정책이 거부한 요청이다. 503은 이 실험에서 앞단이 해당 역할의 정상 프록시를 찾지 못한 경우다. Qdrant에서 받은 쓰기 오류에는 피어 헤더와 JSON 오류가 있다. 504는 프록시의 응답 대기 한도를 먼저 넘긴 경우일 수 있다. **쓰기 실패나 시간 초과가 발생하면 적용 여부를 미확정으로 기록한다.** 이 실습은 다른 갱신자가 없을 때 같은 ID와 값을 명시적으로 재전송한다. 운영에서 재시도할 때는 업무 버전과 중복·역전 가능성을 확인한다.

## 6. 운영 구성 선택과 완료 기준

- **공용 LB**로 시작한다. 이미 정상 피어 탐색과 장애 제외를 제공하는 게이트웨이가 있으면 그 기능을 활용한다. 공용 LB 자체도 한 대에 의존하지 않도록 구성한다.
- **전용 프록시**는 검색 서비스와 수집기의 권한, 요청량, 대기 시간 또는 배포를 독립적으로 제어할 때 선택한다. 이 LAB에서는 경로 제한과 장애 범위를 확인했다. 서버 CPU·디스크는 계속 공유한다.
- **단일 주소 라우팅**은 클라이언트가 주소를 하나만 사용해야 할 때 선택한다. 운영에서는 하나의 게이트웨이에서도 경로별 정책을 적용할 수 있다. 여기서는 장애 범위를 분명히 보이도록 프로세스를 분리했다.
- 이 실험은 단일 호스트의 평문 REST용이다. 직접 접속 포트와 진단 포트는 관찰용이므로 운영에 공개하지 않는다. 운영에서는 원본 포트 접근 제한, TLS, Qdrant 읽기 전용 키나 역할별 권한을 함께 적용한다. [06강 권한 실습](../lessons/06-operations-features.md)도 참고한다. [08강](../lessons/08-placement-and-transfer.md)에서 동일 HTTP 연결과 gRPC 상태 확인 채널의 접수 편중을 비교한다. 실제 서비스 처리량과 가용 영역 장애는 별도 실험이다.

완료하려면 `PASS: proxy lab and cleanup`을 확인한 뒤 한 문장씩 답한다. **같은 POST를 둘로 나눈 기준은 무엇인가? 프록시가 정상인데 B에 쓰지 못한 이유는 무엇인가? 4 / 4 / 4가 나와도 한 샤드가 바쁠 수 있는 이유는 무엇인가?**
