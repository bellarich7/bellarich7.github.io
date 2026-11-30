"""배포된 https://bellarich.co.kr/sim/ 를 실제 브라우저로 확인하고,
PC·모바일 캡처를 한 장(downloads/벨라리치_시뮬레이터_확인_2026-11-30.png)으로 묶습니다.

    PLAYWRIGHT_BROWSERS_PATH=/workspace/.cache/ms-playwright \
    LD_LIBRARY_PATH=/workspace/.libs/root/usr/lib/x86_64-linux-gnu python3 verify_live.py
"""
import os
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageFont

URL = 'https://bellarich.co.kr/sim/?v=1130c'
SIM = '/workspace/bellarich-site/sim/shots'
OUT = '/workspace/downloads/벨라리치_시뮬레이터_확인_2026-11-30.png'

os.makedirs(SIM, exist_ok=True)


def read(page):
    return page.evaluate("""() => {
      const t = s => (document.querySelector(s) || {}).textContent;
      return {
        refund: t('#rRefund').trim(), plus: t('#rPlus').trim(), total: t('#rTotal').trim(),
        rate: t('#rRate').trim(), yrate: t('#rRateY').trim(),
        sub: t('#rRefundSub').trim(), sum: t('#sumLine').trim(),
        tax: [...document.querySelectorAll('#taxLines .eq')].map(e => e.textContent.replace(/\\s+/g,' ').trim()),
        sw: document.documentElement.scrollWidth, vw: document.documentElement.clientWidth
      };
    }""")


with sync_playwright() as p:
    b = p.chromium.launch()

    # ---------- PC ----------
    c = b.new_context(viewport={'width': 1440, 'height': 900}, device_scale_factor=1)
    pg = c.new_page()
    resp = pg.goto(URL, wait_until='networkidle', timeout=60000)
    print('HTTP', resp.status, '| title:', pg.title())
    pg.wait_for_timeout(900)
    d = read(pg)
    print('기본값 :', d['refund'], '|', d['plus'], '|', d['total'], '|', d['rate'], '|', d['yrate'])
    print('  sub  :', d['sub'], '|', d['sum'])
    print('  tax  :', d['tax'])
    print('  overflow:', d['sw'], d['vw'])
    pg.screenshot(path=SIM + '/live-pc-full.png', full_page=True)

    pg.click('#chipsInv .chip[data-v="5000"]')
    pg.wait_for_timeout(250)
    d = read(pg)
    print('5,000만원 :', d['refund'], d['total'], d['rate'], d['yrate'])
    if d['total'] != '2,194만원':
        raise SystemExit('5,000만원 결과가 예상과 다릅니다: ' + d['total'])

    pg.click('#chipsInv .chip[data-v="10000"]')
    pg.wait_for_timeout(250)
    d = read(pg)
    print('1억원     :', d['refund'], d['total'], d['rate'], d['yrate'])
    if d['total'] != '3,271만원':
        raise SystemExit('1억원 결과가 예상과 다릅니다: ' + d['total'])

    # 버튼 계산 + 결과 영역 캡처(1억원 상태)
    pg.evaluate("document.querySelector('#result').scrollIntoView()")
    pg.wait_for_timeout(500)
    pg.screenshot(path=SIM + '/live-pc-result-1eok.png')
    c.close()

    # ---------- 모바일 ----------
    m = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pm = m.new_page()
    pm.goto(URL, wait_until='networkidle', timeout=60000)
    pm.wait_for_timeout(900)
    pm.screenshot(path=SIM + '/live-mo-1.png')
    pm.evaluate("document.querySelector('#result').scrollIntoView()")
    pm.wait_for_timeout(500)
    pm.screenshot(path=SIM + '/live-mo-2.png')
    pm.evaluate("document.querySelector('.tables').scrollIntoView()")
    pm.wait_for_timeout(500)
    pm.screenshot(path=SIM + '/live-mo-3.png')
    d = read(pm)
    print('mobile overflow:', d['sw'], d['vw'], '| 기본값', d['total'], d['rate'])
    m.close()
    b.close()

# ---------- 한 장으로 묶기 ----------
def load(p):
    return Image.open(p).convert('RGB')


pc = load(SIM + '/live-pc-full.png')
mos = [load(SIM + f'/live-mo-{i}.png') for i in (1, 2, 3)]

PC_W = 1120
pc = pc.resize((PC_W, int(pc.height * PC_W / pc.width)), Image.LANCZOS)
MO_W = 390
mos = [im.resize((MO_W, int(im.height * MO_W / im.width)), Image.LANCZOS) for im in mos]

HDR = 96
GAP = 24
PAD = 32
col2_w = MO_W
W = PAD * 2 + PC_W + GAP + col2_w
col2_h = sum(im.height for im in mos) + GAP * (len(mos) - 1)
H = HDR + max(pc.height, col2_h) + PAD

sheet = Image.new('RGB', (W, H), '#FAF8F5')
dr = ImageDraw.Draw(sheet)
try:
    f1 = ImageFont.truetype('/workspace/.local/share/fonts/NotoSansKR.ttf', 30)
except Exception:
    f1 = ImageFont.load_default()
dr.text((PAD, 34), '벨라리치(주)  /sim/ 배포 확인 — 2026-11-30  ·  https://bellarich.co.kr/sim/',
        fill='#0B1933', font=f1)

sheet.paste(pc, (PAD, HDR))
y = HDR
for im in mos:
    sheet.paste(im, (PAD + PC_W + GAP, y))
    y += im.height + GAP

os.makedirs(os.path.dirname(OUT), exist_ok=True)
sheet.save(OUT, optimize=True)
print('saved', OUT, sheet.size, os.path.getsize(OUT) // 1024, 'KB')
