# Two Sum에서 답이 없을 때 / What if no pair exists?

목표가 6일 때 `[3, 3]`에서 답은 `[0, 1]`입니다. 이제 마지막 숫자를 지워 보세요. 같은 칸을 두 번 쓰지 않으면 답이 사라집니다.

For a target of six, `[3, 3]` gives `[0, 1]`. Remove the last number. There is no pair unless you reuse a position.

## 면접에서 먼저 물어볼 것 / Clarify the contract

“한 쌍이 항상 존재하나요? 없을 때는 빈 배열을 돌려줘도 될까요?”

“Can I assume a pair always exists? If there’s no match, should I return an empty list?”

[원래 문제와 풀이](../leetcode-top-100/01-hash/001-two-sum.md)는 정답 한 쌍을 보장합니다. 여기서는 빈 목록 반환을 추가 조건으로 정합니다. `[3]`과 빈 입력은 확장한 조건을 확인하는 반례입니다.

[The original problem and solution](../leetcode-top-100/01-hash/001-two-sum.md) guarantee one pair. Our extended contract returns an empty list for no match. Test that extension with `[3]` and an empty input.

## 답변 예시 / Sample answer

“지금 값의 짝을 이전 위치에서 먼저 찾겠습니다. 찾지 못하면 현재 위치를 저장합니다. 이 순서라면 같은 값을 두 번 쓸 수 있어도 같은 위치는 두 번 쓰지 않습니다.”

“I’d look up the complement before storing the current index. That lets me use equal values at different positions without ever reusing the same index.”

[실행 파일 / Run the solution](../leetcode-top-100/01-hash/001-two-sum.py) · [문제 목록 / Practice list](../leetcode-top-100/README.md)
