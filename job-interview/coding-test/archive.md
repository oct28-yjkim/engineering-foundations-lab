# 기존 코딩 테스트 풀이 17개

[cording-test 원본](https://github.com/oct28-yjkim/cording-test/tree/a85cfbf1a4c6a96ea50dd55585514be38b567264)의 HackerRank Python 풀이 16개와 LeetCode Go 풀이 1개입니다. 각 문제 아래에서 코드를 펼쳐 볼 수 있습니다.

2021년에 작성한 학습 기록을 그대로 보존했습니다. 일부 파일은 채점 환경의 `OUTPUT_PATH`를 사용하거나 함수만 정의합니다. 아래 설명에서 실행할 때 주의할 점을 확인하세요.

## 배열과 문자열

### 모래시계 모양의 최댓값

가로 세 칸씩 두 줄과 가운데 한 칸을 더합니다. 음수만 있는 배열도 확인해 보세요.

[원본 파일](cording-test/hackerrank/interview-prepration-kit/2darray.py)

### 배열 왼쪽 회전

앞에서 잘라 낸 부분을 끝에 붙입니다. 회전 수가 길이보다 크다면 나머지부터 구합니다.

[원본 파일](cording-test/hackerrank/interview-prepration-kit/lift-rotation.py)

### 번갈아 나오는 문자

이웃한 두 문자가 같을 때마다 지워야 할 글자가 하나 늘어납니다.

[원본 파일](cording-test/hackerrank/interview-prepration-kit/alternating-characters.py)

### 문자 빈도 맞추기

글자별 횟수를 다시 세어 봅니다. `aabbbccc`는 한 글자만 지워서 맞출 수 없지만 원본은 `YES`를 반환합니다.

[원본 파일](cording-test/hackerrank/interview-prepration-kit/sherlock-and-valid-string.py)

### 특별한 회문 세기

모든 글자가 같은 구간과 가운데 한 글자만 다른 구간을 나눠 셉니다.

[원본 파일](cording-test/hackerrank/interview-prepration-kit/special-palindrome-again.py)

## 정렬과 탐색

### 참가자 순위 정렬

점수는 내림차순, 이름은 오름차순입니다. 원본은 `cmp_to_key`를 가져오지 않아 그대로 실행하면 오류가 납니다. `key=lambda p: (-p.score, p.name)`으로도 정렬할 수 있습니다.

[원본 파일](cording-test/hackerrank/interview-prepration-kit/sorting-comparator.py)

### 줄에서 추월한 횟수

두 칸보다 더 앞선 사람이 있는지 먼저 확인합니다. 제출할 때는 실패 문구의 대소문자를 확인하세요.

[원본 파일](cording-test/hackerrank/interview-prepration-kit/new-years-chos.py)

### 목표 수량을 만드는 최소 일수

날짜를 정해 생산량을 구하고 이분 탐색합니다. 예를 들어 기계 두 대의 생산 주기가 2일과 3일이면 6일간 각각 3개와 2개를 만듭니다.

[원본 파일](cording-test/hackerrank/interview-prepration-kit/minimum-time-required.py)

### 지출 이상 알림

직전 며칠의 중앙값과 오늘의 지출을 비교합니다. 정렬한 목록의 중간에 삽입하거나 삭제하면 원소 이동 비용이 듭니다.

[원본 파일](cording-test/hackerrank/interview-prepration-kit/fraudulent-activity-notifications.py)

### 격자 위의 성

한 번에 여러 칸을 움직일 수 있습니다. [BFS 예제](posts/04-graph.md)와 비교해 한 번의 이동 범위를 정해 보세요.

[원본 파일](cording-test/hackerrank/interview-prepration-kit/castle-on-the-grid.py)

## 스택과 연결 리스트

### 괄호 짝 검사

[새 해설](posts/02-brackets.md)에서 한 줄씩 검사하는 방식과 원본 입력 처리의 차이를 비교합니다.

[원본 파일](cording-test/hackerrank/interview-prepration-kit/balanced-brackets.py)

### 히스토그램의 최대 직사각형

각 막대의 높이를 유지하며 좌우로 넓힙니다. 높이가 모두 같을 때 반복 횟수가 얼마나 늘어나는지 세어 보세요.

[원본 파일](cording-test/hackerrank/interview-prepration-kit/largest-rectangle.py)

### 두 수 더하기

연결 리스트의 각 자릿수를 더하고 올림을 다음 칸에 넘깁니다. 입력 리스트의 노드를 재사용하므로 원래 값이 바뀔 수 있습니다.

[원본 파일](cording-test/leetcode/add_two_numbers/main.go)

## 그리디와 동적 계획법

### 사탕 나눠 주기

왼쪽과 오른쪽에서 한 번씩 확인해 양옆의 점수 조건을 만족시킵니다.

[원본 파일](cording-test/hackerrank/interview-prepration-kit/candies.py)

### 인접하지 않은 원소의 최대 합

현재 값을 포함할 때와 건너뛸 때를 비교합니다. 전부 음수일 때 아무것도 고르지 않아도 되는지 확인하세요.

[원본 파일](cording-test/hackerrank/interview-prepration-kit/max-array-sum.py)

### 대문자로 바꿔 문자열 만들기

소문자 하나를 지우거나 대문자로 바꿔 앞부분을 맞출 수 있는지 기록합니다.

[원본 파일](cording-test/hackerrank/interview-prepration-kit/abbr.py)

### 최장 공통 부분 수열

두 문자열에서 순서를 유지하며 글자를 고릅니다. 이전 행과 현재 행만 저장해 메모리를 줄입니다.

[원본 파일](cording-test/hackerrank/interview-prepration-kit/common-child.py)

[12주 과정](cording-test/CURRICULUM.md) · [Coding Test](README.md) · [Job Interview](../README.md)
