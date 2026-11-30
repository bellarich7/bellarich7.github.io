#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""/sim/ 히어로 — 제목 줄 오른쪽 끝 '출자 신청하기' + 아래 2버튼(출자안내서·문서자료) 검증.

    PLAYWRIGHT_BROWSERS_PATH=/workspace/.cache/ms-playwright \
    LD_LIBRARY_PATH=/workspace/.libs/root/usr/lib/x86_64-linux-gnu python3 verify_hero_cta_1130.py [url]
"""
import os
import sys

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
URL = sys.argv[1] if len(sys.argv) > 1 else 'file://' + os.path.join(ROOT, 'index.html')
OUT = os.path.join(ROOT, 'shots')
os.makedirs(OUT, exist_ok=True)

READ = r"""() => {
  const box = el => { const r = el.getBoundingClientRect();
    return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width),
            h: Math.round(r.height), r: Math.round(r.right), b: Math.round(r.bottom)}; };
  const inner = document.querySelector('.hero__in');
  const h1 = document.querySelector('.hero h1');
  const cta = document.querySelector('.hero__cta');
  const acts = [...document.querySelectorAll('.hero__acts > *')];
  const de = document.documentElement, bad = [];
  document.querySelectorAll('body *').forEach(el => { const r = el.getBoundingClientRect();
    if (r.width > 0 && (r.right > de.clientWidth + 2 || r.left < -2)) {
      const c = (el.className || '').toString();
      if (!/br-sprite/.test(c)) bad.push(el.tagName + '.' + c.slice(0, 28)); } });
  const lineCount = el => { const r = document.createRange(); r.selectNodeContents(el);
    return [...r.getClientRects()].filter(x => x.width > 1).length; };
  return {
    inner: box(inner), h1: box(h1), h1Font: getComputedStyle(h1).fontSize, h1Lines: lineCount(h1),
    cta: box(cta), ctaFont: getComputedStyle(cta).fontSize,
    ctaRightGap: Math.round(inner.getBoundingClientRect().right - cta.getBoundingClientRect().right),
    sameRow: cta.getBoundingClientRect().top < h1.getBoundingClientRect().bottom - 4,
    acts: acts.map(a => ({t: a.textContent.trim().replace(/\s+/g, ' '), ...box(a),
                          font: getComputedStyle(a).fontSize})),
    actsRow: acts.length === 2 ? Math.abs(acts[0].getBoundingClientRect().top - acts[1].getBoundingClientRect().top) < 1 : false,
    overflow: {scrollW: de.scrollWidth, vw: de.clientWidth, bad: bad.slice(0, 6)}
  };
}"""


def show(tag, s):
    print('\n==', tag)
    print('  hero__in :', s['inner'])
    print('  h1       :', s['h1'], 'font', s['h1Font'], '줄수', s['h1Lines'])
    print('  CTA      :', s['cta'], 'font', s['ctaFont'], '| 오른쪽 여백', s['ctaRightGap'],
          '| 제목과 같은 줄', s['sameRow'])
    for a in s['acts']:
        print('   %-12s w=%3d h=%2d x=%3d y=%3d font=%s' % (a['t'], a['w'], a['h'], a['x'], a['y'], a['font']))
    print('  버튼 한 줄:', s['actsRow'], '| 가로:', s['overflow'])


def main():
    with sync_playwright() as p:
        b = p.chromium.launch()
        errs = []
        for w, h, dsf, mobile in ((1440, 950, 1, False), (1024, 900, 1, False), (768, 900, 1, False),
                                  (430, 900, 2, True), (390, 844, 2, True), (360, 780, 2, True),
                                  (320, 700, 2, True)):
            ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=dsf,
                                is_mobile=mobile, has_touch=mobile)
            pg = ctx.new_page()
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
            pg.goto(URL, wait_until='networkidle')
            pg.wait_for_timeout(300)
            show('%s %d' % ('MO' if mobile else 'PC', w), pg.evaluate(READ))
            pg.screenshot(path=os.path.join(OUT, 'herocta-%d.png' % w),
                          clip={'x': 0, 'y': 0, 'width': w, 'height': min(h, 620)})
            ctx.close()
        b.close()
        print('\nconsole errors:', errs[:5] or 'none')


if __name__ == '__main__':
    main()
