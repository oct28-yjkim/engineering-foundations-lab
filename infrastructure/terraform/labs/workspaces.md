# Terraform workspace — 같은 코드, 서로 다른 state

[← 기본 plan/apply](README.md) · [학습 순서](../learning-path.md) · [다음: module·lifecycle →](../lessons/04-modules-lifecycle.md)

## 1. 먼저 이해할 것

CLI workspace는 같은 working directory/backend에서 사용할 **state를 선택**합니다. `dev`를 선택했다고 입력 변수·클라우드 계정·권한이 자동으로 dev가 되지는 않습니다. 이번 실습은 기존 `terraform_data` 코드 그대로 dev와 prod state를 만든 뒤, workspace 선택과 입력 선택을 따로 검산합니다. [공식 workspace 설명](https://developer.hashicorp.com/terraform/language/state/workspaces).

준비: [환경 안내](../../shared/environment.md)의 새 사본과 `$iacTerraform`, `$iacRun`, 이어서 [기본 LAB](README.md)의 default workspace 적용까지 완료합니다. 같은 PowerShell에서 진행합니다. 이 fixture는 built-in 자원 3개와 local backend만 사용합니다.

```powershell
Set-Location -LiteralPath (Join-Path $iacRun 'infrastructure/terraform/labs/local')
& $iacTerraform workspace show
& $iacTerraform workspace list
```

예상은 `default`입니다. 기존 dev/prod가 보이면 다른 실험과 섞지 말고 새 사본에서 시작합니다.

## 2. dev state에 적용

```powershell
& $iacTerraform workspace new dev
& $iacTerraform plan -input=false -no-color -detailed-exitcode '-var=unit_name=dev-lab' '-out=dev.tfplan'
$LASTEXITCODE
& $iacTerraform show -no-color dev.tfplan
```

예상: exit 2, `unit_name=dev-lab`, 정확히 3개 create입니다. default에서 만든 자원이 있어도 새 dev state에는 없기 때문입니다. 계획을 확인한 뒤 적용합니다.

```powershell
& $iacTerraform apply -input=false -no-color dev.tfplan
& $iacTerraform output -json
$iacDevId = & $iacTerraform output -raw unit_id
& $iacTerraform plan -input=false -no-color -detailed-exitcode '-var=unit_name=dev-lab'
$LASTEXITCODE
```

동일 입력의 재계획은 exit 0입니다. 적용했던 `-var`가 다음 plan의 기본값으로 영구 저장되는 것은 아닙니다.

## 3. prod state와 비교

```powershell
& $iacTerraform workspace new prod
& $iacTerraform plan -input=false -no-color -detailed-exitcode '-var=unit_name=prod-lab' '-out=prod.tfplan'
& $iacTerraform show -no-color prod.tfplan
```

다시 정확히 3개 create, `unit_name=prod-lab`인지 확인한 뒤 적용합니다.

```powershell
& $iacTerraform apply -input=false -no-color prod.tfplan
$iacProdId = & $iacTerraform output -raw unit_id
& $iacTerraform plan -input=false -no-color -detailed-exitcode '-var=unit_name=prod-lab'
$LASTEXITCODE
$iacDevId -ne $iacProdId
```

예상은 exit 0과 `True`입니다. resource 주소가 같아도 연결된 ID와 state가 다릅니다. local backend의 파일을 읽어 확인합니다. 이 합성 fixture 외의 state에는 비밀이 있을 수 있으므로 전체 state를 보고서에 붙이지 않습니다.

```powershell
$iacDevState = Get-Content -Raw -LiteralPath 'terraform.tfstate.d/dev/terraform.tfstate' | ConvertFrom-Json
$iacProdState = Get-Content -Raw -LiteralPath 'terraform.tfstate.d/prod/terraform.tfstate' | ConvertFrom-Json
$iacDevState.lineage -ne $iacProdState.lineage
& $iacTerraform workspace select dev
(& $iacTerraform output -raw unit_id) -eq $iacDevId
```

두 결과 모두 `True`여야 합니다. state 파일을 손으로 복사하거나 수정하지 않습니다.

## 4. 흔한 실수: workspace만 바꾸고 입력을 빠뜨리기

dev를 선택한 상태에서 **계획만** 만듭니다.

```powershell
& $iacTerraform plan -input=false -no-color -detailed-exitcode
$LASTEXITCODE
```

예상은 exit 2입니다. 코드의 기본 입력 `terraform-lab`과 현재 dev state의 `dev-lab`이 달라 변경이 제안됩니다. 원인은 workspace가 깨진 것이 아니라 입력 선택 누락입니다. 이 계획은 적용하지 않습니다.

```powershell
& $iacTerraform workspace show
& $iacTerraform plan -input=false -no-color -detailed-exitcode '-var=unit_name=dev-lab'
$LASTEXITCODE
```

예상은 `dev`, exit 0입니다. `workspace`, backend, 변수, identity를 함께 확인해야 하는 이유를 설명합니다. 이어서 `workspace select default` 후 기본 LAB의 입력으로 plan하면 원래 default도 변경 없음이어야 합니다.

## 5. 지원 범위와 완료

제출: 세 workspace의 이름, dev/prod의 서로 다른 lineage·ID, 잘못된 입력의 exit 2, 올바른 입력의 exit 0, default 복귀 결과입니다. 생성한 state는 실습 사본에 남습니다.

이 실험은 local backend의 namespace 분리입니다. 접근 권한·계정·secret·장애 범위 격리는 입증하지 않습니다. 별도 권한과 배포 수명이 필요한 환경은 별도 root module/backend와 identity로 분리하는 대안을 비교합니다. HCP Terraform workspace와 CLI workspace도 구별합니다. remote backend workspace 지원·lock 경쟁은 별도 환경 과제입니다.
