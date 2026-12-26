# 두 사건 — 정상 동작에서 원인 구분과 회복까지

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 두 장애가 발생한 시점 → 원인을 구분하는 로그와 복구 요청 결과

1. **Skydive에 요청** “이 문서에서 ‘두 장애가 발생한 시점’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** 준비 조건을 확인하고 아래 절차에서 한 단계만 선택하세요. 시작 상태를 기록하고 실습 환경에서 그 단계만 직접 수행하세요.
3. **결과 확인** **원인을 구분하는 로그와 복구 요청 결과**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[← 이 코스의 학습 순서·다음 단계](../learning-path.md)

[첫 LAB](first-cloud.md)의 동일 Bash 세션·변수·UUID 원장을 사용합니다. 기준선 SSH·HTTP·데이터 검증이 실패했다면 사건을 추가하지 않습니다. 전용 학습 자원에 **한 변인씩** 적용하고 결과는 [운영 보고서](../../../foundations/templates/incident-report.md)에 남깁니다.

## 사건 A: ACTIVE인데 HTTP 연결 실패

**예측:** HTTP ingress 규칙을 제거하면 새 TCP/8080 연결이 실패하지만 SSH 규칙과 게스트 웹 서비스는 유지됩니다. 이미 성립한 연결은 stateful SG/conntrack 때문에 계속 동작할 수 있어 새 curl 프로세스로 검사합니다.

1. `HTTP_RULE_ID`, `SG_ID`, `SERVER_ID`의 연결과 원래 규칙을 확인합니다. 포트의 다른 SG가 8080을 허용한다면 먼저 이 실습 조건과 맞추고 변경을 기록합니다.
2. 아래 한 규칙만 제거합니다. SSH 규칙은 진단 통로로 유지합니다.

```bash
osc security group rule show "$HTTP_RULE_ID"
osc security group rule delete "$HTTP_RULE_ID"
curl --fail --connect-timeout 5 --max-time 10 "http://$FIP_ADDRESS:8080/"
```

3. 경쟁 가설은 **SG 차단 / 웹 프로세스 중단 / FIP·라우팅 문제**입니다. `server show`, port의 SG, 게스트 `systemctl`, 게스트 loopback curl을 비교합니다. 상태 ACTIVE만으로 가설을 지우지 않습니다. SSH도 실패한다면 이 사건 외의 원인을 조사하고 추가 변경을 멈춥니다.
4. 동일 CIDR·protocol·port로 규칙을 복원합니다. 새 rule UUID를 원장에 갱신합니다.

```bash
HTTP_RULE_ID=$(osc security group rule create --ingress --ethertype IPv4 --protocol tcp --dst-port 8080 --remote-ip "$CLIENT_CIDR" "$SG_ID" -f value -c id)
curl --fail --connect-timeout 5 --max-time 10 "http://$FIP_ADDRESS:8080/"
```

**통과:** 이전과 동일한 marker, SSH·데이터 정답 유지, rule 전후 ID/내용과 관측 시간. 제거 후에도 새 연결이 성공했다면 미재현으로 기록하고 겹치는 규칙·경로·전파 지연을 조사합니다. 성공하는 결과를 만들려고 광범위 방화벽을 끄지 않습니다.

## 사건 B: VM 수 quota로 생성 요청 거부

운영자가 관리하는 **이 LAB만 존재하는 전용 프로젝트**에서 수행합니다. shared 프로젝트나 실제 업무가 있는 프로젝트에서는 수행하지 않습니다. quota 모델·권한이 CLI 변경을 지원하지 않으면 관리자가 격리 프로젝트에 지원되는 방식으로 설정합니다. 일반 사용자가 환경을 바꿀 권한이 없다면 B는 미실행으로 남기고 접근 거부 자체를 장애 복구 성공으로 세지 않습니다.

**예측:** instance count quota를 현재 사용량 1로 제한하면 기존 VM은 계속 서비스하고, 두 번째 VM 생성은 quota로 거부됩니다. 이는 물리 자원 부족이나 scheduler의 NoValidHost를 주입한 실험이 아닙니다.

1. 운영자 cloud alias를 별도 `ADMIN_CLOUD`로 정합니다. 현재 프로젝트에 기존 VM 1대만 있고 삭제/생성 중인 작업이 없는지 일반 사용자 목록과 운영자 사용량 관측을 대조합니다. 원래 instances quota를 `ORIGINAL_INSTANCES_QUOTA`에 정확히 기록합니다. `-1`이면 무제한이었다는 뜻도 기록합니다. 이 실험은 원래 quota가 2 이상 또는 무제한이고, 두 번째 작은 VM을 수용할 cores/RAM/port quota와 실제 capacity가 충분할 때 진행합니다. 원래 quota가 1이면 이 복구 검증 조건을 만족하지 않으므로 별도 프로젝트를 준비합니다.
2. 관리자가 대상 UUID를 재확인하고 다음을 실행합니다. 배포가 unified limits 등 다른 quota 관리 방식을 사용하는 경우 이 명령을 억지로 적용하지 말고 해당 release의 운영 절차를 사용합니다.

```bash
openstack --os-cloud "$ADMIN_CLOUD" quota show --compute "$PROJECT_ID"
openstack --os-cloud "$ADMIN_CLOUD" quota set --instances 1 "$PROJECT_ID"
```

3. 일반 사용자 `osc`로 같은 image/flavor/network를 사용해 두 번째 생성 요청을 한 번만 보냅니다. stdout/stderr 원문은 로컬에서 읽고 공개 보고서에는 오류 종류·코드·request ID만 정제해 남깁니다.

```bash
osc server create "$LAB_NAME-quota-probe" --image "$IMAGE_ID" --flavor "$FLAVOR_ID" --network "$NET_ID" --security-group "$SG_ID" --key-name "$KEY_NAME"
```

4. quota 거부인지 인증/이미지/네트워크 오류인지 구분합니다. 예상과 달리 객체가 생성됐으면 그 UUID를 원장에 기록하고 추가 생성을 멈춥니다. API timeout도 생성되지 않았다는 증거가 아닙니다. 정확한 후보 객체를 조회해 부분 성공을 조사합니다.
5. 성공/실패/미재현에 관계없이 운영자가 원래 quota를 복원합니다.

```bash
openstack --os-cloud "$ADMIN_CLOUD" quota set --instances "$ORIGINAL_INSTANCES_QUOTA" "$PROJECT_ID"
openstack --os-cloud "$ADMIN_CLOUD" quota show --compute "$PROJECT_ID"
```

6. 실패 객체가 없음을 확인한 뒤 같은 조건의 두 번째 VM 생성·ACTIVE를 검증합니다. 다른 자원/quota 때문에 실패하면 회복 미완료입니다. 생성된 정확 UUID만 삭제하고 기존 VM의 SSH·HTTP marker·데이터 checksum을 재검산합니다.

**통과:** 원래 quota·주입값·실제 오류·원복값·재생성 결과·잔존 객체 0(주 VM 제외). 기존 주 VM의 정상 서비스가 유지됐다는 증거도 필요합니다. 비교 연구로 충분한 quota 상태에서 작은 flavor/Placement 조건을 바꿀 수 있으나 이것은 별도 OS05 과제입니다.

[quota CLI](https://docs.openstack.org/python-openstackclient/2026.1/cli/command-objects/quota.html)와 [Nova quotas](https://docs.openstack.org/nova/2026.1/admin/quotas.html)를 실제 배포 설정과 대조합니다.
