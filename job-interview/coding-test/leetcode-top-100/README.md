# LeetCode Top 100 Liked

[Job Interview](../../README.md) · [Coding Test](../README.md) · [LeetCode 공식 학습 계획](https://leetcode.com/studyplan/top-100-liked/)

**17개 유형, 100문제**를 한 문제씩 풀어 봅니다. 표의 번호는 LeetCode 문제 번호입니다. 제목을 누르면 한국어 해설과 손으로 따라갈 예시, Python 3 제출 코드, 시간·공간 복잡도와 반례가 열립니다.

각 문제의 **직접 풀어보기**에서 Python 코드를 수정하고 `Ctrl + Enter` 또는 `⌘ + Enter`로 실행하세요. **초기화**는 함수 뼈대를, **복원**은 직전 교체 전의 코드를 불러옵니다. 작성 내용은 페이지를 떠나면 사라집니다.

## 어디부터 풀까요?

- **첫 세 문제** · [Two Sum](01-hash/001-two-sum.md) → [Valid Parentheses](12-stack/069-valid-parentheses.md) → [Search Insert Position](11-binary-search/063-search-insert-position.md) 순서로 사전, 스택, 이분 탐색을 익힙니다.
- **같은 입력을 다르게 읽기** · [Search a 2D Matrix](11-binary-search/064-search-a-2d-matrix.md)와 [Search a 2D Matrix II](06-matrix/021-search-a-2d-matrix-ii.md)에서 행과 행 사이의 정렬 조건을 비교합니다.
- **한 단계 더** · [Linked List Cycle](07-list/025-linked-list-cycle.md) → [Linked List Cycle II](07-list/026-linked-list-cycle-ii.md) → [Find the Duplicate Number](17-tricks/100-find-the-duplicate-number.md)에서 고리의 입구를 찾는 원리가 배열 문제에도 통하는 이유를 설명해 보세요.

각 글의 **실행 파일**을 내려받아 `python3 파일명.py`로 실행하면 예시와 경계값을 검사합니다. 성공하면 `OK`와 문제 번호가 나옵니다. 제출할 때는 본문의 풀이 코드만 사용하세요. 이곳의 테스트는 개인 학습용이며 LeetCode 채점 결과와 구분합니다.

<div class="lc-filter" hidden>
  <label>문제 찾기<input type="search" placeholder="번호, 제목, 유형으로 검색" autocomplete="off"></label>
  <label>난이도<select><option value="">전체</option><option>Easy</option><option>Medium</option><option>Hard</option></select></label>
  <button type="button">초기화</button>
  <output aria-live="polite"></output>
</div>

<section class="lc-group" markdown="1">
<a id="topic-1"></a>

## 해시 · 3문제

필요한 값과 이미 본 값을 연결합니다.

| 번호 | 문제와 해설 | 난이도 |
| --- | --- | --- |
| 1 | [Two Sum](01-hash/001-two-sum.md)<br>같은 숫자도 서로 다른 두 칸으로 보기 | Easy |
| 49 | [Group Anagrams](01-hash/002-group-anagrams.md)<br>글자 순서가 다른 단어 묶기 | Medium |
| 128 | [Longest Consecutive Sequence](01-hash/003-longest-consecutive-sequence.md)<br>연속한 정수 묶음의 출발점 찾기 | Medium |

</section>

<section class="lc-group" markdown="1">
<a id="topic-2"></a>

## 두 포인터 · 4문제

어느 쪽 후보를 버려도 되는지 설명합니다.

| 번호 | 문제와 해설 | 난이도 |
| --- | --- | --- |
| 283 | [Move Zeroes](02-pointers/004-move-zeroes.md)<br>순서를 보존하며 0을 뒤로 보내기 | Easy |
| 11 | [Container With Most Water](02-pointers/005-container-with-most-water.md)<br>물을 더 담으려면 어느 벽을 옮길까 | Medium |
| 15 | [3Sum](02-pointers/006-3sum.md)<br>합이 0인 세 수를 한 번씩만 찾기 | Medium |
| 42 | [Trapping Rain Water](02-pointers/007-trapping-rain-water.md)<br>낮은 쪽부터 빗물 높이를 확정하기 | Hard |

</section>

<section class="lc-group" markdown="1">
<a id="topic-3"></a>

## 슬라이딩 윈도우 · 2문제

한 칸 이동할 때 바뀌는 상태만 갱신합니다.

| 번호 | 문제와 해설 | 난이도 |
| --- | --- | --- |
| 3 | [Longest Substring Without Repeating Characters](03-window/008-longest-substring-without-repeating-characters.md)<br>중복 없는 문자열의 왼쪽 경계 | Medium |
| 438 | [Find All Anagrams in a String](03-window/009-find-all-anagrams-in-a-string.md)<br>같은 글자 묶음이 시작하는 자리 | Medium |

</section>

<section class="lc-group" markdown="1">
<a id="topic-4"></a>

## 연속 구간 · 3문제

누적합, 단조 덱, 문자 빈도를 비교합니다.

| 번호 | 문제와 해설 | 난이도 |
| --- | --- | --- |
| 560 | [Subarray Sum Equals K](04-subarray/010-subarray-sum-equals-k.md)<br>누적합이 같은 위치도 모두 세기 | Medium |
| 239 | [Sliding Window Maximum](04-subarray/011-sliding-window-maximum.md)<br>창에서 오래된 최댓값 빼기 | Hard |
| 76 | [Minimum Window Substring](04-subarray/012-minimum-window-substring.md)<br>필요한 글자를 모두 품은 가장 짧은 구간 | Hard |

</section>

<section class="lc-group" markdown="1">
<a id="topic-5"></a>

## 배열 · 5문제

배열 순서와 제자리 갱신 조건을 구분합니다.

| 번호 | 문제와 해설 | 난이도 |
| --- | --- | --- |
| 53 | [Maximum Subarray](05-array/013-maximum-subarray.md)<br>지금까지의 합을 버려야 할 순간 | Medium |
| 56 | [Merge Intervals](05-array/014-merge-intervals.md)<br>맞닿은 구간을 어디까지 합칠까 | Medium |
| 189 | [Rotate Array](05-array/015-rotate-array.md)<br>세 번 뒤집어 오른쪽으로 회전하기 | Medium |
| 238 | [Product of Array Except Self](05-array/016-product-of-array-except-self.md)<br>나눗셈 없이 자기 자리만 빼고 곱하기 | Medium |
| 41 | [First Missing Positive](05-array/017-first-missing-positive.md)<br>배열 자체를 출석부로 바꾸기 | Hard |

</section>

<section class="lc-group" markdown="1">
<a id="topic-6"></a>

## 행렬 · 4문제

가장자리와 좌표 변환으로 탐색 범위를 줄입니다.

| 번호 | 문제와 해설 | 난이도 |
| --- | --- | --- |
| 73 | [Set Matrix Zeroes](06-matrix/018-set-matrix-zeroes.md)<br>첫 행과 열을 표식으로 쓰기 | Medium |
| 54 | [Spiral Matrix](06-matrix/019-spiral-matrix.md)<br>바깥 테두리부터 나선으로 읽기 | Medium |
| 48 | [Rotate Image](06-matrix/020-rotate-image.md)<br>대각선 교환으로 그림 회전하기 | Medium |
| 240 | [Search a 2D Matrix II](06-matrix/021-search-a-2d-matrix-ii.md)<br>오른쪽 위에서 행이나 열 지우기 | Medium |

</section>

<section class="lc-group" markdown="1">
<a id="topic-7"></a>

## 연결 리스트 · 14문제

연결을 바꾸기 전에 남겨 둘 포인터를 고릅니다.

| 번호 | 문제와 해설 | 난이도 |
| --- | --- | --- |
| 160 | [Intersection of Two Linked Lists](07-list/022-intersection-of-two-linked-lists.md)<br>두 경로를 바꿔 타고 공통 노드 찾기 | Easy |
| 206 | [Reverse Linked List](07-list/023-reverse-linked-list.md)<br>끊기 전에 다음 노드 저장하기 | Easy |
| 234 | [Palindrome Linked List](07-list/024-palindrome-linked-list.md)<br>뒤쪽 절반만 뒤집어 대칭 확인하기 | Easy |
| 141 | [Linked List Cycle](07-list/025-linked-list-cycle.md)<br>한 바퀴 차이로 순환 알아내기 | Easy |
| 142 | [Linked List Cycle II](07-list/026-linked-list-cycle-ii.md)<br>고리의 입구를 찾는 두 번째 출발 | Medium |
| 21 | [Merge Two Sorted Lists](07-list/027-merge-two-sorted-lists.md)<br>두 줄의 맨 앞에서 작은 노드 고르기 | Easy |
| 2 | [Add Two Numbers](07-list/028-add-two-numbers.md)<br>일의 자리부터 받아올림 넘기기 | Medium |
| 19 | [Remove Nth Node From End of List](07-list/029-remove-nth-node-from-end-of-list.md)<br>끝에서 n번째 바로 앞에 멈추기 | Medium |
| 24 | [Swap Nodes in Pairs](07-list/030-swap-nodes-in-pairs.md)<br>값을 건드리지 않고 이웃 노드 교환하기 | Medium |
| 25 | [Reverse Nodes in k-Group](07-list/031-reverse-nodes-in-k-group.md)<br>완성된 k개 묶음만 뒤집기 | Hard |
| 138 | [Copy List with Random Pointer](07-list/032-copy-list-with-random-pointer.md)<br>임의의 연결까지 새 노드로 옮기기 | Medium |
| 148 | [Sort List](07-list/033-sort-list.md)<br>중간을 끊고 두 정렬 결과 합치기 | Medium |
| 23 | [Merge k Sorted Lists](07-list/034-merge-k-sorted-lists.md)<br>정렬된 k개 목록의 가장 작은 머리 찾기 | Hard |
| 146 | [LRU Cache](07-list/035-lru-cache.md)<br>조회할 때마다 퇴출 순서 갱신하기 | Medium |

</section>

<section class="lc-group" markdown="1">
<a id="topic-8"></a>

## 이진 트리 · 15문제

방문 순서와 부모에게 넘겨 줄 값을 결정합니다.

| 번호 | 문제와 해설 | 난이도 |
| --- | --- | --- |
| 94 | [Binary Tree Inorder Traversal](08-tree/036-binary-tree-inorder-traversal.md)<br>왼쪽을 마친 뒤 부모로 돌아오기 | Easy |
| 104 | [Maximum Depth of Binary Tree](08-tree/037-maximum-depth-of-binary-tree.md)<br>가장 깊은 잎의 층수 세기 | Easy |
| 226 | [Invert Binary Tree](08-tree/038-invert-binary-tree.md)<br>모든 갈림길의 왼쪽과 오른쪽 바꾸기 | Easy |
| 101 | [Symmetric Tree](08-tree/039-symmetric-tree.md)<br>거울에서 마주 보는 노드끼리 비교하기 | Easy |
| 543 | [Diameter of Binary Tree](08-tree/040-diameter-of-binary-tree.md)<br>루트를 지나지 않는 가장 긴 경로 | Easy |
| 102 | [Binary Tree Level Order Traversal](08-tree/041-binary-tree-level-order-traversal.md)<br>큐의 길이로 층 경계 고정하기 | Medium |
| 108 | [Convert Sorted Array to Binary Search Tree](08-tree/042-convert-sorted-array-to-binary-search-tree.md)<br>정렬된 값의 중앙부터 트리 만들기 | Easy |
| 98 | [Validate Binary Search Tree](08-tree/043-validate-binary-search-tree.md)<br>조상이 정한 범위까지 확인하기 | Medium |
| 230 | [Kth Smallest Element in a BST](08-tree/044-kth-smallest-element-in-a-bst.md)<br>정렬 순서로 k번째에서 멈추기 | Medium |
| 199 | [Binary Tree Right Side View](08-tree/045-binary-tree-right-side-view.md)<br>오른쪽에서 처음 보이는 값 기록하기 | Medium |
| 114 | [Flatten Binary Tree to Linked List](08-tree/046-flatten-binary-tree-to-linked-list.md)<br>전위 순회 순서대로 오른쪽에 잇기 | Medium |
| 105 | [Construct Binary Tree from Preorder and Inorder Traversal](08-tree/047-construct-binary-tree-from-preorder-and-inorder-traversal.md)<br>두 순회 기록에서 부모와 자식 복원하기 | Medium |
| 437 | [Path Sum III](08-tree/048-path-sum-iii.md)<br>현재 가지에서만 누적합 세기 | Medium |
| 236 | [Lowest Common Ancestor of a Binary Tree](08-tree/049-lowest-common-ancestor-of-a-binary-tree.md)<br>두 경로가 처음 합쳐지는 조상 찾기 | Medium |
| 124 | [Binary Tree Maximum Path Sum](08-tree/050-binary-tree-maximum-path-sum.md)<br>부모에게 넘길 가지와 완성된 경로 구분하기 | Hard |

</section>

<section class="lc-group" markdown="1">
<a id="topic-9"></a>

## 그래프 · 4문제

도달 가능성, 여러 출발점, 선행 조건을 다룹니다.

| 번호 | 문제와 해설 | 난이도 |
| --- | --- | --- |
| 200 | [Number of Islands](09-graph/051-number-of-islands.md)<br>이미 방문한 육지를 다시 세지 않기 | Medium |
| 994 | [Rotting Oranges](09-graph/052-rotting-oranges.md)<br>여러 시작점에서 동시에 시간 재기 | Medium |
| 207 | [Course Schedule](09-graph/053-course-schedule.md)<br>선수 과목이 없는 강의부터 지우기 | Medium |
| 208 | [Implement Trie (Prefix Tree)](09-graph/054-implement-trie-prefix-tree.md)<br>접두사와 완성된 단어 구분하기 | Medium |

</section>

<section class="lc-group" markdown="1">
<a id="topic-10"></a>

## 백트래킹 · 8문제

한 갈래를 탐색한 뒤 이전 상태를 복원합니다.

| 번호 | 문제와 해설 | 난이도 |
| --- | --- | --- |
| 46 | [Permutations](10-backtracking/055-permutations.md)<br>빈자리마다 아직 안 쓴 수 고르기 | Medium |
| 78 | [Subsets](10-backtracking/056-subsets.md)<br>새 원소를 넣은 그룹과 뺀 그룹 나누기 | Medium |
| 17 | [Letter Combinations of a Phone Number](10-backtracking/057-letter-combinations-of-a-phone-number.md)<br>전화 키 한 자리씩 후보 늘리기 | Medium |
| 39 | [Combination Sum](10-backtracking/058-combination-sum.md)<br>같은 후보를 다시 쓰되 순서 중복 없애기 | Medium |
| 22 | [Generate Parentheses](10-backtracking/059-generate-parentheses.md)<br>닫을 수 있을 때만 괄호 붙이기 | Medium |
| 79 | [Word Search](10-backtracking/060-word-search.md)<br>현재 단어 경로에서만 칸 막기 | Medium |
| 131 | [Palindrome Partitioning](10-backtracking/061-palindrome-partitioning.md)<br>회문으로 끝나는 지점에서만 자르기 | Medium |
| 51 | [N-Queens](10-backtracking/062-n-queens.md)<br>두 대각선에 번호를 매겨 퀸 놓기 | Hard |

</section>

<section class="lc-group" markdown="1">
<a id="topic-11"></a>

## 이분 탐색 · 6문제

정답이 남아 있는 경계를 정합니다.

| 번호 | 문제와 해설 | 난이도 |
| --- | --- | --- |
| 35 | [Search Insert Position](11-binary-search/063-search-insert-position.md)<br>목표보다 작지 않은 첫 위치 찾기 | Easy |
| 74 | [Search a 2D Matrix](11-binary-search/064-search-a-2d-matrix.md)<br>행렬을 복사하지 않고 한 줄로 찾기 | Medium |
| 34 | [Find First and Last Position of Element in Sorted Array](11-binary-search/065-find-first-and-last-position-of-element-in-sorted-array.md)<br>같은 값이 모인 구간의 양 끝 찾기 | Medium |
| 33 | [Search in Rotated Sorted Array](11-binary-search/066-search-in-rotated-sorted-array.md)<br>회전된 배열에서 정렬된 절반 고르기 | Medium |
| 153 | [Find Minimum in Rotated Sorted Array](11-binary-search/067-find-minimum-in-rotated-sorted-array.md)<br>회전 경계의 최솟값 남기기 | Medium |
| 4 | [Median of Two Sorted Arrays](11-binary-search/068-median-of-two-sorted-arrays.md)<br>두 배열의 중앙을 가르는 선 찾기 | Hard |

</section>

<section class="lc-group" markdown="1">
<a id="topic-12"></a>

## 스택 · 5문제

아직 짝이나 답을 못 찾은 원소를 보관합니다.

| 번호 | 문제와 해설 | 난이도 |
| --- | --- | --- |
| 20 | [Valid Parentheses](12-stack/069-valid-parentheses.md)<br>마지막에 연 괄호부터 닫기 | Easy |
| 155 | [Min Stack](12-stack/070-min-stack.md)<br>꺼내도 이전 최솟값이 남는 스택 | Medium |
| 394 | [Decode String](12-stack/071-decode-string.md)<br>중첩된 반복 문자열을 안쪽부터 풀기 | Medium |
| 739 | [Daily Temperatures](12-stack/072-daily-temperatures.md)<br>더 따뜻한 날을 기다리는 날짜들 | Medium |
| 84 | [Largest Rectangle in Histogram](12-stack/073-largest-rectangle-in-histogram.md)<br>막대가 낮아질 때 직사각형 폭 확정하기 | Hard |

</section>

<section class="lc-group" markdown="1">
<a id="topic-13"></a>

## 힙 · 3문제

일부 순위만 유지하는 방법과 빈도별 분류를 비교합니다.

| 번호 | 문제와 해설 | 난이도 |
| --- | --- | --- |
| 215 | [Kth Largest Element in an Array](13-heap/074-kth-largest-element-in-an-array.md)<br>큰 값 k개만 남겨 순위 찾기 | Medium |
| 347 | [Top K Frequent Elements](13-heap/075-top-k-frequent-elements.md)<br>값을 빈도별 바구니로 옮기기 | Medium |
| 295 | [Find Median from Data Stream](13-heap/076-find-median-from-data-stream.md)<br>두 힙으로 가운데 경계 유지하기 | Hard |

</section>

<section class="lc-group" markdown="1">
<a id="topic-14"></a>

## 그리디 · 4문제

지금 내린 선택이 이후 가능성을 보존하는지 확인합니다.

| 번호 | 문제와 해설 | 난이도 |
| --- | --- | --- |
| 121 | [Best Time to Buy and Sell Stock](14-greedy/077-best-time-to-buy-and-sell-stock.md)<br>오늘 팔 수 있는 가장 싼 매수가 기억하기 | Easy |
| 55 | [Jump Game](14-greedy/078-jump-game.md)<br>현재 도달 가능한 끝만 기억하기 | Medium |
| 45 | [Jump Game II](14-greedy/079-jump-game-ii.md)<br>한 번 더 뛰어 갈 수 있는 범위 묶기 | Medium |
| 763 | [Partition Labels](14-greedy/080-partition-labels.md)<br>마지막 출현 위치에서 문자열 자르기 | Medium |

</section>

<section class="lc-group" markdown="1">
<a id="topic-15"></a>

## 동적 계획법 · 10문제

더 작은 문제의 답과 계산 순서를 정합니다.

| 번호 | 문제와 해설 | 난이도 |
| --- | --- | --- |
| 70 | [Climbing Stairs](15-dp/081-climbing-stairs.md)<br>마지막 한 걸음으로 계단 세기 | Easy |
| 118 | [Pascal's Triangle](15-dp/082-pascals-triangle.md)<br>바로 윗줄의 두 수 더하기 | Easy |
| 198 | [House Robber](15-dp/083-house-robber.md)<br>이웃한 두 집을 함께 고르지 않는 최대 합 | Medium |
| 279 | [Perfect Squares](15-dp/084-perfect-squares.md)<br>마지막에 더한 제곱수 고르기 | Medium |
| 322 | [Coin Change](15-dp/085-coin-change.md)<br>만들 수 없는 금액 구분하기 | Medium |
| 139 | [Word Break](15-dp/086-word-break.md)<br>사전 단어가 끝나는 위치 표시하기 | Medium |
| 300 | [Longest Increasing Subsequence](15-dp/087-longest-increasing-subsequence.md)<br>길이마다 가장 작은 끝값만 남기기 | Medium |
| 152 | [Maximum Product Subarray](15-dp/088-maximum-product-subarray.md)<br>음수를 대비해 최솟값도 기억하기 | Medium |
| 416 | [Partition Equal Subset Sum](15-dp/089-partition-equal-subset-sum.md)<br>전체 합의 절반을 한 번씩 선택하기 | Medium |
| 32 | [Longest Valid Parentheses](15-dp/090-longest-valid-parentheses.md)<br>짝이 맞지 않은 마지막 위치를 기준으로 재기 | Hard |

</section>

<section class="lc-group" markdown="1">
<a id="topic-16"></a>

## 다차원 동적 계획법 · 5문제

두 축이 의미하는 값과 이전 행의 쓰임을 구분합니다.

| 번호 | 문제와 해설 | 난이도 |
| --- | --- | --- |
| 62 | [Unique Paths](16-grid-dp/091-unique-paths.md)<br>위와 왼쪽에서 오는 경로 합치기 | Medium |
| 64 | [Minimum Path Sum](16-grid-dp/092-minimum-path-sum.md)<br>도착 비용이 가장 작은 길 남기기 | Medium |
| 5 | [Longest Palindromic Substring](16-grid-dp/093-longest-palindromic-substring.md)<br>문자와 문자 사이에도 중심 놓기 | Medium |
| 1143 | [Longest Common Subsequence](16-grid-dp/094-longest-common-subsequence.md)<br>건너뛰어도 순서를 지키는 공통 글자 | Medium |
| 72 | [Edit Distance](16-grid-dp/095-edit-distance.md)<br>삽입과 삭제와 교체 중 마지막 작업 고르기 | Medium |

</section>

<section class="lc-group" markdown="1">
<a id="topic-17"></a>

## 자료구조와 수학 · 5문제

비트 연산, 상쇄, 제자리 분할, 순환 검출을 연습합니다.

| 번호 | 문제와 해설 | 난이도 |
| --- | --- | --- |
| 136 | [Single Number](17-tricks/096-single-number.md)<br>짝이 맞는 비트 지우기 | Easy |
| 169 | [Majority Element](17-tricks/097-majority-element.md)<br>서로 다른 두 표를 지워 과반수 찾기 | Easy |
| 75 | [Sort Colors](17-tricks/098-sort-colors.md)<br>세 색을 한 번에 나누기 | Medium |
| 31 | [Next Permutation](17-tricks/099-next-permutation.md)<br>사전순으로 한 단계만 키우기 | Medium |
| 287 | [Find the Duplicate Number](17-tricks/100-find-the-duplicate-number.md)<br>배열의 값을 다음 위치로 읽기 | Medium |

</section>

## 학습 자료

문제 구성은 [Top 100 Liked](https://leetcode.com/studyplan/top-100-liked/)를 기준으로 [번호별 목록](https://iideas18.github.io/2026/03/13/leetcode-top-100/)과 [유형별 목록](https://linkangjun.pages.dev/en/article/leetcode-hot100/)을 대조했습니다. 문제 설명과 예시, 해설, 코드는 이 블로그용으로 작성했습니다. 각 문제의 전체 조건과 제출 창은 해당 글 첫머리의 LeetCode 링크에서 확인하세요.

[12주 학습 계획](../cording-test/CURRICULUM.md) · [오답 노트 양식](../cording-test/templates/review.md) · [기존 풀이 기록](../archive.md)
