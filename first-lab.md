# 주문 수와 고객 수 비교하기

카페에 주문이 세 건 들어왔습니다. 앞의 두 건은 1번 고객이 주문했고, 마지막 주문에는 고객 번호가 빠져 있습니다.

아래에서 **1번**과 **2번**을 번갈아 선택해 보세요. 어떤 숫자가 달라지나요?

<div class="order-lab">
  <fieldset>
    <legend>세 번째 주문의 고객 번호</legend>
    <label><input type="radio" name="customer" value="unknown" checked> 기록 없음</label>
    <label><input type="radio" name="customer" value="1"> 1번</label>
    <label><input type="radio" name="customer" value="2"> 2번</label>
  </fieldset>
  <div role="status" aria-atomic="true">
    <div class="unknown">
      <p>고객 번호 &nbsp; <b>1번 · 1번 · 기록 없음</b></p>
      <p><strong>주문 3건</strong> <strong>확인된 고객 1명</strong></p>
      <p>마지막 주문도 1번 고객이 했을 수 있습니다. 번호가 비어 있어 실제로 몇 명이 주문했는지는 알 수 없습니다.</p>
    </div>
    <div class="same">
      <p>고객 번호 &nbsp; <b>1번 · 1번 · 1번</b></p>
      <p><strong>주문 3건</strong> <strong>확인된 고객 1명</strong></p>
      <p>한 사람이 세 번 주문했습니다. 같은 고객 번호가 세 번 나와도 고객은 한 명입니다.</p>
    </div>
    <div class="different">
      <p>고객 번호 &nbsp; <b>1번 · 1번 · 2번</b></p>
      <p><strong>주문 3건</strong> <strong>확인된 고객 2명</strong></p>
      <p>1번 고객이 두 번, 2번 고객이 한 번 주문했습니다. 주문은 그대로 세 건이고 고객은 두 명입니다.</p>
    </div>
  </div>
</div>

**주문 수**는 주문 내역의 줄 수입니다. **확인된 고객 수**를 구할 때는 빈칸을 빼고 같은 고객 번호를 한 번만 셉니다.

## SQL로 확인하기

데이터베이스에 원하는 값을 요청할 때 쓰는 언어가 SQL입니다. 같은 주문 세 건을 SQL로 세어 볼까요?

[SQL 예제와 결과 보기](foundations/systems-foundations.md#세-줄을-세는-세-가지-방법) · [다른 주제 고르기](README.md#주제별-첫-강의)
