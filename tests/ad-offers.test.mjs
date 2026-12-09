// 0.17.2 자동 테스트: 보고 싶을 때만 보는 광고 제안
//  A) 생명을 잃을 때 "광고 보고 생명 지키기" (마지막 생명 제외, 한 판 2번까지)
//  B) 4스테이지부터 판 시작 전 "광고 보고 무지개 거품 받기" (판마다 1번)
// 실행: node tests/ad-offers.test.mjs
import { chromium, devices } from 'playwright';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';
import { koreanByDefault } from './locale.mjs';

const root = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const fileUrl = pathToFileURL(path.join(root, 'index.html')).href;
const shots = path.join(root, 'design', 'screens');
fs.mkdirSync(shots, { recursive: true });
let pass = 0, fail = 0;
function check(name, ok, info = '') {
  if (ok) { pass++; console.log('  ✅ ' + name); } else { fail++; console.log('  ❌ ' + name + ' ' + info); }
}
const browser = await chromium.launch(process.env.CHROMIUM ? { executablePath: process.env.CHROMIUM } : {});
koreanByDefault(browser);
const phone = { ...devices['iPhone 13'] };
delete phone.defaultBrowserType;

async function open(query) {
  const ctx = await browser.newContext(phone);
  const page = await ctx.newPage();
  const errs = [];
  page.on('pageerror', e => errs.push(e.message));
  page.on('console', m => m.type() === 'error' && !/getImageData/.test(m.text()) && errs.push(m.text()));
  await page.goto(fileUrl + query);
  await page.evaluate(() => JellyMonetize.init());
  await page.evaluate(() => { const j = window.__jp; j.reset(); j.P.seenIntro = true; for (let i = 1; i <= 30; i++) j.P.seenStory[i] = true; j.save(); });
  return { ctx, page, errs };
}
// 생명을 잃을 때까지 천장을 내린다 (제안 창이 뜨거나 생명이 줄면 멈춤)
const hitBottom = page => page.evaluate(() => {
  const j = window.__jp, start = j.P.lives; let n = 0;
  while (j.P.lives === start && !j.offer() && j.G.state !== 'done' && n++ < 40) { j.lowerCeiling(1); if (j.G.state === 'hit' && !j.G.paused) j.advance(); }
  return { offer: j.offer(), lives: j.P.lives, paused: j.G.paused, state: j.G.state };
});
const startStage = (page, n) => page.evaluate(n => { const j = window.__jp; j.P.lives = 3; j.save(); j.startStage(n); j.closeCard(); }, n);

console.log('A) 생명 지키기 — 광고 계정 없으면 창 없음');
{
  const { ctx, page, errs } = await open('?seed=7');
  await startStage(page, 1);
  const r = await hitBottom(page);
  check('광고가 없으면 묻지 않고 생명 -1', !r.offer && r.lives === 2, JSON.stringify(r));
  check('콘솔 에러 없음', errs.length === 0, errs.join(' | '));
  await ctx.close();
}

console.log('A) 생명 지키기 — 가짜 광고');
{
  const { ctx, page, errs } = await open('?monetize=mock&adms=200&seed=7');
  await startStage(page, 1);
  let r = await hitBottom(page);
  check('생명을 잃을 때 "생명 지키기" 창이 뜨고 게임이 멈춤', r.offer === 'keep' && r.paused && r.lives === 3, JSON.stringify(r));
  const t = await page.evaluate(() => ({ yes: document.getElementById('offerYes').textContent, no: document.getElementById('offerNo').textContent }));
  check('버튼: 광고 보고 생명 지키기 / 괜찮아요', t.yes.includes('광고 보고 생명 지키기') && t.no.includes('괜찮아요'), JSON.stringify(t));
  // 창이 대포(포신 끝) 위를 가리지 않는다
  const pos = await page.evaluate(() => { const j = window.__jp, c = document.querySelector('canvas').getBoundingClientRect(), k = document.getElementById('offerCard').getBoundingClientRect(); return { cardBottom: k.bottom, cut: c.top + (j.PIVOT.y - 68) * c.height / j.H }; });
  check('창이 대포 위 글자 금지 구역보다 위', pos.cardBottom <= pos.cut + 1, JSON.stringify(pos));
  await page.screenshot({ path: path.join(shots, 'ad-keep-life.png') });
  // 멈춘 동안은 시간이 흘러도 그대로
  const still = await page.evaluate(() => { const j = window.__jp; for (let i = 0; i < 120; i++) j.update(1 / 60); return { offer: j.offer(), lives: j.P.lives, state: j.G.state }; });
  check('창을 보는 동안 판이 그대로 멈춤', still.offer === 'keep' && still.lives === 3 && still.state === 'hit', JSON.stringify(still));
  // 광고 보기 → 생명 그대로, 판은 밀려 올라가 계속
  await page.click('#offerYes');
  await page.waitForFunction(() => document.getElementById('offerCard').hidden && !document.getElementById('mockAd'), null, { timeout: 4000 });
  r = await page.evaluate(() => { const j = window.__jp; j.advance(); return { lives: j.P.lives, state: j.G.state, keeps: j.G.keeps, safe: j.Board.lowestY(j.G.b) + j.R <= j.LOSE_Y, hearts: document.querySelectorAll('#lives span:not(.off)').length }; });
  check('광고를 보면 생명 3개 그대로 + 판이 밀려 올라가 계속', r.lives === 3 && r.hearts === 3 && r.state === 'aim' && r.safe && r.keeps === 1, JSON.stringify(r));
  // 두 번째: 괜찮아요 → 생명 -1
  r = await hitBottom(page);
  check('다음에 닿으면 다시 물어봄', r.offer === 'keep' && r.lives === 3, JSON.stringify(r));
  await page.click('#offerNo');
  r = await page.evaluate(() => { const j = window.__jp; j.advance(); return { lives: j.P.lives, state: j.G.state, keeps: j.G.keeps, ad: !!document.getElementById('mockAd') }; });
  check('"괜찮아요" → 광고 없이 생명 -1, 계속', r.lives === 2 && r.state === 'aim' && r.keeps === 1 && !r.ad, JSON.stringify(r));
  // 세 번째: 한 번 더 지키기 (한 판 2번까지)
  r = await hitBottom(page);
  check('생명 2개일 때도 물어봄', r.offer === 'keep' && r.lives === 2, JSON.stringify(r));
  await page.click('#offerYes');
  await page.waitForFunction(() => document.getElementById('offerCard').hidden && !document.getElementById('mockAd'), null, { timeout: 4000 });
  r = await page.evaluate(() => { const j = window.__jp; j.advance(); return { lives: j.P.lives, keeps: j.G.keeps }; });
  check('두 번째 지키기 성공 (생명 2개 그대로)', r.lives === 2 && r.keeps === 2, JSON.stringify(r));
  r = await hitBottom(page);
  check('한 판 2번을 다 쓰면 더 묻지 않고 생명 -1', !r.offer && r.lives === 1, JSON.stringify(r));
  // 마지막 생명은 묻지 않고 원래대로 결과 창(광고 보고 이어하기)
  await page.evaluate(() => { const j = window.__jp; j.advance(); j.G.keeps = 0; });
  r = await hitBottom(page);
  check('마지막 생명이면 이 창 대신 게임 오버', !r.offer && r.state === 'done', JSON.stringify(r));
  await page.waitForSelector('#result:not([hidden])', { timeout: 4000 });
  check('게임 오버 화면에 "광고 보고 이어하기" 그대로', await page.locator('#resultAd').isVisible());
  // 새 판이면 다시 2번
  await startStage(page, 1);
  r = await hitBottom(page);
  check('새 판에서는 다시 물어봄', r.offer === 'keep', JSON.stringify(r));
  await page.click('#offerNo');
  check('콘솔 에러 없음', errs.length === 0, errs.join(' | '));
  await ctx.close();
}

console.log('A) 광고를 못 불러오면');
{
  const { ctx, page, errs } = await open('?monetize=mock&adms=100&seed=7');
  await startStage(page, 1);
  await hitBottom(page);
  // 광고 실패(false)를 흉내
  await page.evaluate(() => { JellyMonetize.rewarded = async () => false; });
  await page.click('#offerYes');
  await page.waitForFunction(() => document.getElementById('offerYes').hidden, null, { timeout: 3000 });
  const w = await page.evaluate(() => ({ open: window.__jp.offer(), lives: window.__jp.P.lives, paused: window.__jp.G.paused }));
  check('광고 실패면 창은 남고 광고 버튼만 숨음 (생명 그대로, 멈춤)', w.open === 'keep' && w.lives === 3 && w.paused, JSON.stringify(w));
  await page.click('#offerNo');
  const r = await page.evaluate(() => { const j = window.__jp; j.advance(); return { lives: j.P.lives, state: j.G.state }; });
  check('그다음 "괜찮아요" → 생명 -1로 계속', r.lives === 2 && r.state === 'aim', JSON.stringify(r));
  check('콘솔 에러 없음', errs.length === 0, errs.join(' | '));
  await ctx.close();
}

console.log('광고를 보는 중 지도로 나가면');
{
  const { ctx, page, errs } = await open('?monetize=mock&adms=100&seed=7');
  await startStage(page, 1);
  await hitBottom(page);
  // 광고가 늦게 끝나는 사이 지도로 나갔다가 새 판을 시작
  await page.evaluate(() => { window.__late = null; JellyMonetize.rewarded = () => new Promise(res => { window.__late = res; }); });
  await page.click('#offerYes');
  const m = await page.evaluate(() => { document.getElementById('playMap').click(); return { card: !document.getElementById('offerCard').hidden }; });
  check('지도로 나가면 제안 창이 닫힘', !m.card, JSON.stringify(m));
  const r = await page.evaluate(async () => { const j = window.__jp; j.P.lives = 3; j.startStage(2); j.closeCard(); window.__late(true); await new Promise(r => setTimeout(r, 50)); return { lives: j.P.lives, paused: j.G.paused, state: j.G.state, keeps: j.G.keeps }; });
  check('늦게 끝난 광고는 새 판을 건드리지 않음', r.lives === 3 && !r.paused && r.state === 'aim' && r.keeps === 0, JSON.stringify(r));
  check('콘솔 에러 없음', errs.length === 0, errs.join(' | '));
  await ctx.close();
}

console.log('B) 무지개 거품 받기');
{
  const { ctx, page, errs } = await open('?monetize=mock&adms=200&seed=7');
  const asked = await page.evaluate(() => { const j = window.__jp, out = {}; for (const n of [1, 2, 3, 4, 5]) { j.startStage(n); if (!document.getElementById('hzCard').hidden) document.getElementById('hzOk').click(); out[n] = j.offer(); if (j.offer()) document.getElementById('offerNo').click(); } return out; });
  check('1~3스테이지는 묻지 않음', !asked[1] && !asked[2] && !asked[3], JSON.stringify(asked));
  check('4스테이지부터 판 시작 전에 물어봄 (새 거품 안내 다음)', asked[4] === 'boost' && asked[5] === 'boost', JSON.stringify(asked));
  await page.evaluate(() => { const j = window.__jp; j.startStage(6); if (!document.getElementById('hzCard').hidden) document.getElementById('hzOk').click(); });
  const t = await page.evaluate(() => ({ kind: window.__jp.offer(), paused: window.__jp.G.paused, yes: document.getElementById('offerYes').textContent, before: window.__jp.G.queue[0] }));
  check('버튼: 광고 보고 무지개 거품 받기, 게임은 멈춤', t.kind === 'boost' && t.paused && t.yes.includes('광고 보고 무지개 거품'), JSON.stringify(t));
  await page.screenshot({ path: path.join(shots, 'ad-rainbow-boost.png') });
  await page.click('#offerYes');
  await page.waitForFunction(() => document.getElementById('offerCard').hidden && !document.getElementById('mockAd'), null, { timeout: 4000 });
  const r = await page.evaluate(() => { const j = window.__jp; return { q: j.G.queue[0], paused: j.G.paused, state: j.G.state, again: j.offer() }; });
  check('광고를 보면 첫 거품이 무지개(w), 게임 시작', r.q === 'w' && !r.paused && r.state === 'aim' && !r.again, JSON.stringify(r));
  const n = await page.evaluate(() => { const j = window.__jp; j.think(1); return j.offer(); });
  check('같은 판에서는 다시 묻지 않음', !n);
  const no = await page.evaluate(() => { const j = window.__jp; j.startStage(6); const before = j.G.queue[0]; document.getElementById('offerNo').click(); return { before, after: j.G.queue[0], paused: j.G.paused }; });
  check('"그냥 시작" → 거품 그대로, 바로 시작', no.before === no.after && !no.paused, JSON.stringify(no));
  check('콘솔 에러 없음', errs.length === 0, errs.join(' | '));
  await ctx.close();
}

console.log('프리미엄(광고 없애기)이면 광고 없이');
{
  const { ctx, page, errs } = await open('?monetize=mock&adms=200&seed=7');
  await page.evaluate(() => JellyMonetize.buy('jellypop_supporter'));
  await startStage(page, 1);
  await hitBottom(page);
  const yes = await page.textContent('#offerYes');
  check('버튼에 "광고" 글자 없음 (▶ 생명 지키기)', yes.includes('생명 지키기') && !yes.includes('광고'), yes);
  await page.click('#offerYes');
  await page.waitForFunction(() => document.getElementById('offerCard').hidden, null, { timeout: 3000 });
  const r = await page.evaluate(() => ({ lives: window.__jp.P.lives, ad: !!document.getElementById('mockAd') }));
  check('광고 화면 없이 바로 생명 지킴', r.lives === 3 && !r.ad, JSON.stringify(r));
  check('콘솔 에러 없음', errs.length === 0, errs.join(' | '));
  await ctx.close();
}

console.log('영어·일본어 문구');
for (const [lang, want] of [['en', 'Watch ad to keep life'], ['ja', '広告を見てライフを守る']]) {
  const { ctx, page, errs } = await open(`?monetize=mock&adms=200&seed=7&lang=${lang}`);
  await startStage(page, 1);
  await hitBottom(page);
  const yes = await page.textContent('#offerYes');
  check(`${lang}: ${want}`, yes.includes(want), yes);
  check(`${lang}: 한글이 섞이지 않음`, !/[가-힣]/.test(await page.textContent('#offerCard')), await page.textContent('#offerCard'));
  check(`${lang}: 콘솔 에러 없음`, errs.length === 0, errs.join(' | '));
  await ctx.close();
}

await browser.close();
console.log(`\n결과: ${pass} 통과 / ${fail} 실패`);
process.exit(fail ? 1 : 0);
