#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""/sim/ 자료실 모달 검증 — 히어로 버튼 3개·안내서 이미지·PPT 준비 상태.

    PLAYWRIGHT_BROWSERS_PATH=/workspace/.cache/ms-playwright \
    LD_LIBRARY_PATH=/workspace/.libs/root/usr/lib/x86_64-linux-gnu python3 verify_docs.py [url]
"""
import os
import sys
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
URL = sys.argv[1] if len(sys.argv) > 1 else 'file://' + os.path.join(ROOT, 'index.html')
OUT = os.path.join(ROOT, 'shots')
os.makedirs(OUT, exist_ok=True)


def state(page):
    return page.evaluate("""() => {
      const m = document.querySelector('#docModal');
      const imgs = [...document.querySelectorAll('#docGuide img')].map(i => i.getAttribute('src') + ':' + i.naturalWidth + 'x' + i.naturalHeight);
      return {
        hidden: m.hidden, title: (document.querySelector('#docModalTitle')||{}).textContent,
        guideHidden: document.querySelector('#docGuide').hidden,
        pptHidden: document.querySelector('#docPpt').hidden,
        imgs,
        btnAll: [...document.querySelectorAll('.hero__acts > *')].map(b => b.textContent.trim().replace(/\\s+/g,' ')),
        over: (() => { const de = document.documentElement, bad = [];
          document.querySelectorAll('body *').forEach(el => { const r = el.getBoundingClientRect();
            if (r.width > 0 && (r.right > de.clientWidth + 2 || r.left < -2)) { const c = (el.className||'').toString();
              if (!/br-sprite/.test(c)) bad.push(el.tagName + '.' + c.slice(0,28)); } });
          return { scrollW: de.scrollWidth, vw: de.clientWidth, bad: bad.slice(0,5) }; })()
      };
    }""")


def main():
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={'width': 1440, 'height': 950})
        page = ctx.new_page()
        errs = []
        page.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        page.goto(URL, wait_until='networkidle')
        page.wait_for_timeout(400)
        print('히어로 버튼 :', state(page)['btnAll'])

        page.click('[data-modal="guide"]')
        page.wait_for_timeout(900)
        s = state(page)
        print('안내서 모달 :', s['hidden'], '|', s['title'], '| guide hidden', s['guideHidden'], '| ppt hidden', s['pptHidden'])
        print('  이미지     :', s['imgs'])
        page.screenshot(path=os.path.join(OUT, 'doc-guide-pc.png'))

        page.keyboard.press('Escape')
        page.wait_for_timeout(250)
        print('ESC 닫힘   :', state(page)['hidden'])

        page.click('[data-modal="ppt"]')
        page.wait_for_timeout(400)
        s = state(page)
        print('PPT 모달   :', s['hidden'], '|', s['title'], '| guide hidden', s['guideHidden'], '| ppt hidden', s['pptHidden'])
        page.screenshot(path=os.path.join(OUT, 'doc-ppt-pc.png'))

        page.click('.modal__backdrop', position={'x': 8, 'y': 8})
        page.wait_for_timeout(250)
        print('배경 클릭 닫힘:', state(page)['hidden'])

        page.screenshot(path=os.path.join(OUT, 'hero3-pc.png'), clip={'x': 0, 'y': 0, 'width': 1440, 'height': 560})
        print('PC overflow:', state(page)['over'])
        ctx.close()

        m = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = m.new_page()
        pg.goto(URL, wait_until='networkidle')
        pg.wait_for_timeout(400)
        print('\nMO overflow:', state(pg)['over'])
        pg.screenshot(path=os.path.join(OUT, 'hero3-mo.png'), clip={'x': 0, 'y': 0, 'width': 390, 'height': 700})
        pg.click('[data-modal="guide"]')
        pg.wait_for_timeout(900)
        pg.screenshot(path=os.path.join(OUT, 'doc-guide-mo.png'))
        print('MO 모달 이미지:', state(pg)['imgs'])
        m.close()
        b.close()
        print('\nconsole errors:', errs[:5] or 'none')
    print('shots →', OUT)


if __name__ == '__main__':
    main()
