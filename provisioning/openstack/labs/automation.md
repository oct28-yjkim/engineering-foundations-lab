# 자동화 LAB — 조회에서 재실행 가능한 변경까지

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 같은 설정의 두 번째 실행 → 중복 생성과 추가 변경 건수

1. **Skydive에 요청** “이 문서에서 ‘같은 설정의 두 번째 실행’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** 준비 조건을 확인하고 아래 절차에서 한 단계만 선택하세요. 시작 상태를 기록하고 실습 환경에서 그 단계만 직접 수행하세요.
3. **결과 확인** **중복 생성과 추가 변경 건수**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[← 이 코스의 학습 순서·다음 단계](../learning-path.md)

[OS12](../advanced/02-multinode-automation.md#os12) · [Terraform](../../terraform/README.md)

기본 제공 코드는 읽기 전용 [observe.py](observe.py)입니다. 아래 SDK/Terraform 변경 자동화는 **학습자가 작성하는 확장 과제**이며 완성된 배포기나 검증된 provider 구성을 제공한다는 뜻이 아닙니다. 기존 CLI LAB의 자원을 Terraform으로 중복 생성하거나 자동 인수하지 않습니다.

## 1. SDK 조회 과제

전용 venv에 배포 release와 호환되는 openstacksdk를 설치하고 정확 버전을 기록합니다. 저장소 밖의 clouds.yaml을 사용합니다. [SDK 연결](https://docs.openstack.org/openstacksdk/latest/user/guides/connect.html)의 config 방식을 따라 다음 읽기 전용 예를 자신의 UUID로 실행합니다.

```python
import openstack

conn = openstack.connect(cloud="openstack-lab")
server = conn.compute.get_server("REPLACE_SERVER_UUID")
print({"id": server.id, "status": server.status})
conn.close()
```

연결 환경의 project/region/endpoint를 먼저 확인합니다. 이 짧은 예에는 CLI 수집기의 project guard나 timeout·출력 검사가 없으므로 그대로 무인 운영 코드로 사용하지 않습니다. 과제로 예상 project 검사·API timeout·필드 제한·404/403 구분을 추가하고, API 서버 없이 fake client로 오류 분기를 검사합니다. 실제 API 정합성은 별도 CLOUD-LAB입니다.

## 2. Terraform 구현 계약

새 root module과 새 접두사의 독립 자원으로 시작합니다. provider는 `terraform-provider-openstack/openstack`의 공식 [소스·문서](https://github.com/terraform-provider-openstack/terraform-provider-openstack)를 확인해 사용할 정확 버전을 선택하고 `.terraform.lock.hcl`을 남깁니다. 이 교재는 검증하지 않은 provider 버전을 임의로 고정하지 않습니다.

필수 입력은 cloud alias, 예상 project UUID, image/flavor/external network UUID, client CIDR, network CIDR, 공개키입니다. 비밀번호·개인키는 변수 기본값에 넣지 않습니다. resource 후보는 network/subnet/router/interface/SG/rule/instance/FIP/association/volume/attachment이며, 각 버전의 schema와 삭제 동작을 확인합니다.

| 순서 | 수행 | 독립 검증 |
| --- | --- | --- |
| 설계 | 예상 resource 주소·개수·의존성·보존 데이터 작성 | 기존 CLI 자원과 겹치지 않음 |
| plan | 생성/교체/삭제와 provider 선택 검토 | 예상 주소별 action 일치, 의도치 않은 delete 0 |
| apply | 선택된 격리 프로젝트에서 실행 | 실제 UUID·project·HTTP marker·checksum 확인 |
| 재계획 | 입력을 유지한 full plan | no-op와 실제 자원 동일성, refresh 실패와 구분 |
| 부분 실패 | 잘못된 image ID 등 제한된 한 조건 | 이미 만들어진 network 등 원장, 수정 후 중복 생성 없음 |
| 정리 | 보존할 volume과 제거할 실습 자원 분리 | state뿐 아니라 실제 자원·잔존 비용 확인 |

`sensitive`는 state 암호화가 아닙니다. state·saved plan·debug output은 Git 밖에 보관합니다. provider가 API timeout을 받았어도 원격 생성은 성공했을 수 있으므로 UUID/표식 조회 없이 무한 재시도하지 않습니다. 같은 이름 두 개도 가능하므로 이름만으로 중복 방지를 증명하지 않습니다. Terragrunt의 여러 unit은 이 작은 root의 정확성을 확인한 후 선택 확장합니다.

## 제출

최초 생성·동일 입력 재실행·한 입력 변경·부분 실패/회복 네 경우의 주소/UUID/action 원장, API 오류 처리, 원래 workload의 회복 결과를 제출합니다. CLI 정상 LAB을 지우고 다시 만드는 것만으로 IaC의 상태 관리와 부분 실패를 검증했다고 하지 않습니다.
