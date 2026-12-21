# 미션 3-1 변형 · 클라우드에 내 작업 공간 만들고 AI 붙여 보기

> **상태:** ☁️ 변형 준비물 완료 · 클라우드 계정 필요
>
> [← 저장소 메인으로](../../README.md)

> Codyssey 미션 슬롯 제목이 교체될 때를 대비한 변형 준비물입니다.
> 원래 3-1(클라우드 기초와 서비스 배포: AWS/Azure/GCP 활용)은
> `../03-1-cloud-deploy/`에 있습니다.

## 현재 상태 (정직하게)

- **클라우드 계정 필요**: 아직 클라우드 작업 공간을 실제로 만들지 않았습니다.
  계정 생성, 결제 수단 등록, 비용 알림 설정은 계정 소유자가 직접 해야 합니다.
- 이 폴더에는 선택지 비교, 단계별 가이드 템플릿, AI API 연동 예시 코드가
  준비되어 있어 계정을 만들면 바로 따라 할 수 있습니다.

## 1. 클라우드 작업 공간 선택지 비교

| 선택지 | 예시 | 장점 | 단점 | 적합한 경우 |
| --- | --- | --- | --- | --- |
| 클라우드 VM | AWS EC2, Azure VM, GCP Compute Engine | 리눅스 전체 제어, 서버 운영 학습에 좋음 | 보안 패치·방화벽을 직접 관리, 켜 둔 만큼 과금 | 서버/인프라를 배우고 싶을 때 |
| 컨테이너 | AWS ECS/Fargate, Cloud Run, Azure Container Apps | 배포 단위가 깔끔, 사용량 기반 과금 가능 | 컨테이너 개념 학습 필요, 상시 개발 환경으로는 불편 | 앱을 배포·운영할 때 |
| 클라우드 IDE | GitHub Codespaces, AWS Cloud9(신규 제한), Google Cloud Shell | 브라우저만으로 바로 코딩, 설정 최소화 | 무료 시간 한도, 오프라인 불가, 커스터마이징 제한 | 빠르게 개발 환경만 필요할 때 |
| 노트북형 | Google Colab, SageMaker Studio Lab | GPU 실습, AI/데이터 실습에 최적 | 세션 종료 시 환경 초기화, 파일 관리 불편 | AI 모델 실습 위주일 때 |

추천 순서: 처음이면 **클라우드 IDE**(Codespaces 등)로 시작해 비용·관리 부담을
줄이고, 서버 운영을 배우는 단계에서 VM으로 넘어가는 것이 안전합니다.
AI 실습이 목적이면 노트북형(Colab 등)이 가장 빠릅니다.

## 2. AI 도구 연동 방법

작업 공간에서 AI를 붙이는 방법은 크게 세 가지입니다.

1. **API 직접 호출**: OpenAI/Anthropic/Google 등 AI API 키를 발급받아
   코드에서 호출합니다. 이 폴더의 `example/ai_chat.py`가 최소 예시입니다.
2. **IDE 확장**: Copilot, CodeWhisperer(Amazon Q) 등 코딩 보조 확장을
   클라우드 IDE에 설치합니다. 계정 연동만으로 쓸 수 있습니다.
3. **관리형 AI 서비스**: AWS Bedrock, Azure OpenAI, Vertex AI 등
   클라우드 계정 안에서 모델을 호출합니다. 권한·비용 관리가 계정과 통합됩니다.

### API 키 보안 원칙

- API 키는 **환경변수**로만 전달합니다. 코드, README, 커밋에 넣지 않습니다.
- `.env` 파일을 쓴다면 `.gitignore`에 반드시 추가합니다.
- 키는 용도별로 분리하고, 유출이 의심되면 즉시 폐기·재발급합니다.
- 사용량 한도(월 예산, rate limit)를 콘솔에서 설정해 예상 밖 과금을 막습니다.
- 공용/공유 작업 공간에는 개인 키를 남기지 않습니다.

```bash
export AI_API_KEY="발급받은 키"        # 셸 환경변수로만 설정
python3 example/ai_chat.py "안녕, 자기소개 해줘"
```

키가 없으면 예시 코드는 안내 메시지를 출력하고 종료합니다(실제 호출 없음).

## 3. 진행 절차 체크리스트

계정을 만든 뒤 아래 순서로 진행하고, 각 단계 결과를 기록합니다.

- [ ] 클라우드 계정 생성 + MFA(2단계 인증) 활성화
- [ ] 비용 알림(Budget Alert) 설정 — 예: 월 $5 초과 시 이메일
- [ ] 작업 공간 생성 (VM/컨테이너/클라우드 IDE 중 선택, 선택 이유 기록)
- [ ] 기본 도구 설치 확인 (git, python3, 에디터)
- [ ] 저장소 클론해서 코드가 열리는지 확인
- [ ] AI 연동: API 키를 환경변수로 설정하고 `example/ai_chat.py` 실행
- [ ] AI 응답 캡처와 사용량(토큰/비용) 확인
- [ ] 작업 공간 중지/삭제 방법 확인 (과금 중단)
- [ ] 실습 후 불필요한 리소스 정리, 최종 비용 확인

단계별 상세 양식은 [docs/setup-guide.md](docs/setup-guide.md)를 참고하세요.

## 4. 파일 구조

```text
03-1-cloud-workspace-ai/
├── README.md
├── docs/
│   └── setup-guide.md      # 계정→작업 공간→AI 연동→비용→정리 가이드 템플릿
├── example/
│   └── ai_chat.py          # 환경변수 API 키로 AI API 호출하는 최소 예시
└── tests/
    └── test_ai_chat.py     # API 키 없음 처리 검증
```

## 5. 예시 실행

```bash
# 키가 없을 때: 안내 후 종료 코드 2
python3 example/ai_chat.py "안녕"

# 키가 있을 때: AI 응답 출력
AI_API_KEY="..." python3 example/ai_chat.py "파이썬으로 피보나치 함수 써줘"

# 테스트
python3 -m unittest discover -s tests -v
```

환경변수로 엔드포인트와 모델을 바꿀 수 있습니다.
`AI_API_BASE_URL`(기본 `https://api.openai.com/v1`),
`AI_MODEL`(기본 `gpt-4o-mini`).
