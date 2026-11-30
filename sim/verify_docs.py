#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""/sim/ 검증 — 히어로 배지 삭제·자료 버튼 2개(+출자 신청)·자료실 모달 3섹션·표 A/B 선명도.

    PLAYWRIGHT_BROWSERS_PATH=/workspace/.cache/ms-playwright \\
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
      const vis = [...document.querySelectorAll('#docModal section')].filter(s => !s.hidden).map(s => s.id);
      const cell = sel => { const e = document.querySelector(sel); if (!e) return null;
        const cs = getComputedStyle(e); return {t: e.textContent.trim().replace(/\\s+/g,' '), c: cs.color, w: cs.fontWeight, fs: cs.fontSize}; };
      return {
        hidden: m.hidden, title: (document.querySelector('#docModalTitle')||{}).textContent,
        visiblePanels: vis,
        secHeads: [...document.querySelectorAll('#docDocs .doc-sec__h')].map(h => h.textContent.trim().replace(/\\s+/g,' ')),
        imgs,
        badges: document.querySelectorAll('.hero__meta').length,
        btnAll: [...document.querySelectorAll('.hero__acts > *')].map(b => b.textContent.trim().replace(/\\s+/g,' ')),
        btnBox: [...document.querySelectorAll('.hero__acts > *')].map(b => { const r = b.getBoundingClientRect();
          return {y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)}; }),
        thA: cell('.tsec table.t th'), tdA: cell('.tsec table.t tbody tr td:nth-child(2)'),
        hlA: cell('.tsec table.t tbody tr td.hl'), thB: cell('.tcard:nth-of-type(2) table.t th'),
        tdB: cell('.tcard:nth-of-type(2) table.t tbody tr td:nth-child(2)'),
        over: (() => { const de = document.documentElement, bad = [];
          document.querySelectorAll('body *').forEach(el => { const r = el.getBoundingClientRect();
            if (r.width > 0 && (r.right > de.clientWidth + 2 || r.left < -2)) { const c = (el.className||'').toString();
              if (!/br-sprite/.test(c)) bad.push(el.tagName + '.' + c.slice(0,28)); } });
          return { scrollW: de.scrollWidth, vw: de.clientWidth, bad: bad.slice(0,5) }; })()
      };
    }""")


def show(tag, s):
    print('\n==', tag)
    print('  히어로 배지(.hero__meta) 수 :', s['badges'])
    print('  히어로 버튼 :', s['btnAll'])
    print('  버튼 배치   :', s['btnBox'])
    print('  표A th      :', s['thA'])
    print('  표A 값칸    :', s['tdA'])
    print('  표A 환급칸  :', s['hlA'])
    print('  표B th/값   :', s['thB'], s['tdB'])
    print('  overflow    :', s['over'])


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
        show('PC', state(page))

        page.click('[data-modal="guide"]')
        page.wait_for_timeout(900)
        s = state(page)
        print('\n안내서 모달 :', s['hidden'], '|', s['title'], '| 열린 섹션', s['visiblePanels'])
        print('  이미지     :', s['imgs'])
        page.screenshot(path=os.path.join(OUT, 'doc-guide-pc.png'))
        page.keyboard.press('Escape')
        page.wait_for_timeout(250)
        print('ESC 닫힘   :', state(page)['hidden'])

        page.click('[data-modal="docs"]')
        page.wait_for_timeout(400)
        s = state(page)
        print('\n자료실 모달 :', s['hidden'], '|', s['title'], '| 열린 섹션', s['visiblePanels'])
        print('  섹션 제목  :', s['secHeads'])
        page.screenshot(path=os.path.join(OUT, 'doc-docs-pc.png'))
        page.click('.modal__backdrop', position={'x': 8, 'y': 8})
        page.wait_for_timeout(250)
        print('배경 클릭 닫힘:', state(page)['hidden'])

        page.screenshot(path=os.path.join(OUT, 'hero-pc.png'), clip={'x': 0, 'y': 0, 'width': 1440, 'height': 560})
        ctx.close()

        m = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = m.new_page()
        pg.goto(URL, wait_until='networkidle')
        pg.wait_for_timeout(400)
        show('MO 390', state(pg))
        pg.screenshot(path=os.path.join(OUT, 'hero-mo.png'), clip={'x': 0, 'y': 0, 'width': 390, 'height': 760})
        pg.click('[data-modal="docs"]')
        pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(OUT, 'doc-docs-mo.png'))
        m.close()

        s = b.new_context(viewport={'width': 360, 'height': 780}, device_scale_factor=2, is_mobile=True)
        ps = s.new_page()
        ps.goto(URL, wait_until='networkidle')
        ps.wait_for_timeout(400)
        print('\n360px overflow:', state(ps)['over'])
        s.close()
        b.close()
        print('\nconsole errors:', errs[:5] or 'none')
    print('shots →', OUT)


if __name__ == '__main__':
    main()
