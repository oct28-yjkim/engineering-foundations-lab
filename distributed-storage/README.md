# 분산 스토리지 — 서버 한 대가 꺼져도 파일을 열려면

[전체 학습 지도](../STUDY_GUIDE.md) › 분산 스토리지

영수증 사진을 저장해 두는 컴퓨터 한 대가 멈췄습니다. 가게에서는 어제 결제한 손님에게 영수증을 다시 보내 달라는 요청을 받았습니다. 사진을 세 번 저장해 뒀다면 지금 열 수 있을까요?

세 장을 어디에 뒀는지부터 확인해야 합니다. 한 컴퓨터에 디스크를 세 개 달았다면 전원이 나가는 순간 셋 다 읽을 수 없습니다. 다른 컴퓨터에도 사본이 있다면 거기서 사진을 찾을 기회가 있습니다. 여러 대의 컴퓨터가 서로 협력해 데이터를 저장하는 방식을 **분산 스토리지**라고 합니다.

## 처음이라면

[Ceph 첫 글에서 서버 한 대를 꺼 보세요](ceph/lessons/00-why-ceph.md). 화면 속 모형이므로 프로그램을 설치할 필요가 없습니다. 이제 두 번째 질문을 해 봅시다. 사진은 다시 열리는데 사본이 두 개만 남았다면 복구도 끝났을까요? [마지막 강의](ceph/lessons/11-recovery.md)에서 같은 상황을 다시 만납니다.

| 과정 | 배우는 내용 | 시작하는 방법 |
| --- | --- | --- |
| [Ceph](ceph/README.md) | 저장 위치 선택, 블록·파일·객체 사용, 상태 확인과 복구 | [00~12강 학습 순서](ceph/learning-path.md) · [Python 실습](ceph/labs/README.md) · [실제 데몬 교체](ceph/labs/process.md) |

## 다른 강의에서 넘어왔다면

- **[Hadoop](../data-processing/hadoop/README.md)**에서 본 파일 조각을 어느 서버에 놓을지 궁금하다면 [03강의 배치 규칙](ceph/lessons/03-crush.md)부터 읽어 보세요.
- **[OpenStack](../provisioning/openstack/README.md)**에서 만든 가상 디스크의 저장 위치가 궁금하다면 [05강의 RBD](ceph/lessons/05-rbd.md)를 보세요.
- **[온프레미스 모니터링](../observability/onprem-monitoring/lessons/08-long-term-ha.md)**에서 수집한 지표를 오래 보관할 곳이 필요하다면 [07강의 객체 저장소](ceph/lessons/07-rgw.md)를 열어 보세요.
