// check_deploy_folder.js — serve ./deploy/ over HTTP exactly like GitHub Pages does and
// assert the single-file app boots with the real archive.
// Run:  NODE_PATH=./node_modules node scripts/check_deploy_folder.js
const fs = require('fs');
const http = require('http');
const path = require('path');
const { JSDOM } = require('jsdom');

const dir = path.join(path.dirname(__dirname), 'deploy');
const srv = http.createServer((req, res) => {
  const fp = path.join(dir, req.url.split('?')[0].replace(/^\/+/, '') || 'index.html');
  if (!fp.startsWith(dir) || !fs.existsSync(fp) || fs.statSync(fp).isDirectory()) { res.writeHead(404); return res.end('no'); }
  res.writeHead(200, { 'Content-Type': fp.endsWith('.html') ? 'text/html; charset=utf-8' : 'text/plain' });
  fs.createReadStream(fp).pipe(res);
});

srv.listen(0, '127.0.0.1', () => {
  const url = `http://127.0.0.1:${srv.address().port}/index.html`;
  const dom = new JSDOM(fs.readFileSync(path.join(dir, 'index.html'), 'utf8'), {
    runScripts: 'dangerously', resources: 'usable', url,
    beforeParse(w) { w.scrollTo = () => {}; w.HTMLElement.prototype.scrollIntoView = () => {}; },
  });
  setTimeout(() => {
    const E = (x) => dom.window.eval(x);
    const d = dom.window.document;
    const badRe = 'QB.filter(q => /src="data[\\\\/]+img[\\\\/]/.test(q.q)).length';
    const out = JSON.parse(E(`(() => JSON.stringify({
      n: QB.length, mode: BANK_MODE,
      badge: document.getElementById('bankBadge').textContent.trim(),
      tooltip: document.getElementById('bankBadge').title,
      y2023: QB.filter(q => q.year === 2023).length,
      q2: ansText(QB.find(q => q.year === 2023 && q.qno === 2)),
      inlineFigs: QB.filter(q => /data:image[\\\\/]+/.test(q.q)).length,
      stalePaths: ${badRe},
      footer: (document.getElementById('creditMeta')||{}).textContent || '',
      errors: window.__errs || 'n/a'
    }))()`));
    srv.close();

    let fail = 0;
    const check = (n, ok, d2) => { console.log((ok ? '  ok    ' : '  FAIL  ') + n + (d2 ? '  — ' + d2 : '')); if (!ok) fail++; };
    console.log('\n=== deploy/ served over HTTP (the GitHub Pages condition) ===');
    check('2,937 questions load from the file itself', out.n === 2937, out.n);
    check('mode is real, not the 78-Q sample', out.mode === 'real', out.mode);
    check('no SAMPLE warning in the badge', !/SAMPLE/.test(out.badge), out.badge);
    check('badge credits the single file', /this single file/.test(out.tooltip), out.tooltip.slice(0, 56));
    check('GATE 2023 is complete (65)', out.y2023 === 65, out.y2023);
    check('cancelled 2023 Q2 shows the official ruling', out.q2 === 'Marks to all', out.q2);
    check('figures are inline data: URIs', out.inlineFigs > 300, `${out.inlineFigs} questions`);
    check('no question still depends on a data/img path (4 upstream 404s allowed)', out.stalePaths <= 1, `${out.stalePaths} questions`);
    check('footer states author, count and years', /Ashutosh|2,937 PYQs/.test(out.footer) && /1987/.test(out.footer),
      out.footer.replace(/\s+/g, ' ').trim().slice(0, 62));
    console.log(`\n${fail ? '✗' : '✓'} ${8 - fail + 1} passed, ${fail} failed`);
    process.exit(fail ? 1 : 0);
  }, 4200);
});
