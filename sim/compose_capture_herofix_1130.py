#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""/sim/ 히어로 수정 라이브 확인 캡처 → downloads/벨라리치_시뮬레이터_히어로수정_2026-11-30.png"""
import os
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageFont

URL = 'https://bellarich.co.kr/sim/?v=2f4df81'
TMP = '/workspace/bellarich-site/sim/shots/live'
os.makedirs(TMP, exist_ok=True)
OUT = '/workspace/downloads/벨라리치_시뮬레이터_히어로수정_2026-11-30.png'

FONT = '/workspace/og-work/fonts/Pretendard-%s.otf'
NAVY, GOLD, MUTED = (11, 25, 51), (154, 123, 87), (90, 102, 122)


def shot(page, path, w, h):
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
    pg.screenshot(path=os.path.join(TMP, 'pc_hero.png'), clip={'x': 0, 'y': 0, 'width': 1440, 'height': 600})
    ctx.close()

    for w, h in ((390, 470), (360, 470)):
        c = b.new_context(viewport={'width': w, 'height': 900}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pp = c.new_page()
        pp.goto(URL, wait_until='networkidle')
        pp.wait_for_timeout(500)
        pp.screenshot(path=os.path.join(TMP, 'm%d_hero.png' % w), clip={'x': 0, 'y': 0, 'width': w, 'height': h})
        if w == 390:
            pp.click('[data-modal="guide"]')
            pp.wait_for_timeout(700)
            pp.screenshot(path=os.path.join(TMP, 'm390_guide.png'), clip={'x': 0, 'y': 0, 'width': w, 'height': 640})
        c.close()
    b.close()

W, M = 1560, 48
CW = W - M * 2
pc = Image.open(os.path.join(TMP, 'pc_hero.png'))
m390 = Image.open(os.path.join(TMP, 'm390_hero.png'))
m360 = Image.open(os.path.join(TMP, 'm360_hero.png'))
mguide = Image.open(os.path.join(TMP, 'm390_guide.png'))


def fit(im, w):
    return im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)


pc = fit(pc, CW)
mh = 700
m390 = fit(m390, round(m390.width * mh / m390.height))
m360 = fit(m360, round(m360.width * mh / m360.height))
gap = 28
mw = m390.width + m360.width + gap
shift = (CW - mw) // 2
mguide = fit(mguide, round(mguide.width * mh / mguide.height))

f_title = ImageFont.truetype(FONT % 'ExtraBold', 46)
f_sub = ImageFont.truetype(FONT % 'Medium', 24)
f_h = ImageFont.truetype(FONT % 'Bold', 28)
f_body = ImageFont.truetype(FONT % 'Regular', 21)

H = 48 + 60 + 46 + 40 + pc.height + 40 + 46 + mh + 40 + 46 + mh + 60
img = Image.new('RGB', (W, H), (250, 248, 245))
d = ImageDraw.Draw(img)
y = 44
d.text((M, y), '벨라리치 시뮬레이터 — 히어로 제목·문구 변경 · 버튼 3개 한 줄', font=f_title, fill=NAVY)
y += 64
d.text((M, y), 'https://bellarich.co.kr/sim/   ·   라이브 확인 2026-11-30   ·   PC 1440 / 모바일 390·360',
       font=f_sub, fill=GOLD)
y += 46
d.line([(M, y), (W - M, y)], fill=(219, 210, 196), width=2)
y += 26


def label(y, txt, sub=None):
    d.text((M, y), txt, font=f_h, fill=NAVY)
    if sub:
        d.text((M + d.textlength(txt, font=f_h) + 16, y + 6), sub, font=f_body, fill=MUTED)
    return y + 44


y = label(y, '① PC 1440', '내 소득세 절세금액 알아보기 · 버튼 3개 각 200×58, 3열 한 줄')
img.paste(pc, (M, y))
y += pc.height + 40

y = label(y, '② 모바일 390 · 360', '3개 버튼 각 112.7×54 / 102.7×54 — 같은 너비·높이, 글자 1줄 유지')
img.paste(m390, (M + shift, y))
img.paste(m360, (M + shift + m390.width + gap, y))
y += mh + 40

y = label(y, '③ 출자안내서 모달 (390)', '바뀐 버튼 이름 그대로 눌러서 안내서가 열리는지 확인')
img.paste(mguide, (M + (CW - mguide.width) // 2, y))
y += mguide.height + 40

img = img.crop((0, 0, W, min(y, H)))
img.save(OUT)
print('saved', OUT, img.size)
