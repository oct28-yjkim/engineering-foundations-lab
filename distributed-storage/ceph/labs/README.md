# Ceph 실습 준비 — 내 컴퓨터에서 사본 배치를 확인하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 복제본이 물리적으로 어디에 놓이는지가 장애 후 가용성에 어떤 영향을 주는지 알아봅니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 복제본을 디스크와 호스트별로 표시하고 한 호스트가 멈췄을 때 남는 사본을 셉니다. 모형, 실제 데몬, 다중 호스트는 별도입니다. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[과정 소개](../README.md) · [학습 순서](../learning-path.md) · [검증 기록](validation.md)

| 항목 | 안내 |
| --- | --- |
| 목적 | 같은 데이터의 사본을 어디에 두는지에 따라 서버 한 대가 멈췄을 때 어떤 차이가 생기는지 예측합니다. |
| 관련 강의 | [00 사본 배치](../lessons/00-why-ceph.md)부터 [12 데몬 교체](../lessons/12-daemons.md)까지 다룹니다. |
| 구조 | [저장 위치 그림](../lessons/00-why-ceph.md)과 [예제 코드](demo.py)를 대조합니다. 실제로는 Python 프로세스 하나에서 계산합니다. |
| 제약 | 사본 수와 배치 조건을 설명하는 모형입니다. 실제 CRUSH 계산, 디스크 속도, 클러스터 가용성을 검증할 수는 없습니다. |

## 1. 브라우저에서 먼저 해 보기

[서버 스위치 열기](placement.html)에서 서버 a를 껐다가 다시 켜 보세요. 이번에는 b만 끕니다. 한 서버에 사본이 모인 쪽에서는 어느 서버를 끄느냐에 따라 접근할 수 있는 사본 수가 0개 또는 3개로 크게 달라집니다.

## 2. 똑같은 질문을 Python으로 풀기

[실습 파일 받기](../../../foundations/preparation.md#강의에-나온-파일은-어디에-있나요)에서 안내한 저장소 루트로 이동하세요. Ubuntu 또는 Windows의 WSL2 Ubuntu에서 Bash를 엽니다. Python 3.8 이상이면 추가 패키지나 관리자 권한이 필요 없습니다.

```bash
python3 --version
python3 distributed-storage/ceph/labs/demo.py 00
```

**예상 출력**

```text
같은 서버에 세 사본 | a 정지 후 0개
서로 다른 서버에 세 사본 | a 정지 후 2개
```

두 줄 모두 서버 a만 끈 결과입니다. 첫 줄은 사본이 전부 a에 있었고, 둘째 줄은 b와 c에도 한 장씩 있었습니다. 전원이 돌아오면 a에 있는 사본도 다시 볼 수 있다고 가정한 예제입니다.

끝의 `00`을 원하는 강의 번호로 바꾸면 됩니다. 예를 들어 다음 두 명령은 저장 공간을 계산하고 장애 뒤 사본 수를 비교합니다.

```bash
python3 distributed-storage/ceph/labs/demo.py 04
python3 distributed-storage/ceph/labs/demo.py 11
```

[06강](../lessons/06-cephfs.md)만 임시 폴더에 짧은 예시 파일을 만들고 이름을 바꾼 뒤 정리합니다. 나머지 원리 모형은 메모리에서만 계산합니다. 한꺼번에 볼 때는 마지막 인수로 `all`을 줍니다.

**11강 추가 실험**에서는 [작업 중에 들어온 주문](handoff.html)을 시점별로 살펴봅니다. [관측 기록 판정 연습](../rehearsal.md)에서는 `python3 distributed-storage/ceph/labs/audit.py`로 [가상 기록](requests.csv)을 읽어 시간 초과와 관측 공백을 따로 셉니다. `demo.py all`과 별도로 실행하세요.

## 3. 화면에 다른 결과가 나온다면

| 증상 | 먼저 확인할 곳 |
| --- | --- |
| `can't open file` | `pwd`와 `ls distributed-storage/ceph/labs/demo.py`로 현재 위치를 확인합니다. |
| `invalid choice` | 첫 강의는 `0` 대신 두 자리 번호 `00`을 입력합니다. |
| 06강에서 권한 오류가 남 | 내 계정으로 파일을 만들 수 있는 임시 폴더가 있는지 확인하세요. Windows에서는 WSL2의 Ubuntu 터미널에서 실행하세요. |
| `ceph: command not found` | 실제 장비용 선택 명령을 열었는지 확인하세요. 기본 예제에는 `ceph` 프로그램을 쓰지 않습니다. |

## 4. 프로세스 하나를 교체해 보려면

- [12강](../lessons/12-daemons.md)의 기본 예제는 `python3 distributed-storage/ceph/labs/preflight.py`로 실행합니다.
- 실제 프로세스는 [일회용 Docker 실험](process.md)에서 바꿉니다. 외부 Ceph 서버가 필요 없습니다. [전환 중 측정 기록](validation.md#live)을 함께 보세요.
- 별도 실습망을 준비했다면 [관리·저장 데몬](control.md) 또는 [파일·객체·접속 경로](access.md)로 이동하세요.

## 5. 실제 장비에서 해 보려면

[08강](../lessons/08-cluster.md)에서 별도의 가상 머신과 빈 디스크를 준비하는 절차를 확인하세요. 공개 클라우드를 사용하면 요금이 생길 수 있습니다. **명령을 실행할 장비, 디스크의 용도, 데이터 보존 여부 중 하나라도 확실하지 않으면 여기서 멈추세요.** 자동 검사는 이 명령을 건너뜁니다. `lab_down`은 수동으로 만든 가상 머신과 디스크를 관리하지 않습니다.

## 6. 교재를 검증할 때

공통 러너를 쓰려면 저장소 루트에서 `requirements-lab.txt`의 패키지를 준비한 Linux Python 환경을 사용합니다.

```bash
python3 -B -m unittest discover -s distributed-storage/ceph/labs -p 'test_*.py'
python3 -B scripts/lab_run.py distributed-storage/ceph
```

[공통 실습 표준](../../../foundations/lab-standard.md) · [검증 기록과 한계](validation.md)
