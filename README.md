# Engineering Foundations Lab

짧은 실습으로 데이터베이스, 네트워크, AI의 작동 원리를 익힙니다.

[주제 고르기](#이제-무엇이-궁금한가요) · [새로 올라온 글](#새로-올라온-글) · [전체 학습 지도](STUDY_GUIDE.md) · [실습 환경과 비용](https://oct28-yjkim.github.io/engineering-foundations-lab/labs/)

## 주문은 세 건인데 고객은 몇 명일까요?

고객 번호가 `1`, `1`, `NULL`(기록 없음)이라면 **확인된 고객은 한 명**입니다. 마지막 주문은 다른 사람이 했을 수도 있습니다.

[SQL로 직접 세어 보기](foundations/systems-foundations.md) · [DuckDB 준비](databases/duckdb/labs/README.md) · [도시별 매출 구하기](databases/duckdb/lessons/00-overview-first-query.md)

## 이제 무엇이 궁금한가요?

- **[Linux 운영체제](foundations/posix-linux/README.md) → [NUMA](foundations/numa/README.md) → [하드웨어 가속](foundations/acceleration/README.md)** — 같은 파일을 보내는데 왜 한 서버만 느릴까요?
- **[데이터 저장과 분석](STUDY_GUIDE.md#데이터를-저장하고-분석하기)** — 주문 100만 건의 매출을 어떻게 계산할까요?
- **[로그인과 접근 권한](STUDY_GUIDE.md#로그인과-접근-권한-이해하기)** — 왜 내 주문만 보일까요?
- **[오류와 사용자 행동](STUDY_GUIDE.md#오류와-사용자-행동-살펴보기)** — 결제 버튼을 누른 횟수와 결제 건수는 왜 다를까요?
- **[서버와 네트워크](STUDY_GUIDE.md#서버와-네트워크-이해하기)** — 화면이 멈췄을 때 주문 요청은 어디까지 갔을까요?
- **[AI와 앱 연동](STUDY_GUIDE.md#ai를-배우고-앱에-연결하기)** — 챗봇은 최신 재고를 어떻게 확인할까요?

## 새로 올라온 글

[주문은 세 건인데 왜 답이 늦을까요?](observability/linux-monitoring/lessons/00-first-request.md) 두 번 모두 120밀리초가 걸렸습니다. 한 번은 그동안 줄곧 계산했고, 다른 한 번은 거의 계산하지 않았습니다. 두 기록을 어떻게 구별할까요? **Linux 모니터링 00** · [내 컴퓨터에서 따라 하기](observability/linux-monitoring/README.md#실습-준비)

[파일 검사가 20배 빨라지면 백업도 그만큼 빨라질까?](foundations/acceleration/lessons/09-accelerators.md) 같은 데이터를 두 방법으로 검사했습니다. 먼저 검사값이 같은지 확인하고, 빨라진 구간이 백업에서 얼마나 긴지 따져 봅니다. **인프라 하드웨어 가속 09** · [NUMA 다음 12주 과정](foundations/acceleration/README.md)

[영수증을 세 번 저장했는데 왜 한 장도 못 열까요?](distributed-storage/ceph/lessons/00-why-ceph.md) 서버 하나를 껐을 때 어떤 사본이 남는지 화면에서 직접 확인해 보세요. **Ceph 00** · 설치 없이 시작 · [분산 스토리지 12강](distributed-storage/ceph/learning-path.md)

[로그인했더니 앱에 무엇이 돌아왔을까?](identity/okta/lessons/00-overview-first-token.md) 회사 계정으로 로그인할 때 화면이 다른 주소로 넘어갔다 돌아옵니다. 그 짧은 사이에 앱이 받은 값을 살펴봅니다. **Okta 00** · 로컬 Keycloak 실습

[세 줄짜리 파일로 Hadoop은 무슨 일을 할까?](data-processing/hadoop/lessons/00-overview-first-job.md) 세 줄이라면 눈으로 세는 게 더 빠릅니다. 그 쉬운 일을 여러 곳에 나눠 맡기면 누가 무엇을 해야 하는지 따라가 봅니다. **Hadoop 00** · Docker 실습

[날짜는 세 개인데 파일이 왜 열두 개 생겼을까?](data-processing/spark/lessons/08-tables-writes.md) 같은 주문을 날짜별로 먼저 모아서 저장하면 파일이 몇 개 만들어지는지 비교합니다. **Spark 08** · [처음이라면 첫 집계부터](data-processing/spark/lessons/00-overview-first-job.md)

## 실습 환경과 Compose 위치

[제품별 설치와 실행 파일](REFERENCE.md#실습-환경과-compose-위치)에서 필요한 제품 하나를 고르세요. 여러 도구를 함께 실행할 필요는 없습니다. 예전 PostgreSQL·ClickHouse 데이터를 옮기려면 [데이터 보존 안내](databases/shared/compose-migration.md)를 먼저 읽어 주세요.

[심화 학습 시간표](REFERENCE.md#시간-계획) · [장애를 진단하는 순서](operations/README.md) · [프로젝트 고르기](capstones/README.md) · [교재 작성과 검증 기준](foundations/README.md)
