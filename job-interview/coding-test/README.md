# Coding Test

## 브라우저 실습 / Live coding

[Python으로 Two Sum 풀기](leetcode-top-100/01-hash/001-two-sum.md) · [Python 100문제](leetcode-top-100/README.md) · [JavaScript 실습 21개](javascript-lab.html)

Python 문제마다 코드 편집기와 테스트가 있습니다. `pass`를 풀이로 바꾸고 **테스트 실행**을 누르세요. 처음 실행하면 브라우저가 Python을 내려받습니다. JavaScript 실습은 별도의 주차 순서를 따릅니다.

Edit the Python starter and run the supplied tests in your browser. The JavaScript track has its own weekly schedule.

<!-- reading:start -->

<a id="read"></a>

## 두 수가 같아도 서로 다른 위치를 어떻게 보장할까?

**How do you keep two equal values at different positions?**

**해설 / Reading**　입문 / Intro

합이 6인 두 수를 찾습니다. 첫 3을 읽자마자 저장하고 찾으면 자기 자신을 한 번 더 쓸 수 있습니다. 먼저 이전 위치에서 짝을 찾고 현재 값을 저장합니다.

For a target of six, inserting the first three before lookup can let it match itself. Look for a previous match before inserting the current value.

면접 답변 예시　현재 위치보다 앞에 나온 값만 저장하므로 같은 원소를 두 번 고르지 않습니다.

Interview answer — I store only earlier positions, so I can’t use the same element twice.

<a id="practice"></a>

**선택 과제 / Optional exercise**　기초 / Basic

같은 값이 두 번 올 때와 답이 없을 때를 다른 계약으로 테스트한다.

Test repeated values and a missing answer under both contracts.

[과제 자료 / Exercise material](leetcode-top-100/01-hash/001-two-sum.md) · [원리 더 읽기 / Further reading](posts/01-two-sum.md) · [관련 글 / Related · 실전 면접 복기 / Interview review](../review/README.md#read)

<!-- reading:end -->

---

처음이라면 **Two Sum**부터 풀어 보세요. 숫자 두 개의 합을 찾는 문제로, 반복 횟수를 줄이는 방법과 같은 원소를 두 번 쓰는 실수를 함께 다룹니다.

## LeetCode Top 100 Liked

[100문제 전체 목차](leetcode-top-100/README.md)에서 문제 번호, 제목, 유형이나 난이도로 찾아보세요. 문제마다 풀이를 선택한 이유와 손으로 따라갈 예시, Python 3 코드, 반례를 담았습니다.

- [Two Sum](leetcode-top-100/01-hash/001-two-sum.md)에서 같은 값을 두 번 써야 할 때 위치를 구별합니다.
- [LRU Cache](leetcode-top-100/07-list/035-lru-cache.md)에서 읽기와 갱신이 퇴출 순서에 미치는 영향을 확인합니다.
- [Edit Distance](leetcode-top-100/16-grid-dp/095-edit-distance.md)에서 두 단어를 맞추는 최소 편집 횟수를 구합니다.

## 문제별 해설

- [Two Sum](leetcode-top-100/01-hash/001-two-sum.md) · 필요한 짝을 한 번에 찾는 해시 테이블
- [Balanced Brackets](posts/02-brackets.md) · 가장 최근에 연 괄호부터 닫는 스택
- [LRU Cache](posts/03-lru.md) · 오래 쓰지 않은 항목을 먼저 내보내는 캐시
- [BFS와 DFS](posts/04-graph.md) · 최단 경로와 도달 가능성의 차이

## 12주 학습 과정

[상세 계획과 필수 문제 55개](cording-test/CURRICULUM.md) · [풀이와 복습 방법](cording-test/STUDY_GUIDE.md) · [진도표](cording-test/PROGRESS.md)

| 기간 | 주제 |
| --- | --- |
| 1~3주 | 배열과 문자열, 해시, 스택과 큐 |
| 4~6주 | 정렬과 이분 탐색, 투 포인터, 백트래킹 |
| 7~9주 | 연결 리스트와 힙, 트리, 그래프 탐색 |
| 10~11주 | 최단 경로, 그리디와 동적 계획법 |
| 12주 | 120분 모의 테스트 3회와 오답 복습 |

## 풀이 기록

[기존 풀이 17개](archive.md)에서 HackerRank와 LeetCode 코드를 읽을 수 있습니다. 새 문제를 풀 때는 [Python 풀이 양식](cording-test/templates/solution.py)과 [오답 노트](cording-test/templates/review.md)를 복사해 쓰세요.

[기존 과정 안내](cording-test/README.md) · [Job Interview](../README.md)
