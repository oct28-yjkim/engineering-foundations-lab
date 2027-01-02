# 기술 면접

[가상 서점 장애 진단 / Bookstore troubleshooting](../systems/README.md) · [MySQL 실측 / Measured query plans](../systems/posts/07-mysql.md)

<!-- reading:start -->

<a id="read"></a>

## 인덱스를 만들고도 전체를 읽는 이유는?

**Why would a planner skip an index?**

**해설 / Reading**　기초 / Basic

같은 표에서 주문 한 건을 찾는 일과 모든 주문의 메모를 읽는 일은 다릅니다. 두 번째 쿼리는 인덱스를 따라가도 원본 행 대부분이 필요할 수 있습니다.

Looking up one order differs from reading notes for every order. The second query may still need most of the underlying rows.

면접 답변 예시　두 조건의 결과 행 수와 실행 계획을 비교한 뒤 통계가 실제 분포를 반영하는지 확인하겠습니다.

Interview answer — I’d compare row counts and plans for both filters, then check whether the statistics reflect the data.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

SQLite에서 조건만 바꾼 두 계획을 대조하고 다른 DB에 일반화할 수 없는 부분을 말한다.

Compare two SQLite plans and explain which conclusions are engine-specific.

[과제 자료 / Exercise material](posts/01-index.md) · [관련 글 / Related · SQL Test](../sql-test/README.md#read)

<!-- reading:end -->

---

[면접 준비 / Interview practice](../README.md)
