# Envoy 수동·직접 구현 LAB

[계획](curriculum.md) · [환경](../environment.md) · [fixture·측정](../lab-contract.md)

> 아래 과제 전에 딥다이브 강의의 LAB을 먼저 실행합니다: [E-01](lessons/01-static-proxy.md#5-lab) · [E-02](lessons/02-routing.md#5-lab) · [E-03](lessons/03-timeout-retry.md#5-lab) · [E-04](lessons/04-protection.md#5-lab) · [E-05](lessons/05-tls-xds.md#5-lab). 강의의 `lab/` 파일을 출발점으로 삼아 자기 설정을 만듭니다.

모든 LAB은 **공식 예제 기반 직접 구성**입니다. 고정 Envoy 이미지와 공식 예제 commit을 기록하고, 본인이 만든 설정 파일을 저장합니다. Envoy admin은 제한된 로컬 접근만 사용합니다.

## E-L1 — 정상 경로와 서로 다른 두 사건

**정상:** 공통 v1/v2 backend를 준비하고 Envoy listener → HTTP route → v1 cluster를 연결합니다. 설정 검증 모드로 파일을 검사한 뒤 시작합니다. backend 직접 요청과 프록시 요청 각각 20건의 version·ID를 확인합니다.

**관측:** admin의 /config_dump, /clusters, /stats에서 실제 listener·route·endpoint를 확인합니다. access log에 request ID, upstream host, response code, response flags, response code details, duration을 남깁니다. 설정 위치와 실제 포트를 문서에 기록합니다.

**사건 A:** 정상 Host를 잘못된 Host로 바꿉니다. 앱 404인지 proxy의 route 불일치인지 backend 로그 유무와 선택 route를 비교합니다. Host를 복원하고 20건을 다시 검산합니다.

**사건 B:** route를 그대로 둔 채 해당 backend 프로세스만 중지합니다. route는 존재하지만 upstream 연결이 실패한다는 가설과 route 누락 가설을 로그·endpoint로 가릅니다. backend를 복원하고 동일 입력을 확인합니다.

**완료:** 정상/사건/회복 설정과 로그, 다른 두 원인의 설명. 제품이 항상 같은 503/flag를 낸다고 고정하지 말고 관측한 값의 해당 버전 의미를 확인합니다.

## E-L2 — 시간 예산·재시도·보호

1. /delay/2000의 직접 응답 시간을 측정합니다. request timeout을 1초로 제한하고 retry를 끈 채 프록시 응답과 backend 완료 시각을 비교합니다.
2. /fail에서 retry를 끈 경우와 추가 retry 최대 1회를 설정한 경우를 비교합니다. client 20건의 요청에 대해 upstream 시도 수와 지연을 셉니다.
3. timeout과 per-try timeout을 함께 설정할 때 총 예산 안에 몇 번의 시도가 가능한지 먼저 계산합니다. 설정 변경 뒤 실제 시도와 차이를 설명합니다.
4. 별도의 실험에서 낮은 동시 요청 한계와 지연 backend를 사용해 overflow를 시도합니다. [부하 상한](../environment.md) 안에서 재현하지 못하면 미재현으로 남깁니다.
5. 최소 두 endpoint 중 하나에만 503을 넣고 outlier 설정·최대 제외 비율·healthy/panic 조건을 기록합니다. 탐지·제외·재편입을 관측하고 오류 주입을 해제합니다.

**완료:** 정상/실패 요청을 분리한 지연, retry 증폭률, overflow와 endpoint 제외의 차이. 이 LAB의 GET 결과로 비멱등 쓰기 요청의 retry 안전성을 주장하지 않습니다.

## E-L3 — TLS와 xDS

TLS는 직접 만든 CA·서버 인증서로 시작합니다. 올바른 DNS 이름과 CA로 성공한 뒤 이름 또는 CA 하나만 바꿔 실패시킵니다. curl의 검증을 끄지 않고 정상값으로 되돌립니다. downstream과 upstream 중 어느 구간을 암호화했는지 표시합니다.

xDS는 [공식 개요와 예제 링크](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/operations/dynamic_configuration)에서 해당 릴리스와 맞는 관리 서버 예제를 골라 별도로 기동합니다. 정상 route 업데이트를 보낸 뒤, 필드 검증에 실패하는 업데이트 하나를 보내 수락/거절과 version·nonce를 기록합니다. 관리 서버 로그, Envoy 로그, active config, 실제 요청을 함께 비교합니다. 실패한 업데이트 이후 이전 설정의 처리 상태를 측정하고 정상 업데이트로 복구합니다.

**완료:** TLS 구간도와 검증 결과, xDS 정상 변경·거절·회복 기록. 관리 서버를 준비하지 못했다면 E06은 조사 완료·실행 미수행으로 표시합니다.

---

[이전: E-05 TLS·동적 설정](lessons/05-tls-xds.md) · [전체 읽기 순서](../learning-path.md) · [다음: Cilium C-01](../cilium-gateway/lessons/01-gateway-api-first-route.md)
