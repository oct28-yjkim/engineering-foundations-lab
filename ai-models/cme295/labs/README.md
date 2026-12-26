# CME295 LAB 안내

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 입력 문장이 토큰을 거쳐 문맥을 반영한 벡터로 바뀌는 과정을 살펴봅니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 단어 표기를 조금 바꾸고 토큰 경계와 개수, 표현의 모양을 기록합니다. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[코스 개요](../README.md) · [학습 순서](../learning-path.md)

모든 LAB은 [cme.py](cme.py) 한 파일로 돌아갑니다. python3 표준 라이브러리만 쓰므로 GPU·API 키·패키지 설치가 필요 없고 **비용은 0원**입니다. 숫자는 장난감 크기이지만 강의의 공식·현상(어텐션 가중치, RoPE 상대 위치, KV 캐시 크기, GRPO 이득, pass@k, 마스크드 디퓨전)을 그대로 재현합니다.

## 준비

Ubuntu 22.04/24.04, Amazon Linux 2023 공용. 저장소 루트에서:

```bash
source ai-models/cme295/labs/env.sh
cme list
```

python3가 없다면 Ubuntu `sudo apt-get install -y python3`, Amazon Linux `sudo dnf install -y python3`.

## 명령 목록

| 강의 | 명령 | 무엇을 보나 |
| --- | --- | --- |
| 01 | `cme bpe`, `cme attention --causal`, `cme sincos` | BPE 병합, 어텐션 가중치·인과 마스크, 위치 임베딩 유사도 |
| 02 | `cme rope`, `cme sample`, `cme moe --collapse`, `cme kvcache` | RoPE 상대 위치, 온도·top-p, MoE 붕괴, GQA 절감 |
| 03 | `cme loss`, `cme preference`, `cme lora` | 교차 엔트로피·BPB, Bradley-Terry·DPO, LoRA 파라미터 |
| 04 | `cme baseline`, `cme clip`, `cme grpo`, `cme kl` | 기준선 분산, PPO 클리핑, GRPO 길이 편향, 정·역 KL |
| 05 | `cme online-softmax`, `cme roofline`, `cme specdec`, `cme kvcache --latent 512` | 온라인 softmax, 병목 판정, 추측 디코딩 분포, MLA |
| 06 | `cme rag --query "Where is Cuddly?"` | 의미·BM25·하이브리드 검색과 NDCG |
| 07 | `cme kappa`, `cme passk` | 우연 일치를 뺀 일치도, pass@k 추정량 |
| 08 | `cme diffusion --acc 0.7`, `cme parallel` | 마스크드 디퓨전, 병렬 디코딩 불일치 |

각 명령은 `--help`로 인자를 봅니다. 예: `cme kvcache --help`.

## 검증

강의 문서의 bash 블록을 공통 러너로 모두 실행하고, "예상 출력" 블록을 실제 출력과 비교합니다(규격: [LAB 표준](../../../foundations/lab-standard.md)).

```bash
python3 scripts/lab_run.py ai-models/cme295            # 전체 강의
python3 scripts/lab_run.py ai-models/cme295 05         # 05 강의만
python3 scripts/lab_run.py ai-models/cme295 --fill 05  # 명령을 고친 뒤 예상 출력을 실측값으로 다시 채움
```

## 실제 모델로 넘어가려면

이 LAB은 개념 확인용입니다. 실제 모델 학습·서빙은 [LLM 논문 실험](../../llm-paper-lab/README.md)과 [AI 추론](../../../ai-inference/README.md)으로 이어집니다. API로 LLM 판사(07강)를 돌릴 경우 비용은 판정 1건당 입력 토큰 수에 비례하므로 10~50건으로 먼저 측정한 뒤 늘립니다.
