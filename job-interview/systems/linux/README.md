# Linux 시니어 면접 실습 / Senior Linux interview labs

[CPU 첫 문제 / Start with CPU](../posts/09-cpu.md) · [실습 준비 / Lab setup](../labs/README.md) · [검증한 범위 / What was verified](../labs/validation.md)

서점의 지연, 종료, 연결 실패를 8개 주제로 풉니다. 주제마다 5문제입니다. 1단계에서 관찰한 사실을 말하고, 2단계에서 숫자를 해석하세요. 3단계에서는 반증할 방법, 4단계에서는 커널의 동작, 5단계에서는 고객에게 미칠 영향과 중단 기준을 설명하세요.

Work through eight bookstore incidents, five questions each. State the facts, interpret the metrics, test a competing hypothesis, explain the kernel behavior and make a decision with a stop condition.

| 주제 / Topic | 운영 질문 / Decision |
| --- | --- |
| [CPU와 부하 평균 / CPU and load](../posts/09-cpu.md) | 주문이 아직 느린데 부하는 내려가고 있을까요?<br>Is load easing while orders are still slow? |
| [메모리와 OOM / Memory and OOM](../posts/10-memory.md) | 여유 메모리가 있는데 왜 워커가 종료됐을까요?<br>Why did a worker die with memory to spare? |
| [디스크와 아이노드 / Disk and inodes](../posts/11-disk.md) | 공간이 남았는데 왜 영수증을 저장하지 못할까요?<br>Why can’t we save receipts with space left? |
| [프로세스와 신호 / Processes and signals](../posts/12-process.md) | 종료한 작업이 왜 프로세스 목록에 남아 있을까요?<br>Why does an exited job still appear in the process list? |
| [파일 디스크립터 / File descriptors](../posts/13-fd.md) | 소켓을 닫았는데 연결이 왜 남아 있을까요?<br>Why does a connection survive a close? |
| [TCP 연결 대기열 / TCP accept queues](../posts/14-network.md) | 연결은 됐는데 왜 첫 응답이 오지 않을까요?<br>Why can a connection succeed before the app responds? |
| [컨테이너 CPU 제한 / Container CPU limits](../posts/15-container.md) | 서버가 한가한데 왜 컨테이너가 멈칫할까요?<br>Why does a container stall on a quiet host? |
| [성능 분석과 관측 비용 / Profiling overhead](../posts/16-profile.md) | 느린 주문을 추적하다가 더 느려졌다면?<br>What if tracing makes slow orders slower? |

## 한 시간 연습 / One hour per topic

처음 10분은 해설 없이 1·2단계를 풉니다. 다음 20분은 실습과 3단계에 씁니다. 20분 동안 4·5단계에 답한 뒤 마지막 10분은 기술 판단을 고치고 영어 세 문장으로 다시 말합니다. 설치 없이 가상 기록만으로 풀 수도 있습니다.

Spend ten minutes on levels 1–2, twenty on the probe and diagnosis, twenty on internals and the decision, and ten on feedback and an English retry. You can do every exercise from the supplied evidence alone.

## 답변을 점검하는 방법 / How to review your answer

기술적으로는 대안 두 가지를 가르는 수치, 변경 범위, 중단 조건, 고객이 보는 복구 결과를 하나씩 확인하세요. 영어는 관찰, 이유, 다음 행동을 다른 엔지니어가 재현할 수 있는지 따로 확인합니다. 모르는 값은 측정 방법을 말합니다.

For technical judgment, check the discriminating metric, scope of change, stop condition and customer-visible recovery. Assess English separately. Could a teammate repeat your observation, reason and next step? Explain how you would measure an unknown.

[가상 서점 장애 진단 기초 / Original eight cases](../README.md) · [Linux 모니터링 / Linux monitoring](../../../observability/linux-monitoring/README.md) · [운영체제 기초 / POSIX and Linux](../../../foundations/posix-linux/README.md)
