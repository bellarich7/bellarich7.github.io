#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""/sim/ 히어로 버튼 재배치(출자 신청 위·자료 버튼 2개 아래 1:1) + 문서자료 모달 PPT 삭제 검증.

    PLAYWRIGHT_BROWSERS_PATH=/workspace/.cache/ms-playwright \
    LD_LIBRARY_PATH=/workspace/.libs/root/usr/lib/x86_64-linux-gnu python3 verify_hero_1130.py [url]
"""
import os
import sys
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
URL = sys.argv[1] if len(sys.argv) > 1 else 'file://' + os.path.join(ROOT, 'index.html')
OUT = os.path.join(ROOT, 'shots')
os.makedirs(OUT, exist_ok=True)

READ = r"""() => {
  const box = el => { const r = el.getBoundingClientRect(); return {x: Math.round(r.x), y: Math.round(r.y),
      w: Math.round(r.width), h: Math.round(r.height), r: Math.round(r.right), b: Math.round(r.bottom)}; };
  const acts = [...document.querySelectorAll('.hero__acts > *')];
  const de = document.documentElement, bad = [];
  document.querySelectorAll('body *').forEach(el => { const r = el.getBoundingClientRect();
    if (r.width > 0 && (r.right > de.clientWidth + 2 || r.left < -2)) {
      const c = (el.className || '').toString();
      if (!/br-sprite/.test(c)) bad.push(el.tagName + '.' + c.slice(0, 28)); } });
  const gh = [...document.querySelectorAll('.hero__ghost')];
  const rangeW = el => { const r = document.createRange(); r.selectNodeContents(el);
      return Math.round(r.getBoundingClientRect().width); };
  const wrapped = el => { const r = document.createRange(); r.selectNodeContents(el);
      const tops = new Set([...r.getClientRects()].filter(x => x.width > 1).map(x => Math.round(x.top)));
      return tops.size > 1; };
  return {
    order: acts.map(a => (a.className.includes('hero__cta') ? 'CTA:' : 'GHOST:') + a.textContent.trim().replace(/\s+/g,' ')),
    boxes: acts.map(a => ({cls: a.className, ...box(a)})),
    ghost: gh.map(g => { const cs = getComputedStyle(g);
        return {t: g.textContent.trim().replace(/\s+/g,' '), ...box(g), font: cs.fontSize,
          textW: rangeW(g),
          innerW: g.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight),
          wrapped: wrapped(g)}; }),
    innerW: Math.round(document.querySelector('.hero__in').getBoundingClientRect().width),
    ctaText: (document.querySelector('.hero__cta') || {}).textContent,
    overflow: {scrollW: de.scrollWidth, vw: de.clientWidth, bad: bad.slice(0, 6)},
    docSecs: [...document.querySelectorAll('#docDocs .doc-sec__h')].map(h => h.textContent.trim().replace(/\s+/g,' ')),
    ppt: (document.querySelector('#docModal').innerHTML.match(/PPT/g) || []).length
  };
}"""


def show(tag, s):
    print('\n==', tag, '| hero__in 폭', s['innerW'])
    print('  버튼 순서 :', s['order'])
    for b in s['boxes']:
        print('   ', b['cls'][:9].ljust(9), 'x=%4d y=%4d w=%4d h=%3d right=%4d bottom=%4d'
              % (b['x'], b['y'], b['w'], b['h'], b['r'], b['b']))
    for g in s['ghost']:
        print('  ghost: %-26s | w=%d h=%d font=%s | 글자 %d / 안쪽 %d | 줄바꿈=%s'
              % (g['t'], g['w'], g['h'], g['font'], g['textW'], g['innerW'], g['wrapped']))
    print('  overflow  :', s['overflow'])
    print('  문서자료 섹션:', s['docSecs'], '| 모달 내 PPT 문자열:', s['ppt'])


def main():
    with sync_playwright() as p:
        b = p.chromium.launch()
        errs = []
        ctx = b.new_context(viewport={'width': 1440, 'height': 950})
        page = ctx.new_page()
        page.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        page.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        page.goto(URL, wait_until='networkidle')
        page.wait_for_timeout(400)
        show('PC 1440', page.evaluate(READ))
        page.screenshot(path=os.path.join(OUT, 'hero1130-pc.png'), clip={'x': 0, 'y': 0, 'width': 1440, 'height': 640})
        page.click('[data-modal="docs"]')
        page.wait_for_timeout(400)
        s2 = page.evaluate(READ)
        print('  모달 열린 뒤 문서자료 섹션:', s2['docSecs'], '| PPT:', s2['ppt'])
        page.screenshot(path=os.path.join(OUT, 'docs1130-pc.png'))
        page.keyboard.press('Escape')
        page.wait_for_timeout(200)
        ctx.close()

        for w, h in ((430, 900), (390, 844), (360, 780), (320, 700)):
            mctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2,
                                 is_mobile=True, has_touch=True)
            pg = mctx.new_page()
            pg.goto(URL, wait_until='networkidle')
            pg.wait_for_timeout(400)
            show('MO %d' % w, pg.evaluate(READ))
            pg.screenshot(path=os.path.join(OUT, 'hero1130-m%d.png' % w),
                          clip={'x': 0, 'y': 0, 'width': w, 'height': min(h, 700)})
            if w == 390:
                pg.click('[data-modal="docs"]')
                pg.wait_for_timeout(400)
                pg.screenshot(path=os.path.join(OUT, 'docs1130-m390.png'))
            mctx.close()
        b.close()
        print('\nconsole errors:', errs[:5] or 'none')
    print('shots →', OUT)


if __name__ == '__main__':
    main()
