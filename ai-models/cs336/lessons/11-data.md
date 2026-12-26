# 11. 데이터 — 웹에서 학습 토큰까지

[← 이전: 10 평가](10-evaluation.md) · [학습 순서](../learning-path.md) · [다음: 12 SFT와 RLHF →](12-sft-rlhf.md)

[용어 사전](../glossary.md#11-데이터) · 원 강의 Lecture 13 "Data I" + Lecture 14 "Data II" (Percy Liang) · [Lecture 13 실행형 코드](https://cs336.stanford.edu/lectures/?trace=lecture_13) · [Lecture 14 실행형 코드](https://cs336.stanford.edu/lectures/?trace=lecture_14) · [영상 재생목록](https://www.youtube.com/watch?v=JuoVZkPBiKk&list=PLoROMvodv4rMqXOcazWaTUHhq-yembLCV) · 과제 [A4 data](https://github.com/stanford-cs336/assignment4-data)

여러 웹사이트에 복사된 글을 그대로 학습시키면 그 글이 유난히 큰 비중을 차지합니다. 출처와 이용 조건을 확인한 뒤 웹페이지에서 본문을 추리고, 품질을 검사하고, 비슷한 글을 걸러 내는 과정을 따라갑니다.

이 강의를 마치면:

- GPT-2 WebText부터 C4, The Pile, RefinedWeb, Dolma, DCLM, Nemotron-CC, Common Pile까지 데이터셋 계보와 각 단계의 아이디어를 말합니다.
- 과제 A4의 필터 부품(텍스트 추출, PII 가리기, Gopher 규칙, 품질 점수, 줄 중복 제거, MinHash 중복 제거)을 직접 돌려 봅니다.
- LSH의 밴드·행 수가 중복 판정 문턱을 정하는 원리를 S자 곡선으로 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Common Crawl | 인터넷 통째 스냅샷 | 웹에서 수집한 자료를 공개하는 프로젝트입니다. WARC에는 원본 웹페이지, WET에는 추출한 텍스트가 담깁니다. |
| 텍스트 추출 | 포장지 벗기기 | HTML에서 본문만(resiliparse, trafilatura) |
| 규칙 필터 | 체 | Gopher 규칙: 단어 수·평균 길이·말줄임 줄·알파벳 비율 |
| 모델 필터 | 감별사 | 좋은 글(위키·참고 링크)과 웹을 구분하는 분류기(fastText, DCLM) |
| 정확 중복 제거 | 똑같은 사본 버리기 | 줄·문서 해시가 같으면 하나만 |
| 유사 중복 제거 | 거의 같은 사본 버리기 | Jaccard 유사도를 MinHash로 추정, LSH로 후보만 비교 |
| PII | 개인정보 | 이메일·전화·IP 등을 표지로 바꿈 |
| 데이터 혼합 | 식단 짜기 | 원천별 비율. 고품질은 여러 번 반복, 웹은 한 번 미만 |

## 2. 구조: 사전학습 데이터 파이프라인

**그림 11-1. 논리 구조: 사전학습 데이터 파이프라인**

```mermaid
flowchart LR
    CC["Common Crawl WARC"] --> EX["텍스트 추출"]
    EX --> LID["언어 판별"]
    LID --> RULE["규칙 필터(Gopher·C4)"]
    RULE --> QF["품질 분류기"]
    QF --> TOX["유해성·PII"]
    TOX --> DD["중복 제거<br/>정확(해시) + 유사(MinHash·LSH)"]
    DD --> MIX["혼합: 웹·코드·수학·논문·책"]
    MIX --> TOK["토큰화 → uint16 배열"]
```

**그림 11-2. 물리 구조: 데이터 처리가 일어나는 곳**

```mermaid
flowchart TB
    CC[("Common Crawl<br/>S3 공개 버킷, 월별 WARC·WET")]
    subgraph CLUSTER["CPU 클러스터 (작업 수천 개)"]
        EXT["추출 · 언어 판별 · 필터"]
        DEDUP["MinHash · LSH 중복 제거"]
    end
    CLS["품질 분류기<br/>fastText 등, CPU"]
    OUT[("토큰화 샤드<br/>학습 클러스터 스토리지")]
    CC -->|"읽기"| EXT
    EXT -->|"점수"| CLS
    EXT -->|"통과 문서"| DEDUP
    DEDUP -->|"쓰기"| OUT
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class EXT,DEDUP,CLS proc
    class CC,OUT store
```

## 3. 동작 흐름: MinHash + LSH로 유사 중복 찾기

**그림 11-3. 동작 흐름: MinHash + LSH로 유사 중복 찾기**

```mermaid
sequenceDiagram
    autonumber
    participant D as 문서들
    participant M as MinHash
    participant L as LSH 버킷
    D->>M: 문서를 단어 5-gram 집합으로
    M->>M: 해시 함수 100개 각각의 최솟값 = 서명 100칸
    Note over M: P(서명 칸이 같음) = Jaccard 유사도
    M->>L: 서명을 밴드 10개(각 10칸)로 나눠 밴드별 해시 버킷에
    L->>L: 한 밴드라도 같은 버킷인 쌍만 후보
    L-->>D: 후보 쌍만 실제 유사도 확인 → 클러스터마다 하나만 남김
```

## 4. 기능 한눈에

| 데이터셋(연도) | 핵심 아이디어 |
| --- | --- |
| WebText(2019) | Reddit 추천 3개 이상 링크 = 사람이 고른 품질 |
| C4(2019) | Common Crawl + 규칙 필터(문장 부호로 끝나는 줄 등) |
| The Pile(2020) | 22개 원천 혼합(논문·코드·책 포함) |
| Gopher MassiveText(2021) | 규칙 필터(이 LAB) |
| RefinedWeb(2023) | 웹만으로도 충분, 강한 중복 제거 |
| Dolma(2024) | 공개 파이프라인·도구 |
| DCLM(2024) | 모델 기반 품질 분류기가 규칙보다 크게 우세 |
| Nemotron-CC(2024) | 분류기 앙상블 + 합성 재작성으로 토큰 수 확보 |
| Common Pile(2025) | 공개 라이선스 텍스트만으로 학습 |

| 법·라이선스 쟁점 | 내용 |
| --- | --- |
| 저작권 | 웹 글 대부분 저작권 있음. 공정 이용 판단은 소송 진행 중 |
| 이용 약관·robots.txt | 크롤 거부 사이트 증가 |
| 라이선스 텍스트 | CC-BY·퍼블릭 도메인 등만 모으는 시도(Common Pile) |

## 5. LAB (복사해 실행)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　본문 추출과 정제 규칙 → 학습 데이터에 남은 문장

1. **Skydive에 요청** “이 실습에서 ‘본문 추출과 정제 규칙’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 11-1. HTML에서 본문 뽑기와 PII 가리기’입니다.
3. **결과 확인** **학습 데이터에 남은 문장**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** LAB 11-2에서 저품질 문서가 Gopher 규칙을 통과한 이유는?

실행기 계획 · 출력 대조 5 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

비용 0원. 데이터는 A4 과제 리포의 테스트 파일(모비 딕 HTML, 저품질 CC 문서, 위키 문서, 라이선스 3개, 줄 중복 문서 5개)입니다.

### LAB 11-1. HTML에서 본문 뽑기와 PII 가리기

```bash
source ai-models/cs336/labs/env.sh
py ai-models/cs336/labs/a4/datafilter.py extract $CS336_DATA/a4/moby.html | head -4
py ai-models/cs336/labs/a4/datafilter.py pii "Contact me at jane.doe@example.com or (650) 555-1234, server 192.168.0.1"
```

예상 출력:

<!-- lab: expect -->
```text
Herman Melville - Moby-Dick
Availing himself of the mild, summer-cool weather that now reigned in
these latitudes, and in preparation for the peculiarly active pursuits
shortly to be anticipated, Perth, the begrimed, blistered old
Contact me at |||EMAIL_ADDRESS||| or |||PHONE_NUMBER|||, server |||IP_ADDRESS|||
가린 개수: {'email': 1, 'phone': 1, 'ip': 1}
```

### LAB 11-2. 규칙 필터 vs 모델 점수

```bash
source ai-models/cs336/labs/env.sh
py ai-models/cs336/labs/a4/datafilter.py gopher $CS336_DATA/a4/low_quality_cc.txt
py ai-models/cs336/labs/a4/datafilter.py lmscore $CS336_DATA/a4/low_quality_cc.txt $CS336_DATA/a4/moby.html $CS336_DATA/a4/lines/doc1.txt
```

예상 출력:

<!-- lab: expect -->
```text
low_quality_cc.txt: 통과
   O 단어 수 50~100,000        값 103
   O 평균 단어 길이 3~10          값 5.72
   O 말줄임 줄 비율 ≤30%          값 0.0
   O 알파벳 포함 단어 ≥80%         값 0.94
low_quality_cc.txt       문자 3-gram 퍼플렉시티  14.04  (낮을수록 위키와 비슷)
moby.html                문자 3-gram 퍼플렉시티  10.19  (낮을수록 위키와 비슷)
doc1.txt                 문자 3-gram 퍼플렉시티   9.47  (낮을수록 위키와 비슷)
```

`head -c 600 $CS336_DATA/a4/low_quality_cc.txt`로 원문을 보세요. 포럼 메뉴("FAQFAQ SearchSearch")와 저작권 문구뿐인데 Gopher 규칙 4개를 모두 통과합니다. 위키로 학습한 문자 3-gram 모델의 퍼플렉시티는 이 문서를 가장 "위키답지 않다"고 봅니다. DCLM이 규칙보다 모델 필터가 낫다고 한 이유의 축소판입니다(A4 원판은 fastText 분류기를 학습).

### LAB 11-3. 정확 중복 제거(줄 단위)

여러 문서에 반복되는 줄(메뉴, 쿠키 안내)을 해시로 세어 2번 이상 나온 줄을 지웁니다.

```bash
source ai-models/cs336/labs/env.sh
py ai-models/cs336/labs/a4/datafilter.py linedup
```

예상 출력:

<!-- lab: expect -->
```text
doc1.txt: 1줄 → 0줄
     삭제 | Our servers have detected that you may be accessing this site with an
doc3.txt: 4줄 → 2줄
     삭제 | - home
     삭제 | - menu
     유지 | - back
     유지 | <Insert generic page content here for doc3.txt>
doc5.txt: 1줄 → 1줄
```

### LAB 11-4. MinHash와 LSH

```bash
source ai-models/cs336/labs/env.sh
py ai-models/cs336/labs/a4/datafilter.py minhash
py ai-models/cs336/labs/a4/datafilter.py lsh
```

예상 출력:

<!-- lab: expect -->
```text
pytorch_license.txt    vs react_mit_license.txt  MinHash 추정 0.00 | 실제 0.01 | LSH -
rails_mit_license.txt  vs react_mit_license.txt  MinHash 추정 0.94 | 실제 0.92 | LSH 후보 중복 → 하나만 남김
밴드 b=10, 행 r=10: P(후보) = 1 - (1 - s^r)^b, 문턱 ≈ (1/b)^(1/r) = 0.794
  Jaccard 0.70 →  0.249 #########
  Jaccard 0.80 →  0.679 ###########################
  Jaccard 0.90 →  0.986 #######################################
```

이름만 다른 두 MIT 라이선스는 중복으로 잡히고 BSD 계열은 남습니다. `--bands 20`(행 5)로 바꾸면 문턱이 낮아져 더 많이 잡힙니다.

### LAB 11-5. 혼합 비율과 반복 횟수

```bash
source ai-models/cs336/labs/env.sh
py ai-models/cs336/labs/a4/datafilter.py mixing
```

예상 출력:

<!-- lab: expect -->
```text
고품질 비율  50%: 고품질   50.0회 반복, 웹 0.05회 (학습 1e+12 토큰)
고품질 비율  10%: 고품질   10.0회 반복, 웹 0.09회 (학습 1e+12 토큰)
```

고품질 데이터는 양이 적어 비율을 올리면 같은 문서를 수십 번 보게 됩니다. 4회 정도까지는 새 데이터와 비슷하지만 그 이상은 효과가 빠르게 줄어든다는 결과가 있습니다(Muennighoff 2023).

## 6. 제약사항

| 대상 | 제약 | 결과·대응 |
| --- | --- | --- |
| 규칙 필터 | 메뉴·상용구 문서를 통과시킴 | 모델 기반 분류기와 병행 |
| 품질 분류기 | "좋은 글"의 정의가 편향(위키·학술체) | 다양한 기준 앙상블, 버리는 비율 조정 |
| 유사 중복 제거 | 문서 수십억 개는 쌍 비교 불가 | MinHash + LSH, 밴드·행으로 문턱 조절 |
| 반복 | 고품질 비율↑ = 반복↑ | 약 4에포크 이내 권장, 합성 재작성 |
| 저작권·약관 | 법적 불확실성 | 라이선스 확인, 옵트아웃 존중 |
| PII 정규식 | 놓침·오탐 | 정규식은 최소선, 모델 기반 탐지 보강 |
| 이 LAB | 테스트 파일 몇 개 | A4 원판은 Common Crawl WARC 수천 개 + 학습 평가(B200 8장 약 2시간) |

## 7. 문제 해결

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| 추출 텍스트에 메뉴·광고가 많음 | 추출기 기본 설정 | 본문 추출기 교체, 줄 중복 제거 |
| 중복 제거 후 데이터가 너무 줄어듦 | LSH 문턱이 낮음 | 밴드 줄이고 행 늘리기 |
| 거의 같은 문서가 남음 | n-gram 크기·문턱이 높음 | n 줄이기, 문턱 낮추기 |
| 분류기가 특정 주제를 다 버림 | 양성 예시 편향 | 양성 예시 다양화, 점수 대신 상위 % 선택 |

## 8. 확인 문제

1. LAB 11-2에서 저품질 문서가 Gopher 규칙을 통과한 이유는?
2. MinHash에서 "두 서명 칸이 같을 확률 = Jaccard 유사도"인 이유를 한 문장으로?
3. LSH에서 밴드 수 b를 늘리면 문턱은 어떻게 변하나요?
4. 고품질 데이터 비율을 무작정 올리면 생기는 문제는?
5. DCLM의 핵심 결론은?

<details><summary>정답 보기</summary>

1. 규칙이 단어 수·길이·알파벳 비율 같은 표면 통계만 보기 때문입니다. 메뉴 단어도 정상 길이의 영어 단어입니다.
2. 무작위 순열에서 두 집합 합집합의 최소 원소가 교집합에 속할 확률이 |A∩B| / |A∪B|이기 때문입니다.
3. 낮아집니다((1/b)^(1/r)). 후보가 많아져 더 많이 잡지만 오탐도 늘어납니다.
4. 같은 문서를 여러 번 반복하게 되어 일정 횟수(약 4회) 이후 효과가 줄고 과적합 위험이 생깁니다.
5. 같은 계산 예산에서 모델 기반 품질 필터(fastText 분류기)가 규칙 필터보다 다운스트림 성능을 크게 올린다는 것입니다.

</details>
