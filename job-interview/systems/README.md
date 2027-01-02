# 가상 서점 장애 진단 8편 / Eight bookstore incidents

[Linux 시니어 면접 40문제 / 40 senior Linux questions](linux/README.md) · [CPU 첫 질문 / CPU warm-up](posts/09-cpu.md)

<!-- reading:start -->

<a id="read"></a>

## 주문이 간헐적으로 실패할 때 어디부터 볼까요?

**Where would you start when only some orders fail?**

**해설 / Reading**　기초 / Basic

주문 번호와 시각을 맞추고 요청을 처리한 서버를 찾습니다. 같은 오류율이라도 서버에 연결하지 못한 경우와 연결한 뒤 첫 응답을 기다린 경우는 조사 순서가 다릅니다.

Match the order ID and timestamp to the backend. Even with the same error rate, a refused connection and a delayed response call for different first checks.

면접 답변 예시　실패한 요청이 특정 서버에 몰리는지 보고 같은 경로의 성공 요청과 비교하겠습니다.

Interview answer — I’d check whether failures cluster on one backend and compare them with successful requests on the same route.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

세 대상에 같은 주문을 보내고, 정상·장애·복구 시점의 상태 코드와 주문 합계를 비교합니다.

Send the same order to three backends. Compare status codes and order totals before, during and after each incident.

[과제 자료 / Exercise material](posts/01-gateway.md) · [실습 준비 / Setup](labs/README.md)

<!-- reading:end -->

## 증상에서 시작하기 / Start with a symptom

첫 질문을 읽고 명령 하나와 예상 결과를 적으세요. 관측 기록을 펼쳐 가설을 수정한 뒤에만 해설과 예시 답변을 확인합니다. 각 사건은 독립적으로 풀 수 있습니다.

Write down one command and the result you expect. Inspect the evidence, revise your hypothesis, then open the explanation and sample answer. Start anywhere.

| 순서 / Case | 고객이 본 증상 / Incident | 도구와 주제 / Tools and topics |
| --- | --- | --- |
| 01 | [주문 조회가 가끔 502를 반환하는 이유는?](posts/01-gateway.md)<br>Why do some order requests return 502? | Nginx · 502 / 504 |
| 02 | [DNS에서 찾은 주소를 앱은 왜 모를까요?](posts/02-dns.md)<br>Why can DNS find a name that the app cannot resolve? | DNS · TCP |
| 03 | [로그를 지웠는데 왜 디스크가 꽉 찼을까요?](posts/03-log.md)<br>Why is the disk still full after deleting logs? | Linux · df / du |
| 04 | [접속은 줄었는데 왜 새 연결을 못 받을까요?](posts/04-sockets.md)<br>Why are new connections failing as traffic falls? | FD · CLOSE_WAIT |
| 05 | [CPU는 25%인데 왜 주문이 밀릴까요?](posts/05-load.md)<br>Why are orders backing up at 25% CPU? | Linux · I/O |
| 06 | [왜 PHP 주문 화면만 느릴까요?](posts/06-php.md)<br>Why is only the PHP order page slow? | Nginx · PHP-FPM |
| 07 | [최신 주문 20건을 찾는데 몇 행을 읽었을까요?](posts/07-mysql.md)<br>How many rows did MySQL read to return 20 orders? | MySQL · EXPLAIN ANALYZE |
| 08 | [주문 한 건이 외부 호출 50건이 된다면?](posts/08-backlog.md)<br>What if one order generates 50 outbound calls? | Queue · Rate limiting |

## Linux 심화 과정 / Senior Linux track

- [CPU와 부하 평균 / CPU and load](posts/09-cpu.md)
- [메모리와 OOM / Memory and OOM](posts/10-memory.md)
- [디스크와 아이노드 / Disk and inodes](posts/11-disk.md)
- [프로세스와 신호 / Processes and signals](posts/12-process.md)
- [파일 디스크립터 / File descriptors](posts/13-fd.md)
- [TCP 연결 대기열 / TCP accept queues](posts/14-network.md)
- [컨테이너 CPU 제한 / Container CPU limits](posts/15-container.md)
- [성능 분석과 관측 비용 / Profiling overhead](posts/16-profile.md)

## 2주 연습 / Two weeks of practice

1주차에는 01~04, 2주차에는 05~08을 풉니다. 매주 실습 네 번에 각 90분, 처음 보는 기록으로 재진단하는 데 두 시간을 배정하면 총 16시간입니다. 환경 준비는 별도입니다.

Use cases 01–04 in week one and 05–08 in week two. Four 90-minute sessions and a two-hour retest per week take 16 hours in total, excluding setup.

기술 판단은 가설을 기각한 증거와 복구 검사로 평가합니다. 영어는 관찰, 판단, 조치를 세 문장으로 전달했는지 따로 봅니다. 모의 사건이므로 실제 회사에서 겪은 일처럼 말하지 마세요.

Assess technical judgment through evidence and recovery checks. Score English separately on how clearly three sentences convey observations, reasoning and action. Present these as practice scenarios.

[장애 보고서 / Incident report](../../foundations/templates/incident-report.md) · [검증 기록 / Validation](labs/validation.md) · [면접 준비 / Interview practice](../README.md)
