# 01. 주문 조회가 가끔 502를 반환하는 이유는?

**Why do some order requests return 502?**

[사건 목록 / All cases](../README.md) · [환경과 정리 / Setup and cleanup](../labs/README.md) · Nginx · 502 / 504

같은 주문을 새로 고치면 책 세 권과 18,000원이 보이다가 가끔 오류 화면이 뜹니다. 게이트웨이(Nginx)는 세 대상에 요청을 나눕니다. 두 번의 점검에서 각각 30건 중 10건이 실패했습니다.

Refreshing the same order sometimes shows an error instead of three books and a total of KRW 18,000. Nginx routes requests to three backends. In two separate trials, 10 of 30 requests failed.

**두 사건 모두 결제 코드부터 열어 볼까요? 어느 기록이 첫 조사 대상을 바꿀까요?**

**Would you start with payment code in both cases? Which evidence would change where you look first?**

<details markdown="1">
<summary>1 · 관측 기록 보기 / Inspect the evidence</summary>

```text
A   status=502 peer=127.0.0.1:8199 connect=-     header=- total=0.000
B   status=504 peer=127.0.0.1:8103 connect=0.000 header=- total=0.416
OK  status=200 quantity=3 total_krw=18000
```

</details>

<details markdown="1">
<summary>2 · 가설과 점검 순서 / Compare hypotheses</summary>

A의 8199에는 요청을 받을 프로세스가 없습니다. Nginx 오류 로그에서 연결 거부(Connection refused)를 확인하고 대상에서 `ss -lntp`로 주소와 포트를 대조하세요. 502라는 숫자만으로 애플리케이션 오류를 확정할 수 없습니다.

Nothing is listening on port 8199 in case A. Check the gateway error log for a refused connection and compare it with the listening address and port on the target. A 502 alone cannot identify the cause.

B의 연결은 밀리초 단위로 0에 가깝습니다. 응답 헤더가 오기 전에 읽기 제한 시간 400ms가 지났습니다. 이번에는 느린 대상과 그 대상이 호출한 의존성을 조사합니다.

In B the connection completed in under a millisecond. The 400 ms read timeout expired before headers arrived. Inspect the slow backend and its dependencies.

</details>

## 직접 실습 / Run the lab

<details class="skydive" markdown="1">
<summary>Skydive와 연습하기 / Practice with Skydive</summary>

**실습 목표** 연결 거부와 응답 지연을 구별합니다.

**Goal** Distinguish a refused connection from a delayed response.

1. **Skydive에 요청** “결론은 숨기고 내 가설을 반박할 질문을 하나만 해 줘.”<br>**Ask Skydive** “Keep the answer hidden. Ask one question that challenges my hypothesis.”
2. **직접 실습** 예상값을 먼저 적은 다음, 기록이나 실행 결과와 대조하세요.<br>**Try it** Predict a value, then check it against the evidence or the output.
3. **결과 확인** 예측과 달랐던 값 하나 또는 가설을 기각할 조건 하나를 말하세요.<br>**Check** Name one surprise or one observation that would rule out your hypothesis.

[Skydive 사용법 / Skydive guide](../../../foundations/preparation.md#skydive)

</details>

저장소 최상위 폴더의 Linux 또는 WSL2 터미널에서 실행하세요.

Run from the repository root in a Linux or WSL2 terminal.

```bash
python3 job-interview/systems/labs/web.py gateway
```

[실습 설정](../labs/nginx.conf)에서 닫힌 포트와 550ms 대기를 별도 요청으로 적용합니다. 정상 → 연결 거부 → 헤더 지연 → 정상 순으로 각 30건을 보냅니다. 결과에서 연결 시간과 응답 헤더 시간을 서로 바꿔 읽지 마세요.

The lab runs 30 requests per phase. It starts healthy, selects a closed port, delays headers by 550 ms, then restores the healthy path. Compare connection time with time to response headers.

마지막 30건은 모두 200이어야 합니다. 대상 세 곳의 응답과 본문도 확인합니다. 실습은 세 번째 대상의 자동 제외와 다른 대상으로의 재시도를 껐습니다. 운영에서는 같은 실패율을 보장할 수 없습니다.

All 30 recovery requests must succeed. Check that all three backends responded and returned the correct body. The lab disables passive exclusion for the third target and disables retries. Production error rates can differ.

## 면접 후속 질문 / Interview follow-up

이상한 대상 한 대를 빼도 된다는 판단은 무엇을 근거로 내릴까요?

What evidence would justify taking one backend out of rotation?

<details markdown="1">
<summary>답변 예시 / Sample answer</summary>

특정 대상에서만 연결이 거부되는지 확인하겠습니다. 그 대상을 제외하기 전에 남은 두 대가 트래픽을 감당할 수 있는지 보고, 조치 후 오류율과 응답 시간을 다시 비교하겠습니다.

I’d check whether just one backend refuses connections. Before taking it out of rotation, I’d check capacity on the other two. Then I’d compare error rates and latency against the baseline.

</details>

[기존 주문 서비스 / Full bookstore stack](../../../observability/distributed-performance/labs/stack.md) · [Nginx 측정 변수 / Timing variables](https://nginx.org/en/docs/http/ngx_http_upstream_module.html#variables)

[다음 사건 / Next case](02-dns.md) · [실행 기록 / Validation](../labs/validation.md)
