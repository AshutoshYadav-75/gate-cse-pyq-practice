// test_standalone.js — prove standalone/index.html works ALONE, over both file:// and http://.
//
// The http:// case is the one that matters and the one that was originally missed: GitHub
// Pages serves the file over http, and a served page tries fetch('data/pyq.json') first.
// A failed fetch used to set data = null and throw the embedded archive away, so the
// single-file build fell back to the 78-question sample bank in production while passing
// every file:// test.  Both protocols are therefore asserted here.
//
// Run:  NODE_PATH=./node_modules node scripts/test_standalone.js
const fs = require('fs');
const http = require('http');
const os = require('os');
const path = require('path');
const { JSDOM } = require('jsdom');

const root = path.dirname(__dirname);
// standalone/index.html is a gitignored build output; the bundle ships deploy/index.html
// (byte-identical, produced by the same script), so accept either.
const candidates = [path.join(root, 'standalone', 'index.html'), path.join(root, 'deploy', 'index.html')];
const src = candidates.find((p) => fs.existsSync(p));
if (!src) { console.log('FAIL  run: python3 scripts/make_standalone.py'); process.exit(1); }
const bytes = fs.statSync(src).size;

let pass = 0, fail = 0;
const check = (n, ok, d) => { ok ? (pass++, console.log('  ok    ' + n + (d ? '  — ' + d : ''))) : (fail++, console.log('  FAIL  ' + n + (d ? '  — ' + d : ''))); };

// isolate: only index.html (+ .nojekyll) may exist beside it
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'standalone-'));
fs.copyFileSync(src, path.join(dir, 'index.html'));

const server = http.createServer((req, res) => {
  const fp = path.join(dir, decodeURIComponent(req.url.split('?')[0]).replace(/^\/+/, '') || 'index.html');
  if (!fp.startsWith(dir) || !fs.existsSync(fp) || fp === dir) { res.writeHead(404); return res.end('nope'); }
  res.writeHead(200, { 'Content-Type': fp.endsWith('.html') ? 'text/html; charset=utf-8' : 'application/octet-stream' });
  fs.createReadStream(fp).pipe(res);
});

function boot(url) {
  return new Promise((resolve) => {
    const dom = new JSDOM(fs.readFileSync(path.join(dir, 'index.html'), 'utf8'), {
      runScripts: 'dangerously', resources: 'usable', url,
      beforeParse(w) { w.scrollTo = () => {}; w.HTMLElement.prototype.scrollIntoView = () => {}; },
    });
    const errs = [];
    dom.window.addEventListener('error', (e) => errs.push(String(e.message)));
    setTimeout(() => resolve({ dom, errs }), 3800);
  });
}

const probe = (dom) => JSON.parse(dom.window.eval(`(() => {
  const unresolved = [];
  QB.forEach(q => {
    [q.q, q.exp].concat(q.options || []).forEach(f => {
      (String(f || '').match(/src="data[\\/]+img[\\/]+([^"]+)"/g) || []).forEach(x => unresolved.push(q.id));
    });
  });
  const q29 = QB.find(q => q.year === 2023 && q.qno === 29);
  const q2  = QB.find(q => q.year === 2023 && q.qno === 2);
  return JSON.stringify({
    n: QB.length, mode: BANK_MODE, badge: document.getElementById('bankBadge').textContent.trim(),
    title: document.getElementById('bankBadge').title,
    papers: PAPERS.length, years: new Set(QB.map(q => q.year)).size, mta: QB.filter(q => q.mta).length,
    unresolved: [...new Set(unresolved)].length,
    inlineFig: QB.filter(q => /data:image\\//.test(q.q)).length,
    q29key: q29 ? ansText(q29) : null, q29ok: q29 ? isCorrect(q29, [0, 2]) : null,
    q2label: q2 ? ansText(q2) : null, q2grades: q2 ? isCorrect(q2, 1) : null,
  });
})()`));

(async () => {
  console.log(`\n=== single-file build (${(bytes / 1e6).toFixed(2)} MB) ===`);
  console.log(`isolated dir contains: ${fs.readdirSync(dir).join(', ')}  (no data/ folder)\n`);
  check('no data folder beside it', !fs.existsSync(path.join(dir, 'data')));

  await new Promise((r) => server.listen(0, '127.0.0.1', r));
  const port = server.address().port;

  for (const [label, url] of [['HTTP (GitHub Pages, the case that broke)', `http://127.0.0.1:${port}/index.html`],
                              ['FILE (double-clicked)', 'file://' + path.join(dir, 'index.html')]]) {
    console.log(`\n-- ${label}`);
    const { dom, errs } = await boot(url);
    const j = probe(dom);
    check('  archive is the embedded bank', j.n === 2937, `${j.n} questions`);
    check('  real mode, not the 78-Q sample', j.mode === 'real', `badge: ${j.badge}`);
    check('  badge names the single file as its source', /this single file/.test(j.title), j.title.slice(0, 52));
    check('  no sample-bank warning is shown', !/SAMPLE/.test(j.badge));
    check('  figures inlined as data: URIs', j.inlineFig > 300, `${j.inlineFig} questions carry an inline image`);
    check('  only the 4 upstream-404 figures stay unresolved', j.unresolved === 1,
      `1 question (GATE 2007 Q26) has 4 refs that 404 at the source repo`);
    check('  2023 Q29 graded from the IIT key (A, C)', j.q29key === 'A, C' && j.q29ok === true, `${j.q29key} correct=${j.q29ok}`);
    check('  2023 Q2 shows "Marks to all"', j.q2label === 'Marks to all' && j.q2grades === true, `${j.q2label} correct=${j.q2grades}`);
    check('  50 papers / 40 years / 14 cancelled rows', j.papers === 50 && j.years === 40 && j.mta === 14,
      `${j.papers} papers, ${j.years} years, ${j.mta} MTA`);
    check('  no runtime errors', errs.length === 0, errs.slice(0, 2).join(' | ') || 'none');
    const rendered = dom.window.document.documentElement.outerHTML;
    check('  authorship markers intact', /Ashutosh Yadav/.test(rendered) && !!dom.window.document.getElementById('creditFooter'));
  }

  server.close();
  fs.rmSync(dir, { recursive: true, force: true });
  console.log(`\n${fail ? '✗' : '✓'} ${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
})();
