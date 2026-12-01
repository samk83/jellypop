// i18n.js — 언어 전환 (한국어 / English). 다른 스크립트보다 먼저 불러온다.
// 키 = 한국어 원문. T('스테이지 {n}', { n }) → 영어면 사전(lang-en.js) 값, 사전에 없으면 원문 그대로.
// 언어 고르기: 주소 ?lang=en|ko|ja → 브라우저(기기) 언어(ko면 한국어, ja면 일본어, 나머지 영어)
// 앱 0.17.1: 일본어 추가. 일본어 사전(lang-ja.js)에 없는 문구는 영어 사전 → 한국어 원문 순으로 보여 준다
// 0.17.1: 타이틀 언어 버튼을 없앴으므로 예전에 버튼으로 저장된 선택(localStorage 'jellypop2.lang')은 읽지 않고 지운다
// 정적 HTML 글자는 JellyI18n.apply(document.body)가 텍스트·aria-label·title을 사전으로 바꾼다.
// 다른 파일에서 문구 추가: JellyI18n.add({ '한국어': 'English' }) · 일본어는 JellyI18n.add({ '한국어': '日本語' }, 'ja')
window.JellyI18n = (() => {
  const KEY = 'jellypop2.lang', LANGS = ['ko', 'en', 'ja'];
  const dicts = { en: {}, ja: {} };
  const dict = dicts.en;
  try { localStorage.removeItem(KEY); } catch (e) { /* 저장소를 못 쓰는 환경 */ }
  function pick() {
    try {
      const q = new URLSearchParams(location.search).get('lang');
      if (LANGS.includes(q)) return q;
    } catch (e) { /* 주소를 못 읽는 환경 */ }
    const nav = (navigator.languages && navigator.languages[0]) || navigator.language || '';
    return /^ko\b/i.test(nav) ? 'ko' : /^ja\b/i.test(nav) ? 'ja' : 'en';
  }
  const lang = pick();
  document.documentElement.lang = lang;

  function fill(s, v) {
    return v ? s.replace(/\{(\w+)\}/g, (m, k) => (k in v ? v[k] : m)) : s;
  }
  const has = (d, s) => Object.prototype.hasOwnProperty.call(d, s);
  // 지금 언어의 사전 값. 일본어에 없으면 영어 (한국어가 일본어 화면에 남지 않게)
  function look(s) {
    if (lang === 'ko') return undefined;
    if (lang === 'ja' && has(dicts.ja, s)) return dicts.ja[s];
    return has(dicts.en, s) ? dicts.en[s] : undefined;
  }
  function t(s, v) {
    const d = look(s);
    return fill(d === undefined ? s : d, v);
  }
  function add(obj, l) { Object.assign(dicts[l === 'ja' ? 'ja' : 'en'], obj); }
  // 앞뒤 공백은 그대로 두고 가운데 글자만 사전으로 바꾼다
  function swap(s) {
    const m = /^(\s*)([\s\S]*?)(\s*)$/.exec(s);
    const d = m[2] ? look(m[2]) : undefined;
    return d === undefined ? s : m[1] + d + m[3];
  }
  function apply(root) {
    if (lang === 'ko' || !root) return;
    const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let n = walk.nextNode(); n; n = walk.nextNode()) {
      const p = n.parentNode && n.parentNode.nodeName;
      if (p === 'SCRIPT' || p === 'STYLE') continue;
      const v = swap(n.nodeValue);
      if (v !== n.nodeValue) n.nodeValue = v;
    }
    const els = root.querySelectorAll ? root.querySelectorAll('[aria-label],[title],[placeholder]') : [];
    els.forEach(el => ['aria-label', 'title', 'placeholder'].forEach(a => {
      if (el.hasAttribute(a)) { const v = swap(el.getAttribute(a)); if (v !== el.getAttribute(a)) el.setAttribute(a, v); }
    }));
  }
  return { lang, t, add, apply, dict, dicts };
})();
window.T = window.JellyI18n.t;
