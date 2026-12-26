# OpenStack 실제 LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 가상 머신이 켜지는 것과 네트워크로 접속할 수 있게 되는 조건을 분리합니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 전용 DevStack에서 인스턴스 상태, 포트 연결, 주소와 접근 결과를 확인합니다. 모의 응답만으로 접속 성공을 판단할 수 없습니다. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[← 이 코스의 학습 순서·다음 단계](../learning-path.md)

[과정](../README.md) · [환경 준비](../environment.md) · [운영 카드](../operations.md#basic-lab)

## 제공물과 수행 순서

| 순서 | 자료 | 제공/준비 경계 |
| --- | --- | --- |
| 0 | [환경](../environment.md), [설정 예시](config/clouds.yaml.example) | 실제 OpenStack·계정·CLI·image/flavor는 별도 준비 |
| 1 | [첫 클라우드](first-cloud.md), [cloud-init](config/cloud-init.yaml) | 실제 CLI 수동 생성·관측·SSH/HTTP 절차 |
| 2 | [읽기 전용 수집기](observe.py) | 기본은 무통신 plan; `--run`에서 지정 UUID의 제한된 필드 조회 |
| 3 | [사건 두 개](incidents.md) | SG HTTP 규칙 제거·복원, 전용 프로젝트 quota 거부·원복 |
| 4 | [스토리지 복구](storage-recovery.md) | 게스트 디스크 확인·파일 checksum·안전한 detach/reconnect 수동 절차 |
| 5 | [다중 노드](multinode.md), [자동화](automation.md) | 별도 노드·권한·코드 구현 과제. 완성 배포기 아님 |
| 6 | [미니 캡스톤](capstone.md) | 두 프로젝트·웹/DB·격리·복구 통합 |
| 기록 | [증거 양식](evidence-template.json), [검증 상태](validation.md) | 예측·실제 관측·미검증을 분리 |

아래 명령은 **저장소 루트**에서 실행합니다. 환경에 따라 `python` 대신 `python3`를 사용합니다. 첫 명령은 인증·네트워크 접근·CLI 실행을 하지 않습니다.

```bash
python3 provisioning/openstack/labs/observe.py
python3 -B -m unittest discover -s provisioning/openstack/labs -p test_observe.py -v
```

실제 조회는 UUID를 채운 후 명시적으로 선택합니다. `--expect-project-id`는 cloud alias 오입력을 발견하기 위한 검사이며 endpoint 자체의 신뢰성을 검증하는 기능은 아닙니다.

```bash
python3 provisioning/openstack/labs/observe.py --run --cloud openstack-lab --expect-project-id PROJECT_UUID --server SERVER_UUID --network NETWORK_UUID --volume VOLUME_UUID
```

수집기는 `token issue`의 project_id만 받아 scope를 확인하고, 지정 자원의 ID·상태와 허용된 소수 필드만 반환합니다. 인증 token 자체·user-data·전체 server show·stderr 원문을 출력하지 않습니다. `OS_*` 환경 변수는 `OS_CLIENT_CONFIG_FILE`을 제외하고 자식 CLI에서 제거하므로 cloud 설정에 region·CA 등을 명시합니다. 자원 목록 전체 수집·생성·삭제·상태 강제 변경·자동 재시도는 없습니다. 한 명령당 timeout을 적용합니다. 인증 실패/프로젝트 불일치는 중단하며 일부 조회 실패는 JSON에 남기고 exit 1을 반환합니다.

출력에 UUID·내부 용량 정보 등이 남으므로 공개 전에 검토합니다. API 조회 시간은 CLI 실행·인증·통신 시간을 포함하며 Nova API 순수 처리 시간으로 해석하지 않습니다. 단위 테스트는 fake CLI를 사용하고 실제 OpenStack 동작을 증명하지 않습니다.

모든 생성/변경 명령은 [첫 LAB](first-cloud.md)과 [사건](incidents.md)의 Bash 수동 절차에만 있습니다. 중간 실패 시 생성 명령을 무작정 다시 실행하지 말고 UUID 원장과 잔존 자원을 확인합니다. 삭제는 이름 검색이나 전체 목록 파이프라인 대신 정확한 소유 UUID만 대상으로 합니다.
