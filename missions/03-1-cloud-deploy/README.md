# 미션 3-1: 클라우드 기초와 서비스 배포

> **상태:** ☁️ 준비물 완료 · 클라우드 계정 필요
>
> [← 저장소 메인으로](../../README.md)

## 미션 개요

클라우드 서비스의 기초 개념을 이해하고, 만든 웹 서비스를 실제 클라우드에
배포해 공개 URL로 접속할 수 있게 만드는 미션입니다.

## 현재 상태

> ⚠️ **클라우드 계정 필요 (아직 배포 전)**
>
> 이 폴더는 계정을 만든 뒤 바로 진행할 수 있도록 준비한 문서입니다.
> 클라우드 계정 생성, 서비스 배포, 도메인 연결은 아직 하지 않았습니다.
> 완료한 것처럼 표시한 항목은 없습니다.

## 클라우드 비교 (정적 웹사이트 호스팅 기준)

| 항목 | AWS | Azure | GCP |
| --- | --- | --- | --- |
| 정적 호스팅 | S3 + CloudFront, Amplify Hosting | Static Web Apps, Blob Storage + CDN | Cloud Storage + Cloud CDN, Firebase Hosting |
| 무료 티어 | S3/CloudFront 일정량 12개월, Amplify 빌드 분 등 | Static Web Apps 무료 플랜(개인 프로젝트용) | Cloud Storage 일정량, Firebase Hosting 무료 할당량 |
| HTTPS | ACM 인증서 무료 발급, CloudFront/Amplify 연결 | Static Web Apps 기본 제공, 커스텀 도메인 인증서 자동 | Firebase Hosting 기본 제공, 로드밸런서 관리형 인증서 |
| 배포 방식 | Git 연동(Amplify) 또는 CLI/콘솔 업로드 | GitHub Actions 연동이 기본 | Firebase CLI, gcloud CLI |
| 특징 | 서비스 폭이 가장 넓고 자료가 많음. 설정 항목도 많음 | GitHub/Microsoft 생태계와 연동이 편함 | Firebase로 시작이 가장 간단. GCP 본체는 학습 곡선 있음 |

> 무료 티어 조건은 수시로 바뀌므로 계정 생성 시점에 공식 페이지에서 다시 확인합니다.

## 추천 선택

**1순위: AWS Amplify Hosting 또는 S3 + CloudFront**

- 이유: 클라우드 개념(IAM, 스토리지, CDN, 인증서)을 가장 표준적인 형태로
  경험할 수 있고, 한국어 자료와 트러블슈팅 사례가 가장 많습니다.
- 정적 사이트만 빠르게 올리는 것이 목적이면 Azure Static Web Apps나
  Firebase Hosting이 더 간단하므로, 팀/개인 상황에 따라 바꿀 수 있습니다.

## 계정 생성 후 진행 절차

- [ ] 클라우드 계정 생성 (본인 명의, 결제 수단 등록)
- [ ] 루트/관리자 계정에 MFA(2단계 인증) 설정
- [ ] 일상 작업용 IAM 사용자 생성, 최소 권한 정책 연결
- [ ] Budget Alert 설정 (월 $5 초과 시 이메일 알림)
- [ ] 배포할 정적 사이트 준비 (미션 1-1/1-2 결과물 재사용 가능)
- [ ] 호스팅 서비스 생성 후 사이트 배포
- [ ] HTTPS 적용 확인 (인증서 발급/연결)
- [ ] 공개 URL 접속, 새로고침, 모바일 화면 확인
- [ ] `docs/deployment.md`에 실제 배포 정보와 비용 기록
- [ ] 사용하지 않는 리소스 정리 (과금 방지)

## 문서

- `docs/deployment.md`: 아키텍처, 보안 체크리스트, 배포/모니터링/롤백, 비용 분석, 트러블슈팅 양식
- `docs/learning-notes.md`: IaaS/PaaS/SaaS, IAM, CDN 등 기초 개념 정리

## 확인 방법

실행할 코드는 없고, 클라우드 계정 생성 후 [docs/deployment.md](docs/deployment.md)의 체크리스트대로 배포하고 공개 URL 접속·HTTPS·비용 알림을 확인합니다.
