# MCP Gateway & Registry 실습 검증 기록

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 검증 기록 읽기</summary>

**읽기 목표** 과거에 검증한 범위와 현재 환경에서 다시 확인할 범위를 구분합니다.

1. **Skydive에 요청** “이 기록에서 실행 환경과 확인한 결과가 함께 적힌 부분을 짚어 줘.”
2. **기록 대조** 기록 한 건을 골라 버전, 입력, 관찰값을 적고 내 실습 조건과 나란히 놓으세요.
3. **결과 확인** 같은 조건에서 직접 재현한 항목에만 오늘의 관찰값을 적으세요. 기록이 없는 항목은 미확인으로 두세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

- **목적** · 별칭으로 선택한 창고와 조회 수량을 대조하고 [요청 헤더와 로그인 사용자](#headers)를 구분합니다.
- **관련 강의** · [00. 두 창고의 재고 조회](../lessons/00-virtual-tools.md)
- **구조** · 2026-12-13, Ubuntu(WSL) Python 3.12.3에서 [설정 파일](warehouses.json)과 [로컬 모형](inventory.py)을 실행했습니다.
- **제약** · 창고와 계정은 예시입니다. 전체 게이트웨이 배포, MCP 세션 협상, 실제 인증 기관과 운영 권한은 검증 범위에서 제외했습니다.

## 로컬 실습에서 확인한 결과

| 조건 | 확인한 결과 |
| --- | --- |
| 두 별칭 제거 | `duplicate name: lookup_inventory`를 출력하고 종료 코드 1로 중단했습니다. |
| 별칭 유지 | `/virtual/inventory/mcp`에 `seoul_stock`과 `busan_stock` 두 개가 표시됐습니다. |
| 같은 상품 조회 | `/seoul`은 7개, `/busan`은 2개였습니다. 두 경로 모두 원래 이름은 `lookup_inventory`입니다. |

## 설정 형식 확인

별도로 Windows Python 3.12.14와 Pydantic 2.14.3에서 원본 프로젝트 1.40.0의 [가상 서버 모델](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/registry/schemas/virtual_server_models.py)을 사용했습니다. `warehouses.json`을 `CreateVirtualServerRequest.model_validate_json`으로 읽고 그 결과를 `VirtualServerConfig`로 변환했습니다. 두 모델 모두 경로와 도구 두 개를 읽었고 초기 `is_enabled` 값은 `False`였습니다. 실제 등록 시에는 [서버와 도구가 존재하는지 확인하는 절차](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/registry/services/virtual_server_service.py#L526-L590)도 거칩니다.

## 다시 확인하기

저장소 최상위 폴더에서 실행합니다. 첫 명령은 Python 표준 라이브러리만 사용하고 두 번째는 [공통 러너 환경](../../../foundations/lab-standard.md)이 필요합니다.

```bash
python3 -B -m unittest discover -s ai-agents/mcp-gateway-registry/labs -p 'test_*.py'
python3 -B scripts/lab_run.py ai-agents/mcp-gateway-registry
```

[단위 테스트](test_inventory.py) 7개와 강의 명령 블록 3개를 확인했습니다. 이름 중복 사례는 실패를 예상하고 종료 상태와 문구를 함께 검사했습니다. 공통 러너로 출력을 채운 뒤 다시 실행한 결과 출력 불일치와 건너뛴 블록은 모두 0개였습니다.

<a id="headers"></a>

## 요청 헤더와 로그인 사용자 실습

2026-12-13, Ubuntu 24.04(WSL), Python 3.12.3에서 [헤더 처리 가이드](../request-headers.md)의 사례를 두 번 실행했습니다. 두 실행 모두 실제 HTTP POST로 `tools/call` 본문을 전송했습니다. 가상 계정 두 개와 실행할 때마다 새로 만든 임시 인증값을 사용했습니다.

| 확인한 동작 | 백엔드 입구에서 관찰한 값 | 업무 처리 결과 |
| --- | --- | --- |
| E · 같은 사용자로 세 번 호출 | `Lab-A01` → `Lab-B02` → 헤더 없음 | 각 요청별 추적값 유지, 생략 시 이전 값 없음 |
| C · 같은 사번·부서·테넌트를 두 사용자가 전송 | 두 요청 모두 `LAB-000 / demo / sample` | 첫 계정은 `LAB-101 / sales / north`, 둘째는 `LAB-202 / support / south` |
| 사용자 정보 없이 인증된 호출 | 클라이언트의 쿠키·게이트웨이 인증값·`X-User` 미전달 | 백엔드용 임시 인증값으로 첫 계정 확인 |
| 로그인 없이 사번만 전송 | 모의 게이트웨이가 401 반환 | 업무 호출 0건 |
| 클라이언트용 인증값을 백엔드에 직접 제시 | 모의 백엔드가 401 반환 | 업무 호출 0건 |

### 1. Python만으로 실행

저장소 최상위 폴더에서 [헤더 테스트](test_request_headers.py)를 실행합니다. 모의 게이트웨이와 백엔드가 `127.0.0.1`의 임시 포트에서 실행되고 종료됩니다. 다섯 검사 모두 통과했습니다. 위의 전체 단위 테스트 명령에는 창고 7개와 헤더 5개가 포함됩니다.

```bash
python3 -B ai-agents/mcp-gateway-registry/labs/test_request_headers.py
```

### 2. Nginx와 원본 필터로 다시 실행

Linux에서 Nginx 실행 파일이 `PATH`에 있어야 합니다. 일반 사용자로 실행합니다. [1.40.0의 원본 파일](https://github.com/agentic-community/mcp-gateway-registry/blob/ce85c150bd00e7db0ba3e1bbf9fe16bc432f6f06/auth_server/server.py)을 준비하고 아래 마지막 경로를 해당 파일 위치로 바꿉니다.

```bash
python3 -B ai-agents/mcp-gateway-registry/labs/check_nginx_headers.py /path/to/auth_server/server.py
```

[선택 실습 코드](check_nginx_headers.py)는 임시 설정으로 Nginx를 띄우고 [원본 필터](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/auth_server/server.py#L8601-L8661)와 [교환 성공 후 헤더 처리 부분](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/auth_server/server.py#L10461-L10468)만 분리합니다. 실행할 코드의 SHA-256이 검토한 값과 다르면 중단합니다. Nginx 1.24.0에서 같은 다섯 검사를 통과했습니다. 출력의 `observed`는 백엔드가 받은 가상 입력이고 `effective`는 업무 처리에 사용한 값입니다.

**해석 범위** · Nginx는 헤더 전달에 필요한 지시어만 적용했습니다. 로그인·토큰 교환은 임시 대응표로 재현했고 사번·부서·테넌트를 다시 설정한 부분은 실습용 백엔드 코드입니다. 두 401은 모의 서비스에서 확인한 상태 코드입니다. 실제 환경에서는 [스테이징 확인 절차](../request-headers.md#verify)를 별도로 진행합니다.

## 실제 등록 후에 확인할 항목

이 기록의 7개와 2개는 예제에 고정된 수량입니다. 실제 창고의 데이터와 게이트웨이 권한은 [온보딩 가이드](../backend-onboarding.md#test)에 따라 검증하고 [별도 검증표](../onboarding-checklist.md)에 기록하세요.
