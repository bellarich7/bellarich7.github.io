#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""/sim/ 라이브 — OG 이미지·히어로(제목 줄 오른쪽 끝 출자 신청하기 + 2버튼)·출자안내서 PDF 캡처 합성.

    PLAYWRIGHT_BROWSERS_PATH=/workspace/.cache/ms-playwright \
    LD_LIBRARY_PATH=/workspace/.libs/root/usr/lib/x86_64-linux-gnu python3 compose_capture_ogcta_1130.py

결과: downloads/벨라리치_시뮬레이터_OG_히어로PDF_2026-11-30.png
"""
import os

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

URL = 'https://bellarich.co.kr/sim/?v=52de33f'
TMP = '/workspace/bellarich-site/sim/shots/live'
os.makedirs(TMP, exist_ok=True)
OUT = '/workspace/downloads/벨라리치_시뮬레이터_OG_히어로PDF_2026-11-30.png'
FONT = '/workspace/og-work/fonts/Pretendard-%s.otf'
NAVY, GOLD, MUTED = (11, 25, 51), (154, 123, 87), (90, 102, 122)

READ = r"""() => {
  const box = el => { const r = el.getBoundingClientRect();
    return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width),
            h: Math.round(r.height), r: Math.round(r.right)}; };
  const inner = document.querySelector('.hero__in');
  const h1 = document.querySelector('.hero h1'), cta = document.querySelector('.hero__cta');
  const acts = [...document.querySelectorAll('.hero__acts > *')];
  const de = document.documentElement, bad = [];
  document.querySelectorAll('body *').forEach(el => { const r = el.getBoundingClientRect();
    if (r.width > 0 && (r.right > de.clientWidth + 2 || r.left < -2)) {
      const c = (el.className || '').toString();
      if (!/br-sprite/.test(c)) bad.push(el.tagName + '.' + c.slice(0, 24)); } });
  return {
    h1: box(h1), cta: box(cta), ctaGap: Math.round(inner.getBoundingClientRect().right - cta.getBoundingClientRect().right),
    sameLine: Math.abs(cta.getBoundingClientRect().bottom - h1.getBoundingClientRect().bottom) <= 6,
    acts: acts.map(a => ({t: a.textContent.trim().replace(/\s+/g, ' '), ...box(a),
                          font: getComputedStyle(a).fontSize})),
    overflow: {scrollW: de.scrollWidth, vw: de.clientWidth, bad: bad.slice(0, 5)},
    og: document.querySelector('meta[property="og:image"]').content,
    pdf: [...document.querySelectorAll('#docGuide .guide-pdf__btn')].map(a => a.href + ' | dl=' + a.getAttribute('download'))
  };
}"""


with sync_playwright() as p:
    b = p.chromium.launch()
    errs = []
    ctx = b.new_context(viewport={'width': 1440, 'height': 950})
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
    pg.goto(URL, wait_until='networkidle')
    pg.wait_for_timeout(500)
    s = pg.evaluate(READ)
    print('PC 1440', s['h1'], s['cta'], '오른쪽여백', s['ctaGap'], '제목과 같은 줄', s['sameLine'])
    print('  acts', s['acts'], '| overflow', s['overflow'])
    print('  og', s['og'])
    pg.screenshot(path=os.path.join(TMP, 'og-pc-hero.png'),
                  clip={'x': 0, 'y': 0, 'width': 1440, 'height': 620})
    pg.click('[data-modal="guide"]')
    pg.wait_for_timeout(700)
    print('  pdf buttons', pg.evaluate(READ)['pdf'])
    pg.screenshot(path=os.path.join(TMP, 'og-pc-guide.png'),
                  clip={'x': 240, 'y': 40, 'width': 960, 'height': 620})
    ctx.close()

    for w in (390, 360, 320):
        c = b.new_context(viewport={'width': w, 'height': 900}, device_scale_factor=2,
                          is_mobile=True, has_touch=True)
        pp = c.new_page()
        pp.goto(URL, wait_until='networkidle')
        pp.wait_for_timeout(500)
        sm = pp.evaluate(READ)
        print('MO %d' % w, sm['h1'], sm['cta'], '| acts', sm['acts'], '| overflow', sm['overflow'])
        pp.screenshot(path=os.path.join(TMP, 'og-m%d-hero.png' % w),
                      clip={'x': 0, 'y': 0, 'width': w, 'height': 470})
        if w == 390:
            pp.click('[data-modal="guide"]')
            pp.wait_for_timeout(700)
            pp.screenshot(path=os.path.join(TMP, 'og-m390-guide.png'),
                          clip={'x': 0, 'y': 90, 'width': w, 'height': 640})
        c.close()
    b.close()
    print('console errors:', errs[:5] or 'none')

# ---------- 한 장으로 합치기 ----------
W, M = 1560, 48
CW = W - M * 2
og = Image.open('/workspace/bellarich-site/sim/assets/og-sim.jpg').convert('RGB')
pchero = Image.open(os.path.join(TMP, 'og-pc-hero.png')).convert('RGB')
m390 = Image.open(os.path.join(TMP, 'og-m390-hero.png')).convert('RGB')
m360 = Image.open(os.path.join(TMP, 'og-m360-hero.png')).convert('RGB')
m320 = Image.open(os.path.join(TMP, 'og-m320-hero.png')).convert('RGB')
pcguid = Image.open(os.path.join(TMP, 'og-pc-guide.png')).convert('RGB')
mguid = Image.open(os.path.join(TMP, 'og-m390-guide.png')).convert('RGB')


def fit(im, w):
    return im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)


og_f = fit(og, CW)
pchero_f = fit(pchero, CW)
mh = 660
ms = [fit(im, round(im.width * mh / im.height)) for im in (m390, m360, m320)]
gap = 26
mtot = sum(i.width for i in ms) + gap * 2
pcguid_f = fit(pcguid, 900)
mguid_f = fit(mguid, 420)

f_title = ImageFont.truetype(FONT % 'ExtraBold', 44)
f_sub = ImageFont.truetype(FONT % 'Medium', 23)
f_h = ImageFont.truetype(FONT % 'Bold', 27)
f_body = ImageFont.truetype(FONT % 'Regular', 20)

H = (52 + 54 + 34 + 56 + og_f.height + 60 + 52 + pchero_f.height + 60 + 52 + mh + 60
     + 52 + max(pcguid_f.height, mguid_f.height) + 56)
sheet = Image.new('RGB', (W, H), 'white')
d = ImageDraw.Draw(sheet)

y = 52
d.text((M, y), '벨라리치 /sim/ — 카톡 미리보기 이미지 · 히어로 버튼 재배치 · 출자안내서 PDF', font=f_title, fill=NAVY)
y += 54
d.text((M, y), 'https://bellarich.co.kr/sim/  ·  2026-11-30 라이브 확인', font=f_sub, fill=MUTED)
y += 34
d.line([(M, y), (W - M, y)], fill=(226, 219, 206), width=2)
y += 28

d.text((M, y), '① 카톡·SNS 링크 미리보기 — og-sim.jpg (1200×630)', font=f_h, fill=GOLD)
y += 48
sheet.paste(og_f, (M, y))
y += og_f.height + 60

d.text((M, y), '② PC 1440 — 제목 줄 오른쪽 끝 `출자 신청하기`, 그 아래 `출자안내서` · `문서자료` 2버튼', font=f_h, fill=GOLD)
y += 48
sheet.paste(pchero_f, (M, y))
y += pchero_f.height + 60

d.text((M, y), '③ 모바일 390 · 360 · 320 — 제목 옆(끝줄)에 붙는 출자 신청하기, 2버튼 같은 크기 한 줄', font=f_h, fill=GOLD)
y += 48
x = M + (CW - mtot) // 2
for im in ms:
    sheet.paste(im, (x, y))
    x += im.width + gap
y += mh + 60

d.text((M, y), '④ 출자안내서 모달 — 3호 전체 7p PDF 열기·다운로드 (PC / 모바일 390)', font=f_h, fill=GOLD)
y += 48
sheet.paste(pcguid_f, (M, y))
sheet.paste(mguid_f, (M + pcguid_f.width + 40, y))
y += max(pcguid_f.height, mguid_f.height) + 24
d.text((M, y), '전체 PDF: https://bellarich.co.kr/sim/assets/bellarich-3ho-guide.pdf  (HTTP 200 · 7p · 3.49MB)',
       font=f_body, fill=MUTED)

sheet.save(OUT)
print('sheet ->', OUT, sheet.size)
