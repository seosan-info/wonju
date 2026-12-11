#!/usr/bin/env python3
"""guide/index.html 에 '대표 이름 전체 색인'을 넣는다.

사이트에 실제로 들어 있는 이름만 쓴다(없는 업종·맛집 같은 허위 키워드 0건).
index.html 의 const DATA 와 data-clinic.js 를 읽어 만든다.
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / 'guide' / 'index.html'


def js_object(src, marker='const DATA'):
    i = src.index(marker)
    start = src.index('{', src.index('=', i))
    depth = 0
    instr = esc = False
    for j in range(start, len(src)):
        c = src[j]
        if instr:
            if esc:
                esc = False
            elif c == '\\':
                esc = True
            elif c == '"':
                instr = False
            continue
        if c == '"':
            instr = True
        elif c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                return json.loads(src[start:j + 1])
    raise ValueError('DATA not found')


def clinic_list(src):
    out = []
    for m in re.finditer(r'<script src="([^"]*data-[^"]+\.js)"', src):
        f = ROOT / m.group(1)
        if not f.is_file():
            continue
        js = f.read_text(encoding='utf-8')
        i = js.index('[')
        depth = 0
        instr = esc = False
        for j in range(i, len(js)):
            c = js[j]
            if instr:
                if esc:
                    esc = False
                elif c == '\\':
                    esc = True
                elif c == '"':
                    instr = False
                continue
            if c == '"':
                instr = True
            elif c == '[':
                depth += 1
            elif c == ']':
                depth -= 1
                if depth == 0:
                    out = json.loads(js[i:j + 1])
                    break
    return out


def esc(s):
    return html.escape('' if s is None else str(s), quote=True)


def fmt(n):
    return f'{n:,}'


def main():
    src = (ROOT / 'index.html').read_text(encoding='utf-8')
    data = js_object(src)
    places = data.get('places') or []
    clinic = clinic_list(src)
    HERE = 'guide/index.html 의 색인 자리'
    groups = [
        ('병의원·약국', 'hospital/', [p.get('n') for p in clinic + places if p.get('g') in ('clinic', 'pharm')]),
        ('마트·편의', 'mart/', [p.get('n') for p in places if str(p.get('g', '')).startswith('mart_')]),
        ('운동·체육', 'sports/', [p.get('n') for p in places if str(p.get('g', '')).startswith('fit_')]),
        ('놀이터·키즈', 'kids/', [p.get('n') for p in places if str(p.get('g', '')).startswith('park_')]),
        ('아이 나들이', 'trip/', [k.get('n') for k in (data.get('kids') or [])]),
        ('축제·공연', 'event/', [e.get('name') for e in (data.get('events') or [])]),
        ('할인 브랜드', 'deal/', [b.get('name') for b in ((data.get('deals') or {}).get('brands') or [])]),
    ]
    parts = [
        '<h2 id="name-index">대표 이름 전체 색인</h2>',
        '<p class="note">원주시 생활정보에 실제로 들어 있는 이름을 주제별로 모두 적었습니다. '
        '제목을 누르면 그 목록으로 이동합니다. 주소·전화·영업시간은 각 목록에 있습니다.</p>',
    ]
    total = 0
    for label, page, names in groups:
        names = [str(n).strip() for n in names if n and str(n).strip()]
        names = list(dict.fromkeys(names))
        if not names:
            continue
        total += len(names)
        parts.append(
            f'<h3><a href="{page}">{esc(label)}</a> <span class="n">{fmt(len(names))}</span></h3>')
        parts.append('<p class="note">' + esc(' · '.join(names)) + '</p>')
    parts.append(f'<p class="note">위 목록을 모두 합치면 이름 <b>{fmt(total)}개</b>입니다. '
                 '이 색인은 실제 수록 자료에서만 만들었습니다.</p>')
    section = '\n'.join(parts)

    page = PAGE.read_text(encoding='utf-8')
    page = re.sub(r'<h2 id="name-index">.*?</main>', '</main>', page, flags=re.S) if 'id="name-index"' in page else page
    if '</main>' not in page:
        sys.exit('main 태그를 찾지 못했습니다')
    page = page.replace('</main>', section + '\n</main>', 1)
    PAGE.write_text(page, encoding='utf-8')
    print('index section written:', total, 'names,', len(page), 'bytes')


if __name__ == '__main__':
    main()
