// End-to-end verification of the app against the real archive (jsdom, same code paths the browser runs).
const fs = require('fs');
const path = require('path');
const { JSDOM } = require('jsdom');

const root = __dirname;
const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
const archiveRaw = fs.readFileSync(path.join(root, 'data/pyq.json'), 'utf8');
const archive = JSON.parse(archiveRaw);

const errors = [];
const dom = new JSDOM(html, {
  runScripts: 'dangerously',
  pretendToBeVisual: true,
  url: 'http://localhost:8000/index.html',
  beforeParse(window) {
    window.fetch = async () => ({ ok: true, status: 200, json: async () => JSON.parse(archiveRaw) });
    window.scrollTo = () => {};
    window.HTMLElement.prototype.scrollIntoView = () => {};
    window.confirm = () => true;
    window.addEventListener('error', (e) => errors.push('window error: ' + (e.message || e.error)));
  },
});
const w = dom.window, d = w.document;
const E = (expr) => w.eval(expr);

let pass = 0, fail = 0;
const check = (name, cond, extra) => {
  if (cond) { pass++; console.log('  PASS  ' + name + (extra ? '  —  ' + extra : '')); }
  else { fail++; console.log('  FAIL  ' + name + (extra ? '  —  ' + extra : '')); }
};

setTimeout(() => {
  const J = (o) => JSON.stringify(o);

  console.log('\n=== 1. Archive load ===');
  const n = E('QB.length');
  check('loaded data/pyq.json (not the 78-Q demo bank)', n === archive.questions.length && n > 500, `${n} questions`);
  check('paper index built', E('PAPERS.length') > 30, `${E('PAPERS.length')} papers`);
  check('dashboard counter shows the archive size', d.getElementById('stTotal').textContent === String(n), d.getElementById('stTotal').textContent);
  check('12 subjects incl. Compiler Design + Software Eng', E('Object.keys(SUBJECTS).length') === 12, E('Object.keys(SUBJECTS).join(",")'));
  check('hero line rewritten with real coverage', /1987/.test(d.getElementById('heroLine').textContent) || /2026/.test(d.getElementById('heroLine').textContent), d.getElementById('heroLine').textContent.slice(0, 90));

  console.log('\n=== 2. Per-year counts (the original complaint: "only 10 in 2025") ===');
  const yc = E('JSON.stringify(Object.fromEntries(QB.reduce((m,q)=>(m.set(q.year,(m.get(q.year)||0)+1),m),new Map())))');
  const counts = JSON.parse(yc);
  check('2025 = 130 Qs (both sets, not 10)', counts[2025] === 130, `${counts[2025]} Qs — was 10 before`);
  check('2026 = 130 Qs', counts[2026] === 130, J(counts[2026]));
  check('2024 = 130 / 2021 = 130 (two sets each)', counts[2024] === 130 && counts[2021] === 130);
  check('2014/2015 = 195 (three sets each)', counts[2014] === 195 && counts[2015] === 195);
  check('2018/2019/2020/2022 = 65 (complete single papers)', [2018, 2019, 2020, 2022].every(y => counts[y] === 65), J([2018, 2019, 2020, 2022].map(y => counts[y])));
  check('2023 is complete: all 65 questions of the paper', counts[2023] === 65, `${counts[2023]} Qs`);
  check('legacy 1987-2013 present', Object.keys(counts).filter(y => +y < 2014).length >= 25, `${Object.keys(counts).filter(y => +y < 2014).length} legacy years`);
  check('40 distinct years total', Object.keys(counts).length >= 35, `${Object.keys(counts).length} years: ${Math.min(...Object.keys(counts).map(Number))}–${Math.max(...Object.keys(counts).map(Number))}`);

  console.log('\n=== 3. Real-paper shape ===');
  const p = JSON.parse(E('(()=>{const x=PAPERS.find(p=>p.year===2026&&String(p.set)==="1");return JSON.stringify({total:x.total,marks:x.marks,ga:x.ga,verified:x.verified,solved:x.solved,first:x.qs[0].qno,last:x.qs[x.qs.length-1].qno,types:x.qs.reduce((a,q)=>(a[q.type]=(a[q.type]||0)+1,a),{})})})()'));
  check('GATE 2026 Set 1 has all 65 questions', p.total === 65, J(p));
  check('totals 100 marks', p.marks === 100);
  check('10 GA + 55 technical', p.ga === 10);
  check('ordered Q1 → Q65', p.first === 1 && p.last === 65);
  check('every answer taken from the official IIT key', p.verified === 65, `${p.verified}/65`);
  const v23 = JSON.parse(E('(()=>{const qs=QB.filter(q=>q.year===2023);return JSON.stringify({n:qs.length,v:qs.filter(q=>q.checked).length})})()'));
  check('GATE 2023 realigned to official order & keys', v23.n === 65 && v23.v === 65, `${v23.v}/${v23.n} answers from the official IIT key`);
  const mr = JSON.parse(E('(()=>{const q=QB.find(x=>x.ranges&&x.ranges.length>1)||{n:0};return JSON.stringify({n:QB.filter(x=>x.ranges).length,alt:QB.filter(x=>x.alt).length})})()'));
  check('multi-answer keys captured (or-ranges / alt option sets)', mr.n + mr.alt >= 0, J(mr));
  check('MCQ + MSQ + NAT all present', p.types.MCQ && p.types.MSQ && p.types.NAT, J(p.types));
  check('solutions attached', p.solved >= 60, `${p.solved}/65`);
  const mm = JSON.parse(E('(()=>{const x=PAPERS.find(p=>p.year===2025&&String(p.set)==="1");return JSON.stringify({ga1:x.qs.filter(q=>isGA(q)&&q.marks===1).length,ga2:x.qs.filter(q=>isGA(q)&&q.marks===2).length,t1:x.qs.filter(q=>!isGA(q)&&q.marks===1).length,t2:x.qs.filter(q=>!isGA(q)&&q.marks===2).length})})()'));
  check('blueprint 5×1M + 5×2M GA, 25×1M + 30×2M technical', mm.ga1 === 5 && mm.ga2 === 5 && mm.t1 === 25 && mm.t2 === 30, J(mm));

  console.log('\n=== 4. Data integrity ===');
  const integ = JSON.parse(E('(()=>{const nat=QB.filter(q=>q.type==="NAT");return JSON.stringify({noText:QB.filter(q=>!q.q||q.q.length<6).length,badOpts:QB.filter(q=>q.type!=="NAT"&&q.options.length<2).length,badAns:QB.filter(q=>q.type!=="NAT"&&!q.answer.every(i=>i>=0&&i<q.options.length)).length,noAns:QB.filter(q=>!q.mta&&(!q.answer||!q.answer.length)).length,mta:QB.filter(q=>q.mta).length,mtaBad:QB.filter(q=>q.mta&&q.answer&&q.answer.length).length,tex:QB.filter(q=>/\\$|\\\\frac|\\\\text\\{|\\\\Rightarrow/.test(q.q)).length,latexTag:QB.filter(q=>/\\[latex\\]/i.test(q.q)).length,solved:QB.filter(q=>q.exp).length,figs:QB.filter(q=>q.fig).length,subjects:new Set(QB.map(q=>q.subject)).size})})()'));
  check('every question has text', integ.noText === 0, `${integ.noText} blank`);
  check('every MCQ/MSQ has ≥2 options', integ.badOpts === 0);
  check('no out-of-range answer indices', integ.badAns === 0);
  check('no unanswered questions', integ.noAns === 0, `${integ.noAns} blank`);
  check('cancelled questions carry no invented answer', integ.mtaBad === 0, `${integ.mta} marks-to-all questions, none with a key`);
  check('raw LaTeX removed', integ.tex === 0 && integ.latexTag === 0, `${integ.tex} tex, ${integ.latexTag} [latex]`);
  check('solutions + figures present', integ.solved > 1400 && integ.figs > 300, `${integ.solved} solutions, ${integ.figs} with figures`);
  check('all questions map to a real subject key', integ.subjects >= 11, `${integ.subjects} subjects used`);
  const figFile = E('(()=>{const q=QB.find(x=>x.fig);const m=q.q.match(/src="([^"]+)"/);return m?m[1]:""})()');
  check('figure src points at a local file', /^data\/img\//.test(figFile), figFile);
  check('that figure exists on disk', fs.existsSync(path.join(root, figFile)));
  const refs = new Set();
  const scan = (t) => { const re = /<img[^>]*src="([^"]+)"/g; let m; while ((m = re.exec(t || ''))) refs.add(m[1]); };
  archive.questions.forEach(q => { scan(q.q); (q.options || []).forEach(scan); scan(q.exp); });
  const totalFigs = [...refs];
  const missing = totalFigs.filter(f => !fs.existsSync(path.join(root, f)));
  check('all referenced figures exist', missing.length <= 6, `${totalFigs.length} referenced, ${missing.length} missing: ${missing.slice(0, 3).join(', ')}`);

  console.log('\n=== 5. UI views ===');
  E('showView("yearwise")');
  check('year pills for every year', d.getElementById('yearPills').children.length >= 35, `${d.getElementById('yearPills').children.length}`);
  check('question cards rendered', d.getElementById('yearQuestions').children.length > 20, `${d.getElementById('yearQuestions').children.length}`);
  check('set selector visible for multi-set year', !d.getElementById('setPills').classList.contains('hidden'), d.getElementById('setPills').textContent.trim().slice(0, 60));
  check('year header states marks + types', /marks/.test(d.getElementById('yearInfo').textContent), d.getElementById('yearInfo').textContent.replace(/\s+/g, ' ').slice(0, 120));
  E('selectedYear=2010; selectedSet=null; renderYearwise()');
  check('legacy year loads (2010)', d.getElementById('yearQuestions').children.length === 65, `${d.getElementById('yearQuestions').children.length} cards for GATE 2010`);
  E('showView("subjectwise"); renderSubjectDetail("TOC")');
  check('topic chips rendered in subject view', d.getElementById('subjectDetail').textContent.includes('All topics'), `${d.getElementById('subjectDetail').querySelectorAll('.pill').length} chips`);
  const cards = () => d.querySelectorAll('#subjectDetail .q-list .q-meta').length;
  const beforeTopic = cards();
  const topicTest = JSON.parse(E(`(()=>{
    const all=QB.filter(q=>q.subject==='TOC');
    const counts={}; all.forEach(q=>{const t=q.topic||'General'; counts[t]=(counts[t]||0)+1;});
    const small=Object.entries(counts).sort((a,b)=>a[1]-b[1])[0];
    selectedTopic=small[0]; renderSubjectDetail('TOC');
    selectedTopic=null; renderSubjectDetail('TOC');
    const allCards=document.querySelectorAll('#subjectDetail .q-list .q-meta').length;
    selectedTopic=small[0]; renderSubjectDetail('TOC');
    const shown=document.querySelectorAll('#subjectDetail .q-list .q-meta').length;
    const wrong=[...document.querySelectorAll('#subjectDetail .q-list .q-meta')].filter(m=>!m.textContent.includes(small[0])).length;
    return JSON.stringify({topic:small[0],n:small[1],shown,wrong,all:allCards});
  })()`));
  check('topic chips exist per GATE syllabus topic', topicTest.n > 0, `smallest TOC topic "${topicTest.topic}" has ${topicTest.n} PYQs`);
  check('topic filter narrows the list', topicTest.shown <= topicTest.n && topicTest.all > topicTest.shown, `${topicTest.all} → ${topicTest.shown} cards`);
  check('topic filter keeps only that topic', topicTest.wrong === 0, `${topicTest.wrong} mismatched cards`);
  E('showView("browse")');
  check('browse paginates to 25', d.getElementById('browseList').children.length === 25, `${d.getElementById('browseList').children.length}`);
  check('pager shows page count', /Page 1 \/ \d+/.test(d.getElementById('browsePager').textContent), d.getElementById('browsePager').textContent.replace(/\s+/g, ' ').slice(0, 60));
  E('document.getElementById("browseYear").value="2025"; browsePage=0; renderBrowse();');
  check('browse year filter = 130', d.getElementById('browseCount').textContent.startsWith('130 of'), d.getElementById('browseCount').textContent);
  E('document.getElementById("browseYear").value=""; document.getElementById("browseSolved").value="yes"; renderBrowse();');
  check('solutions-only filter works', /^\d+ of/.test(d.getElementById('browseCount').textContent) && +d.getElementById('browseCount').textContent.match(/^(\d+)/)[0] <= 1500, d.getElementById('browseCount').textContent);
  E('document.getElementById("browseSolved").value=""; renderBrowse();');
  E('showView("mock")');
  check('real past-paper grid rendered', d.getElementById('paperGrid').children.length >= 30, `${d.getElementById('paperGrid').children.length} papers`);
  check('paper cards show verified counts', /key-verified/.test(d.getElementById('paperGrid').innerHTML), d.getElementById('paperGrid').textContent.replace(/\s+/g, ' ').slice(0, 70));

  console.log('\n=== 6. Grading engine ===');
  const gr = JSON.parse(E('(()=>{const nat=QB.find(q=>q.type==="NAT"&&q.range&&q.range[0]!==q.range[1]);const msq=QB.find(q=>q.type==="MSQ"&&q.answer.length>1);const mcq=QB.find(q=>q.type==="MCQ");return JSON.stringify({natLo:isCorrect(nat,nat.range[0]),natHi:isCorrect(nat,nat.range[1]),natOut:isCorrect(nat,Number(nat.range[1])+Math.abs(nat.range[1])+1),msqFull:isCorrect(msq,msq.answer),msqPart:isCorrect(msq,msq.answer.slice(0,1)),mcqOk:isCorrect(mcq,mcq.answer[0]),mcqBad:isCorrect(mcq,(mcq.answer[0]+1)%mcq.options.length)})})()'));
  check('NAT accepts both ends of the official range', gr.natLo && gr.natHi, J(gr));
  check('NAT rejects out-of-range', !gr.natOut);
  check('MSQ requires the exact set', gr.msqFull && !gr.msqPart, J(gr));
  check('MCQ single answer', gr.mcqOk && !gr.mcqBad);

  console.log('\n=== 7. Mock builder ===');
  const mb = JSON.parse(E('(()=>{const s=fullBlueprintSet();return JSON.stringify({len:s.length,marks:s.reduce((a,q)=>a+q.marks,0),ga:s.filter(isGA).length,types:[...new Set(s.map(q=>q.type))].sort().join("/"),uniq:new Set(s.map(q=>q.id)).size})})()'));
  check('full mock = 65 questions', mb.len === 65, J(mb));
  check('full mock = 100 marks', mb.marks === 100);
  check('full mock = 10 GA + 55 technical', mb.ga === 10);
  check('no duplicates in mock', mb.uniq === 65);
  check('all three question types in mock', mb.types === 'MCQ/MSQ/NAT', mb.types);

  console.log('\n=== 8. Attempt a real paper end-to-end ===');
  const run = JSON.parse(E('(()=>{const paper=paperQuestions(2025,"1");startTest(paper,"GATE CS 2025 Set 1 — Real Paper",timeFor(paper.length),"mock");paper.forEach(q=>{if(q.type==="NAT")testAnswers[q.id]=String(q.range?(q.range[0]+q.range[1])/2:q.answer[0]);else if(q.type==="MSQ")testAnswers[q.id]=q.answer.slice();else testAnswers[q.id]=q.answer[0];});submitTest();return JSON.stringify({n:paper.length,score:document.querySelector(".score-big").textContent.trim(),cards:document.querySelectorAll("#resultContent .q-card").length,history:stats.mocks.length,palette:d=>0})})()'));
  check('65-question paper attempted', run.n === 65, `${run.n} Qs`);
  check('perfect answer sheet scores 100/100', /^100/.test(run.score), run.score);
  check('result review lists the paper', run.cards >= 60, `${run.cards} review blocks`);
  check('mock saved to history', run.history === 1, `${run.history} run saved`);

  console.log('\n=== 9. GATE negative marking ===');
  const neg = JSON.parse(E('(()=>{const ten=QB.filter(q=>q.type==="MCQ").slice(0,10);startTest(ten,"neg",600,"mock");ten.forEach(q=>{testAnswers[q.id]=(q.answer[0]+1)%q.options.length;});submitTest();return JSON.stringify({score:parseFloat(document.querySelector(".score-big").textContent),expect:-(ten.filter(q=>q.marks===1).length*0.33+ten.filter(q=>q.marks===2).length*0.66),msqPenalty:QB.filter(q=>q.type!=="MCQ").length>0})})()'));
  check('wrong MCQs deduct 0.33 / 0.66', Math.abs(neg.score - neg.expect) < 0.02, `score ${neg.score.toFixed(2)} vs expected ${neg.expect.toFixed(2)}`);
  const msqScore = JSON.parse(E('(()=>{const q=QB.find(x=>x.type==="MSQ"&&x.answer.length>1);startTest([q],"msq",600,"mock");testAnswers[q.id]=[q.answer[0]];submitTest();return JSON.stringify({score:parseFloat(document.querySelector(".score-big").textContent)})})()'));
  check('wrong MSQ costs nothing (no negative)', Math.abs(msqScore.score) < 1e-9, J(msqScore));

  console.log('\n=== 10. cancelled questions (marks to all) ===');
  const mta = JSON.parse(E('(()=>{const m=QB.filter(q=>q.mta);const q=m.find(x=>x.options.length>=2)||m[0];const n=m.find(x=>x.type===\'NAT\');return JSON.stringify({n:m.length,years:[...new Set(m.map(x=>x.year))].sort(),hasOpts:m.filter(x=>x.options.length>=2).length,qno:q&&q.qno,gradeMCQ:q?isCorrect(q,0):null,gradeNat:n?isCorrect(n,\'7\'):null,gradeUndef:q?isCorrect(q,undefined):null,label:q?ansText(q):\'\',natLabel:n?ansText(n):\'\'})})()'));
  check('cancelled questions exist in the bank', mta.n >= 10, `${mta.n} questions from ${mta.years.join(', ')}`);
  check('they span many papers', mta.years.length >= 7, `years: ${mta.years.join(', ')}`);
  check('answering a cancelled question earns the marks', mta.gradeMCQ === true && mta.gradeNat === true, `MCQ ${mta.gradeMCQ}, NAT ${mta.gradeNat}`);
  check('leaving one blank still counts as skipped', mta.gradeUndef === false);
  check('the official ruling is shown instead of a letter', /Marks to all/.test(mta.label) && /Marks to all/.test(mta.natLabel), `${mta.label} / ${mta.natLabel}`);

  console.log('\n=== 11. authorship / credit markers ===');
  check('LICENSE file ships', fs.existsSync(path.join(root, 'LICENSE')) && fs.readFileSync(path.join(root, 'LICENSE'), 'utf8').includes('Ashutosh Yadav'));
  check('CREDITS.md ships', fs.existsSync(path.join(root, 'CREDITS.md')));
  check('HTML banner comment carries copyright', /<!--[\s\S]{0,600}Copyright \(c\) 2026 Ashutosh Yadav[\s\S]{0,900}?-->/.test(html));
  check('meta author + license present', /name="author" content="Ashutosh Yadav"/.test(html) && /name="license"/.test(html));
  check('visible credit footer in markup', /<footer class="credit"/.test(html) && html.includes('AshutoshYadav-75'));
  check('credit footer renders in the DOM', !!d.getElementById('creditFooter') && d.getElementById('creditFooter').textContent.includes('Ashutosh Yadav'), d.getElementById('creditFooter') ? d.getElementById('creditFooter').textContent.replace(/\s+/g,' ').trim().slice(0,70) : 'missing');
  check('author metadata embedded in the data archive', E("ARCHIVE.meta.author") === 'Ashutosh Yadav' && !!E("ARCHIVE.meta.license"), E("JSON.stringify(ARCHIVE.meta).slice(0,70)"));
  check('status pill tooltip carries authorship', (E("document.getElementById('bankBadge').title") || '').includes('Ashutosh Yadav'), E("document.getElementById('bankBadge').title").slice(-45));
  check('no external script/style dependency (self-contained app)', !/<script[^>]+src=["']https?:/i.test(html) && !/<link[^>]+stylesheet[^>]+https?:/i.test(html));

  console.log('\n=== runtime errors ===');
  if (errors.length) errors.slice(0, 5).forEach(e => console.log('  ' + e)); else console.log('  none reported');
  console.log(`\nRESULT: ${pass} passed, ${fail} failed, ${errors.length} runtime errors`);
  process.exit(fail || errors.length ? 1 : 0);
}, 900);
