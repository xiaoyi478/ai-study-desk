# -*- coding: utf-8 -*-
"""A small, dependency-free Markdown renderer for the local study dashboard.

It intentionally supports the subset of Markdown used by the ai-guide repo and the
personal knowledge base: headings, paragraphs, lists, tables, blockquotes, fenced
code, inline code, links, images, bold/italic, horizontal rules and task lists.
"""

import html
import re

LIST_RE = re.compile(r'^(\s*)([-*+]|\d+[.)])\s+(.*)$')
HEADING_RE = re.compile(r'^(#{1,6})\s+(.*?)\s*#*\s*$')
HR_RE = re.compile(r'^\s*([-*_])(\s*\1){2,}\s*$')
FENCE_RE = re.compile(r'^\s*(```+|~~~+)\s*([\w+#.-]*)\s*$')
QUOTE_RE = re.compile(r'^\s*>\s?(.*)$')
TABLE_SEP_RE = re.compile(r'^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)+\|?\s*$')


def esc(text):
    return html.escape(text, quote=False)


def esc_attr(text):
    return html.escape(text, quote=True)


def strip_markdown(text):
    """Plain-text version of a short markdown string (used for summaries/titles)."""
    text = re.sub(r'<[^>]+>', ' ', text)
    text = html.unescape(text)
    text = re.sub(r'!\[([^\]]*)\]\([^)]*\)', r'\1', text)
    text = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', text)
    text = re.sub(r'<https?://[^>]+>', '', text)
    text = re.sub(r'[`*_~>#|]', '', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


def first_heading(text, fallback=''):
    for line in text.splitlines():
        m = re.match(r'^#\s+(.+?)\s*#*\s*$', line)
        if m:
            return strip_markdown(m.group(1))
    return fallback


def first_paragraph(text, limit=130):
    """Return the first meaningful paragraph after the H1, as plain text."""
    lines = []
    started = False
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith('# '):
            started = True
            continue
        if not started:
            continue
        if not line:
            if lines:
                break
            continue
        if line.startswith(('#', '>', '|', '```', '---', '![')):
            if lines:
                break
            continue
        if line.startswith(('- ', '* ', '1. ')):
            if lines:
                break
            continue
        lines.append(line)
        if sum(len(x) for x in lines) > limit * 2:
            break
    text_out = strip_markdown(' '.join(lines))
    if len(text_out) > limit:
        text_out = text_out[:limit].rstrip() + '…'
    return text_out


class MarkdownRenderer:
    def __init__(self, resolve_link=None, resolve_image=None):
        self.resolve_link = resolve_link or (lambda u: u)
        self.resolve_image = resolve_image or (lambda u: u)
        self.toc = []
        self._counter = 0

    # ---------------------------------------------------------------- inline
    def _anchor(self, href, label_html):
        h = esc_attr(href)
        if re.match(r'^https?://', href, re.I):
            return '<a href="%s" target="_blank" rel="noopener noreferrer">%s</a>' % (h, label_html)
        return '<a href="%s">%s</a>' % (h, label_html)

    def inline(self, text):
        stash = []

        def keep(fragment):
            stash.append(fragment)
            return '\x00%d\x00' % (len(stash) - 1)

        # autolinks <https://...>
        text = re.sub(
            r'<(https?://[^>\s]+)>',
            lambda m: keep(self._anchor(m.group(1), esc(m.group(1)))),
            text,
        )

        # images: ![alt](<url with spaces>) or ![alt](url)
        def img_repl(m):
            alt = m.group(1)
            url = m.group(2) or m.group(3) or ''
            resolved = self.resolve_image(url)
            if not resolved:
                return keep(esc(alt))
            tag = (
                '<img src="%s" alt="%s" loading="lazy" '
                'onerror="this.style.display=\'none\'">'
                % (esc_attr(resolved), esc_attr(alt))
            )
            return keep(tag)

        text = re.sub(r'!\[([^\]]*)\]\((?:<([^>]+)>|([^)\s]+))\)', img_repl, text)

        # links: [label](<url with spaces>) or [label](url)
        def link_repl(m):
            label = m.group(1)
            url = m.group(2) or m.group(3) or ''
            resolved = self.resolve_link(url)
            if not resolved:
                return keep(esc(label))
            return keep(self._anchor(resolved, self.inline(label)))

        text = re.sub(r'\[([^\]]+)\]\((?:<([^>]+)>|([^)\s]+))\)', link_repl, text)

        # inline code
        text = re.sub(
            r'`([^`\n]+)`',
            lambda m: keep('<code>%s</code>' % esc(m.group(1))),
            text,
        )

        text = esc(text)
        text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
        text = re.sub(r'__(.+?)__', r'<strong>\1</strong>', text)
        text = re.sub(r'(?<!\*)\*([^*\n]+)\*(?!\*)', r'<em>\1</em>', text)
        text = re.sub(r'~~(.+?)~~', r'<del>\1</del>', text)

        def restore(m):
            idx = int(m.group(1))
            return stash[idx] if idx < len(stash) else ''

        return re.sub(r'\x00(\d+)\x00', restore, text)

    # ---------------------------------------------------------------- blocks
    def render(self, text):
        text = text.replace('\r\n', '\n').replace('\r', '\n')
        if text.startswith('---\n'):
            m = re.match(r'^---\n.*?\n---\n', text, re.S)
            if m:
                text = text[m.end():]
        return self._blocks(text.split('\n'))

    def _blocks(self, lines):
        out = []
        i = 0
        n = len(lines)
        while i < n:
            line = lines[i]
            if not line.strip():
                i += 1
                continue

            # fenced code
            m = FENCE_RE.match(line)
            if m:
                fence = m.group(1)[0] * 3
                lang = m.group(2)
                i += 1
                code_lines = []
                while i < n and not re.match(r'^\s*' + re.escape(fence) + r'+', lines[i]):
                    code_lines.append(lines[i])
                    i += 1
                i += 1  # skip closing fence
                cls = ' class="language-%s"' % esc_attr(lang) if lang else ''
                out.append(
                    '<pre><code%s>%s</code></pre>' % (cls, esc('\n'.join(code_lines)))
                )
                continue

            # html comments
            if line.strip().startswith('<!--'):
                while i < n and '-->' not in lines[i]:
                    i += 1
                i += 1
                continue

            # headings
            m = HEADING_RE.match(line)
            if m:
                level = len(m.group(1))
                raw = m.group(2)
                self._counter += 1
                hid = 'h-%d' % self._counter
                content = self.inline(raw)
                out.append('<h%d id="%s">%s</h%d>' % (level, hid, content, level))
                if level in (2, 3):
                    plain = strip_markdown(raw)
                    if plain:
                        self.toc.append((level, hid, plain))
                i += 1
                continue

            # horizontal rule
            if HR_RE.match(line):
                out.append('<hr>')
                i += 1
                continue

            # table
            if '|' in line and i + 1 < n and TABLE_SEP_RE.match(lines[i + 1]):
                table_lines = []
                while i < n and lines[i].strip() and '|' in lines[i]:
                    table_lines.append(lines[i])
                    i += 1
                out.append(self._table(table_lines))
                continue

            # blockquote
            if QUOTE_RE.match(line):
                quote_lines = []
                while i < n and QUOTE_RE.match(lines[i]):
                    quote_lines.append(QUOTE_RE.match(lines[i]).group(1))
                    i += 1
                inner = self._blocks(quote_lines)
                out.append('<blockquote>%s</blockquote>' % inner)
                continue

            # list
            if LIST_RE.match(line):
                html_list, i = self._list(lines, i)
                out.append(html_list)
                continue

            # paragraph
            para = []
            while i < n:
                cur = lines[i]
                if not cur.strip():
                    break
                if para and (
                    HEADING_RE.match(cur)
                    or FENCE_RE.match(cur)
                    or HR_RE.match(cur)
                    or QUOTE_RE.match(cur)
                    or LIST_RE.match(cur)
                    or ('|' in cur and i + 1 < n and TABLE_SEP_RE.match(lines[i + 1]))
                ):
                    break
                para.append(cur)
                i += 1
            out.append('<p>%s</p>' % self.inline('\n'.join(para)).replace('\n', '<br>'))
        return '\n'.join(out)

    def _table(self, lines):
        def cells(row):
            row = row.strip()
            if row.startswith('|'):
                row = row[1:]
            if row.endswith('|'):
                row = row[:-1]
            return [c.strip() for c in row.split('|')]

        header = cells(lines[0])
        rows = [cells(x) for x in lines[2:]]
        out = ['<div class="table-wrap"><table><thead><tr>']
        out.extend('<th>%s</th>' % self.inline(c) for c in header)
        out.append('</tr></thead><tbody>')
        for row in rows:
            out.append('<tr>')
            for idx in range(len(header)):
                c = row[idx] if idx < len(row) else ''
                out.append('<td>%s</td>' % self.inline(c))
            out.append('</tr>')
        out.append('</tbody></table></div>')
        return ''.join(out)

    def _list(self, lines, i):
        out = []
        stack = []  # (indent, tag)
        last_li = None
        n = len(lines)
        while i < n:
            line = lines[i]
            if not line.strip():
                j = i + 1
                while j < n and not lines[j].strip():
                    j += 1
                if j < n and LIST_RE.match(lines[j]):
                    i = j
                    continue
                break
            m = LIST_RE.match(line)
            if not m:
                if last_li is not None and (line.startswith('  ') or line.startswith('\t')):
                    out[last_li] += '<br>' + self.inline(line.strip())
                    i += 1
                    continue
                break
            indent = len(m.group(1).replace('\t', '    '))
            marker = m.group(2)
            tag = 'ol' if marker[0].isdigit() else 'ul'
            content = self.inline(self._taskbox(m.group(3)))
            if not stack:
                stack.append((indent, tag))
                out.append('<%s>' % tag)
            else:
                cur_indent, cur_tag = stack[-1]
                if indent > cur_indent + 1:
                    stack.append((indent, tag))
                    out.append('<%s>' % tag)
                elif indent < cur_indent - 1:
                    while len(stack) > 1 and indent < stack[-1][0] - 1:
                        out.append('</%s>' % stack.pop()[1])
                    if stack and tag != stack[-1][1]:
                        out.append('</%s>' % stack.pop()[1])
                        stack.append((indent, tag))
                        out.append('<%s>' % tag)
                elif tag != cur_tag:
                    out.append('</%s>' % stack.pop()[1])
                    stack.append((indent, tag))
                    out.append('<%s>' % tag)
            out.append('<li>%s</li>' % content)
            last_li = len(out) - 1
            i += 1
        while stack:
            out.append('</%s>' % stack.pop()[1])
        return ''.join(out), i

    @staticmethod
    def _taskbox(text):
        text = re.sub(r'^\[ \]\s+', '☐ ', text)
        text = re.sub(r'^\[[xX]\]\s+', '☑ ', text)
        return text
