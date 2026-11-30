#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""/sim/ 개편(2026-11-30) 검증 — 실시간 자동 계산·버튼 제거·진한 글씨·박스·출자 신청 CTA.

    PLAYWRIGHT_BROWSERS_PATH=/workspace/.cache/ms-playwright \
    LD_LIBRARY_PATH=/workspace/.libs/root/usr/lib/x86_64-linux-gnu python3 verify_sim2.py [url]
"""
import os
import sys
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
URL = sys.argv[1] if len(sys.argv) > 1 else 'file://' + os.path.join(ROOT, 'index.html')
OUT = os.path.join(ROOT, 'shots')
os.makedirs(OUT, exist_ok=True)

READ = """() => {
  const t = s => { const e = document.querySelector(s); return e ? e.textContent.trim().replace(/\\s+/g,' ') : null; };
  const de = document.documentElement, bad = [];
  document.querySelectorAll('body *').forEach(el => {
    const r = el.getBoundingClientRect();
    if (r.width > 0 && (r.right > de.clientWidth + 2 || r.left < -2)) {
      const c = (el.className || '').toString();
      if (!/br-sprite/.test(c)) bad.push(el.tagName + '.' + c.slice(0, 30));
    }
  });
  const hero = document.querySelector('.hero__cta');
  const bottom = document.querySelector('.apply__btn');
  return {
    refund: t('#rRefund'), sub: t('#rRefundSub'), plus: t('#rPlus'), total: t('#rTotal'),
    rate: t('#rRate'), yrate: t('#rRateY'), sum: t('#sumLine'),
    ded: [...document.querySelectorAll('#dedLines .eq')].map(e => e.textContent.trim().replace(/\\s+/g,' ')),
    tax: [...document.querySelectorAll('#taxLines .eq')].map(e => e.textContent.trim().replace(/\\s+/g,' ')),
    chips: document.querySelectorAll('.chip, #chipsTax, #chipsInv').length,
    calcBtn: document.querySelectorAll('.calc .cta, button[type=submit]').length,
    sumRow: (document.body.innerHTML.match(/소득공제 합계/g) || []).length,
    unitNote: t('.unit-note'),
    heroCta: hero ? { text: hero.textContent.trim().replace(/\\s+/g,' '), href: hero.getAttribute('href'), target: hero.getAttribute('target') } : null,
    bottomCta: bottom ? { text: bottom.textContent.trim().replace(/\\s+/g,' '), href: bottom.getAttribute('href'), target: bottom.getAttribute('target') } : null,
    noteBox: (() => { const n = document.querySelector('.tnote'); if (!n) return null;
      const cs = getComputedStyle(n);
      return { bg: cs.backgroundColor, border: cs.borderTopColor + ' ' + cs.borderTopWidth,
               color: cs.color, weight: cs.fontWeight, radius: cs.borderTopLeftRadius }; })(),
    eqClr: (() => { const e = document.querySelector('.eq__f'); if (!e) return null;
      const cs = getComputedStyle(e); return cs.color + ' ' + cs.fontWeight; })(),
    threeHo: (document.body.innerText.match(/3호/g) || []).length,
    title: document.title,
    over: { scrollW: de.scrollWidth, vw: de.clientWidth, bad: bad.slice(0, 6) }
  };
}"""


def dump(tag, d):
    print('\n==', tag)
    for k in ('title', 'refund', 'sub', 'plus', 'total', 'rate', 'yrate', 'sum'):
        print('  %-8s %s' % (k, d[k]))
    print('  ded      ', d['ded'])
    print('  tax      ', d['tax'])
    print('  chips=%s calcBtn=%s 소득공제합계=%s 3호=%s' % (d['chips'], d['calcBtn'], d['sumRow'], d['threeHo']))
    print('  unitNote ', d['unitNote'])
    print('  heroCta  ', d['heroCta'])
    print('  bottomCta', d['bottomCta'])
    print('  noteBox  ', d['noteBox'])
    print('  eq__f    ', d['eqClr'])
    print('  overflow ', d['over'])


def main():
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={'width': 1440, 'height': 1000}, device_scale_factor=1)
        page = ctx.new_page()
        page.goto(URL, wait_until='networkidle')
        page.wait_for_timeout(600)
        dump('PC 기본값(버튼 없이 로드 즉시)', page.evaluate(READ))
        page.screenshot(path=os.path.join(OUT, 'new-pc-full.png'), full_page=True)

        # 실시간 — 클릭 없이 타이핑만으로 결과가 바뀌는지
        page.fill('#invest', '5000')
        page.wait_for_timeout(200)
        d = page.evaluate(READ)
        print('\n[실시간] 출자 5,000 입력 →', d['refund'], d['plus'], d['total'], d['rate'], d['yrate'])
        page.fill('#taxBase', '9000')
        page.fill('#invest', '4000')
        page.wait_for_timeout(200)
        d = page.evaluate(READ)
        print('[실시간] 과표 9,000 / 출자 4,000 →', d['refund'], d['total'], d['rate'], d['yrate'])
        print('   sub:', d['sub'])
        print('   ded:', d['ded'])
        print('   tax:', d['tax'])
        page.screenshot(path=os.path.join(OUT, 'new-pc-result.png'), full_page=False)

        page.fill('#taxBase', '15000')
        page.fill('#invest', '3000')
        page.wait_for_timeout(200)
        page.screenshot(path=os.path.join(OUT, 'new-pc-body.png'), full_page=True)
        ctx.close()

        m = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = m.new_page()
        pg.goto(URL, wait_until='networkidle')
        pg.wait_for_timeout(600)
        dump('MO 390 기본값', pg.evaluate(READ))
        pg.screenshot(path=os.path.join(OUT, 'new-mo-full.png'), full_page=True)
        pg.fill('#invest', '7000')
        pg.wait_for_timeout(200)
        d = pg.evaluate(READ)
        print('\n[MO 실시간] 출자 7,000 →', d['refund'], d['total'], d['rate'], d['over'])
        m.close()

        s = b.new_context(viewport={'width': 360, 'height': 780}, device_scale_factor=2, is_mobile=True)
        ps = s.new_page()
        ps.goto(URL, wait_until='networkidle')
        ps.wait_for_timeout(500)
        print('\n360px overflow:', ps.evaluate(READ)['over'])
        s.close()
        b.close()
    print('\nshots →', OUT)


if __name__ == '__main__':
    main()
