# Terraform: 실제 로컬 plan/apply·관측·진단

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 설정과 현재 상태의 차이를 계획하고, 같은 변경을 반복해도 결과가 유지되는지 봅니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 실습용 로컬 상태에서 첫 계획과 적용 뒤 두 번째 계획의 변경 건수를 대조합니다. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[← 이 코스의 학습 순서·다음 단계](../learning-path.md)

[환경 준비](../../shared/environment.md) · [CPU 모형](../../shared/labs/README.md) · [실행 검증 기록](../../shared/validation.md)

실제 CLI 기준선이 기본 시작점입니다. 아래 정상 plan/state를 확보한 뒤 [운영·트러블슈팅](../operations.md)의 exit 분류·replacement·lock·부분 실패 진단으로 확장합니다. 원리 모형은 선택 부록이며 native 실행 전 필수 단계가 아닙니다.

실제 코드 [local/main.tf](local/main.tf)는 [공유 module](../../shared/modules/contract/main.tf)의 built-in `terraform_data` 3개만 사용합니다. `unit`과 `component["ingest"]`, `component["serve"]`의 주소·의존성을 관찰합니다. 외부 provider, cloud, provisioner는 없습니다.

기본 1–3절을 마치면 **[workspace별 state·입력 비교](workspaces.md)**를 이어서 수행합니다. 그다음 module/lifecycle 강의로 이동합니다.

## 1. init·검증·실제 테스트

공통 환경의 새 사본과 `$IAC_RUN`, `$TERRAFORM`을 준비한 bash 터미널에서 **한 명령씩 실행하고 오류 때 중단**합니다.

```bash
cd "$IAC_RUN/provisioning/terraform/labs/local"
"$TERRAFORM" init -input=false -no-color
"$TERRAFORM" validate -no-color
"$TERRAFORM" test -no-color
```

[테스트](local/tests/contract.tftest.hcl)는 ①apply 후 정확한 manifest·ID, ②변경 없는 plan의 ID 유지, ③잘못된 이름 거부의 3개 run입니다. 별도 test state를 사용하고 자기 합성 리소스를 teardown합니다. 실제 인프라가 있는 module의 `terraform test`를 안전한 정적 검사로 간주하지 않습니다. [공식 테스트](https://developer.hashicorp.com/terraform/language/tests).

## 2. 계획을 먼저 검토하고 적용

```bash
"$TERRAFORM" plan -input=false -no-color -detailed-exitcode -out=initial.tfplan; echo "exit=$?"
"$TERRAFORM" show -no-color initial.tfplan
```

`-detailed-exitcode`는 **0=변경 없음, 1=오류, 2=변경 있음**입니다. 최초 결과는 2이고 정확히 위 3개 `terraform_data`의 create만 있어야 합니다. backend는 이 사본의 local이어야 합니다. 다른 resource/provider, destroy, 예상 밖 입력이 있으면 적용하지 않습니다.

검토가 끝났을 때만 아래를 실행합니다. saved plan 적용은 별도 확인창 없이 로컬 state를 변경합니다.

```bash
"$TERRAFORM" apply -input=false -no-color initial.tfplan
"$TERRAFORM" output -json
"$TERRAFORM" plan -input=false -no-color -detailed-exitcode; echo "exit=$?"
```

독립 정답: unit은 `{unit_name="terraform-lab", upstream_unit="none", revision=1}`이며 component는 ingest/capacity 1, serve/capacity 2이고 둘의 unit_name도 terraform-lab입니다. resource UUID는 가변이므로 literal로 고정하지 않습니다. 동일 configuration 재계획은 exit **0**이어야 합니다. 이 0이 cloud drift나 장애 복구까지 검증한 것은 아닙니다.

## 3. replacement와 unknown 전파 — 계획만

```bash
"$TERRAFORM" plan -input=false -no-color -detailed-exitcode -var=revision=2 -out=replacement.tfplan; echo "exit=$?"
"$TERRAFORM" show -no-color replacement.tfplan
```

예상: `unit`의 `triggers_replace` 때문에 replacement 하나, unit.output을 참조하는 두 component의 update가 계획됩니다. input의 unit_name이 unknown으로 바뀌는 이유를 graph로 설명합니다. `1 to add, 2 to change, 1 to destroy`는 리소스 4개의 교체가 아니라 replacement를 create/delete 각각에 포함한 표기입니다. 기본 실습은 이 계획을 적용하지 않습니다.

선택 추가 과제: 새 사본에서 component의 map key 변경과 capacity 변경을 비교하고 resource identity가 유지되는 조건을 입증합니다. `moved`, import, state migration, provider 오류·remote lock 경쟁은 별도 과제이며 제공 fixture가 자동 검증하지 않습니다.
