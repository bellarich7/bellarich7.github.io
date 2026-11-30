#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""/sim/ 히어로 제목·문구 변경 + 3버튼 한 줄 동일 크기 검증.

    PLAYWRIGHT_BROWSERS_PATH=/workspace/.cache/ms-playwright \\
    LD_LIBRARY_PATH=/workspace/.libs/root/usr/lib/x86_64-linux-gnu python3 verify_hero_labels_1130.py [url]
"""
import os
import sys
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
URL = sys.argv[1] if len(sys.argv) > 1 else 'file://' + os.path.join(ROOT, 'index.html')
OUT = os.path.join(ROOT, 'shots')
os.makedirs(OUT, exist_ok=True)

READ = r"""() => {
  const box = el => { const r = el.getBoundingClientRect(); return {x:+(r.x).toFixed(1), y:+(r.y).toFixed(1),
      w:+(r.width).toFixed(2), h:+(r.height).toFixed(2), r:+(r.right).toFixed(1), b:+(r.bottom).toFixed(1)}; };
  const acts = [...document.querySelectorAll('.hero__acts > *')];
  const de = document.documentElement, bad = [];
  document.querySelectorAll('body *').forEach(el => { const r = el.getBoundingClientRect();
    if (r.width > 0 && (r.right > de.clientWidth + 2 || r.left < -2)) {
      const c = (el.className || '').toString();
      if (!/br-sprite/.test(c)) bad.push(el.tagName + '.' + c.slice(0, 28)); } });
  const lines = el => {   // 텍스트가 몇 줄로 그려지는지
    const rg = document.createRange(); rg.selectNodeContents(el);
    const ys = [...rg.getClientRects()].filter(x => x.width > 1).map(x => Math.round(x.top));
    return [...new Set(ys)].length;
  };
  const h1 = document.querySelector('.hero h1');
  const btn = acts.map(a => { const cs = getComputedStyle(a);
    const rg = document.createRange(); rg.selectNodeContents(a);
    const tw = Math.max(...[...rg.getClientRects()].filter(x => x.width > 1).map(x => x.width));
    return {t: a.textContent.trim().replace(/\s+/g, ' '), ...box(a), font: cs.fontSize,
            lines: lines(a), textW: +tw.toFixed(1),
            innerW: +(a.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight)).toFixed(1),
            scrollW: a.scrollWidth, clientW: a.clientWidth}; });
  return {
    title: document.title,
    og: (document.querySelector('meta[property="og:title"]') || {}).content,
    tw: (document.querySelector('meta[name="twitter:title"]') || {}).content,
    h1: h1.textContent.trim().replace(/\s+/g, ' '),
    h1box: {...box(h1), font: getComputedStyle(h1).fontSize, lines: lines(h1)},
    sub: document.querySelector('.hero__sub').textContent.trim().replace(/\s+/g, ' '),
    subbox: box(document.querySelector('.hero__sub')),
    btn,
    overflow: {scrollW: de.scrollWidth, vw: de.clientWidth, bad: bad.slice(0, 6)},
    modalTitles: [...document.querySelectorAll('[data-modal]')].map(b => b.getAttribute('data-modal'))
  };
}"""


def show(tag, s):
    print('\n==', tag)
    print('  <title>      :', s['title'])
    print('  og:title     :', s['og'])
    print('  tw:title     :', s['tw'])
    print('  h1           :', repr(s['h1']), '| %s | %d줄 | y=%s h=%s' % (s['h1box']['font'], s['h1box']['lines'], s['h1box']['y'], s['h1box']['h']))
    print('  sub          :', s['sub'])
    print('  sub box      : y=%s h=%s' % (s['subbox']['y'], s['subbox']['h']))
    for b in s['btn']:
        print('   %-12s x=%6s y=%6s w=%7.2f h=%6.2f | font=%s | 줄=%d 글자폭=%s 안쪽=%s | scroll/client=%d/%d'
              % (b['t'], b['x'], b['y'], b['w'], b['h'], b['font'], b['lines'], b['textW'], b['innerW'], b['scrollW'], b['clientW']))
    bs = s['btn']
    if len(bs) == 3:
        same_w = max(b['w'] for b in bs) - min(b['w'] for b in bs)
        same_h = max(b['h'] for b in bs) - min(b['h'] for b in bs)
        same_y = max(b['y'] for b in bs) - min(b['y'] for b in bs)
        print('  Δ너비=%.2f Δ높이=%.2f Δy=%.1f | 한줄=%s | 순서=%s'
              % (same_w, same_h, same_y, all(b['lines'] == 1 for b in bs), [b['t'] for b in bs]))
    print('  overflow     :', s['overflow'])
    print('  모달 키      :', s['modalTitles'])


def main():
    sizes = [(1440, 950), (1024, 900), (768, 900), (430, 900), (390, 900), (360, 900), (320, 900)]
    with sync_playwright() as p:
        b = p.chromium.launch()
        errs = []
        for w, h in sizes:
            ctx = b.new_context(viewport={'width': w, 'height': h},
                                device_scale_factor=2 if w <= 430 else 1,
                                is_mobile=(w <= 430), has_touch=(w <= 430))
            page = ctx.new_page()
            page.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
            page.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
            page.goto(URL, wait_until='networkidle')
            page.wait_for_timeout(400)
            s = page.evaluate(READ)
            show('%d' % w, s)
            clip_h = 620 if w >= 1024 else (470 if w <= 430 else 560)
            page.screenshot(path=os.path.join(OUT, 'herofix-%d.png' % w),
                            clip={'x': 0, 'y': 0, 'width': w, 'height': clip_h})
            ctx.close()
        print('\n콘솔/페이지 오류:', errs if errs else '없음')
        b.close()


if __name__ == '__main__':
    main()
