"""12강 가상 사례. 실제 장비를 조회하거나 정비를 승인하지 않는다."""
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Plan:
    role: str
    response_ok: bool = True
    single_target: bool = True
    stop_check: bool = True
    members: int = 3
    left: int = 2
    spare: bool = True
    active: bool = False
    drained: bool = True
    in_flight: int = 0
    vip_tested: bool = True


def decide(p):
    if not p.response_ok or not p.single_target:
        return "보류 · 앱 상태와 변경 범위 확인"
    if not p.stop_check:
        return "보류 · 정지 가능 판정 미통과"
    if p.role == "MON":
        if not (0 < p.members and p.members // 2 < p.left < p.members):
            return "보류 · 남은 MON이 과반수 미달"
    elif p.role == "OSD":
        if p.left < 2:  # 수업의 복제 풀 size 3, min_size 2에서만 쓰는 가정
            return "보류 · 한 PG라도 최소 두 사본 미달"
    elif p.role in ("MGR", "MDS"):
        if not p.spare:
            return "보류 · 일을 이어받을 후보 없음"
        if p.active:
            return "인계 먼저 · 새 담당자와 기존 대기 상태 확인"
    elif p.role in ("RGW", "HAProxy", "Keepalived"):
        if not p.spare or not p.vip_tested:
            return "보류 · 대체 경로 미확인"
        if p.role == "Keepalived" and p.active:
            return "인계 먼저 · VIP 단일 소유 확인"
        if not p.drained or p.in_flight != 0:
            return "대기 · 새 요청 우회와 기존 요청 완료 확인"
    else:
        return "보류 · 모르는 역할"
    return "다음 검사 · 실제 서비스 경로와 복귀 계획"


CASES = (
    Plan("MON", left=1), Plan("MGR", active=True), Plan("OSD", left=1),
    Plan("MDS", active=True, spare=False), Plan("RGW", in_flight=1),
    Plan("HAProxy", vip_tested=False), Plan("Keepalived", active=True),
)


if __name__ == "__main__":
    for example in CASES:
        print(example.role, "|", decide(example))
    print("RGW 재확인 |", decide(replace(CASES[4], in_flight=0)))
