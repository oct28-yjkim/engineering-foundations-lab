# NATS 실습 안내

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 메시지가 도착한 횟수와 실제 처리한 횟수를 구분하고 확인 응답의 역할을 배웁니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 같은 메시지 ID의 전송, 전달, ACK, 재전달 횟수를 따로 세세요. 서버와 클라이언트 준비를 확인합니다. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[← 이 코스의 학습 순서·다음 단계](../learning-path.md)

| 칸 | 내용 |
| --- | --- |
| 목적 | 강의 00~07의 LAB 블록을 실행하는 환경(`env.sh`)과 도구(`nt`), 단일 서버 정확성 검사 10개(`lab_check`)를 준비합니다 |
| 관련 강의 | [00 한눈에 보기](../lessons/00-overview-first-message.md) · [05 클러스터](../lessons/05-raft-recovery.md) · [06 보안·운영](../lessons/06-security-operations.md) |
| 구조 | 단일 서버는 [그림 0-1](../lessons/00-overview-first-message.md#2-구조), 3노드 클러스터는 [그림 5-1](../lessons/05-raft-recovery.md#2-구조) |
| 제약 | 한 컴퓨터의 127.0.0.1만 사용. 비용 0원, 강의 하나 10초~1분, 전체 약 3분. 가용 영역·전원 장애·TLS는 재현하지 않음 |

## 1. 준비와 함수

```bash
source streaming/nats/labs/env.sh
lab_up          # nats-server 2.15.0(SHA256 확인) + nats-py 2.16.0 venv → lab-workspaces/
nats_reset      # 빈 단일 서버: 4222(클라이언트) · 8222(모니터링) · JetStream 저장 lab-workspaces/nats-run/single
```

| 함수 | 하는 일 |
| --- | --- |
| `lab_up` / `lab_down` | 바이너리·가상 환경 준비 / 모든 LAB 서버 종료와 `lab-workspaces/nats-*` 삭제 |
| `lab_check` | [native.md](native.md)의 정확성 검사 10개(자기 소유 임시 서버로 실행·정리) |
| `nats_up [설정]` · `nats_stop` · `nats_down` · `nats_reset` | 단일 서버 시작(설정 파일 선택) · 종료(데이터 유지) · 종료와 데이터 삭제 · 빈 서버로 다시 시작 |
| `cluster_up` · `cluster_down` · `node_stop N` · `node_start N` · `node_kill N` | 3노드 n1~n3(4222~4224 · 8222~8224 · 6222~6224) |
| `nt …` | [ntcli.py](ntcli.py): `pub` `sub` `req` `reply` `slow` `drain` `js pub` `stream` `consumer` `kv` `obj` `account` `server` |
| `mon 경로 [jq 필터]` | 모니터링 HTTP 조회. `MON_PORT=8223 mon /jsz`처럼 노드 선택 |
| `bgrun 이름 명령…` · `bgwait 이름` | 구독자 등을 백그라운드로 띄우고 준비될 때까지 기다림 · 끝난 뒤 출력 보기 |

`nt`는 공식 `nats` CLI(natscli)와 같은 일을 하는 작은 파이썬 도구입니다. 강의에서 비교할 값을 매번 같은 모양으로 출력하고, JetStream 관리 명령은 `$JS.API.*` 서브젝트에 JSON 요청을 직접 보내 "관리도 Core 요청·응답"이라는 것을 그대로 보여 줍니다. 공식 CLI 대응은 각 강의의 "기능 한눈에" 표에 있습니다.

## 2. 실행과 검증

```bash
python3 scripts/lab_run.py streaming/nats            # lab_up → 강의 00~07 블록 실행·예상 출력 비교 → lab_check → lab_down
python3 scripts/lab_run.py streaming/nats 05         # 05강만
python3 -B -m unittest discover -s streaming/nats/labs -p 'test_*.py'   # 원리 모형·native runner 단위 테스트
```

실측 기록은 [검증 기록](validation.md)에 있습니다.

## 3. 선택 부록

| 문서 | 내용 |
| --- | --- |
| [native.md](native.md) | `lab_check`가 실행하는 정확성 검사 10개의 내용과 예상 출력 |
| [offline.md](offline.md) | 서버 없이 상태 전이를 손으로 검산하는 CPU 원리 모형 4개 |

## 4. 심화 실험 과제

아래는 강의 LAB이 자동으로 실행하지 않는 확장 과제입니다. 각 항목은 **사전 예측 → 정상군 → 실패군 → 독립 원장 → 복구 증거**를 갖춥니다. 자세한 명세는 [심화 트랙](../advanced/README.md)에 있습니다.

| 과제 | 정상군·실패군 | 독립 원장·통과 기준 |
| --- | --- | --- |
| 재연결·drain | 구독 확인 뒤 발행 / 연결 끊김·버퍼 한계·느린 콜백 | 발행 시도·서버 처리·구독 관측 집합을 분리. 시간 초과를 유실로 단정하지 않음 |
| 중복 제거 창 | 같은 ID·다른 본문 / 창 밖 같은 ID / 다른 ID·같은 업무 키 | 저장 순번과 본문, 업무 원장의 고유 키로 각각 검산 |
| 소비자(consumer) 수명 | durable 재접속 / 삭제·재생성 / ACK 응답 유실 | 스트림 순번·전달 순번·재전달·ack_floor·업무 반영 수 비교 |
| 파일 저장 복구 | 정상 재시작 / 프로세스 강제 종료(`node_kill`) / 스냅샷 복원 | ACK 완료 집합·저장 메시지·해시·소비자 상태 비교. 프로세스 종료와 전원 장애 구분 |
| 쿼럼 | R3에서 1대 중단 / 과반 상실 / 오래 멈춘 노드 복귀 | 클라이언트 성공 응답·그룹 리더·최종 내용 |
| 계정 보안 | 테넌트 A/B, 제한 권한 / 다른 계정·미승인 서브젝트 | 허용·거부 표와 서버 로그. 와일드카드 과잉 허용·관리 API 권한 별도 검사 |
| 용량 | 같은 데이터·동시성·크기 / 느린 작업자·몰린 서브젝트 | p50·p95·p99, 오류율, `slow_consumers`, 미확인 수, 디스크 |

큰 부하·다중 호스트·방화벽·TLS·외부 클라우드는 허가된 별도 환경에서만 합니다.
