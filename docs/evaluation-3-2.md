# 미션 3-2 평가 요청 설명 (제출용 초안)

## 미션 개요
미션 1-1 포트폴리오를 인터넷에 공개하고 접속·검색·공유 설정을 점검한 기록입니다. 폴더: `missions/03-2-launch-check/`, 공개 URL: https://hyper-tokki.github.io/codyssey/ (확인일 2026-12-21)

## 구현/점검 내용
- 플랫폼 선택: GitHub Pages(무료, 저장소 연결, HTTPS 자동, 푸시 자동 배포). Netlify/Vercel, 직접 서버와 비교해 선택 이유를 문서화
- HTTPS 확인: 공개 URL HTTP 200, http 접속 시 https로 301 리다이렉트, 혼합 콘텐츠 없음
- SEO/공유: meta description, Open Graph(title/description/type/url/image/locale), Twitter Card, 파비콘, sitemap.xml, robots.txt 추가
- 성능 실측(curl 3회): 전체 응답 0.28~0.80초, TTFB 0.23~0.73초, 자산 총량 약 50KB. Lighthouse는 실행 환경에 Chrome이 없어 돌리지 못했고 점수를 지어내지 않았습니다.
- 롤백 방법 문서화: 커밋 Revert 후 자동 재배포, 비상시 Pages 비활성화
- docs/launch-checklist.md에 실제로 확인한 것만 완료로 표시

## 실행/검증
공개 URL 접속과 자산 로딩, HTTPS 리다이렉트를 실제로 확인했습니다.

## 배운 점
공개는 배포로 끝나지 않고 HTTPS, 공유 메타, 성능 측정, 롤백 계획까지가 한 세트라는 것을 배웠습니다. og:image가 SVG라 일부 플랫폼 미리보기가 안 뜰 수 있어 PNG 교체를 권장 사항으로 남겼습니다.

## 남은 것
Google Analytics 연동, UptimeRobot 모니터링, Search Console 등록은 계정이 필요해 미연동 상태입니다. 연동 절차와 개인정보/쿠키 검토는 문서에 정리했습니다.
