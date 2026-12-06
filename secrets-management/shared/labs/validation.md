# 검증 기록 — Vault·OpenBao 코스

[LAB 도구](README.md) · [코스 홈](../../README.md)

## 2026-12-06 통합 딥다이브 재작성

환경: Ubuntu 24.04 클라우드 컨테이너, Docker Engine 29.9.3, curl, jq, Python 3, OpenSSL 3.0.13.

| 검사 | OpenBao 2.7.3 | Vault 2.2.2 | 비고 |
| --- | --- | --- | --- |
| 00~08 강의 LAB bash 블록 | 실행·통과 | 실행·통과 | 예상 출력은 실측값. 토큰·키는 `...`로 줄임 |
| 제품 페이지 LAB (namespace, self-init, Enterprise 차단, audit API) | 실행·통과 | 실행·통과 | |
| `compare.sh` | 실행 | 실행 | 출력은 [제품 비교](../comparison.md) |
| `engine_lab.py --run-local` (Compose) | PASS, oracle 8개 | PASS, oracle 8개 | |
| `unittest` (offline·engine mock) | 132개 OK | | 모형·mock 테스트 |

실행하지 못한 것:

| 항목 | 이유 |
| --- | --- |
| 클라우드 KMS·HSM auto-unseal, External keys / Managed Keys | 클라우드 계정·HSM 없음. 개념과 문서만 |
| ACME로 실제 인증서 발급 | ACME 서버가 대상 도메인에 접속할 수 없는 환경. directory 조회까지 |
| ML-DSA 인증서 서명 검증 | OpenSSL 3.5 이상 필요 (환경은 3.0.13) |
| Control group (OpenBao), identity template glob 거부·SPIFFE auto-auth (Vault) | 릴리스 노트 기준으로 표에만 기재 |

이미지 받기: Docker Hub의 `postgres:17.12-alpine`은 이 환경에서 **429 Too Many Requests**가 났습니다. `mirror.gcr.io/library/postgres:17.12-alpine`을 받아 `postgres:17.12-alpine`으로 태그해 실행했습니다([04강](../lessons/04-leases-dynamic-db.md)). Vault·OpenBao 이미지는 Docker Hub에서 정상으로 받았습니다.

## 이전 기록 (2026-10-04)

Windows·CPython 3.12.14, Docker CLI 27.5.1에서 offline 모형 80개·engine mock 52개 테스트 PASS, Compose `config --quiet` PASS. 당시 기준 버전은 OpenBao 2.7.1, Vault 2.1.1이었습니다.
