/*
 * test_keys.js — cross-check data/pyq.json against data/official_keys.json
 *
 * The eight official GATE CS answer keys published by the organising IITs (2022-2026,
 * both sets where GATE ran two shift papers) are re-produced here as plain JSON by
 * data/export_keys.py.  Nothing in this file is rebuilt or trusted from the builder's
 * own report: it re-reads the shipped archive and compares it, question by question,
 * with the examiner's table.
 *
 *   1. the paper is complete      - all 65 question numbers present, no duplicates
 *   2. the paper adds up          - 100 marks, and the GA / 1-mark / 2-mark / type mix
 *                                   matches GATE's published blueprint
 *   3. every stored answer agrees - with the published key
 *
 * Run: node test_keys.js        (exit 0 = every check passed)
 *
 * Why this exists: in December 2026 this check found that GATE 2023 CS was shipped with
 * 53 questions numbered one place early and 45 answers taken from the wrong question -
 * a fault inherited from a PDF text-extraction artefact that no count-based test could
 * ever see.  Answers that are merely "present" are not the same as answers that are right.
 *
 * © 2026 Ashutosh Yadav — github.com/AshutoshYadav-75  (see LICENSE)
 */
const fs = require('fs');
const path = require('path');

const root = __dirname;
const archive = JSON.parse(fs.readFileSync(path.join(root, 'data', 'pyq.json'), 'utf8'));
const keys = JSON.parse(fs.readFileSync(path.join(root, 'data', 'official_keys.json'), 'utf8'));
const QB = archive.questions;

let pass = 0, fail = 0;
const check = (name, ok, detail) => {
  if (ok) { pass++; console.log(`  \u2713 ${name}${detail ? '  — ' + detail : ''}`); }
  else { fail++; console.log(`  \u2717 ${name}${detail ? '  — ' + detail : ''}`); }
};
const plain = (t) => String(t || '').replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim();

// ---------------------------------------------------------------- key parsing
// Same grammar the IITs use in these PDFs, kept deliberately independent of the
// builder's copy so a wrong edit in one place is caught by the other.
function parseKey(raw) {
  raw = String(raw || '').trim();
  if (!raw || /^MTA$/i.test(raw)) return { kind: 'mta' };
  const parts = raw.split(/\s+or\s+/i).map((p) => p.trim()).filter(Boolean);
  const kinds = parts.map((p) => {
    const letters = p.match(/\b[A-D]\b/g);
    const nums = p.match(/-?\d+(?:\.\d+)?/g);
    if (letters && !/\d\s*to\s*\d/.test(p)) return { kind: 'letters', v: letters.map((c) => c.charCodeAt(0) - 65) };
    if (nums && nums.length >= 2) return { kind: 'numeric', v: [parseFloat(nums[0]), parseFloat(nums[nums.length - 1])] };
    if (nums && nums.length === 1) return { kind: 'numeric', v: [parseFloat(nums[0]), parseFloat(nums[0])] };
    return { kind: 'unknown', v: p };
  });
  if (kinds.length > 1) {
    if (kinds[0].kind === 'letters') return { kind: 'altsets', sets: kinds.map((k) => k.v) };
    if (kinds[0].kind === 'numeric') return { kind: 'numalts', ranges: kinds.map((k) => k.v) };
  }
  return kinds[0];
}

// ------------------------------------------------------------------- matching
function rowsFor(yearStr, setCode) {
  // single-set papers store set: null; two-shift papers store '1' / '2'
  const wantSet = setCode === 'CS'
    ? (q) => q.set === null || q.set === undefined || q.set === '' || String(q.set).toUpperCase() === 'CS'
    : (q) => String(q.set) === setCode.replace(/^CS-?/, '');
  return QB.filter((q) => String(q.year) === yearStr && wantSet(q));
}

function agree(q, k) {
  const { kind, v, sets, ranges } = parseKey(k.key);
  const ans = q.answer || [];
  if (kind === 'mta') return !!q.mta && ans.length === 0;
  if (kind === 'letters') return JSON.stringify([...ans].sort((a, b) => a - b)) === JSON.stringify([...v].sort((a, b) => a - b));
  if (kind === 'altsets') return sets.some((s) => JSON.stringify([...ans].sort((a, b) => a - b)) === JSON.stringify([...s].sort((a, b) => a - b)));
  const got = Number(ans[0]);
  if (!isFinite(got)) return false;
  const inR = ([lo, hi]) => {
    const pad = Math.max(0.005, Math.abs(hi) * 1e-6);
    return got >= Number(lo) - pad && got <= Number(hi) + pad;
  };
  if (kind === 'numeric') return inR(v);
  if (kind === 'numalts') return ranges.some(inR);
  return false;
}

// the official GATE CS blueprint for the two-shift era: GA Q1-10 (5x1M + 5x2M),
// technical Q11-65 (25x1M + 30x2M)
function blueprint(qs) {
  const ga = qs.filter((q) => q.section === 'GA');
  const tech = qs.filter((q) => q.section !== 'GA');
  return {
    ga1: ga.filter((q) => +q.marks === 1).length,
    ga2: ga.filter((q) => +q.marks === 2).length,
    t1: tech.filter((q) => +q.marks === 1).length,
    t2: tech.filter((q) => +q.marks === 2).length,
  };
}

console.log('\n=== official answer keys cross-check ===');
console.log(`archive: ${QB.length} questions, build ${archive.meta.version || '?'}  |  keys: ${Object.keys(keys.papers).length} papers\n`);

const problems = [];
for (const [paper, tab] of Object.entries(keys.papers)) {
  const [year, setCode] = paper.split('|');
  const rows = rowsFor(year, setCode);
  const byQno = new Map(rows.map((q) => [Number(q.qno), q]));
  const nums = [...byQno.keys()];
  const missing = [], wrongType = [], wrongMarks = [], wrongAns = [], noText = [];
  let total = 0;

  for (let n = 1; n <= 65; n++) {
    const k = tab[String(n)];
    if (!k) { missing.push(n); continue; }                 // key itself would be broken
    const q = byQno.get(n);
    if (!q) { missing.push(n); continue; }
    total += +q.marks;
    if (q.type !== k.type) wrongType.push(`${n}:${q.type}!=${k.type}`);
    if (+q.marks !== +k.marks) wrongMarks.push(`${n}:${q.marks}!=${k.marks}`);
    if (!plain(q.q)) noText.push(n);
    if (!agree(q, k)) wrongAns.push(`${n}:key"${k.key}"!=${JSON.stringify(q.answer)}`);
  }
  const dupes = nums.length !== rows.length ? rows.length - new Set(nums).size : 0;
  const bp = blueprint(rows);

  const ok = !missing.length && !wrongType.length && !wrongMarks.length && !wrongAns.length &&
    !noText.length && !dupes && total === 100 &&
    bp.ga1 === 5 && bp.ga2 === 5 && bp.t1 === 25 && bp.t2 === 30;
  const detail = [
    `${rows.length}/65 present`, `${total} marks`,
    missing.length ? `MISSING ${missing.join(',')}` : 'no holes',
    wrongType.length ? `TYPE ${wrongType.join(',')}` : '',
    wrongMarks.length ? `MARKS ${wrongMarks.join(',')}` : '',
    wrongAns.length ? `ANSWER ${wrongAns.slice(0, 6).join(' ')}${wrongAns.length > 6 ? ` (+${wrongAns.length - 6})` : ''}` : '',
    noText.length ? `NO TEXT ${noText.join(',')}` : '',
    dupes ? `${dupes} duplicate qnos` : '',
    `GA ${bp.ga1}x1+${bp.ga2}x2, tech ${bp.t1}x1+${bp.t2}x2`,
  ].filter(Boolean).join(' | ');
  check(`GATE ${year} ${setCode}`, ok, detail);
  if (!ok) problems.push(`${year} ${setCode}`);
}

// ---------------------------------------------------------------- other checks
const checked = QB.filter((q) => q.checked === 'official_iit_key');
check('every key-backed row is flagged as such', checked.length >= 520, `${checked.length} rows marked official_iit_key`);

const mta = QB.filter((q) => q.mta);
check('marks-to-all rows exist and hold no invented key',
  mta.length >= 10 && mta.every((q) => (q.answer || []).length === 0),
  `${mta.length} questions from ${[...new Set(mta.map((q) => q.year))].sort().join(', ')}`);

const audit = (archive.meta.key_audit || {});
check('the builder published its own key audit', Object.keys(audit).length >= 8, `${Object.keys(audit).length} papers audited at build time`);
check('the published audit reports no mismatches',
  Object.values(audit).every((a) => !a.missing.length && !a.type_ok_err && a.type_ok === 65 && a.marks_ok === 65 && a.answer_ok === 65 && !a.missing.length),
  Object.entries(audit).map(([p, a]) => `${p}:${a.answer_ok}/65`).join(' '));

console.log(`\n${fail ? '\u2717' : '\u2713'} ${pass} passed, ${fail} failed`);
if (problems.length) console.log(`  papers needing attention: ${problems.join(', ')}`);
process.exit(fail ? 1 : 0);
