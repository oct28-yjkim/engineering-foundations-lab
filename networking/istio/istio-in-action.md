# 《Istio in Action》 읽기와 현재 실습 연결

[Istio 시작](README.md) · [10주 계획](curriculum.md) · [LAB](labs.md)

Christian E. Posta·Rinor Maloku의 《Istio in Action》은 2022년 출간된 책입니다. [출판사 소개](https://www.manning.com/books/istio-in-action)와 [저자 예제 저장소](https://github.com/istioinaction/book-source-code)를 기준으로 주제를 연결했습니다. 아래 표는 책의 목차를 복제한 것이 아니라 **이 과정에서 사용할 주제별 독서 안내**입니다. 번역판의 장 번호나 페이지를 추정하지 않습니다.

| 책에서 찾아 읽을 주제 | 연결 모듈 | 읽은 뒤 할 일 | 현재 문서로 보완할 항목 |
| --- | --- | --- | --- |
| 서비스 메시의 필요와 데이터 플레인 | I01, E01 | proxy가 맡을 일과 앱이 맡을 일 정리 | 현재 설치 profile·지원 Kubernetes |
| Envoy와 제어 플레인 | E01–E06, I01 | 선언과 active proxy config 대조 | 현재 xDS/Envoy 버전 |
| 외부 진입과 세밀한 라우팅 | I02–I03 | v1/v2 요청 표·canary·원복 | Kubernetes Gateway API와 Istio API 구분 |
| 장애에 견디는 통신 | I04 | timeout 예산·retry 시도 수 검산 | 해당 릴리스의 정책 상호작용 |
| 관측과 서비스 간 보안 | I05–I07 | 신원·허용 행렬·로그 증거 | 현재 보안·Telemetry API |
| VM·다중 클러스터·확장 | 선택 심화 | topology·실패 도메인·운영 책임 설계 | 최신 지원표와 별도 실행 환경 |

## 매회 독서 방법

1. 해당 주제를 읽고 풀려는 문제를 한 문장으로 적습니다.
2. 예제 저장소의 관련 디렉터리와 commit SHA, 책이 가정한 버전을 기록합니다.
3. 예제 manifest의 API version, image, 필드, 설치 방식이 현재 실습 환경에 맞는지 대조합니다.
4. 필요한 변경을 diff로 남기고 작은 정상 입력부터 실행합니다.
5. 책의 기대 설명·공식 문서의 현재 보장·자신의 관측을 별도 칸에 적습니다.

책의 옛 명령을 현재 클러스터에 일괄 적용하지 않습니다. 예제 코드를 이 저장소에 복제하지 않았으며 원문 설명·그림을 대체하는 자료도 아닙니다. 책 없이 시작한다면 [공식 자료](../references.md)의 Istio 문서와 동일 LAB을 사용합니다.

## 책 다음에 추가할 현재 주제

I08–I09는 [ambient](https://istio.io/latest/docs/ambient/overview/)와 [waypoint](https://istio.io/latest/docs/ambient/usage/waypoint/)를 공식 문서로 학습하는 별도 보완 구간입니다. ztunnel의 L4와 waypoint의 L7을 구분하고 같은 앱·허용 행렬을 다른 배치에서 다시 검산합니다. 책의 sidecar 실험 완료만으로 ambient 운영을 완료했다고 하지 않습니다.

---

[이전: Cilium LAB](../cilium-gateway/labs.md) · [전체 읽기 순서](../learning-path.md) · [다음: Istio 계획](curriculum.md)
