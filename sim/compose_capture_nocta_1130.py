#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""/sim/ 라이브 확인 — 히어로 제목 옆 '출자 신청하기' 삭제 후 상태 + 모달/하단 버튼 동작.

    PLAYWRIGHT_BROWSERS_PATH=/workspace/.cache/ms-playwright \
    LD_LIBRARY_PATH=/workspace/.libs/root/usr/lib/x86_64-linux-gnu python3 compose_capture_nocta_1130.py

결과: downloads/벨라리치_시뮬레이터_상단버튼삭제_2026-11-30.png
"""
import os

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

URL = 'https://bellarich.co.kr/sim/?v=1130nocta'
TMP = '/workspace/bellarich-site/sim/shots/live-nocta'
os.makedirs(TMP, exist_ok=True)
OUT = '/workspace/downloads/벨라리치_시뮬레이터_상단버튼삭제_2026-11-30.png'
FONT = '/workspace/og-work/fonts/Pretendard-%s.otf'
NAVY, GOLD, MUTED = (11, 25, 51), (154, 123, 87), (90, 102, 122)

READ = r"""() => {
  const box = el => { const r = el.getBoundingClientRect();
    return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width),
            h: Math.round(r.height), r: Math.round(r.right), b: Math.round(r.bottom)}; };
  const h1 = document.querySelector('.hero h1');
  const btns = [...document.querySelectorAll('.hero__acts .hero__btn')];
  const apply = document.querySelector('.apply__btn');
  const de = document.documentElement;
  return {
    heroCta: !!document.querySelector('.hero__cta'),
    h1: box(h1), h1Text: h1.textContent.trim().replace(/\s+/g, ' '),
    h1Display: getComputedStyle(h1).display,
    btns: btns.map(b => box(b)),
    apply: box(apply), applyHref: apply.getAttribute('href'),
    refund: document.getElementById('rRefund').textContent.trim(),
    total: document.getElementById('rTotal').textContent.trim(),
    rate: document.getElementById('rRate').textContent.trim(),
    overflow: {scrollW: de.scrollWidth, vw: de.clientWidth}
  };
}"""

with sync_playwright() as p:
    b = p.chromium.launch()
    errs = []

    # ---------- PC 1440 ----------
    ctx = b.new_context(viewport={'width': 1440, 'height': 950}, device_scale_factor=2)
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
    pg.goto(URL, wait_until='networkidle')
    pg.wait_for_timeout(800)
    pc = pg.evaluate(READ)
    print('\n== PC 1440', pc)
    pg.screenshot(path=os.path.join(TMP, 'pc-hero.png'),
                  clip={'x': 0, 'y': 0, 'width': 1440, 'height': 470})
    # 모달 동작(출자안내서 / 문서자료)
    pg.click('.hero__acts .hero__btn[data-modal="guide"]')
    pg.wait_for_timeout(500)
    guide_open = pg.evaluate("() => { const m = document.querySelector('#modalGuide, [data-modal-panel=guide]'); return m ? getComputedStyle(m).display : null; }")
    print('   guide modal display:', guide_open)
    pg.screenshot(path=os.path.join(TMP, 'pc-guide.png'))
    pg.keyboard.press('Escape')
    pg.wait_for_timeout(400)
    pg.click('.hero__acts .hero__btn[data-modal="docs"]')
    pg.wait_for_timeout(500)
    docs_open = pg.evaluate("() => { const m = document.querySelector('#modalDocs, [data-modal-panel=docs]'); return m ? getComputedStyle(m).display : null; }")
    print('   docs modal display:', docs_open)
    pg.keyboard.press('Escape')
    pg.wait_for_timeout(400)
    # 하단 출자 신청하기
    ap = pg.query_selector('.apply__btn')
    ap.scroll_into_view_if_needed()
    pg.wait_for_timeout(300)
    ap.screenshot(path=os.path.join(TMP, 'pc-apply.png'))
    ctx.close()

    # ---------- 모바일 390 ----------
    mc = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=3,
                       is_mobile=True, has_touch=True)
    mp = mc.new_page()
    mp.on('pageerror', lambda e: errs.append(str(e)))
    mp.goto(URL, wait_until='networkidle')
    mp.wait_for_timeout(800)
    mo = mp.evaluate(READ)
    print('\n== MO 390', mo)
    mp.screenshot(path=os.path.join(TMP, 'm390-hero.png'),
                  clip={'x': 0, 'y': 0, 'width': 390, 'height': 430})
    mp.click('.hero__acts .hero__btn[data-modal="guide"]')
    mp.wait_for_timeout(500)
    print('   guide modal (mo):', mp.evaluate("() => { const m = document.querySelector('#modalGuide, [data-modal-panel=guide]'); return m ? getComputedStyle(m).display : null; }"))
    mp.keyboard.press('Escape')
    mc.close()
    b.close()
    print('\nconsole errors:', errs[:6] or 'none')

# ---------- 한 장으로 합치기 ----------
W, M = 1560, 48
CW = W - M * 2
pch = Image.open(os.path.join(TMP, 'pc-hero.png')).convert('RGB')
mh = Image.open(os.path.join(TMP, 'm390-hero.png')).convert('RGB')
apc = Image.open(os.path.join(TMP, 'pc-apply.png')).convert('RGB')


def fit(im, w):
    return im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)


pch_f = fit(pch, CW)
mh_f = fit(mh, 560)
apc_f = fit(apc, 430)

f_title = ImageFont.truetype(FONT % 'ExtraBold', 44)
f_sub = ImageFont.truetype(FONT % 'Medium', 23)
f_h = ImageFont.truetype(FONT % 'Bold', 27)
f_body = ImageFont.truetype(FONT % 'Regular', 20)

sec2h = mh_f.height + 46
H = 52 + 54 + 34 + 24 + 46 + pch_f.height + 60 + 46 + sec2h + 50 + 40 + apc_f.height + 56
sheet = Image.new('RGB', (W, H), 'white')
d = ImageDraw.Draw(sheet)

y = 52
d.text((M, y), '벨라리치 /sim/ — 히어로 제목 옆 ‘출자 신청하기’ 삭제 (2026-11-30)', font=f_title, fill=NAVY)
y += 54
d.text((M, y), 'https://bellarich.co.kr/sim/  ·  라이브 확인', font=f_sub, fill=MUTED)
y += 34
d.line([(M, y), (W - M, y)], fill=(226, 219, 206), width=2)
y += 24

d.text((M, y), '① PC 1440 히어로 — 제목 한 줄(블록) + 설명 + `출자안내서 ▾` · `문서자료 ▾` 2버튼 한 줄',
       font=f_h, fill=GOLD)
y += 46
sheet.paste(pch_f, (M, y))
y += pch_f.height + 60

d.text((M, y), '② 모바일 390 히어로 — 제목 아래 설명, 그 아래 2버튼 (가로 넘침 0)',
       font=f_h, fill=GOLD)
y += 46
sheet.paste(mh_f, (M + (CW - mh_f.width) // 2, y))
y += sec2h

d.text((M, y), '③ 페이지 하단 `출자 신청하기 →` 는 그대로 유지', font=f_h, fill=GOLD)
y += 46
sheet.paste(apc_f, (M, y))
y += apc_f.height + 56

sheet.save(OUT)
print('\nsheet ->', OUT, sheet.size)
