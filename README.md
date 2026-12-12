# Engineering Foundations Lab

짧은 실습으로 데이터베이스, 네트워크, AI의 작동 원리를 익힙니다.

<a id="주문은-세-건인데-고객은-몇-명일까요"></a>
<div class="start-lesson" markdown="1">

[**설치 없이 해 보는 첫 실습**<br>주문 수와 고객 수 비교하기](first-lab.md)

</div>

<a id="이제-무엇이-궁금한가요"></a>

## 주제별 첫 강의

<div class="start-links" markdown="1">

- **[운영체제](foundations/operating-systems/README.md)** [Ubuntu와 Linux는 어떻게 다를까요?](foundations/posix-linux/lessons/00-interfaces.md)
- **데이터 분석** [주문 내역에서 도시별 매출을 어떻게 구할까요?](databases/duckdb/lessons/00-overview-first-query.md)
- **접근 권한** [같은 앱에서 왜 내가 쓴 메모만 보일까요?](platforms/supabase/lessons/00-overview-first-request.md)
- **오류 추적** [결제 오류는 어디에 기록될까요?](observability/sentry/lessons/00-overview-first-event.md)
- **네트워크** [주소를 입력하면 서버에 어떻게 연결될까요?](service-network/basics/00-request-path.md)
- **AI 연동** [챗봇은 최신 재고를 어떻게 확인할까요?](ai-agents/mcp/lessons/00-overview-first-call.md)

</div>

[전체 학습 지도](STUDY_GUIDE.md) · [학습 가이드](foundations/README.md) · [실습 환경과 비용](https://oct28-yjkim.github.io/engineering-foundations-lab/labs/)

## 새로 올라온 글

- [주문은 세 건인데 왜 답이 늦을까요?](observability/linux-monitoring/lessons/00-first-request.md) · [Linux 모니터링 실습](observability/linux-monitoring/README.md#실습-준비)
- [파일 검사가 20배 빨라지면 백업도 그만큼 빨라질까요?](foundations/acceleration/lessons/09-accelerators.md) · [하드웨어 가속](foundations/acceleration/README.md)
- [영수증을 세 번 저장했는데 왜 한 장도 못 열까요?](distributed-storage/ceph/lessons/00-why-ceph.md) · [Ceph 12강](distributed-storage/ceph/learning-path.md)
- [회사 계정으로 로그인하면 앱은 무엇을 받을까요?](identity/okta/lessons/00-overview-first-token.md) · Okta
- [여러 컴퓨터가 나눠 센 단어 수를 어디서 합칠까요?](data-processing/hadoop/lessons/00-overview-first-job.md) · Hadoop
- [날짜는 세 개인데 왜 파일은 열두 개일까요?](data-processing/spark/lessons/08-tables-writes.md) · [Spark 입문](data-processing/spark/lessons/00-overview-first-job.md)

<a id="실습-환경과-compose-위치"></a>

## 실습 준비

- [터미널과 SQL 입력창 구분하기](foundations/preparation.md#명령은-어디에-입력하나요)
- [제품별 설치 방법과 실행 파일 찾기](REFERENCE.md#실습-환경과-compose-위치)
- [기존 PostgreSQL·ClickHouse 데이터 옮기기](databases/shared/compose-migration.md)
