// Worst case: neither fetch() nor the embedded script can load (data folder absent).
// The app must still render, say so loudly, and never pretend to be the real archive.
const fs = require('fs'), path = require('path'), { JSDOM } = require('jsdom');
const html = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8');
const errors = [];
const dom = new JSDOM(html, {
  runScripts: 'dangerously', pretendToBeVisual: true, url: 'http://localhost:8000/',
  // deliberately NO `resources: 'usable'` -> <script src="data/pyq.js"> cannot load either
  beforeParse(w) {
    w.fetch = async () => { throw new Error('network down'); };
    w.scrollTo = () => {}; w.HTMLElement.prototype.scrollIntoView = () => {};
    w.addEventListener('error', e => errors.push(e.message));
  },
});
const w = dom.window, d = w.document, E = e => w.eval(e);
let pass = 0, fail = 0;
const check = (n, c, x) => { c ? (pass++, console.log('  PASS  ' + n + (x ? '  —  ' + x : ''))) : (fail++, console.log('  FAIL  ' + n + (x ? '  —  ' + x : ''))); };

setTimeout(() => {
  check('page still boots', E('typeof QB') === 'object' && E('QB.length') > 0, `${E('QB.length')} questions`);
  check('uses the 78-question sample bank', E('QB.length') === 78 && E('BANK_MODE') === 'sample', E('BANK_MODE'));
  check('badge warns instead of lying', /SAMPLE BANK/.test(d.getElementById('bankBadge').textContent), d.getElementById('bankBadge').textContent.trim());
  check('badge tooltip carries the reason', /file|HTTP|missing|network/i.test(d.getElementById('bankBadge').title), d.getElementById('bankBadge').title);
  check('hero line explains it', /sample bank/.test(d.getElementById('heroLine').textContent), d.getElementById('heroLine').textContent.replace(/\s+/g, ' ').slice(0, 90) + '…');
  check('subtitle flags sample mode', /sample bank/.test(d.getElementById('stTotalSub').textContent), d.getElementById('stTotalSub').textContent);
  check('no uncaught runtime errors', errors.length === 0, errors.join(' | ') || 'none');
  check('dashboard renders sample data', d.getElementById('stTotal').textContent === '78');
  check('real-paper attempt is blocked with a message',
    (() => { E('selectedYear=2025; startYearPaper()'); return d.getElementById('toast').textContent.includes('Sample bank only'); })(),
    d.getElementById('toast').textContent.slice(0, 55));
  console.log(`\nRESULT: ${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
}, 3600);   // allow the 2.5s script timeout to elapse first
