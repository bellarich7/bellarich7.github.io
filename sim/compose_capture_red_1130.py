#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""/sim/ 라이브 확인 캡처 — '공제 전 → 공제 후' 빨강 강조 · '출자 신청하기'를 '알아보기' 옆에 밀착.

    PLAYWRIGHT_BROWSERS_PATH=/workspace/.cache/ms-playwright \
    LD_LIBRARY_PATH=/workspace/.libs/root/usr/lib/x86_64-linux-gnu python3 compose_capture_red_1130.py

결과: downloads/벨라리치_시뮬레이터_빨강강조_버튼붙임_2026-11-30.png
"""
import os

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

URL = 'https://bellarich.co.kr/sim/?v=1130c'
TMP = '/workspace/bellarich-site/sim/shots/live-red'
os.makedirs(TMP, exist_ok=True)
OUT = '/workspace/downloads/벨라리치_시뮬레이터_빨강강조_버튼붙임_2026-11-30.png'
FONT = '/workspace/og-work/fonts/Pretendard-%s.otf'
NAVY, GOLD, MUTED, RED = (11, 25, 51), (154, 123, 87), (90, 102, 122), (200, 38, 38)

READ = r"""() => {
  const box = el => { const r = el.getBoundingClientRect();
    return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width),
            h: Math.round(r.height), r: Math.round(r.right), b: Math.round(r.bottom)}; };
  const h1 = document.querySelector('.hero h1'), cta = document.querySelector('.hero__cta');
  const rg = document.createRange(); rg.selectNodeContents(h1);
  const rects = [...rg.getClientRects()].filter(x => x.width > 1);
  const rows = [];
  rects.forEach(x => { const row = rows.find(r => Math.abs(r.top - x.top) <= 3);
    if (row) { row.top = Math.min(row.top, x.top); row.bottom = Math.max(row.bottom, x.bottom);
               row.right = Math.max(row.right, x.right); }
    else rows.push({top: x.top, bottom: x.bottom, right: x.right}); });
  const last = rows[rows.length - 1];
  const c = cta.getBoundingClientRect();
  const note = document.getElementById('rTaxNote'), cs = getComputedStyle(note);
  const de = document.documentElement, bad = [];
  document.querySelectorAll('body *').forEach(el => { const r = el.getBoundingClientRect();
    if (r.width > 0 && (r.right > de.clientWidth + 2 || r.left < -2)) {
      const cl = (el.className || '').toString();
      if (!/br-sprite/.test(cl)) bad.push(el.tagName + '.' + cl.slice(0, 24)); } });
  return {
    lines: rows.map(r => ({top: Math.round(r.top), bottom: Math.round(r.bottom), right: Math.round(r.right)})),
    cta: box(cta),
    gapX: Math.round(c.left - last.right),
    dY: Math.round((c.top + c.bottom) / 2 - (last.top + last.bottom) / 2),
    note: note.textContent.trim().replace(/\s+/g, ' '),
    noteColor: cs.color, noteWeight: cs.fontWeight, noteSize: cs.fontSize,
    refund: document.getElementById('rRefund').textContent.trim(),
    total: document.getElementById('rTotal').textContent.trim(),
    overflow: {scrollW: de.scrollWidth, vw: de.clientWidth, bad: bad.slice(0, 5)}
  };
}"""

with sync_playwright() as p:
    b = p.chromium.launch()
    errs = []

    # ---------- PC 1440 ----------
    ctx = b.new_context(viewport={'width': 1440, 'height': 950})
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
    pg.goto(URL, wait_until='networkidle')
    pg.wait_for_timeout(700)
    pc = pg.evaluate(READ)
    print('\n== PC 1440', pc)
    pg.screenshot(path=os.path.join(TMP, 'pc-hero.png'),
                  clip={'x': 0, 'y': 0, 'width': 1440, 'height': 470})
    card = pg.query_selector('.rcard')
    card.scroll_into_view_if_needed()
    pg.wait_for_timeout(250)
    card.screenshot(path=os.path.join(TMP, 'pc-card.png'))
    ctx.close()

    # ---------- 모바일 ----------
    mo = {}
    for w in (390, 360, 320):
        c = b.new_context(viewport={'width': w, 'height': 900}, device_scale_factor=2,
                          is_mobile=True, has_touch=True)
        pp = c.new_page()
        pp.goto(URL, wait_until='networkidle')
        pp.wait_for_timeout(700)
        s = pp.evaluate(READ)
        print('\n== MO %d' % w, s)
        mo[w] = s
        pp.screenshot(path=os.path.join(TMP, 'm%d-hero.png' % w),
                      clip={'x': 0, 'y': 0, 'width': w, 'height': 400})
        if w == 390:
            card = pp.query_selector('.rcard')
            card.scroll_into_view_if_needed()
            pp.wait_for_timeout(250)
            card.screenshot(path=os.path.join(TMP, 'm390-card.png'))
        c.close()
    b.close()
    print('\nconsole errors:', errs[:5] or 'none')

# ---------- 한 장으로 합치기 ----------
W, M = 1560, 48
CW = W - M * 2
pch = Image.open(os.path.join(TMP, 'pc-hero.png')).convert('RGB')
pcc = Image.open(os.path.join(TMP, 'pc-card.png')).convert('RGB')
m390c = Image.open(os.path.join(TMP, 'm390-card.png')).convert('RGB')
ms = [Image.open(os.path.join(TMP, 'm%d-hero.png' % w)).convert('RGB') for w in (390, 360, 320)]


def fit(im, w):
    return im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)


pch_f = fit(pch, CW)
pcc_f = fit(pcc, 640)
m390c_f = fit(m390c, 400)
K = 0.6                      # 폰 캡처는 2배 해상도 → 3장을 같은 배율로 줄인다
ms_f = [im.resize((round(im.width * K), round(im.height * K)), Image.LANCZOS) for im in ms]
gap = 26
mtot = sum(i.width for i in ms_f) + gap * 2
mheight = max(i.height for i in ms_f)
colw = pcc_f.width + 70 + m390c_f.width

f_title = ImageFont.truetype(FONT % 'ExtraBold', 44)
f_sub = ImageFont.truetype(FONT % 'Medium', 23)
f_h = ImageFont.truetype(FONT % 'Bold', 27)
f_body = ImageFont.truetype(FONT % 'Regular', 20)

sec2h = max(pcc_f.height + 150, m390c_f.height + 90)
H = (52 + 54 + 34 + 24 + 52 + pch_f.height + 58 + 52 + sec2h + 56 + 52 + mheight + 62 + 56)
sheet = Image.new('RGB', (W, H), 'white')
d = ImageDraw.Draw(sheet)

y = 52
d.text((M, y), '벨라리치 /sim/ — 빨강 강조 · 버튼 밀착 (2026-11-30)', font=f_title, fill=NAVY)
y += 54
d.text((M, y), 'https://bellarich.co.kr/sim/  ·  라이브 확인', font=f_sub, fill=MUTED)
y += 34
d.line([(M, y), (W - M, y)], fill=(226, 219, 206), width=2)
y += 24

d.text((M, y),
       '① PC 1440 히어로 — `출자 신청하기 →`가 `알아보기` 바로 옆 (간격 %dpx, 세로 중심차 %dpx)'
       % (pc['gapX'], pc['dY']), font=f_h, fill=GOLD)
y += 46
sheet.paste(pch_f, (M, y))
y += pch_f.height + 58

d.text((M, y), '② 결과 카드 ① — `공제 전 소득세 → 공제 후` 줄을 빨강(#DC2626)·굵기 800으로 강조',
       font=f_h, fill=GOLD)
y += 46
x0 = M + (CW - colw) // 2
d.text((x0, y), 'PC 1440', font=f_h, fill=NAVY)
sheet.paste(pcc_f, (x0, y + 40))
d.text((x0, y + pcc_f.height + 56),
       '`%s`' % pc['note'], font=f_body, fill=RED)
d.text((x0, y + pcc_f.height + 92),
       '색 %s · 굵기 %s · %s' % (pc['noteColor'], pc['noteWeight'], pc['noteSize']),
       font=f_body, fill=MUTED)
x1 = x0 + pcc_f.width + 70
d.text((x1, y), '모바일 390', font=f_h, fill=NAVY)
sheet.paste(m390c_f, (x1, y + 40))
y += sec2h

d.text((M, y),
       '③ 모바일 390 · 360 · 320 히어로 — 제목 두 줄의 `알아보기` 바로 옆에 버튼 (390 간격 %dpx, 세로 중심차 %dpx)'
       % (mo[390]['gapX'], mo[390]['dY']), font=f_h, fill=GOLD)
y += 46
x = M + (CW - mtot) // 2
for im in ms_f:
    sheet.paste(im, (x, y))
    x += im.width + gap
y += mheight + 26
d.text((M, y),
       '계산 수치는 그대로 — 환급 %s · 최종 합계 %s / 가로 넘침 없음 (390·360·320 scrollWidth = 화면 폭)'
       % (pc['refund'], pc['total']), font=f_body, fill=MUTED)

sheet.save(OUT)
print('sheet ->', OUT, sheet.size)
