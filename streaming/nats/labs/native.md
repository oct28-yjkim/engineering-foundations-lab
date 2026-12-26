# 실제 Core NATS·JetStream 정확성 실습

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 구독과 확인 응답의 시점 → 실제로 재전달된 메시지 ID

1. **Skydive에 요청** “이 문서에서 ‘구독과 확인 응답의 시점’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** 준비 조건을 확인하고 아래 절차에서 한 단계만 선택하세요. 시작 상태를 기록하고 실습 환경에서 그 단계만 직접 수행하세요.
3. **결과 확인** **실제로 재전달된 메시지 ID**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[← 이 코스의 학습 순서·다음 단계](../learning-path.md)

| 칸 | 내용 |
| --- | --- |
| 목적 | 고정 서버·클라이언트로 Core 전달, no responders, 중복 제거, NAK 재전달, ACK, limits 보존, 업무 원장을 한 번에 검사(검사 10개) |
| 관련 강의 | [01](../lessons/01-architecture-subjects.md) · [02](../lessons/02-delivery-clients.md) · [03](../lessons/03-streams-publishing.md) · [04](../lessons/04-consumers-ack.md) |
| 구조 | 러너가 임의 포트에 자기 소유 서버 하나를 띄우고 끝나면 종료·저장소 삭제. [그림 0-1](../lessons/00-overview-first-message.md#2-구조)과 같은 단일 서버 배치 |
| 제약 | 단일 서버·짧은 실행. HA·전원 장애·DB 트랜잭션·중복 제거 창 만료는 검사하지 않음. 비용 0원, 약 5초 |

고정 **nats-server 2.15.0 + nats-py 2.16.0**으로 합성 메시지를 교환합니다. SDK mock이나 CPU 모델을 실제 서버 결과로 집계하지 않습니다. 저장소 루트에서 실행합니다.

## 준비

`env.sh`의 `lab_up`이 [환경 준비](../environment.md)의 두 단계를 대신합니다. 격리 venv(`lab-workspaces/nats-sdk-2.16.0`)에 nats-py를 설치하고, 공식 릴리스 archive를 받아 SHA256을 확인한 뒤 `lab-workspaces/nats-server-2.15.0` 아래에 풉니다. 이미 있으면 다시 받지 않습니다. GitHub 다운로드가 막힌 환경에서는 같은 버전의 공식 Docker 이미지(`nats:2.15.0`)에서 바이너리를 꺼냅니다.

```bash
source streaming/nats/labs/env.sh
lab_up
```

<!-- lab: expect -->
```text
nats-server: v2.15.0
```

## 실행

기본은 계획 출력이며 어떤 서버에도 접속하지 않습니다.

```bash
python3 -B streaming/nats/labs/native_lab.py
```

`lab_up`으로 준비했거나 공식 Linux archive를 [환경 안내](../environment.md)의 경로에 직접 준비한 경우:

```bash
ARCH=$(uname -m | sed 's/x86_64/amd64/; s/aarch64/arm64/')
NATS_BIN=$(realpath "lab-workspaces/nats-server-2.15.0/nats-server-v2.15.0-linux-$ARCH/nats-server")
./lab-workspaces/nats-sdk-2.16.0/bin/python -B streaming/nats/labs/native_lab.py --run-local --server-binary "$NATS_BIN"
./lab-workspaces/nats-sdk-2.16.0/bin/python -B -O streaming/nats/labs/native_lab.py --run-local --server-binary "$NATS_BIN"
```

예상 출력(두 번 실행 중 첫 번째, 두 번째도 같음):

<!-- lab: expect -->
```text
{
  "mode": "verified-local",
  "server_version": "2.15.0",
  "sdk_version": "2.16.0",
  "checks": [
    "core_subscription_flush_publish",
    "request_no_responders_is_error",
    "fresh_file_stream",
    "publish_id_dedup_same_sequence",
    "publish_dedup_first_body_wins",
    "explicit_ack_pending",
    "nak_redelivery_preserves_stream_sequence",
    "business_ledger_independent_of_delivery",
    "double_ack_pending_zero",
    "limits_retention_keeps_acked_message"
  ],
  "check_count": 10,
  "business": {
    "deliveries": 2,
    "naive_total": 14,
    "idempotent_total": 7,
    "applied_business_keys": 1,
    "transactional_database": false
  },
  "not_proven": [
    "HA/Raft",
    "power-loss durability",
    "database transaction",
    "end-to-end exactly-once",
    "dedup after window expiry"
  ],
  "owned_server_stopped": true,
  "owned_storage_removed": true
}
```

macOS는 해당 OS archive를 사용하고 executable 경로를 실제 추출한 `nats-server`의 **절대 경로**로 바꿉니다. Windows는 WSL2 Ubuntu에서 위 명령을 그대로 씁니다. `--server-binary`는 이미 신뢰를 확인한 파일만 지정하며 상대 경로는 거부합니다.

## 사전 예측과 oracle

| 순서 | 동작 | 예상 관측 |
| --- | --- | --- |
| Core | SUB를 flush한 뒤 합성 PUB | 지정 subject·payload 수신. flush는 업무 처리 ACK가 아님 |
| no responder | 아무 subscriber도 없는 request subject | NoResponders 오류. 일반 timeout을 같은 성공으로 취급하지 않음 |
| publish dedup | 같은 `Nats-Msg-Id`로 두 번 publish, body는 다르게 | 두 PubAck의 stream sequence 동일, 두 번째 duplicate 표시, 저장 body는 처음 것 |
| delivery | explicit ACK durable pull 소비자(consumer)로 첫 fetch | stream sequence와 첫 delivery attempt 확인 |
| retry | 첫 메시지 NAK 뒤 다시 fetch | 같은 stream sequence, 증가한 delivery count; 새 메시지가 아니라 재전달 |
| ACK 확인 | 재전달 메시지 `ack_sync` | 소비자 pending ACK가 0으로 수렴 |
| 저장과 소비 분리 | ACK 후 Limits stream 상태 조회 | 메시지 1건이 여전히 보존됨. ACK가 모든 정책의 삭제 조건은 아님 |
| 업무 처리 비교 | 같은 합성 업무 key를 두 delivery에서 처리 | 단순 횟수 2, 중복 방지 집합 기반 effect 1 |

업무 effect 비교는 **프로세스 메모리의 작은 oracle**입니다. 실제 DB의 unique constraint·transaction·crash durability를 검증하지 않습니다. PubAck와 double ACK를 확인해도 외부 결제·DB·메일이 exactly-once라는 결론은 나오지 않습니다.

runner는 새 이름의 stream/consumer를 자기 서버에만 생성하며 기존 서버/stream 삭제를 요구하지 않습니다. 정상/실패 종료에서 owned process와 임시 저장소 정리를 시도합니다. 강제 OS 종료까지 보장하지 않으며 다운로드한 바이너리와 venv는 남깁니다.

## 실패를 성공으로 읽지 않기

- 버전 불일치: 준비한 binary와 실행 venv를 확인합니다. 고정 값을 임의로 바꿔 검사를 우회하지 않습니다.
- 권한/로컬 socket/process 실행 거부: 현재 실행 환경의 허용 범위를 확인합니다. timeout이나 PermissionError는 메시지 거부 실험 PASS가 아닙니다. 보안 설정을 전역 해제하지 않습니다.
- 기동/응답 timeout: server exit·잘못된 실행 파일·자원 상태를 점검하고 원래 증거를 보존합니다. deadline을 크게 늘렸다는 사실만으로 안정성을 주장하지 않습니다.
- 예상과 다른 duplicate/metadata/pending 결과: 고정 SDK/서버 소스와 config를 대조합니다. JSON에 기대값을 직접 써 넣거나 assertion을 제거하지 않습니다.

## 이 실습 밖의 보장

재연결 buffer, Core queue fairness, dedup window 만료의 실제 경계, AckWait timer, MaxDeliver 고갈, retention별 삭제, 소비자 재시작, fsync/전원 장애, Raft 복제, route/gateway/leaf node, TLS/accounts/JWT, cross-language, KV/Object Store, backup/restore, DB 통합, 장시간 부하를 검증하지 않습니다. 이 항목은 [추가 실험](README.md)과 강의에서 독립적으로 수행합니다.
