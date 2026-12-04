#!/usr/bin/env python3
"""Render exported Notion pages (Notion-flavored markdown) into a single
self-contained practice viewer: docs/practice.html."""
import html, json, re, sys
from pathlib import Path

SRC = Path(sys.argv[1])           # notion_export dir
OUT = Path(sys.argv[2])           # output html path
TEMPLATE = Path(__file__).resolve().parent.parent / 'assets' / 'practice_template.html'

# key, group, notion id
PAGES = [
    ('00', '안내', '40eaa318b143818cb3a3e9a9259597c0'),
    ('S00', '안내', '42caa318b14381a88975f9a3f7357f56'),
    ('5-1', '심화 1부 · 프로젝트·RAG', '42caa318b143813dbe1cce6edffd6c3e'),
    ('5-2', '심화 1부 · 프로젝트·RAG', '42caa318b14381a6b8bec48af5f19e7a'),
    ('5-3', '심화 1부 · 프로젝트·RAG', '42caa318b143814d9bedf7db6b1ed9fb'),
    ('5-4', '심화 1부 · 프로젝트·RAG', '42caa318b143817aac11c950554b194e'),
    ('6-1', '심화 2부 · 제작·자동화', '42caa318b14381ec8dbed65506891c85'),
    ('6-2', '심화 2부 · 제작·자동화', '42caa318b14381e18506fe0a8a914317'),
    ('6-3', '심화 2부 · 제작·자동화', '42caa318b14381498afac5c90d88bd6c'),
    ('1-1', '1교시 · 검증', '40eaa318b14381f3bd54e9479395acb5'),
    ('1-2', '1교시 · 검증', '40eaa318b1438196a92af4bb4292ba32'),
    ('1-3', '1교시 · 검증', '40eaa318b143811bba85f66cbf0e9ed2'),
    ('1-4', '1교시 · 검증', '40eaa318b1438195b921c9cc25fab84d'),
    ('1-5', '1교시 · 검증', '40eaa318b143813a9607e82e136e234d'),
    ('2-1', '2교시 · 분석·기획', '40eaa318b14381c4b1a7ec3b63451030'),
    ('2-2', '2교시 · 분석·기획', '40eaa318b1438185a75cde7e9f57003d'),
    ('2-3', '2교시 · 분석·기획', '40eaa318b14381859a09e6088973439b'),
    ('2-4', '2교시 · 분석·기획', '40eaa318b14381d9a1e0cf03f7f096fd'),
    ('2-5', '2교시 · 분석·기획', '40eaa318b1438169b234ce45d8a8ecd6'),
    ('3-1', '3교시 · 인터뷰', '40eaa318b1438174a64ede80a38d2176'),
    ('3-2', '3교시 · 인터뷰', '40eaa318b14381869b9ac50f52332b9d'),
    ('3-3', '3교시 · 인터뷰', '40eaa318b143815b8babc61036de29f8'),
    ('3-4', '3교시 · 인터뷰', '40eaa318b14381c6a28bec302b900d21'),
    ('3-5', '3교시 · 인터뷰', '40eaa318b143819da563f1da63a76e4d'),
    ('4-1', '4교시 · 책임·실행', '40eaa318b1438165b59af35442dad070'),
    ('4-2', '4교시 · 책임·실행', '40eaa318b14381b2a9f5f4732f2f3b56'),
    ('4-3', '4교시 · 책임·실행', '40eaa318b143818eb684d15ad17fde64'),
    ('4-4', '4교시 · 책임·실행', '40eaa318b1438187953ae13a96730598'),
    ('4-5', '4교시 · 책임·실행', '40eaa318b1438122947dce5a4da3c8d0'),
    ('99', '마무리', '40eaa318b14381ce91e3c2625894d845'),
]
ID2KEY = {pid: key for key, _, pid in PAGES}

COLORS = {'gray': 'gray', 'brown': 'brown', 'orange': 'orange', 'yellow': 'yellow', 'green': 'green',
          'blue': 'blue', 'purple': 'purple', 'pink': 'pink', 'red': 'red'}

MD_ESC = re.compile(r'\\([\\`*_{}\[\]()#+\-.!|~<>$=])')


def page_id(url):
    m = re.search(r'([0-9a-f]{32})', url.replace('-', ''))
    return m.group(1) if m else None


def inline(s):
    """Render one line of inline Notion markdown to HTML."""
    keep = []

    def stash(h):
        keep.append(h)
        return f'\x00{len(keep) - 1}\x00'

    # inline code first (content verbatim)
    s = re.sub(r'`([^`]+)`', lambda m: stash(f'<code>{html.escape(MD_ESC.sub(r"\1", m.group(1)), quote=False)}</code>'), s)
    s = re.sub(r'<code>(.*?)</code>', lambda m: stash(f'<code>{html.escape(MD_ESC.sub(r"\1", m.group(1)), quote=False)}</code>'), s)

    def mention(m):
        url, text = m.group(1), m.group(2)
        pid = page_id(url)
        key = ID2KEY.get(pid)
        label = text or (TITLES.get(key) if key else '') or '페이지'
        label = MD_ESC.sub(r'\1', label)
        if key:
            return stash(f'<a class="mention" href="#{key}" data-page="{key}">📄 {html.escape(label, quote=False)}</a>')
        return stash(f'<span class="mention">{html.escape(label, quote=False)}</span>')

    s = re.sub(r'<mention(?:-page)?\s+url="([^"]+)"\s*>(.*?)</mention(?:-page)?>', mention, s)
    s = re.sub(r'<mention(?:-page)?\s+url="([^"]+)"\s*/>()', mention, s)
    s = re.sub(r'<mention-date[^>]*start="([^"]+)"[^>]*/>', lambda m: stash(html.escape(m.group(1))), s)

    # markdown links
    def link(m):
        text, url = m.group(1), m.group(2)
        if re.fullmatch(r'https?://[A-Z]+\.md/?', url):  # Notion auto-linked file names (DESIGN.md, SKILL.md)
            return stash(inline(text))
        pid = page_id(url) if 'notion' in url else None
        if pid and pid in ID2KEY:
            return stash(f'<a class="mention" href="#{ID2KEY[pid]}">📄 {render_text(text)}</a>')
        return stash(f'<a href="{html.escape(url)}" target="_blank" rel="noopener">{inline(text)}</a>')

    s = re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', link, s)
    # allowed html tags
    s = re.sub(r'<br\s*/?>', lambda m: stash('<br>'), s)
    s = re.sub(r'</?(b|strong|i|em|u|s|del|sup|sub)>', lambda m: stash(m.group(0)), s)
    s = re.sub(r'<span[^>]*color="([a-z_]+)"[^>]*>', lambda m: stash(f'<span class="c-{m.group(1).replace("_background", "_bg")}">'), s)
    s = re.sub(r'</span>', lambda m: stash('</span>'), s)
    s = re.sub(r'<(/?)color[^>]*>', '', s)
    s = render_text(s)
    # bold / italic markdown
    s = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', s)
    s = re.sub(r'(?<![\w*])\*([^*\s][^*]*?)\*(?![\w*])', r'<i>\1</i>', s)
    s = re.sub(r'~~(.+?)~~', r'<s>\1</s>', s)
    for _ in range(3):
        s = re.sub(r'\x00(\d+)\x00', lambda m: keep[int(m.group(1))], s)
    return s


def render_text(s):
    s = MD_ESC.sub(r'\1', s)
    # escape html but keep placeholders
    return html.escape(s, quote=False)


TABLE_SEP = re.compile(r'^\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$')


def split_row(line):
    line = line.strip()
    if line.startswith('|'):
        line = line[1:]
    if line.endswith('|') and not line.endswith('\\|'):
        line = line[:-1]
    cells, cur, i = [], '', 0
    while i < len(line):
        c = line[i]
        if c == '\\' and i + 1 < len(line) and line[i + 1] == '|':
            cur += '|'
            i += 2
            continue
        if c == '|':
            cells.append(cur)
            cur = ''
        else:
            cur += c
        i += 1
    cells.append(cur)
    return [c.strip() for c in cells]


def indent_of(line):
    n = 0
    for ch in line:
        if ch == '\t':
            n += 4
        elif ch == ' ':
            n += 1
        else:
            break
    return n


LIST_RE = re.compile(r'^(\s*)(?:([-*+])|(\d+)[.)])\s+(\[( |x|X)\]\s+)?(.*)$')


def blocks(lines):
    out = []
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        st = line.strip()
        if not st:
            i += 1
            continue
        # code fence
        m = re.match(r'^\s*(```+)\s*([\w+-]*)\s*$', line)
        if m:
            fence = m.group(1)
            lang = m.group(2)
            body = []
            i += 1
            while i < n and not re.match(r'^\s*' + fence + r'\s*$', lines[i]):
                body.append(lines[i])
                i += 1
            i += 1
            # dedent common indent
            ind = min((indent_of(b) for b in body if b.strip()), default=0)
            text = '\n'.join(b[ind:] if len(b) >= ind else b for b in body)
            out.append(f'<div class="code"><button class="copy" type="button">복사</button>'
                       f'<pre><code>{html.escape(text, quote=False)}</code></pre></div>')
            continue
        # callout
        m = re.match(r'^\s*<callout(.*?)>(.*)$', line)
        if m:
            attrs = m.group(1)
            icon = re.search(r'icon="([^"]*)"', attrs)
            color = re.search(r'color="([^"]*)"', attrs)
            inner = []
            rest = m.group(2)
            depth = 1
            if rest.strip():
                if '</callout>' in rest:
                    inner.append(rest.split('</callout>')[0])
                    depth = 0
                else:
                    inner.append(rest)
            i += 1
            while i < n and depth:
                l = lines[i]
                if re.match(r'^\s*<callout', l):
                    depth += 1
                if '</callout>' in l:
                    depth -= 1
                    if depth == 0:
                        before = l.split('</callout>')[0]
                        if before.strip():
                            inner.append(before)
                        i += 1
                        break
                inner.append(l)
                i += 1
            ic = html.escape(icon.group(1)) if icon else '💡'
            col = (color.group(1) if color else 'gray_bg').replace('_background', '_bg')
            out.append(f'<div class="callout c-{col}"><div class="ci">{ic}</div><div class="cb">{blocks(dedent(inner))}</div></div>')
            continue
        # details / toggle
        m = re.match(r'^\s*<details[^>]*>\s*$', line)
        if m:
            i += 1
            summary = ''
            inner = []
            depth = 1
            while i < n:
                l = lines[i]
                sm = re.match(r'^\s*<summary>(.*)</summary>\s*$', l)
                if sm and not summary and depth == 1:
                    summary = sm.group(1)
                    i += 1
                    continue
                if re.match(r'^\s*<details', l):
                    depth += 1
                if re.match(r'^\s*</details>\s*$', l):
                    depth -= 1
                    if depth == 0:
                        i += 1
                        break
                inner.append(l)
                i += 1
            out.append(f'<details class="toggle"><summary>{inline(summary)}</summary><div>{blocks(dedent(inner))}</div></details>')
            continue
        # skip file/image/unknown embeds
        if re.match(r'^\s*<(file|pdf|video|audio|embed|image)\b', st):
            im = re.search(r'source="([^"]+)"', st)
            if st.startswith('<file'):
                from urllib.parse import unquote
                nm = re.search(r'[?&]name=([^&"]+)', st)
                fname = unquote(nm.group(1)) if nm else '첨부 파일'
                out.append(f'<div class="file">📎 {html.escape(fname)} <small>(노션 첨부 파일 · 같은 내용이 이 페이지에 텍스트로 들어 있습니다)</small></div>')
            if st.startswith('<image') and im and im.group(1).startswith('http'):
                out.append(f'<img class="img" src="{html.escape(im.group(1))}" alt="">')
            i += 1
            continue
        if re.match(r'^</?(columns|column|empty-block)\b', st) or st in ('<empty-block/>',):
            i += 1
            continue
        # heading
        m = re.match(r'^(#{1,4})\s+(.*)$', st)
        if m:
            lv = min(len(m.group(1)) + 1, 4)
            out.append(f'<h{lv}>{inline(m.group(2))}</h{lv}>')
            i += 1
            continue
        if re.match(r'^(-{3,}|\*{3,}|_{3,})$', st):
            out.append('<hr>')
            i += 1
            continue
        # table (markdown)
        if st.startswith('|') and i + 1 < n and TABLE_SEP.match(lines[i + 1].strip()):
            head = split_row(st)
            i += 2
            rows = []
            while i < n and lines[i].strip().startswith('|'):
                rows.append(split_row(lines[i]))
                i += 1
            h = '<div class="tbl"><table><thead><tr>' + ''.join(f'<th>{inline(c)}</th>' for c in head) + '</tr></thead><tbody>'
            for r in rows:
                h += '<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in r) + '</tr>'
            out.append(h + '</tbody></table></div>')
            continue
        # html table
        if st.startswith('<table'):
            buf = []
            while i < n:
                buf.append(lines[i])
                if '</table>' in lines[i]:
                    i += 1
                    break
                i += 1
            out.append(html_table('\n'.join(buf)))
            continue
        # quote
        if st.startswith('>'):
            buf = []
            while i < n and lines[i].strip().startswith('>'):
                buf.append(re.sub(r'^\s*>\s?', '', lines[i]))
                i += 1
            out.append(f'<blockquote>{blocks(buf)}</blockquote>')
            continue
        # list
        if LIST_RE.match(line):
            items = []
            while i < n:
                l = lines[i]
                if not l.strip():
                    # blank line inside list: continue if next is list item / indented
                    if i + 1 < n and (LIST_RE.match(lines[i + 1]) or (indent_of(lines[i + 1]) > 0 and lines[i + 1].strip())):
                        i += 1
                        continue
                    break
                lm = LIST_RE.match(l)
                if lm:
                    items.append([indent_of(l), lm, []])
                elif indent_of(l) > 0 and items:
                    items[-1][2].append(l)
                else:
                    break
                i += 1
            out.append(render_list(items))
            continue
        # paragraph
        buf = [st]
        i += 1
        out.append(f'<p>{inline(" ".join(buf))}</p>')
    return '\n'.join(out)


def html_table(src):
    rows = re.findall(r'<tr[^>]*>(.*?)</tr>', src, re.S)
    has_head = 'header-row="true"' in src
    h = '<div class="tbl"><table>'
    for ri, r in enumerate(rows):
        cells = re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', r, re.S)
        tag = 'th' if has_head and ri == 0 else 'td'
        h += '<tr>' + ''.join(f'<{tag}>{inline(c.strip())}</{tag}>' for c in cells) + '</tr>'
    return h + '</table></div>'


def dedent(lines):
    ind = min((indent_of(l) for l in lines if l.strip()), default=0)
    return [l[ind:] if l.strip() else '' for l in lines]


def render_list(items):
    # build nested lists by indent
    html_out = []
    stack = []  # (indent, tag)

    def open_list(ind, tag, cls):
        stack.append((ind, tag))
        html_out.append(f'<{tag}{cls}>')

    for ind, lm, extra in items:
        ordered = lm.group(3) is not None
        task = lm.group(4) is not None
        tag = 'ol' if ordered else 'ul'
        cls = ' class="tasks"' if task else ''
        while stack and ind < stack[-1][0]:
            html_out.append(f'</li></{stack.pop()[1]}>')
        if not stack or ind > stack[-1][0]:
            start = f' start="{lm.group(3)}"' if ordered and lm.group(3) != '1' and not stack else ''
            open_list(ind, tag, cls + start)
        else:
            html_out.append('</li>')
            if stack[-1][1] != tag:
                html_out.append(f'</{stack.pop()[1]}>')
                open_list(ind, tag, cls)
        text = inline(lm.group(6))
        if task:
            checked = ' checked' if (lm.group(5) or '').lower() == 'x' else ''
            text = f'<label><input type="checkbox"{checked}> <span>{text}</span></label>'
        html_out.append(f'<li>{text}')
        if extra:
            html_out.append(blocks(dedent(extra)))
    while stack:
        html_out.append(f'</li></{stack.pop()[1]}>')
    return ''.join(html_out)


TITLES = {}


def load(key):
    raw = (SRC / f'{key}.md').read_text(encoding='utf-8')
    head, _, body = raw.partition('\n---\n')
    meta = {}
    for l in head.splitlines():
        k, _, v = l.partition(':')
        meta[k.strip()] = v.strip()
    return meta, body


def main():
    data = []
    loaded = {}
    for key, group, pid in PAGES:
        meta, body = load(key)
        title = meta.get('TITLE', key)
        title = re.sub(r'^\W+\s', '', title) if title[:1] and not title[:1].isalnum() else title
        TITLES[key] = title
        loaded[key] = (meta, body)
    for key, group, pid in PAGES:
        meta, body = loaded[key]
        data.append({
            'key': key, 'group': group, 'title': TITLES[key], 'icon': meta.get('ICON', '📄'),
            'summary': inline(meta.get('SUMMARY', '')),
            'html': blocks(body.splitlines()),
        })
    tpl = TEMPLATE.read_text(encoding='utf-8')
    payload = json.dumps(data, ensure_ascii=False).replace('</', '<\\/')
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(tpl.replace('/*__DATA__*/[]', payload), encoding='utf-8')
    print(f'{len(data)} pages -> {OUT} ({OUT.stat().st_size // 1024} KB)')


if __name__ == '__main__':
    main()
