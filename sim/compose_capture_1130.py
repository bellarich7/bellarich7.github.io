#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""/sim/ 라이브 확인 캡처 → downloads/벨라리치_시뮬레이터_버튼배치_2026-11-30.png 한 장으로 합칩니다."""
import os
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageFont

URL = 'https://bellarich.co.kr/sim/?v=1130shot'
TMP = '/workspace/bellarich-site/sim/shots/live'
os.makedirs(TMP, exist_ok=True)
OUT = '/workspace/downloads/벨라리치_시뮬레이터_버튼배치_2026-11-30.png'

FONT = '/workspace/og-work/fonts/Pretendard-%s.otf'
NAVY, GOLD, INK, MUTED = (11, 25, 51), (154, 123, 87), (11, 25, 51), (90, 102, 122)


def shot_hero(page, path, w, h):
    page.set_viewport_size({'width': w, 'height': h})
    page.goto(URL, wait_until='networkidle')
    page.wait_for_timeout(500)
    page.screenshot(path=path, clip={'x': 0, 'y': 0, 'width': w, 'height': h})


with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 1440, 'height': 950})
    pg = ctx.new_page()
    pg.goto(URL, wait_until='networkidle')
    pg.wait_for_timeout(600)
    pg.screenshot(path=os.path.join(TMP, 'pc_hero.png'), clip={'x': 0, 'y': 0, 'width': 1440, 'height': 620})
    pg.click('[data-modal="docs"]')
    pg.wait_for_timeout(500)
    pg.screenshot(path=os.path.join(TMP, 'pc_docs.png'), clip={'x': 240, 'y': 60, 'width': 960, 'height': 830})
    ctx.close()

    for w, h in ((390, 470), (360, 470)):
        c = b.new_context(viewport={'width': w, 'height': 900}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pp = c.new_page()
        pp.goto(URL, wait_until='networkidle')
        pp.wait_for_timeout(500)
        pp.screenshot(path=os.path.join(TMP, 'm%d_hero.png' % w), clip={'x': 0, 'y': 0, 'width': w, 'height': h})
        if w == 390:
            pp.click('[data-modal="docs"]')
            pp.wait_for_timeout(500)
            pp.screenshot(path=os.path.join(TMP, 'm390_docs.png'), clip={'x': 0, 'y': 150, 'width': w, 'height': 700})
        c.close()
    b.close()

# ---------- 합치기 ----------
W, M = 1560, 48
CW = W - M * 2
pc = Image.open(os.path.join(TMP, 'pc_hero.png'))
m390 = Image.open(os.path.join(TMP, 'm390_hero.png'))
m360 = Image.open(os.path.join(TMP, 'm360_hero.png'))
pcdocs = Image.open(os.path.join(TMP, 'pc_docs.png'))
mdocs = Image.open(os.path.join(TMP, 'm390_docs.png'))


def fit(im, w):
    return im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)


pc = fit(pc, CW)
mh = 700
m390 = fit(m390, round(m390.width * mh / m390.height))
m360 = fit(m360, round(m360.width * mh / m360.height))
gap = 28
mw_total = m390.width + m360.width + gap
shift = (CW - mw_total) // 2
pcdocs = fit(pcdocs, 980)
mdocs = fit(mdocs, mcdocs_w := 470)

f_title = ImageFont.truetype(FONT % 'ExtraBold', 46)
f_sub = ImageFont.truetype(FONT % 'Medium', 24)
f_h = ImageFont.truetype(FONT % 'Bold', 28)
f_body = ImageFont.truetype(FONT % 'Regular', 21)

H = (48 + 60 + 46 + 60 + 46 + 330 + 30 + mh + 60 + 46 + 200
     + max(pcdocs.height, mdocs.height) + 60)


def label(d, y, txt, sub=None):
    d.text((M, y), txt, font=f_h, fill=NAVY)
    if sub:
        d.text((M + d.textlength(txt, font=f_h) + 16, y + 6), sub, font=f_body, fill=MUTED)
    return y + 45


img = Image.new('RGB', (W, H), (250, 248, 245))
d = ImageDraw.Draw(img)
d.text((M, 44), '벨라리치 시뮬레이터 — 히어로 버튼 재배치 · 문서자료 PPT 삭제', font=f_title, fill=NAVY)
d.text((M, 108), 'https://bellarich.co.kr/sim/   ·   라이브 확인 2026-11-30   ·   PC 1440 / 모바일 390·360',
       font=f_sub, fill=GOLD)
d.line([(M, 152), (W - M, 152)], fill=(219, 210, 196), width=2)

y = 176
y = label(d, y, '① PC 1440', '출자 신청하기 620×62 전폭 → 아래 두 버튼 305×54 동일 크기')
img.paste(pc, (M, y))
y += pc.height + 40

y = label(d, y, '② 모바일', '390px · 360px — 출자 신청 전폭 / 아래 두 버튼 같은 너비·높이, 1줄 유지')
img.paste(m390, (M + shift, y))
img.paste(m360, (M + shift + m390.width + gap, y))
y += mh + 40

y = label(d, y, '③ 문서자료 모달', '01 출자신청서류 다운로드 · 02 관련 참고서류(예시) — PPT 섹션 삭제')
img.paste(pcdocs, (M, y))
img.paste(mdocs, (M + pcdocs.width + (CW - pcdocs.width - mdocs.width) // 2, y))
y += max(pcdocs.height, mdocs.height) + 40

img = img.crop((0, 0, W, min(y, H)))
img.save(OUT)
print('saved', OUT, img.size)
