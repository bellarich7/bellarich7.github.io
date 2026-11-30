#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""/sim/ 페이지 계산 검증 + 캡처.

    PLAYWRIGHT_BROWSERS_PATH=/workspace/.cache/ms-playwright \
    LD_LIBRARY_PATH=/workspace/.libs/root/usr/lib/x86_64-linux-gnu python3 shot_sim.py [url]
"""
import os
import sys
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
URL = sys.argv[1] if len(sys.argv) > 1 else 'file://' + os.path.join(ROOT, 'index.html')
OUT = os.path.join(ROOT, 'shots')
os.makedirs(OUT, exist_ok=True)


def read(page):
    return page.evaluate("""() => {
      const t = s => { const e = document.querySelector(s); return e ? e.textContent.trim().replace(/\\s+/g,' ') : null; };
      return {
        refund: t('#rRefund'), sub: t('#rRefundSub'), plus: t('#rPlus'), total: t('#rTotal'),
        rate: t('#rRate'), yrate: t('#rRateY'), sum: t('#sumLine'),
        ded: [...document.querySelectorAll('#dedLines .eq')].map(e => e.textContent.trim().replace(/\\s+/g,' ')),
        tax: [...document.querySelectorAll('#taxLines .eq')].map(e => e.textContent.trim().replace(/\\s+/g,' ')),
        cur: [...document.querySelectorAll('.tsec.is-cur .tcap b')].map(e => e.textContent.trim()),
        over: (() => {
          const de = document.documentElement, bad = [];
          document.querySelectorAll('body *').forEach(el => {
            const r = el.getBoundingClientRect();
            if (r.width > 0 && (r.right > de.clientWidth + 2 || r.left < -2)) {
              const c = (el.className || '').toString();
              if (!/br-sprite/.test(c)) bad.push(el.tagName + '.' + c.slice(0, 30));
            }
          });
          return { scrollW: de.scrollWidth, vw: de.clientWidth, bad: bad.slice(0, 6) };
        })()
      };
    }""")


def case(name, expect):
    print('\n==', name)


def main():
    with sync_playwright() as p:
        b = p.chromium.launch()
        # ---------- PC ----------
        ctx = b.new_context(viewport={'width': 1440, 'height': 1000}, device_scale_factor=1)
        page = ctx.new_page()
        page.goto(URL, wait_until='networkidle')
        page.wait_for_timeout(700)
        d = read(page)
        print('PC 기본값 :', d['refund'], d['total'], d['rate'], d['yrate'])
        print('  sub    :', d['sub'])
        print('  ded    :', d['ded'])
        print('  tax    :', d['tax'])
        print('  cur    :', d['cur'])
        print('  overflow:', d['over'])
        page.screenshot(path=os.path.join(OUT, 'sim-pc-full.png'), full_page=True)
        page.screenshot(path=os.path.join(OUT, 'sim-pc-top.png'))

        # 5,000만원
        page.click('#chipsInv .chip[data-v="5000"]')
        page.wait_for_timeout(250)
        d = read(page)
        print('\nPC 5,000만원 :', d['refund'], d['plus'], d['total'], d['rate'], d['yrate'])
        print('  tax lines :', d['tax'])

        # 1억원
        page.click('#chipsInv .chip[data-v="10000"]')
        page.wait_for_timeout(250)
        d = read(page)
        print('PC 1억원    :', d['refund'], d['plus'], d['total'], d['rate'], d['yrate'])

        # 입력 후 버튼
        page.fill('#taxBase', '9000')
        page.fill('#invest', '4000')
        page.click('.cta')
        page.wait_for_timeout(400)
        d = read(page)
        print('PC 9,000만 / 4,000만 :', d['refund'], d['plus'], d['total'], d['rate'], d['yrate'])
        print('  sub    :', d['sub'])
        print('  ded    :', d['ded'])
        print('  tax    :', d['tax'])

        page.fill('#taxBase', '15000')
        page.fill('#invest', '3000')
        page.click('.cta')
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(OUT, 'sim-pc-result.png'))
        ctx.close()

        # ---------- 모바일 ----------
        m = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                          is_mobile=True, has_touch=True)
        pg = m.new_page()
        pg.goto(URL, wait_until='networkidle')
        pg.wait_for_timeout(700)
        d = read(pg)
        print('\nMO 기본값 :', d['refund'], d['total'], d['rate'], d['yrate'], d['over'])
        pg.screenshot(path=os.path.join(OUT, 'sim-mo-full.png'), full_page=True)

        pg.click('#chipsInv .chip[data-v="10000"]')
        pg.wait_for_timeout(300)
        d = read(pg)
        print('MO 1억원  :', d['refund'], d['total'], d['rate'], d['yrate'], d['over'])
        pg.screenshot(path=os.path.join(OUT, 'sim-mo-1000.png'), full_page=True)
        m.close()

        # ---------- 360px ----------
        s = b.new_context(viewport={'width': 360, 'height': 780}, device_scale_factor=2, is_mobile=True)
        ps = s.new_page()
        ps.goto(URL, wait_until='networkidle')
        ps.wait_for_timeout(600)
        d = read(ps)
        print('360px overflow:', d['over'])
        ps.screenshot(path=os.path.join(OUT, 'sim-360-full.png'), full_page=True)
        s.close()
        b.close()
    print('\nshots →', OUT)


if __name__ == '__main__':
    main()
