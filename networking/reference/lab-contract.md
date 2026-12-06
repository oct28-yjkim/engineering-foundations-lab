# 공통 실습 입력과 증거

[공통 규격](../../foundations/lab-contract.md) · [사건 기록](../../foundations/templates/incident-report.md) · [환경](../environment.md)

## 직접 준비할 fixture

완성된 앱은 제공하지 않습니다. 공식 echo 예제를 수정하거나 작은 HTTP 앱을 직접 작성해 아래 계약을 만족시킵니다. 먼저 backend에 직접 요청해 정답을 확인합니다.

| 대상 | 입력 | 독립 기대값 |
| --- | --- | --- |
| v1 / v2 | GET /version, X-Request-ID | 200, 해당 version과 전달된 request ID |
| 지연 경로 | GET /delay/2000 | 앱이 약 2초 기다린 뒤 200; 실제 지연을 기록 |
| 오류 경로 | GET /fail | 결정적인 503과 request ID |
| 없는 경로 | GET /missing | 앱이 반환하는 404 |
| 권한 경로 | GET /private | 프록시 정책 적용 전 앱은 200; 이후 허용/거부 행렬로 검증 |
| 호출자 | allow-client / deny-client | 별도 ServiceAccount, 필요 시 mesh 밖 client 추가 |

두 version은 응답에서 반드시 구별되어야 합니다. health 경로는 정상이고 /fail만 오류인 구성을 사용해 readiness 제외와 L7 오류를 혼동하지 않습니다. retry 실험은 GET만 사용하며 앱 로그에서 동일 request ID의 시도 횟수를 셉니다. Istio I-L2 fault 실험은 프록시 fault injection과 timeout/retry를 한 요청에 중첩하지 않고 각각 분리합니다.

## 매 LAB의 실행 루프

1. 버전·context·설정·endpoint·예상 결과를 기록하고 backend 직접 요청을 검산합니다.
2. 정상 GET 20건을 보내 상태·version·ID를 확인합니다.
3. 설정, access log, backend log, 지표의 기준선을 같은 관측 창에서 수집합니다.
4. 장애 변수 하나만 바꿉니다. 요청 수/동시성/최대 실행 시간을 고정합니다.
5. 가설 두 개와 이를 구분할 관측을 적고 원인 증거를 보존합니다.
6. 변경 diff를 원복하고 같은 20건과 거부되어야 하는 요청을 다시 확인합니다.

## 결과를 계산하는 규칙

- weighted routing은 요청 수 1,000건 이하에서 v1/v2 건수와 실패 건수를 함께 보고합니다. 작은 표본의 정확한 90:10 일치를 요구하지 않습니다.
- 지연은 성공 요청과 실패 요청을 분리하고 표본 수·p50/p95·timeout 비율을 기록합니다. 20건의 p95를 운영 SLO의 증거로 확대하지 않습니다.
- client 요청 수와 upstream attempt 수를 따로 셉니다. retry로 오류 비율이 줄어도 호출 증폭과 전체 지연이 늘 수 있습니다.
- counter는 전후 차이와 reset 여부를 기록합니다. HTTP status, response flag, transport 오류, gRPC status를 서로 대체하지 않습니다.
- 로그의 request ID는 추적 상관관계용입니다. request ID만 같다고 분산 trace가 구현된 것은 아닙니다.

## 기록 양식

```text
모듈 / 날짜 / 버전·context:
정상 입력·정답 / 실제 상태·본문:
경로와 정책 집행 지점:
설정·로그·지표 위치 / 단위·관측 창:
사건 변경 하나 / 가설 A·B / 구분 증거:
조치 diff / 같은 입력의 회복 / 거부 조건 보존:
실행하지 않은 항목 / 다음 단계:
```
