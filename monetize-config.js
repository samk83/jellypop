// monetize-config.js — 광고·결제 설정 (여기 값만 바꾸면 된다. 코드는 monetize.js)
// 지금은 계정이 없어서 진짜 광고·결제는 꺼져 있다. Owner가 계정을 만든 뒤 빈 칸('')에 ID를 채우면 켜진다.
// 자세한 순서: docs/MONETIZATION.md 의 "Owner가 할 일"
//
// 시험해 보기: 주소 끝에 ?monetize=mock 을 붙이면 가짜 광고(2초)·가짜 결제로 버튼 흐름을 볼 수 있다. (돈·계정 필요 없음)
window.JellyMonetizeConfig = {
  enabled: true,              // false 면 광고·상점 버튼을 모두 숨긴다
  continuePerStage: 1,        // 실패했을 때 "광고 보고 이어하기" 가능 횟수 (스테이지 한 판마다)

  // ---- 웹(젤리독·PWA) ----
  // 'none' = 광고 없음 / 'h5' = Google H5 게임 광고(Ad Placement API, AdSense 승인 필요)
  web: {
    provider: 'none',
    h5: { client: '', test: true },   // client 예: 'ca-pub-1234567890123456'. 승인 전에는 test: true
  },

  // ---- 안드로이드·아이폰 앱(Capacitor) — AdMob ----
  // 비어 있으면 Google 공식 "테스트 광고"가 나온다 (돈 안 됨, 개발 확인용). 출시 전에 진짜 ID로 바꾸기
  admob: {
    testing: { android: true, ios: false },   // 플랫폼별. 아이폰 = 실광고(2026-11-23), 안드로이드 = AdMob ID 받기 전까지 시험 광고
    childDirected: false,      // 13세 미만 대상 앱으로 등록하면 true (Families 정책)
    android: { rewarded: '', banner: '' },
    ios: { rewarded: 'ca-app-pub-9373122711379804/2564297508', banner: '' },   // AdMob 앱 'JellyPop iOS' · 보상형 'continue'
    bannerOnMap: false,        // 지도 화면 아래 배너 광고 (기본 끔 — 게임 화면을 가리지 않게)
    // 아이폰 "앱 추적 허용" 창(ATT): 앱을 켜자마자 묻지 않고, 처음으로 한 판을 깬 뒤 딱 한 번 묻는다.
    // 거절해도 광고·게임은 그대로 된다(맞춤이 아닌 광고). AdMob 콘솔의 'IDFA 안내 메시지'는 만들지 말 것(켜자마자 창이 떠 버림)
    iosTrackingPrompt: 'afterFirstWin',   // 'afterFirstWin' | 'off'
  },

  // ---- Unity Ads (아이폰 보상형 광고) ----
  // 2026-12-05 Owner: AdMob 계정이 두 번 거절돼서 Unity Ads 로 바꿈. gameId 가 비어 있으면 예전처럼 AdMob(광고 없음 → 무료 이어하기)
  // Unity Cloud → Monetization(Unity Ads) → 프로젝트의 iOS Game ID, 광고 단위 'Rewarded_iOS'
  unity: {
    testing: { ios: false, android: true },   // true = Unity 테스트 광고
    ios: { gameId: '800491778', rewarded: 'BP_Rewarded_iOS' },
    android: { gameId: '', rewarded: 'Rewarded_Android' },
  },

  // ---- 토스 앱인토스(미니앱) ----
  toss: { rewardedAdGroupId: '' },   // 앱인토스 콘솔 → 광고 그룹 ID

  // ---- 인앱 구매 상품 ----
  // id 는 Google Play Console·App Store Connect·앱인토스 콘솔에 같은 이름으로 만들어야 한다
  products: [
    {
      id: 'jellypop_supporter',
      type: 'non-consumable',               // 한 번 사면 계속 (복원 가능)
      // "광고 없애기 프리미엄" (2026-11-22 Owner: 광고 없애는 프리미엄, 가격은 추천값). 예전 이름 '말랑이 후원 팩'과 같은 상품(id 그대로)
      grants: ['noads', 'freecontinue'],    // 광고 없음 + 광고 없이 이어하기
      price: { KRW: 3300, USD: 2.99 },      // 표시용 기본값. 실제 가격은 스토어에서 받아 온다 (App Store·Play 모두 ₩3,300 / $2.99 로 등록)
      title: { ko: '광고 없애기 프리미엄', en: 'Premium — No Ads' },
      desc: { ko: '광고 없이 바로 이어하기 + 배너 광고 없음 · 한 번 사면 계속', en: 'Continue instantly without ads + no banner ads · one-time purchase' },
    },
  ],
};
