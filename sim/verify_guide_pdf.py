#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""/sim/ 출자안내서 모달의 3호 전체 PDF(7p) 블록 검증.

    PLAYWRIGHT_BROWSERS_PATH=/workspace/.cache/ms-playwright \
    LD_LIBRARY_PATH=/workspace/.libs/root/usr/lib/x86_64-linux-gnu python3 verify_guide_pdf.py [url]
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
  const de = document.documentElement, bad = [];
  document.querySelectorAll('body *').forEach(el => { const r = el.getBoundingClientRect();
    if (r.width > 0 && (r.right > de.clientWidth + 2 || r.left < -2)) {
      const c = (el.className || '').toString();
      if (!/br-sprite/.test(c)) bad.push(el.tagName + '.' + c.slice(0, 28)); } });
  const block = document.querySelector('#docGuide .guide-pdf');
  const btns = [...document.querySelectorAll('#docGuide .guide-pdf__btn')];
  const wrapped = el => { const r = document.createRange(); r.selectNodeContents(el);
    return [...r.getClientRects()].filter(x => x.width > 1).length > 2; }; /* 아이콘 svg 포함 */
  const modal = document.querySelector('#docModal');
  const body = modal.querySelector('.modal__body');
  const gImg = [...document.querySelectorAll('#docGuide .doc img')];
  return {
    hasBlock: !!block,
    block: block ? box(block) : null,
    title: (document.querySelector('#docModalTitle') || {}).textContent,
    head: box(modal.querySelector('.modal__head')),
    btns: btns.map(a => ({text: a.textContent.trim().replace(/\s+/g, ' '),
        href: a.getAttribute('href'), download: a.getAttribute('download'),
        target: a.getAttribute('target'), rel: a.getAttribute('rel'),
        ...box(a), font: getComputedStyle(a).fontSize, wrapped: wrapped(a)})),
    docImgs: gImg.map(i => ({src: i.getAttribute('src'), nw: i.naturalWidth, nh: i.naturalHeight,
        ...box(i)})),
    modalBody: {scrollW: body.scrollWidth, clientW: body.clientWidth},
    pageOverflow: {scrollW: de.scrollWidth, vw: de.clientWidth, bad: bad.slice(0, 6)}
  };
}"""


def show(tag, s):
    print('\n==', tag, '|', s['title'])
    print('  PDF 블록:', s['block'])
    for b in s['btns']:
        print('   %-12s w=%3d h=%3d x=%3d y=%3d font=%s 줄바꿈=%s\n      href=%s download=%s target=%s'
              % (b['text'], b['w'], b['h'], b['x'], b['y'], b['font'], b['wrapped'],
                 b['href'], b['download'], b['target']))
    print('  이미지:', [(i['src'], '%dx%d' % (i['nw'], i['nh'])) for i in s['docImgs']])
    print('  모달 본문 가로:', s['modalBody'], '| 페이지 가로:', s['pageOverflow'])


def main():
    with sync_playwright() as p:
        b = p.chromium.launch()
        errs = []
        ctx = b.new_context(viewport={'width': 1440, 'height': 950})
        page = ctx.new_page()
        page.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        page.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        page.goto(URL, wait_until='networkidle')
        page.click('[data-modal="guide"]')
        page.wait_for_timeout(700)
        show('PC 1440', page.evaluate(READ))
        page.screenshot(path=os.path.join(OUT, 'guidepdf-pc.png'))
        page.screenshot(path=os.path.join(OUT, 'guidepdf-pc-block.png'),
                        clip=page.evaluate("() => { const r = document.querySelector('#docGuide .guide-pdf').getBoundingClientRect();\n"
                                           "return {x: r.x, y: r.y, width: r.width, height: r.height}; }"))

        # 전체 PDF 열기 → 새 탭(popup) 열리는지
        with ctx.expect_page() as pi:
            page.click('#docGuide .guide-pdf__btn--open')
        pop = pi.value
        try:
            pop.wait_for_load_state('domcontentloaded', timeout=5000)
        except Exception:
            pass          # 크로미움 내장 PDF 뷰어는 load 이벤트를 주지 않습니다
        print('  새 탭 URL:', pop.url)
        pop.close()
        ctx.close()

        for w, h in ((430, 900), (390, 844), (360, 780), (320, 700)):
            mctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2,
                                 is_mobile=True, has_touch=True)
            pg = mctx.new_page()
            pg.goto(URL, wait_until='networkidle')
            pg.click('[data-modal="guide"]')
            pg.wait_for_timeout(700)
            show('MO %d' % w, pg.evaluate(READ))
            pg.screenshot(path=os.path.join(OUT, 'guidepdf-m%d.png' % w))
            mctx.close()
        b.close()
        print('\nconsole errors:', errs[:5] or 'none')
    print('shots →', OUT)


if __name__ == '__main__':
    main()
