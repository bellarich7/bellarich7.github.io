#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""/sim/ 히어로에서 제목 옆 '출자 신청하기' 버튼을 뺀 결과 확인(로컬/라이브 공용).

    PLAYWRIGHT_BROWSERS_PATH=/workspace/.cache/ms-playwright \
    LD_LIBRARY_PATH=/workspace/.libs/root/usr/lib/x86_64-linux-gnu \
    python3 verify_nocta_1130.py [url]
"""
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = sys.argv[1] if len(sys.argv) > 1 else 'file://' + os.path.join(HERE, 'index.html')
TAG = sys.argv[2] if len(sys.argv) > 2 else 'local'
OUT = os.path.join(HERE, 'shots', 'nocta-' + TAG)
os.makedirs(OUT, exist_ok=True)

READ = r"""() => {
  const box = el => { const r = el.getBoundingClientRect();
    return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width),
            h: Math.round(r.height), r: Math.round(r.right), b: Math.round(r.bottom)}; };
  const h1 = document.querySelector('.hero h1');
  const rg = document.createRange(); rg.selectNodeContents(h1);
  const rects = [...rg.getClientRects()].filter(x => x.width > 1);
  const rows = [];
  rects.forEach(x => { const row = rows.find(r => Math.abs(r.top - x.top) <= 3);
    if (row) { row.top = Math.min(row.top, x.top); row.bottom = Math.max(row.bottom, x.bottom);
               row.left = Math.min(row.left, x.left); row.right = Math.max(row.right, x.right); }
    else rows.push({top: x.top, bottom: x.bottom, left: x.left, right: x.right}); });
  const btns = [...document.querySelectorAll('.hero__acts .hero__btn')].map(b => box(b));
  const apply = document.querySelector('.apply__btn');
  const de = document.documentElement, bad = [];
  document.querySelectorAll('body *').forEach(el => { const r = el.getBoundingClientRect();
    if (r.width > 0 && (r.right > de.clientWidth + 2 || r.left < -2)) {
      const cl = (el.className || '').toString();
      if (!/br-sprite/.test(cl)) bad.push(el.tagName + '.' + cl.slice(0, 24)); } });
  return {
    hasHeroCta: !!document.querySelector('.hero__cta'),
    hasBrk: !!document.querySelector('.hero__brk'),
    h1: box(h1),
    h1Lines: rows.map(r => ({top: Math.round(r.top), bottom: Math.round(r.bottom),
                             left: Math.round(r.left), right: Math.round(r.right)})),
    h1Text: h1.textContent.trim().replace(/\s+/g, ' '),
    btns, btnTexts: [...document.querySelectorAll('.hero__acts .hero__btn')].map(b => b.textContent.trim().replace(/\s+/g, ' ')),
    apply: apply ? box(apply) : null,
    applyText: apply ? apply.textContent.trim().replace(/\s+/g, ' ') : null,
    hero: box(document.querySelector('.hero')),
    sub: box(document.querySelector('.hero__sub')),
    overflow: {scrollW: de.scrollWidth, vw: de.clientWidth, bad: bad.slice(0, 5)}
  };
}"""

WIDTHS = [(1440, 950), (1280, 900), (1024, 860), (768, 900), (600, 900), (430, 900), (390, 844), (360, 780), (320, 720)]

with sync_playwright() as p:
    b = p.chromium.launch()
    errs = []
    res = {}
    for w, h in WIDTHS:
        mobile = w <= 430
        ctx = b.new_context(viewport={'width': w, 'height': h},
                            device_scale_factor=2 if mobile else 1,
                            is_mobile=mobile, has_touch=mobile)
        pg = ctx.new_page()
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        pg.goto(URL, wait_until='networkidle')
        pg.wait_for_timeout(600)
        d = pg.evaluate(READ)
        res[w] = d
        same_row = len(d['btns']) == 2 and abs(d['btns'][0]['y'] - d['btns'][1]['y']) <= 2
        print('\n== %d  (hero cta=%s / brk=%s)' % (w, d['hasHeroCta'], d['hasBrk']))
        print('   h1   :', d['h1Text'], '| lines:', len(d['h1Lines']), d['h1Lines'], 'font-box h=%d' % d['h1']['h'])
        print('   2btn :', same_row, [(x['w'], x['h']) for x in d['btns']], d['btnTexts'])
        print('   apply:', d['applyText'], d['apply'])
        print('   over :', d['overflow'])
        if w in (1440, 390):
            pg.screenshot(path=os.path.join(OUT, 'hero-%d.png' % w),
                          clip={'x': 0, 'y': 0, 'width': w, 'height': min(h, 470)})
        if w == 390:
            pg.screenshot(path=os.path.join(OUT, 'full-390.png'), full_page=True)
        ctx.close()
    b.close()
    print('\nconsole errors:', errs[:5] or 'none')
    ok = all(not res[w]['hasHeroCta'] and not res[w]['hasBrk'] for w in res)
    print('hero cta removed at every width:', ok)
    print('shots →', OUT)
