# 04. 하루 10TB의 로그 수집

[시스템 설계 문제 목록](../README.md) · [관련 과정 · 서비스 신뢰성 엔지니어링](../../../platform-engineering/sre/README.md)

십진 단위로 원본 10TB를 매일 받아 7일 보관합니다. 압축 후 크기는 25%, 복제는 두 벌입니다.

**먼저 3분 동안** 처리 경로를 그리고 용량을 계산하세요. 단위와 가정을 적은 뒤 실패 시 멈출 동작 하나를 표시합니다.

<details markdown="1">
<summary>설계 예시와 계산 펼치기</summary>

## 요청의 흐름

수집기에서 민감 필드를 제거하고 큐를 거쳐 압축 저장합니다. 시간과 서비스 단위로 분할한 뒤 최근 검색용 인덱스를 따로 둡니다.

## 규모 계산

평균 유입은 약 115.7MB/s입니다. 본문 저장량은 10 × 7 × 0.25 × 2 = 35TB이며 인덱스와 임시 공간은 추가합니다.

## 대안 비교

모든 필드를 인덱싱하면 검색은 쉬워도 쓰기 비용이 큽니다. 자주 쓰는 조건만 인덱싱하고 원문은 별도 보관합니다.

</details>

## 조건이 바뀌면

> 로그가 세 배로 늘면 어떤 기록을 계속 검색할 수 있게 하겠습니까?
>
> What do you keep searchable when ingestion triples?

<details>
<summary>후속 질문을 풀 때 확인할 근거</summary>
<p>처리량 200MB/s에서 350MB/s가 10분간 오면 약 90GB가 밀립니다. 큐 여유와 가장 오래된 미처리 시각으로 손실 위험을 판단합니다.</p>
<p><strong>답변 예시 / Sample answer</strong></p>
<p>오류와 요청 ID부터 인덱스에 넣고 반복되는 정상 로그는 표본만 남기겠습니다. 누락량을 집계해 조사 범위를 알리겠습니다.</p>
<p lang="en">I’d index errors and request IDs first and sample repetitive success logs. I’d count dropped events so responders know what’s missing.</p>
</details>

[설계 결정 기록 양식](../../../foundations/templates/design-review.md) · [다음 문제 · 여러 AWS 계정의 통합 로그인](05-accounts.md)
