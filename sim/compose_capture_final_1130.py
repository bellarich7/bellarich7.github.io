#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""/sim/ 라이브 최종 확인 캡처 — 히어로(PC·모바일)·입력/결과 카드(50% 문구 삭제)·새 OG 이미지.

    PLAYWRIGHT_BROWSERS_PATH=/workspace/.cache/ms-playwright \
    LD_LIBRARY_PATH=/workspace/.libs/root/usr/lib/x86_64-linux-gnu python3 compose_capture_final_1130.py

결과: downloads/벨라리치_시뮬레이터_최종정리_2026-11-30.png
"""
import os

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

URL = 'https://bellarich.co.kr/sim/?v=1130b'
TMP = '/workspace/bellarich-site/sim/shots/live'
os.makedirs(TMP, exist_ok=True)
OUT = '/workspace/downloads/벨라리치_시뮬레이터_최종정리_2026-11-30.png'
FONT = '/workspace/og-work/fonts/Pretendard-%s.otf'
NAVY, GOLD, MUTED = (11, 25, 51), (154, 123, 87), (90, 102, 122)

READ = r"""() => {
  const box = el => { const r = el.getBoundingClientRect();
    return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width),
            h: Math.round(r.height), r: Math.round(r.right), b: Math.round(r.bottom)}; };
  const h1 = document.querySelector('.hero h1'), cta = document.querySelector('.hero__cta');
  const inner = document.querySelector('.hero__in');
  const lines = (() => { const rg = document.createRange(); rg.selectNodeContents(h1);
    const rects = [...rg.getClientRects()].filter(x => x.width > 1);
    // 같은 높이(±3px) 사각형은 한 줄로 묶는다
    const rows = [];
    rects.forEach(x => { const row = rows.find(r => Math.abs(r.top - x.top) <= 3);
      if (row) { row.top = Math.min(row.top, x.top); row.bottom = Math.max(row.bottom, x.bottom);
                 row.right = Math.max(row.right, x.right); }
      else rows.push({top: x.top, bottom: x.bottom, right: x.right}); });
    return rows.map(r => ({top: Math.round(r.top), bottom: Math.round(r.bottom), right: Math.round(r.right)}));
  })();
  const de = document.documentElement, bad = [];
  document.querySelectorAll('body *').forEach(el => { const r = el.getBoundingClientRect();
    if (r.width > 0 && (r.right > de.clientWidth + 2 || r.left < -2)) {
      const c = (el.className || '').toString();
      if (!/br-sprite/.test(c)) bad.push(el.tagName + '.' + c.slice(0, 24)); } });
  const txt = el => el ? el.textContent.trim().replace(/\s+/g, ' ') : null;
  const last = lines[lines.length - 1] || null;
  const c = cta.getBoundingClientRect();
  return {
    h1: box(h1), lines: lines, cta: box(cta),
    ctaRightGap: Math.round(inner.getBoundingClientRect().right - c.right),
    ctaCenterVsLastLine: last ? Math.round((c.top + c.bottom) / 2 - (last.top + last.bottom) / 2) : null,
    heroSub: txt(document.querySelector('.hero__sub')),
    panelText: txt(document.querySelector('.panel')),
    resultText: txt(document.querySelector('.rcards')),
    pctInPanel: (document.querySelector('.panel').innerText.match(/50%/g) || []).length,
    pctInResult: (document.querySelector('.rcards').innerText.match(/50%/g) || []).length,
    pctInTnote: (document.querySelector('.tnote').innerText.match(/50%/g) || []).length,
    og: document.querySelector('meta[property="og:image"]').content,
    ogAlt: document.querySelector('meta[property="og:image:alt"]').content,
    overflow: {scrollW: de.scrollWidth, vw: de.clientWidth, bad: bad.slice(0, 5)}
  };
}
"""


def show(tag, s):
    print('\n==', tag)
    print('  h1', s['h1'], '줄', s['lines'])
    print('  CTA', s['cta'], '| 오른쪽여백', s['ctaRightGap'],
          '| 마지막줄 중심과 세로차', s['ctaCenterVsLastLine'])
    print('  히어로 설명:', s['heroSub'])
    print('  50%% — 입력카드 %d · 결과카드 %d · 참고박스 %d'
          % (s['pctInPanel'], s['pctInResult'], s['pctInTnote']))
    print('  og', s['og'], '|', s['ogAlt'])
    print('  overflow', s['overflow'])


with sync_playwright() as p:
    b = p.chromium.launch()
    errs = []
    ctx = b.new_context(viewport={'width': 1440, 'height': 950})
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
    pg.goto(URL, wait_until='networkidle')
    pg.wait_for_timeout(600)
    pc = pg.evaluate(READ)
    show('PC 1440', pc)
    pg.screenshot(path=os.path.join(TMP, 'fin-pc-hero.png'),
                  clip={'x': 0, 'y': 0, 'width': 1440, 'height': 470})
    box = pg.evaluate("""() => { const cs = ['#result'];
        const el = document.querySelector('.rcards');
        const p = document.querySelector('.panel').closest('section');
        const r = el.getBoundingClientRect(), q = p.getBoundingClientRect();
        return {panelTop: Math.round(q.top + window.scrollY), rcardsTop: Math.round(r.top + window.scrollY),
                rcardsBottom: Math.round(r.bottom + window.scrollY)}; }""")
    pg.screenshot(path=os.path.join(TMP, 'fin-pc-cards.png'),
                  clip={'x': 0, 'y': box['panelTop'] - 18, 'width': 1440,
                        'height': box['rcardsBottom'] - box['panelTop'] + 46}, full_page=True)
    ctx.close()

    mo = {}
    for w in (390, 360, 320):
        c = b.new_context(viewport={'width': w, 'height': 900}, device_scale_factor=2,
                          is_mobile=True, has_touch=True)
        pp = c.new_page()
        pp.goto(URL, wait_until='networkidle')
        pp.wait_for_timeout(600)
        s = pp.evaluate(READ)
        show('MO %d' % w, s)
        mo[w] = s
        pp.screenshot(path=os.path.join(TMP, 'fin-m%d-hero.png' % w),
                      clip={'x': 0, 'y': 0, 'width': w, 'height': 470})
        if w == 390:
            b2 = pp.evaluate("""() => { const p = document.querySelector('.panel').closest('section');
                const el = document.querySelector('.rcards');
                const q = p.getBoundingClientRect(), r = el.getBoundingClientRect();
                return {panelTop: Math.round(q.top + window.scrollY),
                        rcardsBottom: Math.round(r.bottom + window.scrollY)}; }""")
            pp.screenshot(path=os.path.join(TMP, 'fin-m390-cards.png'),
                          clip={'x': 0, 'y': b2['panelTop'] - 14, 'width': w,
                                'height': b2['rcardsBottom'] - b2['panelTop'] + 34}, full_page=True)
        c.close()
    b.close()
    print('\nconsole errors:', errs[:5] or 'none')

# ---------- 한 장으로 합치기 ----------
W, M = 1560, 48
CW = W - M * 2
og = Image.open('/workspace/bellarich-site/sim/assets/og-sim.jpg').convert('RGB')
pch = Image.open(os.path.join(TMP, 'fin-pc-hero.png')).convert('RGB')
pcc = Image.open(os.path.join(TMP, 'fin-pc-cards.png')).convert('RGB')
m390c = Image.open(os.path.join(TMP, 'fin-m390-cards.png')).convert('RGB')
ms = [Image.open(os.path.join(TMP, 'fin-m%d-hero.png' % w)).convert('RGB') for w in (390, 360, 320)]


def fit(im, w):
    return im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)


og_f = fit(og, CW)
pch_f = fit(pch, CW)
pcc_f = fit(pcc, CW)
mh = 640
ms_f = [fit(im, round(im.width * mh / im.height)) for im in ms]
gap = 26
mtot = sum(i.width for i in ms_f) + gap * 2
mcar_f = fit(m390c, 470)

f_title = ImageFont.truetype(FONT % 'ExtraBold', 44)
f_sub = ImageFont.truetype(FONT % 'Medium', 23)
f_h = ImageFont.truetype(FONT % 'Bold', 27)
f_body = ImageFont.truetype(FONT % 'Regular', 20)

H = (52 + 54 + 34 + 52 + og_f.height + 58 + 52 + pch_f.height + 58 + 52 + pcc_f.height + 58
     + 52 + mh + 58 + 52 + mcar_f.height + 58 + 56)
sheet = Image.new('RGB', (W, H), 'white')
d = ImageDraw.Draw(sheet)

y = 52
d.text((M, y), '벨라리치 /sim/ — 최종 정리 (2026-11-30)', font=f_title, fill=NAVY)
y += 54
d.text((M, y), 'https://bellarich.co.kr/sim/  ·  라이브 확인', font=f_sub, fill=MUTED)
y += 34
d.line([(M, y), (W - M, y)], fill=(226, 219, 206), width=2)
y += 24

d.text((M, y), '① 링크 미리보기 og-sim.jpg (1200×630) — 오른쪽 `3년 MATURITY` 원형 배지 삭제', font=f_h, fill=GOLD)
y += 46
sheet.paste(og_f, (M, y))
y += og_f.height + 58

d.text((M, y), '② PC 1440 히어로 — `출자 신청하기`는 `알아보기` 오른쪽 끝', font=f_h, fill=GOLD)
y += 46
sheet.paste(pch_f, (M, y))
y += pch_f.height + 58

d.text((M, y), '③ PC 1440 입력·결과 카드 — `소득공제 한도 50%%` 안내 두 곳 삭제 (입력 카드 하단·결과 카드 중간)', font=f_h, fill=GOLD)
y += 46
sheet.paste(pcc_f, (M, y))
y += pcc_f.height + 58

d.text((M, y), '④ 모바일 390 · 360 · 320 히어로 — `출자 신청하기`가 `알아보기` 줄 높이에 딱 붙음 (320은 제목이 한 줄이라 아래 오른쪽)',
       font=f_h, fill=GOLD)
y += 46
x = M + (CW - mtot) // 2
for im in ms_f:
    sheet.paste(im, (x, y))
    x += im.width + gap
y += mh + 58

d.text((M, y), '⑤ 모바일 390 입력·결과 카드 — 50%% 안내 없음, 숫자는 그대로(환급 1,155 · 추가 300 · 합계 1,455만원)',
       font=f_h, fill=GOLD)
y += 46
sheet.paste(mcar_f, (M + (CW - mcar_f.width) // 2, y))
y += mcar_f.height + 24
d.text((M, y), '참고 표 A 아래 크림 박스의 `소득공제 한도 — 해당 과세연도 종합소득금액의 50%` 안내만 유지',
       font=f_body, fill=MUTED)

sheet.save(OUT)
print('sheet ->', OUT, sheet.size)
