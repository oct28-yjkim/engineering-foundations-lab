# 용어 표준 — 표기 원칙과 통일안

[전체 지도](../STUDY_GUIDE.md) › [기술 글쓰기](README.md) › 용어 표준

같은 개념은 모든 코스에서 같은 말로 씁니다. 2026-12-06 점검에서 맞춤법이 틀린 외래어(메세지, 디렉토리 등)는 0건이었지만, 같은 개념을 한글·영문·다른 한글로 섞어 쓴 곳이 많았습니다(replica 222회 · 복제본 57회 · 레플리카 22회 등). 이 문서는 그 혼용을 없애는 기준입니다.

## 1. 표기 원칙

[쿠버네티스 한글화 가이드](https://kubernetes.io/ko/docs/contribute/localization_ko/)의 우선순위를 그대로 씁니다.

1. 본문은 한글 단어(우리말·한자어·외래어)로 씁니다. 외래어는 [국립국어원 외래어 표기법](https://kornorms.korean.go.kr/regltn/regltnView.do?regltn_code=0003)을 따릅니다.
2. 페이지에서 처음 나올 때 한 번만 `복제본(replica)`처럼 영문을 병기합니다. 제목도 포함입니다.
3. 명령, 설정 키, API 이름, 로그 문자열은 원문 그대로 둡니다(`min.insync.replicas`, `kind: Deployment`, `ISR`). 코드 서체로 씁니다.
4. 제품·기능 고유명사는 공식 이름을 씁니다(Amazon EBS, KRaft, Transit Gateway).
5. 표기가 갈리면 [AWS 한국어 공식 문서](https://docs.aws.amazon.com/ko_kr/glossary/latest/reference/glos-chap.html) 표기를 기준으로 맞춥니다. 학습자가 실무에서 가장 많이 읽는 문서와 같은 말을 쓰기 위해서입니다(2026-12-06 결정). AWS에 없는 용어는 해당 제품의 한국어 공식 문서(쿠버네티스 등) → [TTA 정보통신용어사전](http://terms.tta.or.kr/) → 리포에서 가장 많이 쓰는 표기 순으로 정하고, 이 표에 추가합니다.

## 2. 통일안

| 영문 | 통일안 | 쓰지 않을 표기 | 근거 |
| --- | --- | --- | --- |
| replication / replica | 복제 / 복제본 | 레플리카, 리플리케이션, 복사본 | TTA: replication = 복제. 쿠버네티스 `replicas` 필드와 레플리카셋(ReplicaSet)은 예외 |
| copy (백업 등) | 사본 | 복사본 | 리포 최다(205회) |
| snapshot | 스냅샷 | 스냅숏 | AWS 한국어 문서("DB 스냅샷", "EBS 스냅샷"). TTA·표준어는 "스냅숏"이지만 원칙 5에 따라 AWS 표기 |
| commit | 커밋 | 커미트, 설명이 아닌 "확정" | 업계·쿠버네티스 문서 표기. "확정"은 뜻을 풀어 쓸 때만 |
| column / row | 열 / 행 | 컬럼, 칼럼, 로우 | AWS 한국어 문서·TTA 용어사전 "열"·"행", 리포 최다(열 390회, 행 956회) |
| index / query / transaction / schema | 인덱스 / 쿼리 / 트랜잭션 / 스키마 | 색인, 질의 | 리포 최다. 검색엔진의 동작(indexing)을 말할 때만 "색인 작업" 허용 |
| compaction / compression | 컴팩션 / 압축 | compaction을 "압축"으로 쓰는 것 | 두 개념이 한 단어로 겹치면 구분할 수 없음 |
| broker · topic · partition · offset | 브로커 · 토픽 · 파티션 · 오프셋 | 본문 속 영문 | 원칙 1 |
| leader · follower | 리더 · 팔로워 | 본문 속 영문 | 원칙 1 |
| producer · consumer | 생산자 · 소비자 | 프로듀서, 컨슈머, 본문 속 영문 | 원칙 5. AWS 한국어 문서 Kinesis Data Streams("생산자 구현", "소비자 구현")·MSK 시작하기("콘솔 생산자", "소비자 창"). 일반 의미와 겹치므로 페이지 첫 등장에 `생산자(producer)`처럼 병기 |
| consumer group · rebalance | 소비자 그룹 · 재조정 | 컨슈머 그룹, 리밸런스 | 원칙 5. AWS MSK 문서 "소비자 그룹은 재조정이 성공적으로 완료된 후 STABLE". CloudWatch 지표 이름 등 원문은 코드 서체로 그대로 |
| Pod · Deployment · Secret · Service | 파드 · 디플로이먼트(Deployment) · 시크릿(Secret) · 서비스 | 본문 속 Pod | [쿠버네티스 한글화 용어집](https://kubernetes.io/ko/docs/contribute/localization_ko/#한글화-용어집) |
| namespace · endpoint · sidecar | 네임스페이스 · 엔드포인트 · 사이드카 | 본문 속 영문 | 쿠버네티스 한글화 용어집 |
| control plane · data plane | 컨트롤 플레인 · 데이터 플레인 | 제어 평면, 데이터 평면 | 쿠버네티스 한글화 용어집 |
| context | 컨텍스트 | 콘텍스트 | AWS 한국어 문서·쿠버네티스 용어집 "컨텍스트"(국립국어원 규범 미확정) |
| repository | 리포지토리 | 레포, 리포지터리 | AWS 한국어 문서("Git 리포지토리", "ECR 리포지토리"). "저장소"는 store·storage 뜻으로만 씀 |
| load balancer | 로드 밸런서 | 로드밸런서, 부하 분산기 | 띄어쓰기 통일 |
| latency / throughput | 지연 시간 / 처리량 | 레이턴시, 스루풋 | 리포 최다 |
| checkpoint · tokenizer · fine-tuning | 체크포인트 · 토크나이저 · 미세 조정 | 파인튜닝 | 리포 최다 |
| region · availability zone | 리전 · 가용 영역 | 지역(클라우드 리전의 뜻일 때) | AWS 한국어 문서 |

맞춤법상 이미 통일된 표기는 계속 지킵니다: 메시지, 디렉터리, 셸, 스레드, 아키텍처, 메서드, 액세스, 캐시, 템플릿, 메타데이터.

## 3. 검사

`python3 scripts/content_lint.py --terms`가 2절의 "쓰지 않을 표기"를 본문(코드 블록·인라인 코드 제외)에서 찾아 줄 번호와 통일안을 출력합니다. 표를 고치면 `scripts/content_lint.py`의 `TERMS`도 같이 고칩니다.
