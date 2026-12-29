#!/usr/bin/env python3
"""Parse official GATE CS question papers + answer keys into structured JSON."""
import pymupdf, re, json, os, glob, sys

PDF_DIR = os.path.join(os.path.dirname(__file__), 'pdf')

# paper -> (year, set)
PAPERS = {
    '2026_QPs_CS1.pdf':      (2026, 'CS-1'),
    '2026_QPs_CS2.pdf':      (2026, 'CS-2'),
    '2025_CS12025.pdf':      (2025, 'CS-1'),
    '2025_CS22025.pdf':      (2025, 'CS-2'),
    '2024_CS124S5.pdf':      (2024, 'CS-1'),
    '2024_CS224S6.pdf':      (2024, 'CS-2'),
    '2023_cs_2023.pdf':      (2023, 'CS'),
    '2022_cs_2022.pdf':      (2022, 'CS'),
    '2021_cs_2021.pdf':      (2021, 'CS'),
}
KEYS = {
    '2026_Keys_CS1_Keys.pdf':            (2026, 'CS-1'),
    '2026_Keys_CS2_Keys.pdf':            (2026, 'CS-2'),
    '2025_Key_CS1_Keys.pdf':             (2025, 'CS-1'),
    '2025_Key_CS2_Keys.pdf':             (2025, 'CS-2'),
    '2024_CS1FinalAnswerKey.pdf':        (2024, 'CS-1'),
    '2024_CS2FinalAnswerKey.pdf':        (2024, 'CS-2'),
    'Answer_keys2023_CS_ANS_GATE2023.pdf': (2023, 'CS'),
    'Answer_keys2022_cs_2022.pdf':       (2022, 'CS'),
    'Answer_keys2021_cs_merged_2021.pdf': (2021, 'CS'),
}

HDR = re.compile(r'^(Computer Science and Information Technology|Organising Institute|Organizing Institute|Page\s+\d+\s+of\s+\d+|GATE\s*20\d\d|General Aptitude\s*\(GA\)|IIT\s|Indian Institute)')
SECT = re.compile(r'^Q\.\d+\s*[–-]\s*Q\.\d+.*Carry\s+(ONE|TWO)\s+mark', re.I)
QSTART = re.compile(r'^Q\.(\d{1,2})\s*$')
OPT = re.compile(r'^\(([A-E])\)\s*$')
OPT_INLINE = re.compile(r'^\(([A-E])\)\s*(.*)$')

def clean_line(l):
    l = l.replace('\u2013','-').replace('\u2014','-').replace('\u2018',"'").replace('\u2019',"'")
    l = l.replace('\u201c','"').replace('\u201d','"').replace('\u00a0',' ')
    return l.strip()

def parse_paper(path):
    doc = pymupdf.open(path)
    lines = []
    for p in range(len(doc)):
        for l in doc[p].get_text().split('\n'):
            l = clean_line(l)
            if not l:
                continue
            if HDR.match(l):
                continue
            if SECT.match(l):
                continue
            lines.append(l)
    # join into text
    text = '\n'.join(lines)
    # split into question blocks
    blocks = []
    cur = None
    i = 0
    while i < len(lines):
        l = lines[i]
        m = QSTART.match(l)
        if m:
            if cur:
                blocks.append(cur)
            cur = {'qno': int(m.group(1)), 'lines': [], 'opts': {}, 'opt_order': []}
            i += 1
            continue
        if cur is None:
            i += 1
            continue
        om = OPT.match(l)
        if om:
            cur['opt_order'].append(om.group(1))
            cur['opts'][om.group(1)] = []
            i += 1
            # consume option text until next option marker or next Q
            while i < len(lines):
                nl = lines[i]
                if QSTART.match(nl) or OPT.match(nl):
                    break
                if SECT.match(nl):
                    i += 1
                    continue
                cur['opts'][om.group(1)].append(nl)
                i += 1
            continue
        cur['lines'].append(l)
        i += 1
    if cur:
        blocks.append(cur)
    # assemble
    out = []
    for b in blocks:
        qtext = ' '.join(b['lines']).strip()
        qtext = re.sub(r'\s+', ' ', qtext)
        opts = []
        for k in b['opt_order']:
            t = ' '.join(b['opts'][k]).strip()
            t = re.sub(r'\s+', ' ', t)
            opts.append(t)
        out.append({'qno': b['qno'], 'text': qtext, 'options': opts})
    return out

def parse_key(path):
    doc = pymupdf.open(path)
    txt = '\n'.join(clean_line(l) for p in range(len(doc)) for l in doc[p].get_text().split('\n'))
    lines = [l for l in txt.split('\n') if l.strip()]
    # some keys glue the session and the type onto one line, e.g. "1 MCQ" (GATE 2023)
    flat = []
    for l in lines:
        m = re.match(r'^(\d{1,2})\s+(MCQ|MSQ|NAT)$', l.strip())
        if m:
            flat += [m.group(1), m.group(2)]
        else:
            flat.append(l)
    lines = flat
    rows = []
    i = 0
    while i < len(lines):
        l = lines[i].strip()
        if re.fullmatch(r'\d{1,2}', l):
            # try to read 6 fields
            window = lines[i:i+8]
            if len(window) >= 6:
                qno = window[0].strip()
                typ = None; sect = None; key = None; marks = None
                # find type
                j = 1
                session = window[j].strip(); j += 1
                if j < len(window) and window[j].strip() in ('MCQ','MSQ','NAT'):
                    typ = window[j].strip(); j += 1
                    sect = window[j].strip(); j += 1
                    key = window[j].strip(); j += 1
                    marks = window[j].strip()
                    if re.fullmatch(r'[12]', marks):
                        rows.append({'qno': int(qno), 'type': typ, 'section': sect, 'key': key, 'marks': int(marks)})
                        i += j
                        continue
        i += 1
    return rows

def norm_key(key, opts_count):
    """Structured answer: indices for MCQ/MSQ, {'range':..} for NAT, {'alts':..} when the key lists alternatives."""
    k = key.strip()
    # multiple accepted answers, e.g. "A, C, D or C, D"  /  "2 to 2 OR 4 to 4"
    if re.search(r'\s+or\s+', k, re.I):
        parts = re.split(r'\s+or\s+', k, flags=re.I)
        if all(re.search(r'\d\s+to\s+\d', x, re.I) for x in parts):
            ranges = []
            for x in parts:
                v = [float(y) for y in re.findall(r'-?\d+(?:\.\d+)?', x)]
                ranges.append([min(v), max(v)])
            return {'ranges': ranges}
        alts = [sorted(set(ord(c) - 65 for c in re.findall(r'[A-E]', x.upper()))) for x in parts]
        alts = [a for a in alts if a]
        if alts:
            return {'alts': alts}
    if k.upper() == 'MTA':
        return None
    # MSQ / MCQ letters possibly with ; or , or 'or'
    letters = re.findall(r'[A-E]', k)
    if letters and not re.search(r'\d', k):
        return sorted(set(ord(c) - 65 for c in letters if 0 <= ord(c)-65 < max(opts_count,5)))
    # range like "21 to 21" or "-2.1 to -1.9" or "7 to 8"
    m = re.findall(r'-?\d+(?:\.\d+)?', k)
    if m:
        vals = [float(x) for x in m]
        return {'range': [min(vals), max(vals)]}
    return None

def classify_subject(text):
    t = text.lower()
    rules = [
        ('GA', ['article','antonym','synonym','passage','average marks','ice-cream','trapezium','paper is folded','word with a meaning','fill the blank','sentence','paragraph','proportion','ratio of the area']),
        ('TOC', ['dfa','nfa','turing machine','context-free','regular language','pumping lemma','cfg','automata','finite automata','decidable','undecidable','halting']),
        ('CD', ['symbol table','code optimization','live variable','parsing','grammar productions','intermediate code','register allocation','lexical analysis','syntax directed']),
        ('OS', ['deadlock','page table','page size','scheduling','semaphore','thrashing','virtual memory','paging','round robin','banker','page replacement','inode','file system','process synchronization','belady']),
        ('DBMS', ['normal form','transitive','sql','candidate key','functional dependence','b+ tree','serializable','transaction','rollback','foreign key','er diagram','relational','acid','concurrency']),
        ('CN', ['tcp','udp','osi','routing','subnet','ip address','crc','sliding window',' congestion','ethernet','http','dns','packet','bandwidth','latency','checksum','mac address']),
        ('ALGO', ['quicksort','mergesort','binary search','dijkstra','minimum spanning','bfs','dfs','time complexity','dynamic programming','greedy','recurrence','big o','heap','topological']),
        ('PDS', ['linked list','stack','queue','binary tree','pointer','recursion','malloc','struct','postfix','infix','height of','balanced tree','hash']),
        ('COA', ['cache','pipeline','flip-flop','addressing mode','instruction','register','alu','memory hierarchy','miss rate','set associative','dma','interrupt','opcode','ram','rom','two-level','carry']),
        ('DL', ['boolean','k-map','karnaugh','multiplexer','decoder','counter','gray code','full adder','half adder','logic gate','truth table','complement','minterm','simplify','flip flop']),
        ('EM', ['eigenvalue','matrix','determinant','integral','probability','random variable','derivative','vector','rank of','linear algebra','binomial','mean and variance','limit','distribution','numerical']),
    ]
    for subj, kws in rules:
        for kw in kws:
            if kw in t:
                return subj
    return 'CS'

def main():
    all_q = []
    qid = 1
    report = []
    for fname, (year, setn) in PAPERS.items():
        p = os.path.join(PDF_DIR, fname)
        if not os.path.exists(p):
            report.append(f"MISSING paper {fname}")
            continue
        try:
            qs = parse_paper(p)
        except Exception as e:
            report.append(f"ERR paper {fname}: {e}")
            continue
        kfname = [k for k,v in KEYS.items() if v == (year, setn)]
        keys = {}
        if kfname:
            kp = os.path.join(PDF_DIR, kfname[0])
            if os.path.exists(kp):
                try:
                    krows = parse_key(kp)
                    for r in krows:
                        keys[r['qno']] = r
                except Exception as e:
                    report.append(f"ERR key {kfname[0]}: {e}")
            else:
                report.append(f"MISSING key {kfname[0]}")
        else:
            report.append(f"NO key mapping for {year} {setn}")
        matched = 0
        for q in qs:
            k = keys.get(q['qno'])
            typ = k['type'] if k else ('NAT' if not q['options'] else 'MCQ')
            marks = k['marks'] if k else (1 if q['qno']<=10 else 2)
            ans = norm_key(k['key'], len(q['options'])) if k else None
            if ans is not None:
                matched += 1
            subj = 'GA' if (k and k['section']=='GA') else classify_subject(q['text'])
            all_q.append({
                'id': qid, 'year': year, 'set': setn, 'qno': q['qno'],
                'subject': subj, 'marks': marks, 'type': typ,
                'difficulty': 'Medium',
                'q': q['text'], 'options': q['options'],
                'answer': ans, 'exp': '',
            })
            qid += 1
        report.append(f"{fname}: parsed {len(qs)} questions, {len(keys)} keys, matched {matched}")
    out = os.path.join(os.path.dirname(__file__), 'pdf_parsed.json')
    with open(out, 'w') as f:
        json.dump(all_q, f, indent=1)
    print('\n'.join(report))
    print(f"\nTOTAL questions: {len(all_q)} -> {out}")
    # stats
    from collections import Counter
    print("by year:", dict(sorted(Counter(q['year'] for q in all_q).items())))
    print("by type:", dict(Counter(q['type'] for q in all_q)))
    print("by subject:", dict(Counter(q['subject'] for q in all_q)))
    print("unanswered:", sum(1 for q in all_q if q['answer'] is None))

if __name__ == '__main__':
    main()
