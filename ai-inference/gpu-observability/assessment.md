# 평가 관문과 미니 캡스톤

[시작](README.md) · [커리큘럼](curriculum.md) · [LAB](labs/README.md) · [보고서](templates/experiment-report.md)

## 진입 진단

1. GPU busy 90%와 VRAM 90%는 각각 어떤 측정인가?
2. counter/gauge/histogram을 어떻게 구분하며 restart는 무엇을 바꾸는가?
3. client latency와 server inference latency의 차이는 어디서 생기는가?
4. LLM TTFT와 생성 속도가 서로 다르게 나빠질 수 있는가?
5. 임베딩 1 request와 1 text·1 chunk의 관계는 무엇인가?
6. 지표가 없는 것과 0은 어떻게 구분하는가?

모르는 항목은 M01–04와 [지표 사전](metrics.md)으로 보충합니다. CUDA kernel 구현은 입문 진단에 요구하지 않습니다.

## 이수 관문

| 단계 | 필수 증거 | 통과하지 못하는 예 |
| --- | --- | --- |
| A: 정상·관측 | 정상 출력 검산, 버전 원장, raw metrics·단위·UUID·기준선 | nvidia-smi 화면 한 장 |
| B: 의미·집계 | GPU/VRAM 활동 구분, request/text/token 분모, histogram 집계, 누락 탐지 | p95 평균, GPU_UTIL에 다시 100 곱하기 |
| C: 진단·복구 | 서로 다른 사건 두 개, 경쟁 가설, 구별 증거, 같은 workload 회복 | 재시작 후 health green만 확인 |
| D: 내부 분석 | CPU/copy/kernel 경로, 메모리 범위, profiler 영향, 비프로파일 재측정 | profiler 실행 시간을 production 성능으로 제출 |
| E: 운영 설계 | SLO·goodput·capacity·알림/runbook·원복·비용 분모 | GPU 사용률 최대화만 목표 |
| F: 분산 확장 | GPU/파드/entity 매핑, 공유 한계, topology·rank/replica 분석 | 단일 GPU 결과를 다중 GPU 검증으로 제출 |

기본 LAB은 A–C, 단일 GPU 심화는 A–E입니다. F는 추가 환경 실측 또는 명시적인 설계 평가로 분리합니다. 기간 이수만으로 실제 운영 숙련도를 인증하지 않습니다.

## 미니 캡스톤 — M14의 24시간

**선택 A: 대화형 LLM 서비스.** 입력 길이 구간별 client TTFT·완료율·생성 간격·E2E를 정하고 queue/KV/GPU/host와 연결합니다. queue 증가, 긴 입력, 수집 단절, 배포 회귀 중 사건 두 개를 선택합니다.

**선택 B: 온라인+배치 임베딩.** 고정 문서/query 집합, chunk/model/차원 계약, latency·texts/s·backlog·누락/중복을 정의합니다. batch/길이 상한, CPU 공급 지연, 수집 누락, 인덱스 실패 중 두 사건을 선택합니다. vector DB 구성은 선택 과제입니다.

두 선택 모두 다음 산출물을 제출합니다.

1. 요구사항·workload·품질/SLO·측정 경계 1장.
2. 환경 원장·metric 이름/type/단위/labels·지원 확인표.
3. 정상·사건·복구 구간이 표시된 대시보드와 raw 기록.
4. 사건별 경쟁 가설 두 개, 원인을 가르는 검사, 조치/원복.
5. 변경 한 개의 전후 비교: 표본 수·변동·정확성·goodput·비용.
6. 알림/runbook·관측 실패 탐지·다음 담당자의 재현 절차.
7. 실행한 것·조사한 것·미검증 부분의 구분.

### 채점 기준

| 항목 | 배점 |
| --- | --- |
| 측정 계약·정확한 단위/분모·재현 조건 | 20 |
| 정상 출력·품질·기준선 | 20 |
| 원인 구별과 증거·내부 설명 | 25 |
| 조치·원복·동일 조건 회복 | 20 |
| SLO·알림·비용·한계·전달 가능한 기록 | 15 |

예시 통과 기준은 80/100이며 **실측하지 않은 결과를 실측으로 표기, 실패/timeout을 숨긴 분모, 정확성 검증 누락**은 점수와 별개로 재제출합니다. 장비가 없는 조사형은 같은 구조로 채점하되 A–E 실측 이수와 구분합니다.

## 소스 읽기 확장

[출처와 소스 지도](references.md)를 이용해 metric 한 개를 생성 지점까지 추적합니다. “어느 요청이 언제 histogram에 들어가는가”, “실패와 cancellation은 어디서 빠지는가”, “어느 entity의 GPU 값인가” 중 하나를 고르고 고정 commit에서 설명합니다. 문서의 이름과 실제 코드가 다르면 버전 차이를 기록하고 쿼리 계약을 수정합니다.
