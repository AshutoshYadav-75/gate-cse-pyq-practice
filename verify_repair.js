// verify_repair.js — one-shot proof that the 2023 re-keying and the marks-to-all rows
// survive all the way from data/pyq.js into the app's grading functions.
// Run: NODE_PATH=./node_modules node verify_repair.js
const fs = require('fs');
const path = require('path');
const { JSDOM } = require('jsdom');

const root = __dirname;
const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
const jsRaw = fs.readFileSync(path.join(root, 'data', 'pyq.js'), 'utf8');
const jsBody = jsRaw.replace(/^\/\*[\s\S]*?\*\//, '').trim();
const assign = jsBody.indexOf('=');
const jsJson = JSON.parse(jsBody.slice(assign + 1).replace(/;\s*$/, ''));
console.log(`data/pyq.js  : ${jsJson.questions.length} questions, ` +
  `${jsJson.questions.filter((q) => q.mta).length} marks-to-all, build ${jsJson.meta.version}`);
console.log(`data/pyq.json: ${JSON.parse(fs.readFileSync(path.join(root, 'data', 'pyq.json'), 'utf8')).questions.length} questions`);

const dom = new JSDOM(html, {
  runScripts: 'dangerously', resources: 'usable',
  url: 'file://' + path.join(root, 'index.html'),
  beforeParse(w) { w.scrollTo = () => {}; w.HTMLElement.prototype.scrollIntoView = () => {}; },
});

setTimeout(() => {
  const E = (x) => dom.window.eval(x);
  console.log(`index.html   : loads ${E('QB.length')} questions in ${E('BANK_MODE')} mode\n`);

  const out = E(`(() => {
    const mta = QB.filter(q => q.mta);
    const withOpts = mta.find(q => q.options.length >= 2);
    const natType = mta.find(q => q.type === 'NAT');
    const q23 = n => QB.find(q => q.year === 2023 && q.qno === n) || {};
    const shape = q => 'Q' + q.qno + ' ' + q.type + ' ' + q.marks + 'M key=' + JSON.stringify(q.answer) +
      (q.mta ? ' MTA' : '') + (q.checked ? ' checked' : '') + (q.fig ? ' fig' : '');
    return JSON.stringify({
      mtaCount: mta.length,
      mtaYears: [...new Set(mta.map(q => q.year))].sort((a,b)=>a-b),
      optLabel: ansText(withOpts), natLabel: ansText(natType),
      badge: mtaBadge(withOpts).replace(/<[^>]*>/g, ''),
      gradeOpt: isCorrect(withOpts, 2), gradeNat: isCorrect(natType, '9'),
      gradeSkip: isCorrect(withOpts, undefined),
      noteHasRuling: /Marks to all/.test(srcNote(withOpts)),
      spot: [shape(q23(2)), shape(q23(11)), shape(q23(29)), shape(q23(30)), shape(q23(32)), shape(q23(56)), shape(q23(65))],
      q29text: String(q23(29).q || '').replace(/<[^>]*>/g, ' ').replace(/\\s+/g, ' ').slice(0, 62),
      q30opts: (q23(30).options || []).length,
      q2opts: (q23(2).options || []).length,
      natWithOpts: QB.filter(q => q.type === 'NAT' && (q.options || []).length).length,
      holes: (() => { const g = {}; QB.forEach(q => { const k = q.year + '|' + q.set; (g[k] = g[k] || []).push(+q.qno); });
        return Object.entries(g).filter(([k, v]) => {
          const s = [...v].sort((a, b) => a - b);
          if (s.length !== new Set(s).size) return true;                  // a duplicated number
          return s.some((n, i) => n !== i + 1);                           // not exactly 1..N
        }).map(([k, v]) => k + ':' + v.length); })(),
    });
  })()`);
  const r = JSON.parse(out);
  console.log('marks-to-all rows :', r.mtaCount, 'from', r.mtaYears.join(', '));
  console.log('  key shown       :', r.optLabel, '/', r.natLabel, '| badge:', r.badge);
  console.log('  grading         : answered→', r.gradeOpt, '/', r.gradeNat, '| blank→skipped:', !r.gradeSkip);
  console.log('  solution text   : mentions the ruling?', r.noteHasRuling);
  console.log('2023 spot checks  :', r.spot.join('  |  '));
  console.log('  Q29 text        :', r.q29text);
  console.log('  Q30 options     :', r.q30opts, '(NAT must be 0) | Q2 options:', r.q2opts);
  console.log('NAT rows carrying options:', r.natWithOpts);
  console.log('papers whose qnos are not 1..N:', r.holes.length ? r.holes.join(' ') : 'NONE');
  const ok = r.mtaCount >= 10 && r.optLabel === 'Marks to all' && r.natLabel === 'Marks to all' &&
    r.gradeOpt && r.gradeNat && !r.gradeSkip && r.q30opts === 0 && r.natWithOpts === 0 && r.holes.length === 0;
  console.log('\n' + (ok ? '✓ repair verified end-to-end' : '✗ something is off'));
  process.exit(ok ? 0 : 1);
}, 2200);
