# 운영체제

[전체 학습 지도](../../STUDY_GUIDE.md)

[Ubuntu Server 24.04 디스크 빌드](../numa/platform-build.md) · [루트 파일시스템 조립](../acceleration/lessons/00-hardware.md) · [커널 소스 빌드](../acceleration/lessons/01-kernel.md)

**같은 파일을 백업하는데 왜 한 서버만 느릴까요?** 파일을 읽는 프로세스부터 살펴보고, CPU가 데이터를 가져오는 경로를 따라갑니다. 마지막에는 직접 빌드한 운영체제에서 가속 기능을 켜기 전과 후의 결과를 비교합니다.

처음이라면 세 과정을 순서대로 진행하세요. 전체 24주 과정이며, 이미 다뤄 본 내용은 건너뛰어도 됩니다.

## 1. POSIX·Linux · 8주

백업 명령을 실행하면 어떤 프로세스가 파일을 열까요? 셸에서 명령을 실행하고 Linux가 파일을 읽고 쓰는 과정을 추적합니다. 실행 중인 프로그램이 CPU를 쓰는지, 입출력을 기다리는지도 확인합니다.

[과정 목차](../posix-linux/README.md) · [Ubuntu 실습 환경](../posix-linux/environment.md) · [첫 강의에서 배포판과 커널 구분하기](../posix-linux/lessons/00-interfaces.md)

## 2. NUMA · 4주

실행할 CPU를 정하면 데이터도 가까운 메모리에 놓일까요? CPU를 고정한 뒤 메모리의 위치만 바꿔 접근 시간을 비교합니다. [Kubernetes 사례](../numa/kubernetes.md)에서는 네트워크 카드까지 같은 NUMA 노드에 배치하는 이유를 살펴봅니다.

[과정 목차](../numa/README.md) · [실습 장비 확인](../numa/environment.md) · [첫 강의에서 CPU와 메모리 위치 읽기](../numa/lessons/00-topology.md)

## 3. 인프라 하드웨어 가속 · 12주

파일 검사 시간이 줄면 백업 전체도 그만큼 빨라질까요? Ubuntu 이미지와 커널을 빌드해 부팅한 뒤 읽기·검사·전송 방식을 한 번에 하나씩 바꿉니다. 결과가 같은지 확인하고 전체 소요 시간과 CPU 사용량을 비교합니다.

[과정 목차](../acceleration/README.md) · [빌드 환경 준비](../acceleration/environment.md) · [첫 강의에서 Ubuntu 이미지 만들기](../acceleration/lessons/00-hardware.md)

실습 장비가 없다면 [세 가지 실측 결과](../acceleration/labs/validation.md)에서 처리 시간이 줄어든 경우와 CPU만 절약한 경우를 비교해 보세요.
