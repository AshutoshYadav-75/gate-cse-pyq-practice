#!/usr/bin/env python3
"""LaTeX/HTML -> readable text for the GATE PYQ archive (no math renderer required)."""
import os
import re
import html

# ---------------------------------------------------------------- tables ----
SYM = {
    'le': '≤', 'leq': '≤', 'leqslant': '≤', 'ge': '≥', 'geq': '≥', 'geqslant': '≥',
    'ne': '≠', 'neq': '≠', 'lt': '<', 'gt': '>',
    'rightarrow': '→', 'longrightarrow': '→', 'to': '→', 'Rightarrow': '⇒', 'implies': '⇒',
    'leftrightarrow': '↔', 'Leftrightarrow': '⇔', 'iff': '⇔', 'leftarrow': '←',
    'Leftarrow': '⇐', 'mapsto': '↦', 'gets': '←', 'minus': '−',
    'times': '×', 'div': '÷', 'pm': '±', 'mp': '∓', 'cdot': '·', 'ast': '∗', 'star': '∗',
    'bullet': '•', 'infty': '∞', 'partial': '∂', 'nabla': '∇',
    'emptyset': '∅', 'varnothing': '∅',
    'in': '∈', 'notin': '∉', 'ni': '∋', 'subset': '⊂', 'subseteq': '⊆', 'supset': '⊃',
    'supseteq': '⊇', 'sqsubseteq': '⊑', 'prec': '≺', 'preceq': '≼', 'succ': '≻',
    'cup': '∪', 'cap': '∩', 'setminus': '\\', 'smallsetminus': '\\', 'uplus': '⊎',
    'neg': '¬', 'lnot': '¬', 'wedge': '∧', 'land': '∧', 'vee': '∨', 'lor': '∨',
    'barwedge': '⊼', 'curlywedge': '⋏', 'curlyvee': '⋎', 'oplus': '⊕', 'ominus': '⊖',
    'otimes': '⊗', 'odot': '⊙', 'oslash': 'ø', 'ominus': '⊖',
    'equiv': '≡', 'approx': '≈', 'cong': '≅', 'simeq': '≃', 'sim': '∼', 'thicksim': '∼',
    'propto': '∝', 'perp': '⊥', 'parallel': '∥', 'mid': '|', 'vert': '|',
    'lvert': '|', 'rvert': '|', 'langle': '⟨', 'rangle': '⟩',
    'lceil': '⌈', 'rceil': '⌉', 'lfloor': '⌊', 'rfloor': '⌋',
    'ulcorner': '⌜', 'urcorner': '⌝', 'llcorner': '⌞', 'lrcorner': '⌟',
    'cdots': '…', 'ldots': '…', 'dots': '…', 'vdots': '⋮', 'ddots': '⋱',
    'sum': 'Σ', 'prod': 'Π', 'int': '∫', 'iint': '∬', 'oint': '∮', 'coprod': '∐',
    'bigsqcup': '⊔', 'sqcup': '⊔', 'dagger': '†', 'degree': '°', 'prime': "'",
    'quad': ' ', 'qquad': '  ', 'thinspace': ' ', 'neg': '¬',
    'triangleright': '▷', 'triangleleft': '◁', 'triangle': '△', 'blacksquare': '■',
    'square': '□', 'diamond': '◇', 'checkmark': '✓', 'clubsuit': '♣',
    'top': 'T', 'bot': '⊥', 'models': '⊨', 'Vdash': '⊩', 'dashv': '⊣',
    'aleph': 'ℵ', 'hbar': 'ℏ', 'ell': 'ℓ', 'wp': '℘', 'Re': 'ℜ', 'Im': 'ℑ',
}
DROP = {'left', 'right', 'big', 'Big', 'bigg', 'Bigg', 'bigl', 'bigr', 'Bigl', 'Bigr',
        'biggl', 'biggr', 'displaystyle', 'textstyle', 'scriptstyle', 'limits', 'nolimits',
        'nonumber', 'notag', 'centering', 'raggedright', 'small', 'normalsize',
        'mathversion', 'arraybackslash', 'hline', 'cline', 'multirow', 'nonstring',
        'mathopen', 'mathclose', 'openbracket', 'closebracket'}
GREEK = {'alpha': 'α', 'beta': 'β', 'gamma': 'γ', 'delta': 'δ', 'epsilon': 'ε',
         'varepsilon': 'ε', 'zeta': 'ζ', 'eta': 'η', 'theta': 'θ', 'vartheta': 'ϑ',
         'iota': 'ι', 'kappa': 'κ', 'lambda': 'λ', 'mu': 'μ', 'nu': 'ν', 'xi': 'ξ',
         'pi': 'π', 'rho': 'ρ', 'sigma': 'σ', 'varsigma': 'ς', 'tau': 'τ',
         'upsilon': 'υ', 'phi': 'φ', 'varphi': 'ϕ', 'chi': 'χ', 'psi': 'ψ', 'omega': 'ω',
         'Gamma': 'Γ', 'Delta': 'Δ', 'Theta': 'Θ', 'Lambda': 'Λ', 'Xi': 'Ξ', 'Pi': 'Π',
         'Sigma': 'Σ', 'Upsilon': 'Υ', 'Phi': 'Φ', 'Psi': 'Ψ', 'Omega': 'Ω'}
BB = {'R': 'ℝ', 'N': 'ℕ', 'Z': 'ℤ', 'Q': 'ℚ', 'C': 'ℂ', 'P': 'ℙ', 'E': '𝔼', 'F': '𝔽',
      'H': 'ℍ', 'A': '𝔸', 'L': '𝕃'}
SUBMAP = {'0': '₀', '1': '₁', '2': '₂', '3': '₃', '4': '₄', '5': '₅', '6': '₆', '7': '₇',
          '8': '₈', '9': '₉', '-': '₋', '+': '₊', 'a': 'ₐ', 'e': 'ₑ', 'h': 'ₕ', 'i': 'ᵢ',
          'j': 'ⱼ', 'k': 'ₖ', 'l': 'ₗ', 'm': 'ₘ', 'n': 'ₙ', 'o': 'ₒ', 'p': 'ₚ', 'r': 'ᵣ',
          's': 'ₛ', 't': 'ₜ', 'u': 'ᵤ', 'v': 'ᵥ', 'x': 'ₓ'}
SUPMAP = {'0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴', '5': '⁵', '6': '⁶', '7': '⁷',
          '8': '⁸', '9': '⁹', '-': '⁻', '+': '⁺', 'a': 'ᵃ', 'b': 'ᵇ', 'c': 'ᶜ', 'd': 'ᵈ',
          'e': 'ᵉ', 'f': 'ᶠ', 'g': 'ᵍ', 'h': 'ʰ', 'i': 'ⁱ', 'j': 'ʲ', 'k': 'ᵏ', 'l': 'ˡ',
          'm': 'ᵐ', 'n': 'ⁿ', 'o': 'ᵒ', 'p': 'ᵖ', 'r': 'ʳ', 's': 'ˢ', 't': 'ᵗ', 'u': 'ᵘ',
          'v': 'ᵛ', 'w': 'ʷ', 'x': 'ˣ', 'y': 'ʸ', 'z': 'ᶻ', 'T': 'ᵀ'}


def _grab(s, i):
    """(content, next_index) for a possibly-braced LaTeX argument at position i."""
    while i < len(s) and s[i] == ' ':
        i += 1
    if i >= len(s):
        return '', i
    if s[i] == '{':
        depth, j = 1, i + 1
        while j < len(s) and depth:
            if s[j] == '{':
                depth += 1
            elif s[j] == '}':
                depth -= 1
            j += 1
        return s[i + 1:j - 1], j
    return s[i], i + 1


def _affix(body, table, mark):
    if body in table:
        return table[body]
    if body and all(c in table for c in body):
        return ''.join(table[c] for c in body)
    return mark + body


def _tok(m):
    n = m.group(1)
    if n in SYM:
        return SYM[n]
    if n in GREEK:
        return GREEK[n]
    if n in DROP:
        return ''
    return n


# ------------------------------------------------------------- converter ----
ARGLESS = ('text', 'textrm', 'textbf', 'textit', 'mathrm', 'mathit', 'mathtt', 'mathbf',
           'mathsf', 'mathcal', 'mathfrak', 'mathscr', 'boldsymbol', 'operatorname', 'mbox',
           'hbox', 'underline', 'overbrace', 'underbrace', 'widetilde', 'widehat', 'hat',
           'vec', 'bar', 'dot', 'tilde', 'check')


def latex_to_text(s):
    """Best-effort LaTeX -> Unicode/plain text readable without a math renderer."""
    if not s:
        return ''
    s = s.replace('\\dfrac', '\\frac').replace('\\tfrac', '\\frac').replace('\\dbinom', '\\binom')
    # matrices / arrays -> [[a, b], [c, d]]
    s = re.sub(r'\\begin\{(bmatrix|pmatrix|Bmatrix|vmatrix|Vmatrix|matrix)\}(?:\s*\{[^}]*\})?',
               '\ue000M', s)
    s = re.sub(r'\\end\{(bmatrix|pmatrix|Bmatrix|vmatrix|Vmatrix|matrix)\}', 'M\ue001', s)

    def flat(m):
        rows = [r.strip() for r in re.split(r'\\\\', m.group(1)) if r.strip()]
        cells = [[re.sub(r'\s+', ' ', c.strip()) for c in r.split('&') if c.strip()] for r in rows]
        return '[' + ', '.join('[' + ', '.join(r) + ']' for r in cells) + ']'

    s = re.sub('\ue000M(.*?)M\ue001', flat, s, flags=re.S)
    # piecewise / array cases: { a if cond ; b otherwise }
    def flat_cases(m):
        rows = [r.strip() for r in re.split(r'\\\\', m.group(1)) if r.strip()]
        cells = [' '.join(c.strip() for c in r.split('&') if c.strip()) for r in rows]
        return '{ ' + ' ; '.join(cells) + ' }'
    s = re.sub(r'\\(?:left\s*)?\\\{\s*\\begin\{(?:cases|array|dcases|rcases)\}(?:\s*\{[^}]*\})?(.*?)\\end\{(?:cases|array|dcases|rcases)\}\s*(?:\\right\s*\\\.|\\right\s*\})?',
               flat_cases, s, flags=re.S)
    s = re.sub(r'\\begin\{(?:cases|array|dcases|rcases)\}(.*?)\\end\{(?:cases|array|dcases|rcases)\}', flat_cases, s, flags=re.S)
    envs = (r'aligned|align\*?|gather\*?|split|subarray|smallmatrix|equation\*?|multline\*?|'
            r'array|tabular\w*|subequations|figure|center|eqnarray\*?|boxed|bmod')
    s = re.sub(r'\\begin\{(?:' + envs + r')\}(?:\s*\{[^}]*\})?', '', s)
    s = re.sub(r'\\end\{(?:' + envs + r')\}', '', s)
    s = s.replace('\\\\', ' ; ')
    # argument-taking commands
    for cmd in ARGLESS:
        i = 0
        while True:
            k = s.find('\\' + cmd, i)
            if k < 0:
                break
            arg, j = _grab(s, k + len(cmd) + 1)
            s = s[:k] + arg + s[j:]
            i = k + len(arg)
    i = 0
    while True:                                     # \overline{A} -> A + combining macron
        k = s.find('\\overline', i)
        if k < 0:
            break
        arg, j = _grab(s, k + 10)
        rep = arg + '\u0305' if 0 < len(arg) <= 2 else ('NOT(' + arg + ')' if arg else '')
        s = s[:k] + rep + s[j:]
        i = k + len(rep)
    i = 0
    while True:                                     # \binom{n}{r} -> C(n,r)
        k = s.find('\\binom', i)
        if k < 0:
            break
        a, j = _grab(s, k + 6)
        b, j = _grab(s, j)
        s = s[:k] + 'C(%s,%s)' % (a, b) + s[j:]
        i = k + 4
    i = 0
    while True:                                     # \frac{a}{b} -> a/b
        k = s.find('\\frac', i)
        if k < 0:
            break
        a, j = _grab(s, k + 5)
        b, j = _grab(s, j)
        num = a if (len(a) == 1 or re.fullmatch(r'-?\d+(\.\d+)?', a)) else '(' + a + ')'
        den = b if (len(b) == 1 or re.fullmatch(r'-?\d+(\.\d+)?', b)) else '(' + b + ')'
        s = s[:k] + num + '/' + den + s[j:]
        i = k + len(num) + len(den) + 1
    i = 0
    while True:                                     # \sqrt[n]{x} / \sqrt{x}
        k = s.find('\\sqrt', i)
        if k < 0:
            break
        idx, j = None, k + 5
        if j < len(s) and s[j] == '[':
            e = s.find(']', j)
            idx, j = s[j + 1:e], e + 1
        arg, j = _grab(s, j)
        rep = ('root[%s](%s)' % (idx, arg)) if idx else ('√(%s)' % arg)
        s = s[:k] + rep + s[j:]
        i = k + len(rep)
    s = re.sub(r'\\mathbb\s*\{?\s*([A-Z])\s*\}?', lambda m: BB.get(m.group(1), m.group(1)), s)
    s = re.sub(r'\\([A-Za-z]+)', _tok, s)
    s = s.replace('\\,', ' ').replace('\\;', ' ').replace('\\:', ' ').replace('\\/', '/')
    s = re.sub(r'\\([^A-Za-z\s])', lambda m: {'{': '\ue010', '}': '\ue011'}.get(m.group(1), m.group(1)), s)
    s = s.replace('\\ ', ' ')
    # superscripts / subscripts
    out, i = [], 0
    while i < len(s):
        m = re.match(r'([\^_])\{([^{}]{1,12})\}', s[i:]) or re.match(r'([\^_])([A-Za-z0-9+\-])', s[i:])
        if m:
            mark, body = m.group(1), m.group(2)
            out.append(_affix(body, SUPMAP if mark == '^' else SUBMAP, mark))
            i += m.end()
            continue
        out.append(s[i])
        i += 1
    s = ''.join(out)
    subs = ''.join(SUBMAP.values())
    s = re.sub(r'(?<=[A-Za-z0-9)\]])[ \t]+(?=[%s])' % re.escape(subs), '', s)
    s = re.sub(r'\^\(([^()]*)\)', r'^\1', s)
    s = s.replace('{', '').replace('}', '')
    s = s.replace('\ue010', '{').replace('\ue011', '}')
    s = re.sub(r'\(\s*\)', '', s)
    s = re.sub(r',\s*,', ',', s)
    s = re.sub(r'¬[ \t]+', '¬', s)
    s = re.sub(r'\s+([,;.:%)\]])', r'\1', s)
    s = re.sub(r'\(\s+', '(', s)
    s = re.sub(r'[ \t]{2,}', ' ', s)
    return s.strip()


def strip_math_delims(s):
    s = re.sub(r'\\\[(.*?)\\\]', lambda m: ' ' + latex_to_text(m.group(1)) + ' ', s, flags=re.S)
    s = re.sub(r'\\\((.*?)\\\)', lambda m: ' ' + latex_to_text(m.group(1)) + ' ', s, flags=re.S)
    s = re.sub(r'\$+([^$]{1,600}?)\$+', lambda m: ' ' + latex_to_text(m.group(1)) + ' ', s, flags=re.S)
    s = re.sub(r'\$+', '', s)
    return s


def clean_html(s):
    """Fragment -> readable HTML safe for innerHTML (keeps <br>, <b>, <i>, <pre>, <img>)."""
    if s is None:
        return ''
    s = str(s)
    s = re.sub(r'<a\s+name="[^"]*"\s*></a>', '', s)
    s = re.sub(r'<script.*?</script>', '', s, flags=re.S | re.I)
    s = re.sub(r'<style.*?</style>', '', s, flags=re.S | re.I)
    s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
    s = re.sub(r'<(div|span|section|article|center|blockquote)(\s[^>]*)?>', '', s, flags=re.I)
    s = re.sub(r'</(div|span|section|article|center|blockquote)>', '', s, flags=re.I)
    s = re.sub(r'<strong(\s[^>]*)?>', '<b>', s, flags=re.I)
    s = re.sub(r'</strong>', '</b>', s, flags=re.I)
    s = re.sub(r'<em(\s[^>]*)?>', '<i>', s, flags=re.I)
    s = re.sub(r'</em>', '</i>', s, flags=re.I)
    s = re.sub(r'<p(\s[^>]*)?>', ' ', s, flags=re.I).replace('</p>', ' ')
    s = re.sub(r'<br\s*/?>', '<br>', s, flags=re.I)
    s = re.sub(r'<pre(\s[^>]*)?>', '<pre class="code">', s, flags=re.I)
    s = re.sub(r'<ul(\s[^>]*)?>', '', s, flags=re.I).replace('</ul>', '')
    s = re.sub(r'<ol(\s[^>]*)?>', '', s, flags=re.I).replace('</ol>', '')
    s = re.sub(r'<li(\s[^>]*)?>', '• ', s, flags=re.I).replace('</li>', '<br>')

    def img(m):
        src = m.group(1)
        if 'question-images' in src or src.startswith('/Gate_QA/'):
            src = 'data/img/go/' + os.path.basename(src)
        elif src.startswith('http'):
            src = 'data/img/go/' + os.path.basename(src.split('?')[0])
        elif not src.startswith('data/img/'):
            src = 'data/img/' + src.lstrip('./')
        return ('<img class="fig" src="%s" loading="lazy" alt="figure"'
                ' onerror="this.outerHTML=\'<span class=figfail>figure unavailable</span>\'">' % src)

    s = re.sub(r'<img[^>]*src="([^"]+)"[^>]*>', img, s, flags=re.I)
    s = re.sub(r'<img(?![^>]*class="fig")[^>]*/?>', '', s, flags=re.I)
    s = re.sub(r'<(table|thead|tbody)(\s[^>]*)?>', ' ', s, flags=re.I)
    s = re.sub(r'</(table|thead|tbody)>', ' ', s, flags=re.I)
    s = re.sub(r'<tr(\s[^>]*)?>', ' ', s, flags=re.I).replace('</tr>', ' |')
    s = re.sub(r'<t([hd])(\s[^>]*)?>', ' ', s, flags=re.I)
    s = re.sub(r'</t([hd])>', ' ·', s, flags=re.I)
    s = html.unescape(s)
    s = re.sub(r'\[\s*latex\s*\](.*?)\[\s*/\s*latex\s*\]', lambda m: ' $' + m.group(1) + '$ ',
               s, flags=re.S | re.I)
    s = re.sub(r'\[\s*/?\s*latex\s*\]', '', s, flags=re.I)
    s = strip_math_delims(s)
    s = re.sub(r'\\([A-Za-z]+)', lambda m: m.group(1), s)
    s = re.sub(r'\\([^A-Za-z])', r'\1', s)
    s = html.unescape(s)
    s = re.sub(r'&(?!(amp|lt|gt|quot|nbsp|#\d+);)', '&amp;', s)
    s = re.sub(r'[ \t]{2,}', ' ', s)
    s = re.sub(r'\s*(<br>\s*){2,}', '<br><br>', s)
    s = re.sub(r'^(\s|<br>|[,;])+', '', s)
    s = re.sub(r'(\s|<br>)+$', '', s)
    return s.strip()


def plain(s):
    s = re.sub(r'<[^>]+>', ' ', s or '')
    s = html.unescape(s)
    return re.sub(r'\s+', ' ', s).strip()


def sig(text):
    t = re.sub(r'[^a-z0-9]', '', plain(text).lower())
    return t[:220]


def sim(a, b):
    """Token overlap between two question texts (0..1). Used to validate answer-key joins."""
    ta = set(re.findall(r'[a-z0-9]{2,}', plain(a).lower()))
    tb = set(re.findall(r'[a-z0-9]{2,}', plain(b).lower()))
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / max(1, min(len(ta), len(tb)))
