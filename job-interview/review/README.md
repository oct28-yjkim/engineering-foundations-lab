# 실전 면접 복기

<!-- reading:start -->

<a id="read"></a>

## 답을 틀리게 만든 가장 작은 입력은 무엇일까?

**What is the smallest input that breaks the solution?**

**해설 / Reading**　입문 / Intro

합이 6인 두 위치를 찾는 함수가 원소 하나인 목록 [3]에서 답을 냈습니다. 이 반례는 정답이 없을 수도 있다는 조건에서 유효합니다.

A function returns two positions for [3] with a target of six. That counterexample is valid when the contract permits no solution.

면접 답변 예시　정답이 항상 있다면 [3, 3]으로 바꾸고 서로 다른 두 위치를 반환하는지 확인하겠습니다.

Interview answer — If a solution is guaranteed, I’d use [3, 3] and check that the indices differ.

<a id="practice"></a>

**선택 과제 / Optional exercise**　기초 / Basic

같은 원소를 두 번 쓰는 반례부터 다시 풀고 복기 메모를 쓴다.

Use the smallest valid counterexample and write a short review.

[과제 자료 / Exercise material](posts/01-counterexample.md) · [관련 글 / Related · Coding Test](../coding-test/README.md#read)

<!-- reading:end -->

---

[면접 준비 / Interview practice](../README.md)
