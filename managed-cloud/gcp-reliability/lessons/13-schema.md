# GCP 13. 두 버전이 함께 읽는 주문 테이블

[← 12강](12-connection-pool.md) · [과정 안내](../README.md) · [14강 →](14-recovery.md)

구버전은 orders.item을 읽습니다. 새 버전이 product를 읽도록 바꾸는 동안에도 주문 42의 값 tea가 유지되어야 합니다.

**SQLite · 로컬 0원** · [개념 설명](../concepts.md) · [참고 문서](https://www.prisma.io/docs/guides/database/data-migration)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 확장 | 새 칸 마련 | 기존 열을 유지하면서 새 열을 추가합니다. |
| 백필 | 빈칸 채우기 | 기존 행에 저장된 값을 새 열에 맞게 옮겨 채우는 작업입니다. |
| 축소 | 옛 칸 정리 | 롤백 기간과 구버전 의존성이 끝난 뒤 기존 열을 제거합니다. |

## 2. 구조

**그림 13-1. 물리 구조: 로컬 실행 환경**

```mermaid
flowchart LR
    L["로컬 Python"] --> R["SQLite 메모리 DB"]
```

**그림 13-2. 논리 구조: 두 버전이 함께 읽는 주문 테이블**

```mermaid
flowchart LR
    A["구버전과 신규 앱"] --> B["공유 주문 테이블"] --> C["기존 열 item과 새 열 product"]
```

## 3. 동작 흐름

**그림 13-3. 동작 흐름: 기존 주문 조회**

```mermaid
sequenceDiagram
    participant A as 구버전과 신규 앱
    participant B as 공유 주문 테이블
    participant C as 기존 열 item과 새 열 product
    A->>B: 기존 주문 조회
    B->>C: 새 열 추가 후 두 열에 쓰기
    C-->>A: 과거 행을 채우고 양쪽 읽기 비교
```

이름 변경을 먼저 시도해 구버전 쿼리 오류를 확인합니다. 저장점으로 되돌린 뒤 새 열을 추가하고 43번 주문을 두 열에 씁니다. 비어 있는 값만 채워 신규 쓰기를 보존합니다.

## 4. 기능 한눈에

| 설정 또는 도구 | 확인할 내용 |
| --- | --- |
| `SAVEPOINT` | 실패 실험만 독립적으로 되돌립니다. |
| `UPDATE ... WHERE product IS NULL` | 예제에서 새 열이 비어 있는 행을 채웁니다. |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　구버전과 신버전의 읽기 방식 → 두 버전이 모두 읽을 수 있는 열

1. **Skydive에 요청** “이 실습에서 ‘구버전과 신버전의 읽기 방식’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 로컬 예제를 실행하고 같은 요청의 조건별 결과를 적으세요. 실제 클라우드의 동작은 별도 측정이 필요합니다. 첫 실습은 ‘LAB 13-1. 기존 주문 조회’입니다.
3. **결과 확인** **두 버전이 모두 읽을 수 있는 열**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** 열을 언제 삭제하나요?

실행기 계획 · 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 13-1. 기존 주문 조회

저장소 루트에서 실행합니다. 구버전 쿼리 오류와 복구 후 두 주문의 ID, 두 열의 값까지 확인합니다.

```bash
python3 managed-cloud/gcp-reliability/labs/rehearse.py 13
```

`rename_error`에는 `no such column: item`이 나옵니다. `dual_read`의 42번은 tea, 43번은 coffee가 두 번씩 나타납니다. 구버전 쓰기가 계속되면 백필 후에도 차이가 생기므로 전체 쓰기 경로를 바꾼 뒤 검산합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| SQLite 인메모리 실험입니다. | PostgreSQL의 잠금과 복제 지연은 다릅니다. | [잠금 강의](../../../databases/postgresql/lessons/03-locks.md)에서 차단 시간을 확인합니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 구분할 증거 |
| --- | --- | --- |
| 두 열의 값이 다름 | 누락된 쓰기 경로 또는 백필 경합 | 새 열 읽기를 중단하고 불일치 ID부터 확인합니다. |

## 확인 문제

<details>
<summary>열을 언제 삭제하나요?</summary>
<p>구버전 읽기와 쓰기, 롤백 필요가 모두 사라진 뒤입니다.</p>
</details>

<details>
<summary>백필을 나누는 이유는?</summary>
<p>한 번에 잡는 잠금과 변경량을 줄입니다.</p>
</details>

<details>
<summary>행 수가 같으면 충분한가요?</summary>
<p>주문별 값도 대조해야 합니다.</p>
</details>
