# OpenStack 트랙 작성·검증 기록

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 검증 기록 읽기</summary>

**읽기 목표** 과거에 검증한 범위와 현재 환경에서 다시 확인할 범위를 구분합니다.

1. **Skydive에 요청** “이 기록에서 실행 환경과 확인한 결과가 함께 적힌 부분을 짚어 줘.”
2. **기록 대조** 기록 한 건을 골라 버전, 입력, 관찰값을 적고 내 실습 조건과 나란히 놓으세요.
3. **결과 확인** 같은 조건에서 직접 재현한 항목에만 오늘의 관찰값을 적으세요. 기록이 없는 항목은 미확인으로 두세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

검사일: **2026-12-05 (Asia/Seoul)**. 이 기록은 교재와 보조 도구의 작성 환경 검증이며 학습자의 CLOUD-LAB 실행 기록이 아닙니다.

## 실행한 검사

| 항목 | 결과 | 증명하는 범위 |
| --- | --- | --- |
| Python 관측 도구 단위 테스트 | 10개 통과 | 무통신 기본값, project guard, 출력 필드 제한, 오류/timeout 처리, CLI 환경 변수 분리 |
| 기본 collector 실행 | PLAN, network_calls 0 | 실제 CLI·인증 호출 없이 실행 계획 출력 |
| Python 문법·증거 JSON | 통과 | 소스 파싱·JSON 문법 |
| YAML 예시 | 3개 파싱 통과, PyYAML 6.0.2 | cloud-init/clouds/Kolla fragment 문법. 서비스별 schema·배포 성공은 미검증 |
| 문서 Bash 블록 | 20개 `bash -n` 통과 | shell 문법만 검사; 명령 자체는 실행하지 않음 |
| 내부 링크·anchor·커리큘럼 구조 | 통과 | 새 문서와 추가 안내 링크, 14모듈·7강·14 anchor 연결 |
| 소스 지도 | 3개 commit·6개 경로/symbol 확인 | Nova·Neutron·Cinder의 고정 소스 존재. 제품 테스트 실행 아님 |
| 저장소 통합 | 최신 Kubeflow·GPU 관측 자료를 보존해 병합 | 기존 트랙 유지, 제품 목록 19개로 갱신 |

단위 테스트는 fake subprocess 응답만 사용합니다. 실제 API 응답 필드·권한·버전 호환성과 서비스 의미는 검증하지 않습니다. `all_reads_ok`는 workload 정상이나 데이터 정합성 PASS가 아닙니다.

## 재실행 가능한 로컬 검사

저장소 루트에서 Python 3.10+로 실행합니다. dependency 설치나 클라우드 접근이 없습니다.

```text
python provisioning/openstack/labs/observe.py
python -B -m unittest discover -s provisioning/openstack/labs -p test_observe.py -v
```

작성 환경은 Windows이며 Bash는 문법 검사에만 사용했습니다. Python 실행기는 3.12 계열입니다. YAML 파서는 별도 임시 검증 디렉터리에 준비했으며 교재나 실행 도구의 dependency로 추가하지 않았습니다. API/SDK/CLI·배포 환경은 이 검사로 설치하지 않았습니다.

## 실행하지 않은 항목

- DevStack/Kolla 설치·Linux/중첩 가상화·실제 OpenStackClient API 호출.
- VM 생성·SSH·cloud-init·HTTP marker·FIP/OVN 패킷 경로.
- SG/quota 사건 재현·원복, Cinder attach/detach·format·checksum·복구.
- 다중 노드·migration·evacuation·Controller HA·Ceph·backup 서비스.
- Terraform provider/SDK 변경 자동화·실제 plan/apply·소스 단위/functional/Tempest 테스트.
- 최종 프로젝트의 DB 배포·독립 복원·프로젝트 간 권한/통신 격리.

위 항목은 [환경](../environment.md)을 준비한 뒤 [기본 LAB](README.md)에 따라 직접 수행하고 증거를 추가해야 합니다. 기대 결과와 실제 결과를 별도 칸에 기록하며, 미재현/권한 부족/미지원은 성공으로 표시하지 않습니다.
