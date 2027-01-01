#!/usr/bin/env python3
"""Turn the LaTeX notes into the website. Usage: python3 build.py
The .tex files of the two editions are the only source and are kept outside this repository.
docs/ and the chapter list in README.md are generated: do not edit them by hand.
To publish a chapter, add its number to PUBLISHED, run this script, then commit and push.
"python3 build.py check" test-converts every chapter without writing anything.
"""
import html, json, re, shutil, sys
from pathlib import Path

PUBLISHED = [1]          # chapters that are online, e.g. [1, 2, 3]

HERE = Path(__file__).resolve().parent
OUT = HERE / 'docs'
SITE = 'https://guoqing-chem.github.io/computational-chemistry-notes/'
KATEX = 'https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/'
LANG = {
 'en': dict(src=HERE.parent / 'English version/qc-handbook', html='en', other='zh', switch='中文',
    title='Computational Chemistry Notes', sub='Mathematics and Algorithms', chap='Chapter {}', part='Part {}', nums=['I','II','III','IV','V'],
    question='Questions for this chapter', card='Math card: ', answers='Answers', note='Note: ', fig='Figure', show='click to open',
    start='Start reading', contents='Contents', home='Home', soon='coming soon', search='Search', none='No results',
    prev='Previous', next='Next', theme='Switch light/dark', menu='Contents', soonref='This chapter is not online yet'),
 'zh': dict(src=HERE.parent / 'chinese version/qc-handbook', html='zh-CN', other='en', switch='English',
    title='计算化学笔记', sub='数学与算法', chap='第 {} 章', part='第{}篇', nums='一二三四五',
    question='本章要解决的问题', card='数学小卡片：', answers='答案', note='笔记：', fig='图', show='点击展开',
    start='开始阅读', contents='目录', home='首页', soon='待更新', search='搜索', none='没有找到',
    prev='上一章', next='下一章', theme='切换深浅色', menu='目录', soonref='这一章还没有更新'),
}
esc = html.escape

# ---------- helpers for reading LaTeX ----------
def group(s, i, o='{', c='}'):
    """s[i] is the opening bracket; return (content, position after the closing bracket)"""
    assert s[i] == o, f'expected {o}: {s[i:i+40]!r}'
    d, j = 0, i
    while j < len(s):
        if s[j] == '\\': j += 2; continue
        if s[j] == o: d += 1
        elif s[j] == c:
            d -= 1
            if d == 0: return s[i+1:j], j + 1
        j += 1
    raise ValueError(f'unbalanced bracket: {s[i:i+60]!r}')

def env_end(s, name, i):
    """i is just after \\begin{name}; return (content, position after \\end{name})"""
    d = 1
    for m in re.compile(r'\\(begin|end)\{%s\}' % re.escape(name)).finditer(s, i):
        d += 1 if m[1] == 'begin' else -1
        if d == 0: return s[i:m.start()], m.end()
    raise ValueError(f'environment not closed: {name}')

def split_top(s, sep):
    """split at sep, but only outside brackets, math and environments"""
    out, cur, i, d, math, env = [], '', 0, 0, False, 0
    while i < len(s):
        if not d and not math and not env and s.startswith(sep, i) and not (sep == '\\item' and s[i+5:i+6].isalpha()):
            out.append(cur); cur = ''; i += len(sep); continue
        if s[i] == '\\':
            if s.startswith('\\begin{', i): env += 1
            elif s.startswith('\\end{', i): env -= 1
            cur += s[i:i+2]; i += 2; continue
        if s[i] == '$': math = not math
        elif s[i] == '{': d += 1
        elif s[i] == '}': d -= 1
        cur += s[i]; i += 1
    return out + [cur]

class Chapter:
    def __init__(self, lang, n, text, labels):
        self.lang, self.n, self.t, self.labels = lang, n, LANG[lang], labels
        self.s = re.sub(r'(?<!\\)%.*', '', text)
        self.toc, self.sec, self.figs, self.bold, self.used = [], 0, 0, False, []

    # ---------- inline ----------
    def math(self, x, display=False):
        x = re.sub(r'\\label\{[^}]*\}', '', x).strip().replace(r'\bm', r'\boldsymbol')
        if self.bold and not display: x = r'\boldsymbol{%s}' % x
        return f'<div class="math">{esc(x)}</div>' if display else f'<span class="math">{esc(x)}</span>'

    def ref(self, key):
        if key not in self.labels: raise ValueError(f'unknown label {key}')
        num, ch, anchor = self.labels[key]
        if ch not in PUBLISHED: return f'<span class="ref soon" title="{self.t["soonref"]}">{num}</span>'
        url = ('' if ch == self.n else f'ch{ch:02d}.html') + (f'#{anchor}' if anchor else ('#top' if ch == self.n else ''))
        return f'<a class="ref" href="{url}">{num}</a>'

    def inline(self, s):
        o, i = [], 0
        while i < len(s):
            c = s[i]
            if c == '$':
                j = i + 1
                while s[j] != '$': j += 2 if s[j] == '\\' else 1
                o.append(self.math(s[i+1:j])); i = j + 1
            elif c == '{':
                x, i = group(s, i); o.append(self.inline(x))
            elif c == '~': o.append('&nbsp;'); i += 1
            elif s.startswith('---', i): o.append('—'); i += 3
            elif s.startswith('--', i): o.append('–'); i += 2
            elif s.startswith('``', i): o.append('“'); i += 2
            elif s.startswith("''", i): o.append('”'); i += 2
            elif c == '`': o.append('‘'); i += 1
            elif c == "'": o.append('’'); i += 1
            elif c == '\\':
                m = re.compile(r'\\([A-Za-z]+\*?)').match(s, i)
                if not m:
                    k = s[i+1]
                    lit = {'%':'%','&':'&amp;','_':'_','#':'#','$':'$','{':'{','}':'}',' ':' ',',':'&#8239;','\\':'<br>','-':'','/':''}
                    if k not in lit: raise ValueError(f'unknown symbol \\{k}: {s[i:i+40]!r}')
                    o.append(lit[k]); i += 2; continue
                cmd, i = m[1], m.end()
                tags = {'textsubscript':'sub','textsuperscript':'sup','emph':'em','textit':'em','texttt':'code','small':None}
                if cmd == 'textbf':
                    x, i = group(s, i); old, self.bold = self.bold, True
                    o.append(f'<strong>{self.inline(x)}</strong>'); self.bold = old
                elif tags.get(cmd):
                    x, i = group(s, i); o.append(f'<{tags[cmd]}>{self.inline(x)}</{tags[cmd]}>')
                elif cmd == 'href':
                    u, i = group(s, i); x, i = group(s, i)
                    u = re.sub(r'\\([%&_#~])', r'\1', u)
                    o.append(f'<a class="ext" href="{esc(u)}" target="_blank" rel="noopener">{self.inline(x)}</a>')
                elif cmd in ('ref', 'eqref'):
                    x, i = group(s, i); r = self.ref(x); o.append(f'({r})' if cmd == 'eqref' else r)
                elif cmd == 'texorpdfstring':
                    x, i = group(s, i); _, i = group(s, i); o.append(self.inline(x))
                elif cmd in ('textdegree', 'textbackslash', 'dots', 'ldots', 'quad', 'qquad'):
                    o.append({'textdegree':'°','textbackslash':'\\','dots':'…','ldots':'…','quad':'&emsp;','qquad':'&emsp;&emsp;'}[cmd])
                    if s[i:i+2] == '{}': i += 2
                elif cmd in ('small', 'par', 'noindent', 'centering', 'smallskip', 'medskip'): pass
                else: raise ValueError(f'unknown command \\{cmd}: {s[m.start():m.start()+60]!r}')
            else: o.append(esc(c, quote=False)); i += 1
        return ''.join(o)

    def para(self, s):
        h = self.inline(s.strip())
        # make the whole of "Section 2.9" or "第 7 章" the link, not just the number
        R = r'(<(a|span) class="ref[^>]*>)([\d.]+)(</(?:a|span)>)'
        h = re.sub(r'第&nbsp;' + R + r'&nbsp;章', r'\1第&nbsp;\3&nbsp;章\4', h)
        h = re.sub(r'(?<![\w>])' + R + r'&nbsp;节', r'\1\3&nbsp;节\4', h)
        h = re.sub(r'(Chapter|Section)&nbsp;' + R, r'\2\1&nbsp;\4\5', h)
        return h

    # ---------- blocks ----------
    def blocks(self, s):
        o, buf = [], ''
        def flush():
            nonlocal buf
            for p in re.split(r'\n\s*\n', buf):
                if p.strip(): o.append(f'<p>{self.para(p)}</p>')
            buf = ''
        i = 0
        tok = re.compile(r'(?P<skip>\\\$|\$(?:\\.|[^$\\])*\$)|\\begin\{([A-Za-z*]+)\}|\\\[|\\(section|subsection)(\*?)(?=\{)|\\(chapter|label|markright)(?=\{)|\\addcontentsline')
        while True:
            m = tok.search(s, i)
            if not m: buf += s[i:]; flush(); return '\n'.join(o)
            buf += s[i:m.start()]; i = m.end()
            if m['skip']: buf += m[0]; continue
            if m[0] == '\\[':
                flush(); j = s.index('\\]', i); o.append(self.math(s[i:j], True)); i = j + 2
            elif m[2]:
                flush(); body, i2 = env_end(s, m[2], i); o.append(self.env(m[2], body)); i = i2
            elif m[3]:
                flush(); x, i = group(s, i); o.append(self.heading(m[3], m[4], x))
            elif m[5]: _, i = group(s, i)      # titles are handled elsewhere; labels come from scan()
            else:
                for _ in range(3): _, i = group(s, i)

    def heading(self, kind, star, x):
        t = self.para(x)
        if kind == 'section':
            self.sub = 0
            if star: self.star = getattr(self, 'star', 0) + 1; a, num = f'end-{self.star}', ''
            else: self.sec += 1; num = f'{self.n}.{self.sec}'; a = f'sec-{num}'
            self.toc.append((a, num, t)); lab = f'<span class="num">{num}</span>' if num else ''
            return f'<h2 id="{a}">{lab}{t}<a class="anchor" href="#{a}" aria-label="link">#</a></h2>'
        self.sub += 1; a = f'sec-{self.n}.{self.sec}-{self.sub}'
        return f'<h3 id="{a}">{t}<a class="anchor" href="#{a}" aria-label="link">#</a></h3>'

    def env(self, name, b):
        t = self.t
        if name in ('itemize', 'enumerate'):
            b = re.sub(r'^\s*\[[^\]]*\]', '', b); tag = 'ul' if name == 'itemize' else 'ol'; li = []
            head, *items = split_top(b, '\\item')
            if head.strip(): raise ValueError(f'text before the first list item: {head[:50]!r}')
            for it in items:
                h = self.blocks(it)
                if h.count('<p>') == 1 and h.startswith('<p>'): h = h.replace('<p>', '', 1).replace('</p>', '', 1)
                li.append(f'<li>{h}</li>')
            return f'<{tag}>' + '\n'.join(li) + f'</{tag}>'
        if name in ('booktable', 'longbooktable'):
            cols, i = group(b, b.index('{')); ws = re.findall(r'L\{([\d.]+)\}', cols)
            b = re.sub(r'\\(endhead|endfirsthead|endfoot|endlastfoot)\b', '', b[i:])
            hd, *rest = b.split('\\midrule'); rest = '\\midrule'.join(rest)
            def rows(x, c):
                r = []
                for k, rule in enumerate(x.split('\\midrule')):
                    for line in split_top(rule, '\\\\'):
                        if not line.strip(): continue
                        r.append('<tr>' + ''.join(f'<{c}>{self.para(q)}</{c}>' for q in split_top(line, '&')) + '</tr>')
                return ''.join(r)
            cg = '<colgroup>' + ''.join(f'<col style="width:{float(w)*100:.1f}%">' for w in ws) + '</colgroup>' if ws else ''
            return f'<div class="table{" wide" if len(ws) > 2 else ""}" tabindex="0"><table>{cg}<thead>{rows(hd,"th")}</thead><tbody>{rows(rest,"td")}</tbody></table></div>'
        if name == 'question':
            return f'<section class="box question"><p class="box-title">{t["question"]}</p>{self.blocks(b)}</section>'
        if name in ('mathcard', 'note'):
            x, i = group(b, b.index('{'))
            return f'<section class="box card"><p class="box-title">{t["card" if name=="mathcard" else "note"]}{self.para(x)}</p>{self.blocks(b[i:])}</section>'
        if name == 'answers':
            return f'<details class="box answers"><summary>{t["answers"]}<span>{t["show"]}</span></summary>{self.blocks(b)}</details>'
        if name == 'figure':
            g = re.search(r'\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}', b)[1]; g = Path(g).stem
            cap, _ = group(b, b.index('\\caption') + 8); self.figs += 1; self.used.append(g)
            svg = (self.t['src'] / 'figures' / f'{g}.svg').read_text('utf8')
            alt = re.search(r'aria-label="([^"]*)"', svg); w = re.search(r'<svg[^>]*\bwidth="(\d+)"[^>]*\bheight="(\d+)"', svg)
            dim = f' width="{w[1]}" height="{w[2]}"' if w else ''
            return (f'<figure id="fig-{self.n}.{self.figs}"><div class="pic" tabindex="0"><img src="img/{g}.svg" alt="{alt[1] if alt else ""}"{dim}></div>'
                    f'<figcaption><b>{t["fig"]} {self.n}.{self.figs}</b>{self.para(cap)}</figcaption></figure>')
        if name in ('equation', 'align', 'equation*', 'align*'):
            return self.math(b if name[0] == 'e' else r'\begin{aligned}%s\end{aligned}' % b, True)
        if name == 'quote': return f'<blockquote>{self.blocks(b)}</blockquote>'
        if name == 'center': return self.blocks(b)
        raise ValueError(f'unknown environment {name}')

def scan(src, lang):
    """read the parts and chapters from main.tex and number every label"""
    parts, labels, titles, texts = [], {}, {}, {}
    main = re.sub(r'(?<!\\)%.*', '', (src / 'main.tex').read_text('utf8'))
    for m in re.finditer(r'\\part\{([^}]*)\}|\\include\{chapters/ch(\d+)\}', main):
        if m[1]: parts.append((m[1], []))
        else: parts[-1][1].append(int(m[2]))
    for n in [c for p in parts for c in p[1]]:
        s = texts[n] = (src / f'chapters/ch{n:02d}.tex').read_text('utf8'); s = re.sub(r'(?<!\\)%.*', '', s)
        titles[n] = group(s, s.index('\\chapter{') + 8)[0]; sec = fig = eq = 0; cur = (str(n), '')
        for m in re.finditer(r'\\section\{|\\begin\{figure\}|\\begin\{equation\}|\\label\{([^}]*)\}', s):
            if m[0] == '\\section{': sec += 1; cur = (f'{n}.{sec}', f'sec-{n}.{sec}')
            elif 'figure' in m[0]: fig += 1; cur = (f'{n}.{fig}', f'fig-{n}.{fig}')
            elif 'equation' in m[0]: eq += 1; cur = (f'{n}.{eq}', '')
            else: labels[m[1]] = (cur[0], n, cur[1])
    return parts, labels, titles, texts

def page(lang, title, body, name, mathjs=True):
    t = LANG[lang]; o = t['other']
    k = (f'<link rel="stylesheet" href="{KATEX}katex.min.css">\n<script defer src="{KATEX}katex.min.js"></script>\n') if mathjs else ''
    return f'''<!DOCTYPE html>
<html lang="{t['html']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<script>try{{var m=localStorage.getItem('theme');if(m)document.documentElement.dataset.theme=m}}catch(e){{}}</script>
<link rel="stylesheet" href="../assets/style.css">
{k}<script defer src="search.js"></script>
<script defer src="../assets/site.js"></script>
</head>
<body id="top" data-none="{t['none']}">
<header class="bar">
<button class="menu" aria-expanded="false" aria-controls="nav">{t['menu']}</button>
<a class="brand" href="index.html">{t['title']}</a>
<div class="search"><input type="search" placeholder="{t['search']}" aria-label="{t['search']}" autocomplete="off"><div class="hits" hidden></div></div>
<a class="lang" href="../{o}/{name}" data-lang="{o}" lang="{LANG[o]['html']}">{t['switch']}</a>
<button class="theme" aria-label="{t['theme']}" title="{t['theme']}">◐</button>
</header>
{body}
</body>
</html>
'''

def build_lang(lang, pub):
    t = LANG[lang]; parts, labels, titles, texts = scan(t['src'], lang); d = OUT / lang; (d / 'img').mkdir(parents=True)
    plain = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', re.sub(r'</(td|th|p|li|summary|figcaption)>', ' ', s)))).strip()
    def nav(cur, secs=''):
        h = []
        for k, (p, cs) in enumerate(parts):
            h.append(f'<p class="part">{t["part"].format(t["nums"][k])}<span>{esc(p)}</span></p><ul>')
            for c in cs:
                x = Chapter(lang, c, '', labels).para(titles[c]); lab = f'<span class="n">{c}</span><span>{x}</span>'
                h.append(f'<li><a href="ch{c:02d}.html"{" aria-current=page" if c == cur else ""}>{lab}</a>{secs if c == cur else ""}</li>' if c in pub
                         else f'<li><span class="off">{lab}<em>{t["soon"]}</em></span></li>')
            h.append('</ul>')
        return ''.join(h)
    index = []
    for n in pub:
        c = Chapter(lang, n, texts[n], labels)
        try: body = c.blocks(c.s)
        except Exception as e: sys.exit(f'{lang} chapter {n} failed: {e}')
        ttl = c.para(titles[n])
        for g in c.used: shutil.copy(t['src'] / 'figures' / f'{g}.svg', d / 'img')
        for chunk in re.split(r'(?=<h2 )', body):
            m = re.match(r'<h2 id="([^"]+)">(.*?)<a class="anchor"', chunk, re.S)
            index.append([f'ch{n:02d}.html' + (f'#{m[1]}' if m else ''), plain(m[2].replace('</span>', ' </span>')) if m else plain(ttl), plain(chunk)])
        def go(k, lab, cls):
            if k not in titles: return '<span></span>'
            x = f'<small>{lab}</small>{Chapter(lang, k, "", labels).para(titles[k])}'
            return f'<a class="{cls}" href="ch{k:02d}.html">{x}</a>' if k in pub else f'<span class="{cls} off">{x}<em>{t["soon"]}</em></span>'
        toc = '<ul class="secs">' + ''.join(f'<li><a href="#{a}">{f"<span>{x}</span>" if x else ""}{y}</a></li>' for a, x, y in c.toc) + '</ul>'
        main = f'''<div class="layout">
<nav id="nav" class="side"><a class="homelink" href="index.html">{t['home']}</a>{nav(n, toc)}</nav>
<main><p class="chapno">{t['chap'].format(n)}</p><h1>{ttl}</h1>
{body}
<div class="pager">{go(n-1, t['prev'], 'prev')}{go(n+1, t['next'], 'next')}</div></main>
</div>'''
        (d / f'ch{n:02d}.html').write_text(page(lang, f'{t["chap"].format(n)} {plain(ttl)} · {t["title"]}', main, f'ch{n:02d}.html'), 'utf8')
    src = (t['src'] / 'main.tex').read_text('utf8'); m = re.search(r'\\begin\{tcolorbox\}\[.*?\]\n(.*?)\\end\{tcolorbox\}', src, re.S)
    intro = Chapter(lang, 0, '', labels).para(m[1]); first = f'ch{pub[0]:02d}.html'
    home = f'''<main class="home"><h1>{t['title']}</h1><p class="sub">{t['sub']}</p><p class="author">GUOQING ZHANG</p>
<div class="box"><p>{intro}</p></div><p><a class="start" href="{first}">{t['start']}</a></p>
<h2>{t['contents']}</h2><div class="list">{nav(0)}</div></main>'''
    (d / 'index.html').write_text(page(lang, f'{t["title"]}: {t["sub"]}' if lang == 'en' else f'{t["title"]}：{t["sub"]}', home, 'index.html'), 'utf8')
    (d / 'search.js').write_text('window.SEARCH=' + json.dumps(index, ensure_ascii=False).replace('</', '<\\/') + ';', 'utf8')

def update_readme():
    """rewrite the chapter list in README.md between the two markers: English first, Chinese below"""
    data = {l: scan(LANG[l]['src'], l) for l in LANG}; o = []
    def line(l, c):
        x = html.unescape(re.sub(r'<[^>]+>', '', Chapter(l, c, '', data[l][1]).inline(data[l][2][c])))
        if c in PUBLISHED: return f'[{x}]({SITE}{l}/ch{c:02d}.html)' + ('（中文版）' if l == 'zh' else '')
        return x + ('（中文版，待更新）' if l == 'zh' else ' (coming soon)')
    for k, (p, cs) in enumerate(data['en'][0]):
        part = {l: LANG[l]['part'].format(LANG[l]['nums'][k]) for l in LANG}
        o.append(f'\n### {part["en"]}. {p}<br>{part["zh"]} {data["zh"][0][k][0]}\n')
        o += [f'{c}. {line("en", c)}<br>\n    {line("zh", c)}' for c in cs]
    f = HERE / 'README.md'; s = f.read_text('utf8')
    a, b = s.index('\n', s.index('<!-- chapters:start')) + 1, s.index('<!-- chapters:end')
    f.write_text(s[:a] + '\n'.join(o) + '\n\n' + s[b:], 'utf8')

def check():
    """test-convert every chapter and report problems; writes nothing"""
    global PUBLISHED
    PUBLISHED = list(range(1, 18)); bad = 0
    for lang in LANG:
        _, labels, _, texts = scan(LANG[lang]['src'], lang)
        for n in texts:
            c = Chapter(lang, n, texts[n], labels)
            try: c.blocks(c.s)
            except Exception as e: bad += 1; print(lang, n, e)
    print(f'{bad} chapters have problems' if bad else 'All chapters of both editions convert')

if __name__ == '__main__':
    if sys.argv[1:] == ['check']: check(); sys.exit()
    if OUT.exists(): shutil.rmtree(OUT)
    shutil.copytree(HERE / 'assets', OUT / 'assets'); (OUT / '.nojekyll').touch()
    for lang in LANG: build_lang(lang, PUBLISHED)
    (OUT / 'index.html').write_text('''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Computational Chemistry Notes 计算化学笔记</title>
<script>var l;try{l=localStorage.getItem('lang')}catch(e){}
if(l!=='zh'&&l!=='en')l='en';location.replace(l+'/index.html')</script></head>
<body><p><a href="en/index.html">Computational Chemistry Notes</a> · <a href="zh/index.html">计算化学笔记</a></p></body></html>
''', 'utf8')
    update_readme()
    print('Built', OUT, 'with chapters', PUBLISHED)
