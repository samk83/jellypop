# STATUS — jellypop

단일 진실 원본(모든 스레드 현황). 스레드는 시작·단위 완료·종료 시 자기 행을 갱신한다.
상태값: TODO / IN PROGRESS / BLOCKED / REVIEW / DONE

> 작업 흐름: `main`에서 기능 브랜치 → `npm test` 통과 → push → `gh pr create` → 검토 → Merge → main 동기화. GitHub Actions 사용 안 함. 자세히: [docs/GITHUB-POLICY.md](docs/GITHUB-POLICY.md)

| 스레드명 | 상태 | 진행 | 마지막 갱신 | 다음 할 일 | Owner 액션 필요 |
|---|---|---|---|---|---|
| ios-preflight | REVIEW | 제출 전 자동 점검을 Codemagic 빌드에 추가, 소스 점검 오류 0. 실제 빌드로는 아직 확인 전 | 2026-12-22 | 다음 빌드에서 두 점검 단계 확인 | — |
| ad-offers-0.17.2 | REVIEW | 앱 0.17.2: 생명 잃을 때 "광고 보고 생명 지키기"(한 판 2번) + 4스테이지부터 판 시작 전 "광고 보고 무지개 거품 받기"(판마다 1번), 모두 선택. 테스트 ad-offers 38 포함 전부 통과 | 2026-12-09 | Codemagic 빌드 → App Store 심사 제출(자동 출시) | 출시 뒤 휴대폰에서 광고 빈도 확인, Unity 지급 프로필 입력 |
| appstore-promo-images | DONE | App Store 소개 이미지 28장: 한국어·영어 × iPhone 6.9" 1320×2868 7장 · iPad 13" 2064×2752 7장. 실제 게임 화면 + 홍보 문구 + 게임 캐릭터 그림. `npm run promo`로 다시 만듦(결과는 Git 제외, 프로젝트 폴더 jellypop-launch/appstore-images/) | 2026-11-22 | App Store Connect에 올리기 | 이미지 확인, iPad 지원 여부(아이폰 전용 권장), 플레이 화면 위 예시 배너 정리 여부 |
| setup-harness | DONE | 하네스 0.5.0 설치, 훅·승인 목록 설정 | 2026-10-20 | — | 없음 |
| kickoff | TODO | 기획서 대기 | 2026-10-20 | 기획서 검토 → 문서(CLAUDE.md, docs/*) 작성 | 기획서 붙여 넣기 |
| jellypop-game | REVIEW | 시안 겸 플레이 버전 완성, 자동 테스트 52/52 통과, 리뷰어 지적 3건 수정, 플레이 링크 공개 | 2026-10-20 | 실기기 피드백 반영 / 배포 | 휴대폰으로 플레이해 보기, 배포 여부 결정 |
| jellypop-storyboard | DONE | 스토리보드 v0.2 확정 (Owner "계속진행해", 코드 그림·월드 1 먼저) | 2026-10-20 | — | 없음 |
| jellypop-bubble | REVIEW | v0.2 버블 슈터 월드 1(6스테이지) 완성, 자동 테스트 76/76 + 이전 버전 52/52 통과, 리뷰어 지적 5건 수정, 모험 지도를 한 화면 2D 애니메이션 마을로 개편(3D 시험 장면은 보관), 렌더링 시안 5장(타이틀·지도·게임·클리어·보스) 공개 | 2026-10-20 | 시안·실기기 피드백 반영 → 월드 2 | 렌더링 시안 확인, 휴대폰으로 플레이해 보기(난이도 느낌 포함), 배포 여부 결정 |
| jellypop-2.5d-mockups | REVIEW | Owner가 컨셉 A(투명 구미 젤리) 선택 → 5개 화면 전부 구미 스타일로 완성(`design/mockups-2.5d/png/gummy-*.png`, `SCENES=./gummy.cjs node shot.mjs all 3`). 컨셉 비교 8장·2.5D 초안 5장은 보관 | 2026-10-21 | 게임(index.html) 그림을 구미 스타일로 교체 (별도 스레드 권장) | 시안 최종 확인, 게임 적용 지시 |
| jellypop-gummy-apply | REVIEW | 구미 젤리 시안을 게임 전 화면(타이틀·프롤로그·지도·플레이·클리어·보스·스티커 북)에 적용 완료(`gummy.js` + `index.html`), 자동 테스트 76/76 + 52/52 통과, 플레이 링크 공개 | 2026-10-21 | Owner 실기기 확인 → 피드백 반영 | 휴대폰으로 플레이해 보기(그림·속도 느낌), 배포 여부 결정 |
| stages-30 | REVIEW | 0.4.0 구현 완료: 30스테이지·방해 9종·특수 거품 8종·보스 4종, 테스트 통과, 리뷰 지적 반영, 0.4.1 Owner 피드백(안개·시럽 거품·조준선 점점 짧게), 0.5.0(큰 대포·대포 돌리기 조작·배경 음악·젤리 추임새), 0.6.1(스테이지 1 난이도 올림) 반영 | 2026-10-26 | Owner 피드백 반영 | 휴대폰으로 월드 2~5 플레이 → 난이도·방해 체감 피드백 (봇 기준 월드 5 72%로 목표 40%보다 쉬움) / 배포 여부(L3) |
| forest-3d-visual | REVIEW | 0.10.5: 지도·이야기 소품 전부 3D(탑·울타리·종유석·파이프·벨트·공장·쿠키 추가), 3D 그림 파일 나눔(첫 화면 9.6→6.9초, 느린 4G), 테스트 통과 | 2026-10-27 | Owner 실기기 확인 | 휴대폰으로 첫 로딩·지도·컷신 확인 |
| rescue-story | REVIEW | 0.7.0 완료: 구출된 친구가 통통 튕기고 데굴데굴 굴러 말랑이 옆으로 + 스테이지 첫 클리어 스토리 컷신 30개(노놈 생일 초대장 이야기, docs/STORY.md). 테스트 story 28·bubble 81·stages30 73·game 52 통과, 리뷰어 지적 6건 반영 | 2026-10-26 | Owner 실기기 피드백 반영 | 휴대폰에서 굴러오는 연출·컷신 길이·대사 확인 |
| play-screen-mockup-v2 | REVIEW | 0.8.0 게임 적용 완료: 발사 수 제한 없앰 → 시간 천장 타임어택(흔들림·한 칸 하강), 위쪽 배너(banner.js)·시간 게이지, 말랑이 통통한 두 팔. 테스트 통과, 리뷰어 7건 반영 | 2026-10-26 | Owner 실기기 피드백 반영 | 휴대폰에서 천장 속도·흔들림 확인, 배너 내용 결정 |
| retro-bgm | REVIEW | 0.9.0 레트로 칩튠 배경음악 + 0.10.6 휴대폰 소리 안 나는 문제 고침(터치 때마다 소리 다시 깨우기·무음 스위치 우회·🔇 소리 켜기 안내) | 2026-10-27 | Owner 휴대폰 확인 | 휴대폰에서 링크 새로 열고 화면 한 번 누른 뒤 소리 나는지 확인 |
| bomb-random-bubble | REVIEW | 0.10.3 폭탄 거품(닿으면 둘레 색 무관 펑·연쇄, 전용 폭발음)·랜덤 거품(좋은 4종 60%/나쁜 3종 40%), 보스 18·24·30 랜덤알, 선물 상자 폭탄 40%, 줄 선 폭탄·무지개 표시. 테스트 stages30 97·bubble 85·game 52·story 28·jelly3d 44 통과 | 2026-10-27 | Owner 실기기 피드백 반영 | 휴대폰에서 4·14·18·23스테이지 해 보기(폭탄 범위·폭발음·꽝 비율) |
| github-policy | DONE | GitHub 운영 정책 적용: Actions 워크플로 없음 확인, docs/GITHUB-POLICY.md 추가, claude/jellypop-game → main PR로 합침, 테스트 85/101/52/52/28 통과 | 2026-10-27 | 이후 모든 작업은 기능 브랜치 → PR → Merge | 없음 |
| english-version | DONE | 0.11.0 영어판 + 언어 전환 완료. **JellyDock 운영 배포 완료** (2026-10-27, jellydock PR #20 `935ecd6`): https://jellydock.com/jellypop/ (Beta, 처음 올린 버전 0.11.0 → 2026-10-28 0.14.0으로 갱신, 아래 jellydock-0.14.0) | 2026-10-27 | 0.12.0 이후 게임을 젤리독에 반영할 때 jellydock `docs/DEPLOY.md` 순서대로 public/jellypop/ 교체(PR) | 휴대폰에서 jellydock.com/jellypop/ 영어·한국어 확인 |
| jellydock-0.14.0 | DONE | 젤리독 게임을 0.14.0(main `6ef03ac`)으로 교체해 운영 배포 (2026-10-28, jellydock PR #25 `7ebdeba`, Cloudflare 운영 배포 16:20 UTC 성공). 사이트 검사·화면 테스트 110 통과, 웹 광고·상점 버튼은 숨김 그대로 | 2026-10-28 | 다음 게임 버전을 올릴 때 jellydock `docs/DEPLOY.md` 순서대로 public/jellypop/ 교체(PR, Merge=운영 배포) | 휴대폰에서 https://jellydock.com/jellypop/ 새 버전 확인(예전 화면이면 새로고침) |
| jellydock-0.15.2 | DONE | 젤리독 게임을 0.15.2(main `377ccda`)로 그대로 교체해 운영 배포 (2026-10-30, jellydock PR #27 `a72f54a`, Cloudflare 운영 배포 05:20 UTC, jellydock.com/jellypop/sw.js VERSION jellypop-v0.15.2 확인). 비주얼·속도·해상도 변경 없음, 사이트 검사(단위 82)·화면 테스트 111 통과 | 2026-10-30 | 다음 게임 버전도 jellydock `docs/DEPLOY.md` 순서대로 | 휴대폰에서 https://jellydock.com/jellypop/ 확인(예전 화면이면 새로고침) |
| monetize-launch | BLOCKED | (사유: 스토어·광고 계정은 Owner만 만들 수 있음, L3) 0.12.0 수익화(광고 보고 이어하기·후원 팩)·PWA·안드로이드/아이폰(Capacitor)·토스 미니앱 프로젝트·스토어 자료 완료, 테스트 monetize 57·app 21 통과, 리뷰어 지적 7건+α 반영 | 2026-10-27 | Owner 계정 ID 받으면 설정 교체 → 실기기 확인 | 계정 만들기(L3·유료): Google Play $25 → AdMob → 앱인토스(결제는 사업자등록) → Apple $99/년+Mac 결정, 개인정보처리방침 연락 이메일 |
| intro-bubbles | REVIEW | 0.12.1 시작 설명 말풍선화: 프롤로그(위 반투명 해설 띠+캐릭터 말풍선+작은 다음 버튼, 그림 눌러 넘김)·첫 판 안내(말랑이 옆 작은 말풍선, 6초 자동 숨김)·새 거품 카드(화면 아래 말풍선). 테스트 intro 32 포함 전부 통과 | 2026-10-27 | Owner 휴대폰 확인 | 플레이 링크에서 처음부터(이야기 보기) 확인, 젤리독 반영 여부(L3) |
| result-score-gameover | REVIEW | 0.13.0 클리어 점수표(줄마다 점수 올라감·별 하나씩·최고 기록)·패널티 때 꼬마 놈놈 등장(천장 꾹/안개 뿅/뒤죽박죽 + 효과음)·게임 오버를 실패한 판 위 GAME OVER 글자+놈놈으로. 테스트 result 21 포함 9종 통과 | 2026-10-28 | Owner 휴대폰 확인 | 휴대폰에서 클리어·실패 화면, 놈놈 빈도 확인 |
| world-music | REVIEW | 0.13.1 월드별 칩튠 5곡+보스 곡, 지도·다음 판·다시 하기에도 음악 이어짐(곡 바뀔 때만 크로스페이드), 휴대폰 소리 장치 멈춤 감지→터치로 복구. 테스트 8종 통과 | 2026-10-28 | Owner 휴대폰 확인 | 플레이 링크에서 월드 1→2 넘어가며 음악 바뀌는지, 앱을 나갔다 와서 소리 나는지 확인 |
| difficulty-obstacles | REVIEW | 0.14.0 조준선 월드별 단계(끝까지→400→300→210→140px)·스테이지 1·2 천장 느긋하게·지형 장애물 3종(나뭇가지·솜사탕 거미줄·풍차 날개, 11개 스테이지). 테스트 8종 통과 | 2026-10-28 | Owner 휴대폰 체감 피드백 반영 | 플레이 링크에서 9·13·19스테이지 해 보기(장애물 재미·난이도) |
| boss-bonus-lives | DONE | 0.15.0 부두목전(놈놈 부하)·대포 위 안내 창 치움·보너스 젤리→보너스 스테이지(생명 +1)·생명 3개·젤리 표정·게임 오버 선 낮춤·구미 젤리 모양. 테스트 10종 전부 통과(새 lives-bonus 25), 내부 리뷰 7건 반영 | 2026-10-29 | Owner 휴대폰 체감 피드백 반영, 젤리독 반영 완료(0.15.2) | 플레이 링크에서 3·6스테이지 해 보기 |
| gameover-contact | DONE | 0.15.1 닿아야 실패(말랑이·대포·기다리는 젤리·바닥), 예전 선은 강한 경고, 닿은 자리 표시, 작은 게임 오버 창(위쪽) | 2026-10-30 | Owner 휴대폰 확인, 젤리독 반영 완료(0.15.2) | 플레이 링크에서 일부러 져 보기 |
| classic-bubbles | REVIEW | 0.15.2 판 거품을 예전 구슬 모양으로 되돌림(Owner 선택), 나머지 0.15.1 그대로 | 2026-10-30 | Owner 휴대폰 확인, 젤리독 반영 완료(0.15.2) | 플레이 링크 확인 |
| firefly-label-off-cannon | BLOCKED | (사유: 젤리독 운영 배포는 Owner 승인, L3) 0.15.3 반딧불 남은 발 수 글자를 대포 위 → 옆 빈자리로. PR #15 Merge, 플레이 링크 버전 28, 테스트 12종 통과. 젤리독 PR samk83/jellydock#29 준비(verify 통과) | 2026-10-31 | 승인 시 jellydock #29 Merge → 운영 확인 | 젤리독 배포 승인 |
| ending-credits | REVIEW | 0.16.0 엔딩 크레딧: 30판 클리어 시 엔딩 컷신 뒤 크레딧(주인공·친구 33명·보스·만든 사람·끝), 다시 깨면 크레딧만. 테스트 story 36 통과 | 2026-11-10 | Owner 휴대폰 확인, 크레딧 이름 문구 확인 | 플레이 링크에서 30판 깨고 크레딧 보기, "만든 사람" 이름 원하는 대로 알려 주기 |
| android-play-launch | BLOCKED | (사유: Play Console 등록·공개·AdMob 계정은 Owner 몫, L3) 안드로이드 출시용 서명 AAB·시험 APK 클라우드 빌드 성공, 수익모델 확정, 출시 가이드 docs/LAUNCH-ANDROID.md. 실제 폰 실행은 미확인 | 2026-11-17 | Owner 폰 시험 결과·AdMob ID 받으면 진짜 광고 AAB(versionCode 2) | 시험 APK 설치, 서명 키 백업, Play Console 앱 만들기·비공개 테스트 시작, AdMob ID 전달, 지원 이메일 |
| ios-appstore-launch | BLOCKED | (사유: Apple 개발자 가입 $99·App Store 제출·AdMob 계정은 Owner 몫, L3) 앱 0.17.0: 아이폰 ATT(첫 판 클리어 뒤)·SKAdNetwork·개인정보 매니페스트·광고 없애기 프리미엄 ₩3,300·Codemagic 클라우드 Mac 빌드 설정·출시 가이드 docs/LAUNCH-IOS.md. 테스트 통과. IPA 빌드·실기기 미확인 | 2026-11-22 | AdMob iOS ID 받으면 진짜 광고로 교체 → Codemagic 빌드 → TestFlight | Apple Developer 가입, App Store Connect 앱·결제 상품 만들기, AdMob iOS ID 전달, Codemagic 연결, 지원 이메일 |
