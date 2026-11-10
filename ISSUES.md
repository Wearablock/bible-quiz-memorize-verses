# Bible Quiz — 정밀 점검 11-10 (1.0.2+3 · iOS 시뮬레이터 iPhone 16 Pro · 캡처 hub/h662/episodes/apps-04/material/audit-bible-1110/)

찾는 날과 고치는 날을 나눈다(hub/apps/APP-AUDIT.md). 고치기는 1.0.3 묶음.

| # | 칸 | 이슈 | 크기 | 상태 |
|---|---|---|---|---|
| 1 | ⑤ 데이터 | 🔴 **성경 번역본 저작권** — en = NIV 2011 문구(«submit to him») · ko = 개역개정으로 보임 · ja = 新改訳 계열 · es = Reina-Valera 1960 · de = Luther 1912(공유) · zh = 和合本(공유). 앱 어디에도 출처 · 저작권 고지가 없다. 광고 + Remove Ads $3.99 = 상업. 대부분 «N절까지 고지 조건으로 허락» 이지만 고지가 없으면 위반(추정) | 큼 | 🙋 결정 — ① 출처 고지 + 각 출판사 정책 확인 ② 공유 저작물로 교체(KJV/WEB · 개역한글 · 口語訳 · RV1909 · Luther 1912 · 和合本) |
| 2 | ① 화면 | 힌트 버튼 글자가 «Watching»(광고 준비됨 상태) — «Watch» 여야 함 · 15개 언어 arb 같은 키 | 작음 | 1.0.3 |
| 3 | ② 숫자 | 통계 «Category Progress» — 퀵 퀴즈 10문제(Love 문제 포함) 뒤에도 카테고리가 전부 0 answered · 전체(10 · 30%)는 맞음. 코드상 매핑(q_love_ → love)은 맞아 보여 원인 미확정(FutureBuilder 캐시? 기록 시점?) | 보통 | 고치는 날 재현 → 원인 |
| 4 | ④ 습관 | 추적 허용(ATT) 창이 첫 실행 스플래시 위에 바로 뜸 — 앱을 보기도 전에 묻는다(허용률이 낮아지는 자리 · 추정) | 작음 | 1.0.3 후보(첫 퀴즈 끝난 뒤로) |
| 5 | ③ 광고 | 퀴즈 끝 «Back to Home» 에서 전면 광고 · 힌트는 보상형 광고 — 중간 끊김 없음 🟢 · EasyBudget 처럼 «보상형 빼기» 는 🙋 판단(힌트 = 앱 기능이라 유지 쪽 추정) | — | 기록만 |
| 6 | ⑦ 코드 | iOS 최소 13.0 → **15.0**(✅ 11-10 · ITMS-90068) · Podfile.lock sqlite3 3.51.1 → 3.52.0(플러그인 0.5.42 와 충돌로 빌드 막힘 · 고침) · Info.plist ITSAppUsesNonExemptEncryption 없음 | 작음 | ✅ 13→15 · ⬜ 암호화 키 |
| 7 | ⑦ 코드 | 미커밋 7(✅ 0ee4812) — MainActivity 패키지 · INTERNET · DB 이름 + 옛 파일 옮기기 | — | ✅ |
| 8 | ⑥ 스토어 | 아직 안 봄 — 지원 URL(wearablock.github.io/bible-quiz-memorize-verses) · 스크린샷 세로 리뉴얼 · iOS 스토어 1.0 ↔ 손 1.0.2 | — | ⬜ 다음 칸 |

AdMob(11-10) — Android 7일 요청 10 · 노출 2 · eCPM $0.26 · 수익 $0.00 = 광고는 뜬다 · 사용자가 거의 없다.
