# Amazon Connect 입문 · 서점에 걸려 온 전화 한 통

<!-- reading:start -->

<a id="read"></a>

## 상담원이 있는데도 전화가 연결되지 않는 이유는?

**Why is a caller still waiting when an agent is free?**

**해설 / Reading**　입문 / Intro

반품 전화는 반품 대기열에 들어갔습니다. 비어 있는 상담원이 배송 대기열만 맡는다면 두 조건은 동시에 참입니다.

The call enters the returns queue. A free agent handles shipping only. Both facts can be true at once.

같은 전화에서 연결 가능한 대기열만 바꿔 보세요. 인원 부족과 배정 규칙의 차이가 드러납니다.

Change just the eligible queue. This separates staffing shortages from a routing mismatch.

<a id="practice"></a>

**선택 과제 / Optional exercise**　기초 / Basic

같은 전화를 대기열과 상담원 상태만 바꿔 추적한다.

Route the same call with different queues and agent states.

[과제 자료 / Exercise material](lessons/02-routing.md) · [원리 더 읽기 / Further reading](lessons/01-call.md)

<!-- reading:end -->

---

“반품은 1번, 배송은 2번을 눌러 주세요.” 1번을 누르면 음악이 나오고, 잠시 뒤 반품 담당자가 전화를 받습니다. **Amazon Connect Customer는 이런 고객센터를 AWS에서 운영할 수 있게 해 주는 서비스입니다.** 전화와 웹 채팅을 한곳에서 받고, 문의 내용에 따라 담당자에게 연결할 수 있습니다.

[가상 서점에서 전화 걸어 보기](labs/bookshop.html) · [첫 강의](lessons/01-call.md) · [용어 사전](glossary.md) · [전체 학습 지도](../../STUDY_GUIDE.md)

> **‘AWS Connect’로 검색했다면** 고객센터의 예전 이름은 Amazon Connect이고, [현재 공식 명칭은 Amazon Connect Customer](https://docs.aws.amazon.com/connect/latest/adminguide/what-is-amazon-connect.html)입니다. 이 글에서 Connect는 이 고객센터를 뜻합니다. 회사 네트워크를 AWS와 전용 회선으로 잇는 서비스는 [AWS Direct Connect](https://docs.aws.amazon.com/directconnect/latest/UserGuide/Welcome.html)입니다.

## 1분 실습

[가상 서점](labs/bookshop.html)을 열고 아래 순서로 눌러 보세요. 브라우저 안에서만 동작합니다. 전화번호, AWS 계정, 설치가 필요 없습니다.

1. **반품 1번**을 고릅니다. 고객은 대기 음악을 듣고, 상담원 지수의 화면에는 수락 버튼이 뜹니다. 아직 두 사람은 통화할 수 없습니다.
2. **상담 수락**을 누릅니다. 고객이 처음으로 지수의 목소리를 듣습니다.
3. **처음부터**를 누르고 지수의 상태를 **자리 비움**으로 바꿔 같은 번호를 누릅니다. 문의는 대기열에 들어갔지만 수락할 사람이 없습니다. 지수를 **응대 가능**으로 돌려 보세요.

## 메뉴부터 연결까지 세 가지 질문

| 질문 | 서점에서 일어나는 일 | AWS에서 쓰는 이름 |
| --- | --- | --- |
| 1번을 누르면 어떻게 할까? | 안내를 재생하고 반품 담당으로 보낼 길을 정합니다. | 흐름(Flow) |
| 지수가 바쁘면 고객은 어디서 기다릴까? | 반품 문의가 대기합니다. | 대기열(Queue) |
| 지수에게 어떤 문의를 보낼까? | 반품 대기열의 전화와 채팅을 받을 수 있게 설정합니다. | 라우팅 프로필(Routing profile) |

흐름을 설계하는 사람은 고객이 밟을 순서를 정합니다. 상담원에게 프로필을 지정하는 사람은 누가 어느 문의를 받을 수 있는지 정합니다. **한쪽만 설정하면 고객이 기다리는 동안 상담원 화면은 조용할 수 있습니다.**

## 서점 문의 한 건을 따라가는 네 편

| 차례 | 궁금한 점 | 직접 확인할 것 |
| --- | --- | --- |
| 01 | [반품 1번을 누르면 어디로 갈까요?](lessons/01-call.md) | 영업시간 안과 밖의 [안내 차이](lessons/01-call.md#result) |
| 02 | [상담원이 있는데 왜 채팅이 안 올까요?](lessons/02-routing.md) | 전화와 채팅의 [배정 조건](lessons/02-routing.md#result) |
| 03 | [반품 기한 3일은 누가 정할까요?](lessons/03-lookup.md) | 조회 성공, 권한 미확인, 시간 초과에 따른 [답변 차이](lessons/03-lookup.md#result) |
| 04 | [연결까지 50초를 어디에서 썼을까요?](lessons/04-record.md) | 안내 시간과 [실제 대기 시간](lessons/04-record.md#result) |

처음에는 01·02강까지만 읽어도 좋습니다. 03강은 기존 [Bedrock 서점 상담](../bedrock/README.md#practice)과 같은 주문 B-102를 씁니다. 04강에서는 고객이 “한참 기다렸다”고 한 이유를 시각 세 개로 좁힙니다.

각 강의의 **결과와 해설**은 실행 없이 펼쳐 볼 수 있습니다. 숫자와 조건을 바꾸려면 [파이썬 예제](labs/desk.py)를 사용하세요. [실습 범위와 검증 기록](labs/validation.md)에서 실제 AWS와 다른 점을 볼 수 있습니다.

## 실제 상담 화면이 궁금하다면

별도의 실습용 센터를 이용할 수 있다면 [테스트 채팅 해 보기](environment.md)에서 고객 창과 상담원 창을 비교하세요. 이 단계는 선택 사항이며 AWS 사용료가 발생할 수 있습니다.

[매니지드 클라우드 운영](../README.md) · [AWS 운영 실습](../aws/README.md) · [01강에서 전화 받기 →](lessons/01-call.md)
