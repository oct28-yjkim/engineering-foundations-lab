# LAB 운영 방침 — 추가·검증 주기·버전·깨진 LAB·폐기

[전체 지도](../STUDY_GUIDE.md) › [기술 글쓰기](README.md) › LAB 운영 방침

LAB 상태는 날짜가 붙은 값이고, 기한이 지나면 자동으로 드러납니다. 사람이 매번 점검하지 않아도 CI와 사이트 배지가 오래된 LAB을 알려 주도록 하는 것이 이 방침의 목적입니다. 형식은 [LAB 표준](lab-standard.md), LAB 내용은 [기본 LAB 규격](lab-contract.md)을 따릅니다.

## 1. 신규 LAB 추가 기준

코스를 새로 받는 기준은 두 가지입니다. 업무에서 실제로 쓰는 서비스이거나 직접 요청한 주제여야 하고, 기존 코스와 대부분 겹치면 새 코스 대신 기존 코스에 합칩니다(예: Vault와 OpenBao는 강의가 94~95% 겹쳐 `secrets-management/shared`로 통합).

새 LAB은 `beta`로 공개할 수 있습니다. `stable`로 올리려면 아래를 모두 만족해야 합니다.

- [ ] `lab.yaml`이 정적 검사를 통과한다
- [ ] `lab_up` → `lab_check` → `lab_down`이 돌고, `lab_down` 뒤 남은 리소스가 없다
- [ ] 강의의 모든 `bash`·`sql` 블록이 러너로 실행되거나 마커에 사유가 있다
- [ ] 예상 출력은 `--fill`로 실측값을 채웠고, 손으로 쓴 출력은 "출력 예시"로 표시했다
- [ ] 버전이 패치까지 고정되어 있다
- [ ] `cost.tier`가 있고 유료 블록에는 `paid` 마커가 있다
- [ ] bash(Ubuntu·Amazon Linux 공용)로 쓰고, PowerShell은 Windows 전용 절차만 남겼다
- [ ] `status.level`이 `normal-verified` 이상이다

## 2. 검증 주기

| 런타임 | 자동 검증 | 사람 검증 | `review_by` 기본값 |
| --- | --- | --- | --- |
| none, cli, python | 모든 PR(단위 테스트) + 주 1회 | 필요 없음 | 실측일 + 180일 |
| docker, compose | 코스가 바뀐 PR + 주 1회 전체 | 필요 없음 | 실측일 + 180일 |
| kind, vm | 가능하면 CI(kind) | 분기 1회 | 실측일 + 90일 |
| cloud, gpu, api | 없음 | 메이저 버전이 바뀔 때 실행, 분기마다 요금표·CLI 문법 검토 | 실측일 + 90일 |

`ci: smoke`·`full` 코스는 주간 CI가 통과할 때마다 사실상 다시 검증된 것이므로 배지에 CI 날짜가 붙습니다. `ci: manual` 코스는 사람이 실행한 뒤 `verified_at`과 `review_by`를 고치고 `validation.md`에 무엇을 돌렸는지 남깁니다.

## 3. 버전 고정과 업데이트

- **고정 단위:** 컨테이너 이미지는 패치 태그(`postgres:18.7`), pip는 `==`, CLI 바이너리는 정확한 버전입니다. `latest`와 태그 없음은 정적 검사가 막습니다. 다이제스트 고정은 선택입니다.
- **버전을 적는 곳:** compose 이미지 태그는 compose 파일이 원본이고 사이트가 자동으로 읽습니다. compose 밖 도구(CLI·pip·바이너리)는 `lab.yaml`의 `versions`에 적습니다.
- **업데이트:** Renovate가 매달 1일 업데이트 PR을 엽니다(`renovate.json`). 패치는 CI가 통과하면 자동 머지하고, 마이너는 같은 PR에 묶어 직접 머지합니다. 출력이 바뀌어 예상 출력 비교가 실패하면 `lab_run.py --fill`로 갱신해 같은 PR에 커밋합니다.
- **메이저 버전:** 강의 내용이 바뀔 수 있어 자동으로 올리지 않습니다. Renovate 대시보드 이슈에서 승인한 것만 PR이 열립니다.
- 강의 본문에 적은 버전 숫자(예: "PostgreSQL 18.7 기준")는 업데이트 PR에서 함께 고칩니다.

## 4. 미검증·깨진 LAB

| 상황 | 즉시 | 30일 경과 | 90일 경과 |
| --- | --- | --- | --- |
| 미검증(`design`, `record-analysis`) | `beta`로 공개, 배지 "미검증". 본문에 면책 문장을 쓰지 않음 | 변화 없음 | 변화 없음(실행 환경이 생기면 실측 후 승격) |
| 주간 CI 실패 | `lab-broken` 이슈 자동 생성, 배지 "CI 실패". 업스트림 변경이 원인이면 직전 버전으로 되돌림 | `stable`이면 `beta`로 강등, README 맨 위 한 줄 안내 | `deprecated` 후보 |
| `review_by` 지남 | 배지 "검토 기한 지남", 월간 이슈 목록에 포함 | 변화 없음 | `stable`이면 `beta`로 강등 |

CI가 다시 통과하면 이슈를 닫고 강등 전 `lifecycle`으로 되돌립니다.

## 5. 소유와 폐기

- **소유:** 개인 저장소라 소유자는 저장소 주인 한 명이고 CODEOWNERS는 두지 않습니다. 상태를 누가 보증하는지는 `status.verified_by`(`ci`·`manual`)로, 마지막 검증 PR은 `validation.md`에 남깁니다.
- **폐기 기준(하나라도 해당):** 업스트림 프로젝트 지원 종료·아카이브, 90일 넘게 깨진 채 수리 계획 없음, 다른 코스와 대부분 중복, 더 이상 학습 대상이 아님.
- **폐기 절차:**
    1. `lifecycle: deprecated`와 `replaced_by`(대체 코스)를 적습니다. 사이드바에는 남고 "폐기 예정" 배지가 붙습니다.
    2. 다음 분기에 `retired`로 바꾸면 LAB 목록에서 빠집니다. 파일은 `archive/`로 옮기고 `python3 scripts/check_links.py`로 깨진 링크가 없는지 확인합니다.
    3. 내용은 git 이력에 남습니다.

## 6. 참고한 사례

| 사례 | 가져온 것 |
| --- | --- |
| [Killercoda·Katacoda 시나리오](https://interactive-docs.oreilly.com/configuration/index-json.html) | 단계별 verify 스크립트(exit 0 통과), 소요 시간·난이도 메타데이터 |
| [Instruqt 수명주기 스크립트](https://docs.instruqt.com/sandboxes/lifecycle-scripts) | setup·check·cleanup 동사 고정, `FAIL:` 메시지 규약 |
| [The Carpentries 레슨 생애주기](https://docs.carpentries.org/resources/curriculum/lesson-life-cycle.html) | pre-alpha→stable→Retired 단계와 승격 기준 |
| [Google Codelabs 형식](https://github.com/foxfoxio/tools/blob/v2.2.3/FORMAT-GUIDE.md) | Draft·Published·Deprecated 상태 값, 목록 자동 생성 |
| [Azure Innovation Engine](https://raw.githubusercontent.com/Azure/InnovationEngine/main/README.md) | 예상 출력 블록 앞 HTML 주석 마커와 유사도 비교 |
| [Software Engineering at Google 10장](https://abseil.io/resources/swe-book/html/ch10.html) | 문서 소유자와 freshness 날짜, 오래된 문서 알림 |
| [Renovate regex 매니저](https://docs.renovatebot.com/modules/manager/regex) | YAML 안 버전 자동 업데이트 |
