# 용어 사전

[코스 홈](README.md)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| HBM / GPU 메모리 | High Bandwidth Memory | GPU 책상 크기 · 가중치·KV cache·activation이 올라가는 GPU 전용 메모리 | [02](lessons/02-memory-sizing.md) |
| Dense / MoE | — | 전원 출근 / 담당자만 출근 · 모든 파라미터를 매 토큰 쓰는 모델 / 일부 expert만 쓰는 모델 | [01](lessons/01-accelerator-selection.md) |
| BF16·FP8·FP4 | bfloat16 · 8-bit / 4-bit floating point | 숫자를 적는 자릿수 · 파라미터 하나에 2·1·0.5바이트. 작을수록 메모리·연산 절약, 정확도 손실 가능 | [01](lessons/01-accelerator-selection.md) |
| GQA | Grouped-Query Attention | 질문자는 많고 답변 메모는 적게 · Query head보다 KV head를 적게 두어 KV cache를 줄이는 구조 | [02](lessons/02-memory-sizing.md) |
| KV cache | — | 대화 메모장 · 앞선 토큰의 Key/Value. 컨텍스트 길이 × 동시 요청 수에 비례 | [02](lessons/02-memory-sizing.md) |
| 16 B/param | — | 학습 짐 무게 · bf16 가중치 2 + gradient 2 + fp32 마스터 4 + Adam 상태 8바이트 | [02](lessons/02-memory-sizing.md) |
| On-Demand | — | 현장 결제 · 약정 없이 초 단위 과금, 용량 보장 없음 | [03](lessons/03-purchase-options.md) |
| ODCR | On-Demand Capacity Reservation | 자리 맡아 두기 · 특정 AZ의 용량을 예약. 쓰든 안 쓰든 온디맨드 요금 | [03](lessons/03-purchase-options.md) |
| Capacity Block | — | GPU 호텔 예약 · 미래 날짜의 P·Trn 인스턴스를 1일 단위로 선불 예약. 취소·환불 불가 | [03](lessons/03-purchase-options.md), [04](lessons/04-capacity-blocks.md) |
| Spot | — | 빈자리 할인 · 남는 용량을 최대 90% 할인. 2분 전 알림 후 회수될 수 있음 | [03](lessons/03-purchase-options.md) |
| Savings Plans | — | 약정 할인 · 1·3년 시간당 사용액 약정으로 할인. 용량 보장은 아님 | [03](lessons/03-purchase-options.md) |
| Price List API | — | 공개 가격표 · 인증 없이 받는 AWS 서비스별 요금 파일 | [03](lessons/03-purchase-options.md) |
| UltraCluster | — | 같은 동네 · 저지연 네트워크로 묶인 대규모 인스턴스 배치. 한 Capacity Block 안은 여기에 가깝게 배치 | [04](lessons/04-capacity-blocks.md) |
| Spot placement score | — | 확보 가능성 점수 · 인스턴스·리전별 Spot 확보 가능성 1~10. On-Demand 가용성의 간접 지표 | [04](lessons/04-capacity-blocks.md) |
