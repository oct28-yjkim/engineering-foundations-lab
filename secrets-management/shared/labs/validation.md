# 검증 기록 — Vault·OpenBao 코스

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 검증 기록 읽기</summary>

**읽기 목표** 과거에 검증한 범위와 현재 환경에서 다시 확인할 범위를 구분합니다.

1. **Skydive에 요청** “이 기록에서 실행 환경과 확인한 결과가 함께 적힌 부분을 짚어 줘.”
2. **기록 대조** 기록 한 건을 골라 버전, 입력, 관찰값을 적고 내 실습 조건과 나란히 놓으세요.
3. **결과 확인** 같은 조건에서 직접 재현한 항목에만 오늘의 관찰값을 적으세요. 기록이 없는 항목은 미확인으로 두세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

## 2026-12-27 · [02강 토큰 수명과 연쇄 폐기](../lessons/02-auth-policy-token.md)

GitHub Actions의 Ubuntu에서 `python3 scripts/lab_run.py secrets-management/shared 02`를 실행했습니다. 기본 실행 대상 14개와 준비·과정 검사·정리가 모두 통과했습니다. [실행 로그](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52043659479/job/160918039431)

**LAB 2-5**　OpenBao에서 발급 TTL 600초와 유효한 잔여 시간을 확인했습니다. 부모 폐기 후 부모와 자식은 각각 403, 독립 토큰은 200을 반환했습니다.

[LAB 도구](README.md) · [코스 홈](../../README.md)

## 2026-12-06 LAB 표준 러너 전환

`python3 scripts/lab_run.py secrets-management/shared`가 강의 00~08의 bash 블록을 순서대로 실행하고 예상 출력과 대조합니다. 토큰·lease ID·인증서 serial·시각처럼 매번 바뀌는 값은 `lab.yaml`의 `runner.masks`로 가립니다.

| 환경 | 결과 |
| --- | --- |
| 클라우드 컨테이너(Ubuntu 24.04, Docker 29.9, OpenSSL 3.0.13) | 00~08 통과, `lab_up` → `lab_check` → `lab_down` 뒤 남은 컨테이너·볼륨 0 |
| GitHub Actions ubuntu-latest(Ubuntu 26.04) | full 통과 |

러너에서 바뀐 점: 00의 apt 설치 블록과 07의 Vault 전용 블록은 사유를 달아 건너뜁니다. 06의 `openssl verify` 실패 시연은 `expect-fail`입니다. Ubuntu 26.04의 새 OpenSSL은 인증서 주체를 `CN=...`(이전 `CN = ...`)로 찍어 마스크로 맞췄고, 08의 Raft 리더는 실행마다 다른 노드가 될 수 있어 노드 이름을 비교하지 않습니다.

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
