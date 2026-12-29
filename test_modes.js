// Simulates opening the app the way a user does: double-click index.html (file://),
// served over http, and with the data folder missing.
const fs = require('fs');
const path = require('path');
const { JSDOM } = require('jsdom');

const root = __dirname;
// the expected size comes from the shipped archive, so a rebuild that legitimately adds
// or removes questions never turns this file red on its own
const EXPECT = JSON.parse(fs.readFileSync(path.join(root, 'data/pyq.json'), 'utf8')).questions.length;
const EXPECT_BADGE = EXPECT.toLocaleString('en-IN') + ' real PYQs';
let pass = 0, fail = 0;
const check = (n, c, x) => { c ? (pass++, console.log('  PASS  ' + n + (x ? '  —  ' + x : ''))) : (fail++, console.log('  FAIL  ' + n + (x ? '  —  ' + x : ''))); };

function boot(opts) {
  return new Promise((resolve) => {
    const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
    const dom = new JSDOM(html, {
      runScripts: 'dangerously',
      resources: 'usable',                 // lets <script src="data/pyq.js"> load from disk
      url: opts.url,
      beforeParse(w) {
        if (opts.blockFetch) w.fetch = async () => { throw new Error('fetch blocked'); };
        else if (opts.fetchOk) w.fetch = async (u) => {
          if (opts.fetchStatus && opts.fetchStatus !== 200) return { ok: false, status: opts.fetchStatus };
          return { ok: true, status: 200, json: async () => JSON.parse(fs.readFileSync(path.join(root, 'data/pyq.json'), 'utf8')) };
        };
        w.scrollTo = () => {};
        w.HTMLElement.prototype.scrollIntoView = () => {};
      },
    });
    dom.window.addEventListener('error', () => {});
    setTimeout(() => resolve(dom), 1800);
  });
}

(async () => {
  const fileUrl = 'file://' + path.join(root, 'index.html');

  console.log('\n=== A. DOUBLE-CLICKED FILE (file://) — the reported case ===');
  console.log('    url:', fileUrl);
  let dom = await boot({ url: fileUrl });
  let d = dom.window.document, E = (x) => dom.window.eval(x);
  const nA = E('QB.length'), modeA = E('BANK_MODE'), badgeA = d.getElementById('bankBadge').textContent.trim();
  check('loads the full archive, not 78', nA === EXPECT, `${nA} questions via ${modeA}`);
  check('badge reports real bank', modeA === 'real' && badgeA.includes(EXPECT_BADGE), badgeA);
  check('tooltip names the load path', /data\/pyq\.js/.test(d.getElementById('bankBadge').title), d.getElementById('bankBadge').title);
  check('2025 shows 130 Qs', E('QB.filter(q=>q.year===2025).length') === 130);
  E('showView("yearwise")');
  check('yearwise renders real cards', d.getElementById('yearQuestions').children.length >= 60, `${d.getElementById('yearQuestions').children.length} cards`);
  check('subject list has 12 subjects', E('Object.keys(SUBJECTS).length') === 12);
  dom.window.close();

  console.log('\n=== B. SERVED OVER HTTP (fetch path) ===');
  dom = await boot({ url: 'http://localhost:8000/index.html', fetchOk: true });
  d = dom.window.document; E = (x) => dom.window.eval(x);
  check('loads archive through fetch', E('QB.length') === EXPECT && E('BANK_MODE') === 'real', `badge: ${d.getElementById('bankBadge').textContent.trim()}`);
  check('official-archive mode reported', d.getElementById('stTotalSub').textContent.includes('official archive'), d.getElementById('stTotalSub').textContent);
  dom.window.close();

  console.log('\n=== C. DATA FOLDER MISSING — must be loud, not silently wrong ===');
  fs.renameSync(path.join(root, 'data/pyq.js'), path.join(root, 'data/pyq.js.off'));
  dom = await boot({ url: fileUrl });
  d = dom.window.document; E = (x) => dom.window.eval(x);
  const badgeC = d.getElementById('bankBadge').textContent.trim();
  check('falls back to 78', E('QB.length') === 78 && E('BANK_MODE') === 'sample', `${E('QB.length')} Qs`);
  check('badge says SAMPLE BANK', /SAMPLE BANK/.test(badgeC), badgeC);
  check('hero explains the reason', /file:\/\/|pyq\.js|python serve\.py/.test(d.getElementById('heroLine').textContent), d.getElementById('heroLine').textContent.replace(/\s+/g, ' ').slice(0, 110) + '…');
  check('real-paper attempt is blocked', (() => { E('selectedYear=2025; startYearPaper()'); return d.getElementById('toast').textContent.includes('Sample bank only'); })(), d.getElementById('toast').textContent.slice(0, 60));
  dom.window.close();
  fs.renameSync(path.join(root, 'data/pyq.js.off'), path.join(root, 'data/pyq.js'));

  console.log('\n=== D. fetch fails but script works (server up, json unreadable) ===');
  dom = await boot({ url: 'http://localhost:8000/index.html', fetchOk: true, fetchStatus: 500 });
  E = (x) => dom.window.eval(x);
  check('recovers via embedded script', E('QB.length') === EXPECT, `${E('QB.length')} Qs, mode ${E('BANK_MODE')}`);
  dom.window.close();

  console.log(`\nRESULT: ${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
})();
