# AWS 용어 사전

[코스 개요](README.md)

강의 08~22 첫머리 "쉬운 말 표"의 용어를 강의 순서로 모았습니다. 00~07의 공통 개념과 AWS 이름은 [공통 용어 사전](../shared/glossary.md)과 [3사 비교표](../shared/comparison.md)에 있습니다. 영문이 `—`인 칸은 원래 이름이 영문(제품·설정 이름)인 용어입니다.

## AWS 08. 멀티 계정 IAM — Organizations·SCP·교차 계정 역할·EKS 액세스 항목

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Organizations | — | 계정 여러 개를 묶는 상위 조직. 결제가 하나로 모임 | [08](lessons/08-multi-account-iam.md) |
| OU | — | 계정을 담는 폴더. 정책이 아래로 상속됨 | [08](lessons/08-multi-account-iam.md) |
| SCP | — | 조직이 계정에 거는 **상한선**. 권한을 주지 않고 막기만 함 | [08](lessons/08-multi-account-iam.md) |
| 신뢰 정책 | trust policy | 역할 문에 붙은 출입 명단. 다른 계정 번호를 적으면 교차 계정 위임 | [08](lessons/08-multi-account-iam.md) |
| `sts:AssumeRole` | — | 역할을 맡아 임시 자격 증명(기본 1시간)을 받는 호출 | [08](lessons/08-multi-account-iam.md) |
| 외부 ID | ExternalId | 역할을 맡을 때 함께 내야 하는 암호 같은 값. 제3자 위임에서 혼동된 대리인 문제 방지 | [08](lessons/08-multi-account-iam.md) |
| 권한 경계 | permissions boundary | 역할이 가질 수 있는 최대 권한. 정책을 넓게 붙여도 경계 밖은 안 됨 | [08](lessons/08-multi-account-iam.md) |
| 액세스 항목 | EKS access entry | EKS 클러스터에 "이 IAM 역할은 이 네임스페이스에서 이 권한"을 등록하는 것 | [08](lessons/08-multi-account-iam.md) |

## AWS 09. Transit Gateway — 허브로 VPC 3개 연결하고 구역 나누기

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Transit Gateway(TGW) | — | VPC·VPN을 꽂는 리전 단위 라우터 | [09](lessons/09-transit-gateway.md) |
| attachment | — | TGW에 꽂은 선 하나(VPC 하나, VPN 하나) | [09](lessons/09-transit-gateway.md) |
| TGW 라우팅 표 | Transit Gateway route table | TGW 안의 길 안내판. attachment마다 **어느 표를 볼지(연결)** 정함 | [09](lessons/09-transit-gateway.md) |
| 전파 | propagation | attachment가 자기 CIDR을 어떤 표에 자동으로 적어 넣는 것 | [09](lessons/09-transit-gateway.md) |
| 블랙홀 | blackhole route | 표에 길이 없거나 막힌 경로. 패킷이 버려짐 | [09](lessons/09-transit-gateway.md) |
| Managed Prefix List | — | CIDR 묶음에 이름을 붙인 것. 여러 SG·라우팅 표가 같은 목록을 참조 | [09](lessons/09-transit-gateway.md) |
| Reachability Analyzer | — | 패킷을 보내지 않고 설정만 보고 길이 있는지 계산 | [09](lessons/09-transit-gateway.md) |

## AWS 10. internal ALB·NLB — NLB가 ALB를 대상으로, NodePort 대상과 비교

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| ALB | — | HTTP를 이해하는 로드 밸런서. 경로·호스트로 나눠 보냄. **IP가 바뀜** | [10](lessons/10-nlb-alb.md) |
| NLB | — | TCP 단위 로드 밸런서. AZ마다 **고정 IP** | [10](lessons/10-nlb-alb.md) |
| 대상 그룹 | target group | 로드 밸런서가 보낼 곳 목록 + 헬스 체크 | [10](lessons/10-nlb-alb.md) |
| 대상 유형 | target type | `instance`(노드 포트로), `ip`(IP로), `lambda`, `alb`(NLB 전용) | [10](lessons/10-nlb-alb.md) |
| NodePort | — | K8s가 모든 노드에 여는 30000~32767 포트. instance 대상이 여기로 보냄 | [10](lessons/10-nlb-alb.md) |
| internal | — | 사설 IP만 가진 로드 밸런서(VPC·TGW·VPN에서만 접근) | [10](lessons/10-nlb-alb.md) |

## AWS 11. 가중치 DNS 단계 전환 — 옛 경로(NLB→ALB)에서 새 경로(ALB 직결)로

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 사설 호스팅 영역 | private hosted zone | 연결한 VPC 안에서만 보이는 DNS 영역 | [11](lessons/11-weighted-dns-cutover.md) |
| 가중치 레코드 | weighted record | 같은 이름에 답을 여러 개 두고, 숫자 비율로 골라 주는 레코드 | [11](lessons/11-weighted-dns-cutover.md) |
| `SetIdentifier` | — | 같은 이름 레코드들을 구분하는 이름표(old, new) | [11](lessons/11-weighted-dns-cutover.md) |
| TTL | — | 리졸버가 답을 기억하는 시간. 바꾼 가중치는 **TTL이 지나야** 반영 | [11](lessons/11-weighted-dns-cutover.md) |
| VPC 리졸버 | Route 53 VPC Resolver | VPC 안에서 DNS를 물어보는 곳(VPC CIDR +2 주소). 답을 TTL 동안 캐시 | [11](lessons/11-weighted-dns-cutover.md) |
| 별칭 레코드 | alias record | AWS 리소스(ALB·NLB)를 가리키는 Route 53 전용 레코드. 대상 헬스를 볼 수 있음 | [11](lessons/11-weighted-dns-cutover.md) |

## AWS 12. Flow Logs·Reachability Analyzer로 "통신이 안 돼요" 원인 찾기

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Flow Logs | — | 네트워크 인터페이스를 지나간 연결 요약(누가→누구, 포트, 허용/거부). **실제로 일어난 일** | [12](lessons/12-flowlogs-reachability.md) |
| `action` | — | ACCEPT(SG·NACL 통과) / REJECT(막힘) | [12](lessons/12-flowlogs-reachability.md) |
| `flow-direction` | — | 이 ENI 기준 ingress(들어옴) / egress(나감) | [12](lessons/12-flowlogs-reachability.md) |
| TGW Flow Logs | — | TGW를 지나간 트래픽 기록. 계정·VPC 사이 흐름 확인 | [12](lessons/12-flowlogs-reachability.md) |
| Logs Insights | — | CloudWatch Logs를 SQL 비슷한 문법으로 검색 | [12](lessons/12-flowlogs-reachability.md) |
| 접두사 목록 버전 | managed prefix list version | 목록을 고칠 때마다 버전이 올라가고, 이전 버전으로 되돌릴 수 있음 | [12](lessons/12-flowlogs-reachability.md) |

## AWS 13. CloudTrail 조사 — 누가 언제 무엇을 바꿨나, S3·Athena·GuardDuty

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 관리 이벤트 | management event | 리소스를 만들고·바꾸고·지우는 API 호출(`ModifyManagedPrefixList` 등) | [13](lessons/13-cloudtrail-investigation.md) |
| 데이터 이벤트 | data event | 리소스 **안의** 동작(S3 객체 읽기, Lambda 호출). 기본 꺼짐, 유료 | [13](lessons/13-cloudtrail-investigation.md) |
| 이벤트 기록 | CloudTrail event history | 콘솔·`lookup-events`로 보는 최근 90일 관리 이벤트. 무료, 리전별 | [13](lessons/13-cloudtrail-investigation.md) |
| 추적 | trail | 이벤트를 S3(·CloudWatch Logs)에 계속 쌓는 설정. 장기 보관·조직 전체 수집 | [13](lessons/13-cloudtrail-investigation.md) |
| `userIdentity` | — | 누가: IAM 사용자·역할 세션·서비스 | [13](lessons/13-cloudtrail-investigation.md) |
| Athena | — | S3 파일에 SQL을 바로 실행. 스캔한 양만큼 과금 | [13](lessons/13-cloudtrail-investigation.md) |
| 파티션 프로젝션 | partition projection | 날짜 경로를 계산으로 찾게 해서 스캔량을 줄이는 Athena 설정 | [13](lessons/13-cloudtrail-investigation.md) |
| GuardDuty | — | CloudTrail·Flow Logs·DNS 로그를 분석해 의심 행동을 알려 주는 서비스 | [13](lessons/13-cloudtrail-investigation.md) |

## AWS 14. ECS Fargate — ECR 풀스루 캐시 · Secrets Manager · SSM · KMS · ALB · 오토스케일

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 클러스터 | ECS cluster | 서비스를 묶는 이름표. Fargate만 쓰면 서버가 없음 | [14](lessons/14-ecs-fargate.md) |
| 태스크 정의 | task definition (AWS 한국어 문서: 작업 정의) | 컨테이너 설계도(이미지·CPU·메모리·환경 변수·비밀값·로그). 고칠 때마다 **새 리비전** | [14](lessons/14-ecs-fargate.md) |
| 태스크 | task (AWS 한국어 문서: 작업) | 설계도로 띄운 실행 단위(컨테이너 1개 이상). Fargate에선 태스크마다 ENI 1개 | [14](lessons/14-ecs-fargate.md) |
| 서비스 | ECS service | "태스크 N개를 항상 유지"하는 관리자. ALB 대상 등록·롤링 배포 담당 | [14](lessons/14-ecs-fargate.md) |
| 실행 역할 | task execution role | **ECS 에이전트**가 이미지 pull·비밀값 읽기·로그 쓰기에 쓰는 역할 | [14](lessons/14-ecs-fargate.md) |
| 태스크 역할 | task role | **컨테이너 안의 앱**이 AWS API를 부를 때 쓰는 역할 | [14](lessons/14-ecs-fargate.md) |
| 풀스루 캐시 | pull through cache | ECR이 외부 레지스트리(public.ecr.aws, Docker Hub 등) 이미지를 첫 pull 때 복사해 두는 기능 | [14](lessons/14-ecs-fargate.md) |
| 배포 회로 차단기 | deployment circuit breaker | 새 리비전 태스크가 계속 실패하면 배포를 멈추고 이전 리비전으로 되돌림 | [14](lessons/14-ecs-fargate.md) |

## AWS 15. Glue 카탈로그·크롤러·ETL + Athena — S3 로그를 표로 읽고 Parquet로 바꾸기

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Data Catalog | — | "S3 어느 폴더가 어떤 열을 가진 표인지" 적어 둔 메타데이터 저장소. Athena·EMR·Redshift Spectrum이 같이 씀 | [15](lessons/15-glue-athena.md) |
| 데이터베이스·테이블 | Glue database · table | 카탈로그 안의 이름 묶음과 표 정의(위치·형식·열·파티션) | [15](lessons/15-glue-athena.md) |
| 크롤러 | crawler | S3를 훑어 형식·열·파티션을 추측해 테이블을 만들거나 고치는 작업 | [15](lessons/15-glue-athena.md) |
| 파티션 | partition | `dt=2026-12-01` 같은 폴더. 쿼리에서 조건을 주면 그 폴더만 읽음 | [15](lessons/15-glue-athena.md) |
| Glue ETL 잡 | Glue ETL job (AWS 한국어 문서: 작업) | 서버 없이 도는 Spark 작업. DPU(4 vCPU·16GB) 시간으로 과금 | [15](lessons/15-glue-athena.md) |
| Parquet | — | 열 단위로 압축해 저장하는 형식. 필요한 열만 읽음 | [15](lessons/15-glue-athena.md) |

## AWS 16. Route 53 Resolver — DNS Firewall · 쿼리 로그 · 전달 규칙 · 규칙 공유

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| .2 주소 | Resolver | VPC마다 있는 기본 DNS 서버(VPC CIDR + 2). 사설 존·퍼블릭 DNS를 대신 물어봄 | [16](lessons/16-route53-resolver.md) |
| DNS Firewall | — | Resolver가 답하기 전에 도메인 목록을 보고 막거나(BLOCK) 기록만(ALERT) 하는 규칙 | [16](lessons/16-route53-resolver.md) |
| 도메인 목록 | domain list | 막을 도메인 모음. 직접 만들거나 AWS 관리 목록(악성 도메인 등) 사용 | [16](lessons/16-route53-resolver.md) |
| 쿼리 로그 | Resolver query logging | VPC 안에서 나간 DNS 질문·답 기록. CloudWatch Logs·S3·Firehose로 | [16](lessons/16-route53-resolver.md) |
| 아웃바운드 엔드포인트 | outbound endpoint | VPC에서 **밖의 DNS 서버로** 물어보러 나가는 ENI(2개 이상) | [16](lessons/16-route53-resolver.md) |
| 인바운드 엔드포인트 | inbound endpoint | 밖(온프레미스)에서 **VPC의 사설 존을** 물어보러 들어오는 ENI | [16](lessons/16-route53-resolver.md) |
| 전달 규칙 | forwarding rule | "이 도메인은 저 IP의 DNS 서버에 물어봐라". VPC에 연결해야 적용 | [16](lessons/16-route53-resolver.md) |
| RAM 공유 | AWS Resource Access Manager share | 전달 규칙·방화벽 규칙 그룹을 다른 계정(또는 OU)에 나눠 줌. 엔드포인트는 소유 계정에 하나만 | [16](lessons/16-route53-resolver.md) |

## AWS 17. CloudFormation StackSet — 여러 리전·계정에 같은 기본 구성 배포, 드리프트·변경 세트

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 스택 | stack | 템플릿 하나로 만든 리소스 묶음. 같이 만들고 같이 지움 | [17](lessons/17-cloudformation-stacksets.md) |
| StackSet | — | "이 템플릿을 이 계정들 × 이 리전들에 스택으로 깔아라"는 상위 묶음 | [17](lessons/17-cloudformation-stacksets.md) |
| 스택 인스턴스 | stack instance | StackSet이 특정 계정·리전에 만든 스택 하나 | [17](lessons/17-cloudformation-stacksets.md) |
| self-managed | — | 관리 역할·실행 역할을 내가 만든 방식. 조직 밖 계정에도 가능 | [17](lessons/17-cloudformation-stacksets.md) |
| service-managed | — | Organizations와 연동. OU를 대상으로 하고 **새 계정이 OU에 들어오면 자동 배포** | [17](lessons/17-cloudformation-stacksets.md) |
| 작업 기본 설정 | operation preferences | 동시에 몇 리전·계정, 몇 개 실패하면 멈출지 | [17](lessons/17-cloudformation-stacksets.md) |
| 드리프트 | drift | 템플릿과 실제 리소스가 달라진 상태(콘솔·CLI로 직접 고친 경우) | [17](lessons/17-cloudformation-stacksets.md) |
| 변경 세트 | change set | 실행 전에 "무엇이 추가·수정·교체·삭제되는지" 보여 주는 미리 보기 | [17](lessons/17-cloudformation-stacksets.md) |

## AWS 18. CodeBuild · CodePipeline · ECS 배포 — 소스 → 이미지 → 롤링 배포, 블루/그린 비교

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 파이프라인 | pipeline | 단계(Source → Build → Deploy)를 순서대로 실행하는 흐름 | [18](lessons/18-codepipeline.md) |
| 액션 | action | 단계 안의 작업 하나(S3에서 받기, CodeBuild 실행, ECS 배포 등) | [18](lessons/18-codepipeline.md) |
| 아티팩트 | artifact | 단계 사이에 넘기는 zip. 파이프라인 전용 S3 버킷에 저장 | [18](lessons/18-codepipeline.md) |
| buildspec | — | CodeBuild가 실행할 명령 목록(YAML) | [18](lessons/18-codepipeline.md) |
| 특권 모드 | privileged mode | CodeBuild 컨테이너 안에서 `docker build`를 하려면 켜야 하는 옵션 | [18](lessons/18-codepipeline.md) |
| imagedefinitions.json | — | "컨테이너 이름 → 새 이미지 URI" 목록. ECS 배포 액션이 읽음 | [18](lessons/18-codepipeline.md) |
| V2 파이프라인 | pipeline type V2 | 액션 실행 분 단위 과금, 트리거 필터·변수·실행 모드(QUEUED 등) 지원 | [18](lessons/18-codepipeline.md) |
| 블루/그린 | blue/green deployment | 새 버전 태스크 묶음을 따로 띄우고 트래픽을 한 번에(또는 단계적으로) 넘김 | [18](lessons/18-codepipeline.md) |

## AWS 19. 이벤트·메시징 — API Gateway → Lambda → SNS → SQS → Lambda, DLQ·재처리, EventBridge·Scheduler

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| SNS | — | 게시하면 구독자 모두에게 복사해 보내는 **방송**(fan-out) | [19](lessons/19-events-messaging.md) |
| 필터 정책 | subscription filter policy | 구독자가 "이런 속성의 메시지만 받겠다"고 거는 조건 | [19](lessons/19-events-messaging.md) |
| SQS | — | 꺼내 갈 때까지 보관하는 **우편함**. 소비자가 지우기 전까지 남음 | [19](lessons/19-events-messaging.md) |
| 가시성 제한 시간 | visibility timeout | 누가 꺼내 간 메시지를 다른 소비자에게 숨기는 시간. 그 안에 안 지우면 다시 보임 | [19](lessons/19-events-messaging.md) |
| DLQ | — | `maxReceiveCount`번 실패한 메시지를 옮겨 두는 큐 | [19](lessons/19-events-messaging.md) |
| redrive | — | DLQ의 메시지를 원래 큐로 되돌려 다시 처리 | [19](lessons/19-events-messaging.md) |
| 이벤트 소스 매핑 | event source mapping | Lambda가 SQS를 대신 폴링해 배치로 함수를 호출하는 연결 | [19](lessons/19-events-messaging.md) |
| EventBridge 규칙 | EventBridge rule | 이벤트 버스에 들어온 JSON을 패턴으로 골라 대상(SQS·Lambda 등)으로 보냄 | [19](lessons/19-events-messaging.md) |
| EventBridge Scheduler | — | cron·rate·한 번만 일정으로 대상 호출. 일정 수백만 개까지 | [19](lessons/19-events-messaging.md) |

## AWS 20. Bedrock · SageMaker — 관리형 LLM 호출과 내 모델 학습·서버리스 추론

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Bedrock | — | 여러 회사의 기반 모델을 API 하나로 부르는 서비스. 서버·GPU 관리 없음, 토큰 단위 과금 | [20](lessons/20-bedrock-sagemaker.md) |
| 추론 프로필 | inference profile | 모델 + 처리할 리전 묶음. `us.`·`global.` 접두사 프로필은 여러 리전에 요청을 나눠 처리(교차 리전 추론) | [20](lessons/20-bedrock-sagemaker.md) |
| Converse API | — | 모델 종류와 상관없이 같은 형식(messages·system·toolConfig)으로 부르는 API | [20](lessons/20-bedrock-sagemaker.md) |
| 모델 호출 로깅 | model invocation logging | 프롬프트·응답·토큰 수를 CloudWatch Logs·S3에 남기는 계정·리전 단위 설정 | [20](lessons/20-bedrock-sagemaker.md) |
| SageMaker 학습 잡 | SageMaker training job (AWS 한국어 문서: 훈련 작업) | 지정한 인스턴스를 잠깐 띄워 컨테이너로 학습하고 결과(model.tar.gz)를 S3에 저장한 뒤 종료 | [20](lessons/20-bedrock-sagemaker.md) |
| 스크립트 모드 | script mode | AWS가 만든 프레임워크 컨테이너(scikit-learn·PyTorch 등)에 내 `train.py`만 얹어 실행 | [20](lessons/20-bedrock-sagemaker.md) |
| 서버리스 추론 | serverless inference | 요청이 있을 때만 컨테이너를 띄우는 엔드포인트. CPU 전용, 메모리 1~6GB, 처리 시간만 과금 | [20](lessons/20-bedrock-sagemaker.md) |
| 실시간 엔드포인트 | real-time endpoint | 인스턴스를 계속 띄워 두는 엔드포인트. GPU 가능, 켜 둔 시간만큼 과금 | [20](lessons/20-bedrock-sagemaker.md) |

## AWS 21. CloudFront OAC + S3 + WAF — 비공개 버킷을 CDN으로만 공개하고 엣지에서 막기

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 배포 | distribution | CloudFront 설정 단위. `dxxxx.cloudfront.net` 주소를 받음 | [21](lessons/21-cloudfront-waf.md) |
| 오리진 | origin | CloudFront가 원본을 가지러 가는 곳(S3, ALB, 임의 HTTP 서버) | [21](lessons/21-cloudfront-waf.md) |
| OAC | — | CloudFront가 S3에 **서명된 요청**으로 접근하게 하는 설정. 예전 OAI의 후속 | [21](lessons/21-cloudfront-waf.md) |
| 캐시 정책 | cache policy | 무엇을 캐시 키로 쓰고(경로·쿼리·헤더) 얼마나 보관할지. 관리형 정책 사용 권장 | [21](lessons/21-cloudfront-waf.md) |
| 무효화 | invalidation | 엣지 캐시에서 특정 경로를 지워 원본을 다시 가져오게 함 | [21](lessons/21-cloudfront-waf.md) |
| Web ACL | — | WAF 규칙 묶음. CloudFront용은 **us-east-1**에 `CLOUDFRONT` 범위로 만듦 | [21](lessons/21-cloudfront-waf.md) |
| 관리 규칙 그룹 | managed rule group | AWS가 유지하는 규칙 묶음(일반 웹 공격, 알려진 악성 입력 등) | [21](lessons/21-cloudfront-waf.md) |
| 속도 기반 규칙 | rate-based rule | IP 등 기준으로 일정 시간 요청 수가 넘으면 차단 | [21](lessons/21-cloudfront-waf.md) |

## AWS 22. Control Tower 랜딩 존 — 조직·로그/감사 계정·Controls·Account Factory·RCP·Identity Center·위임 관리자

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 관리 계정 | management account | 조직을 만든 계정. 결제·조직 관리 전용. SCP·RCP가 **적용되지 않으니** 워크로드를 두지 않음 | [22](lessons/22-control-tower-landing-zone.md) |
| 랜딩 존 | landing zone | 계정 여러 개 + 공통 울타리 + 로그·보안 계정을 미리 깔아 둔 바닥 구성 | [22](lessons/22-control-tower-landing-zone.md) |
| 로그 아카이브 계정 | Log Archive account | 조직 CloudTrail·Config 기록이 모이는 S3 버킷을 가진 계정 | [22](lessons/22-control-tower-landing-zone.md) |
| 감사 계정 | Audit account | 보안 팀이 모든 계정을 읽기·조사하는 계정. 보안 서비스의 위임 관리자 | [22](lessons/22-control-tower-landing-zone.md) |
| 베이스라인 | baseline | Control Tower가 OU·계정에 깔아 주는 기본 구성(역할·Config·트레일 연결). OU에 켜면 "등록", 계정이 받으면 "등록(enroll)" | [22](lessons/22-control-tower-landing-zone.md) |
| Controls | — | 이름 붙은 울타리. 예방(SCP·RCP), 탐지(Config 규칙), 사전 예방(CloudFormation 훅) | [22](lessons/22-control-tower-landing-zone.md) |
| Account Factory | — | Control Tower 방식으로 계정을 만들고 OU에 넣고 베이스라인을 받게 하는 절차 | [22](lessons/22-control-tower-landing-zone.md) |
| RCP | — | 리소스 쪽 상한. "조직 밖 주체는 우리 리소스에 접근 불가"를 OU 단위로 | [22](lessons/22-control-tower-landing-zone.md) |
| 위임 관리자 | delegated administrator | 관리 계정 대신 특정 계정(감사 계정)이 조직 전체의 보안 서비스를 운영하게 지정 | [22](lessons/22-control-tower-landing-zone.md) |
