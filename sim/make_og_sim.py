#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""카톡·SNS 링크 미리보기용 /sim/ 전용 OG 이미지(1200×630)를 만듭니다.

    PLAYWRIGHT_BROWSERS_PATH=/workspace/.cache/ms-playwright \
    LD_LIBRARY_PATH=/workspace/.libs/root/usr/lib/x86_64-linux-gnu python3 make_og_sim.py

결과: sim/assets/og-sim.jpg (1200×630, JPG q92)
디자인: 딥네이비 + 골드, BellaRich 로고, '내 소득세 절세금액 알아보기',
        '벤처투자 소득공제 · 3년 만기 예상수익 계산'
"""
import base64
import os
import pathlib

from PIL import Image
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(os.path.dirname(os.path.abspath(__file__)))
SITE = HERE.parent
FONTS = pathlib.Path('/workspace/og-work/fonts')
BUILD = HERE / 'shots'
OUT = HERE / 'assets' / 'og-sim.jpg'

NAVY = '#0B1933'
GOLD = '#C5A47E'
GOLD_L = '#E4C9A4'
GOLD_D = '#A8855A'


def font_face(family, file, weight):
    data = base64.b64encode((FONTS / file).read_bytes()).decode()
    kind = 'woff2' if file.endswith('.woff2') else 'opentype'
    return ("@font-face{font-family:'%s';font-weight:%s;font-style:normal;font-display:block;"
            "src:url(data:font/%s;base64,%s) format('%s');}" % (family, weight, kind, data, kind))


FONT_CSS = '\n'.join([
    font_face('Pretendard', 'Pretendard-Medium.otf', 500),
    font_face('Pretendard', 'Pretendard-SemiBold.otf', 600),
    font_face('Pretendard', 'Pretendard-Bold.otf', 700),
    font_face('SerifKR', 'NotoSerifKR-600.woff2', 600),
    font_face('SerifKR', 'NotoSerifKR-700.woff2', 700),
])

_LOGO_RAW = (SITE / 'assets' / 'logo-symbol.html').read_text(encoding='utf-8').strip()
LOGO_LIGHT = (_LOGO_RAW.replace('var(--br-blk,#0B1933)', 'transparent')
              .replace('var(--br-let,#FFFFFF)', '#FFFFFF')
              .replace('var(--br-gold,#E4B477)', GOLD))

HTML = """<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><style>
%(fonts)s
*{box-sizing:border-box;margin:0;padding:0}
body{background:#fff;-webkit-font-smoothing:antialiased;text-rendering:geometricPrecision}
.canvas{position:relative;overflow:hidden;width:1200px;height:630px;background:%(navy)s;
  font-family:'Pretendard',sans-serif;color:#fff}
.deep{position:absolute;inset:0;
  background:radial-gradient(112%% 104%% at 8%% 10%%,rgba(35,59,99,.95) 0%%,rgba(11,25,51,0) 62%%),
             radial-gradient(74%% 96%% at 100%% 112%%,rgba(197,164,126,.22) 0%%,rgba(197,164,126,0) 62%%)}
.grid{position:absolute;inset:0;
  background-image:repeating-linear-gradient(90deg,rgba(255,255,255,.045) 0 1px,transparent 1px 150px);
  -webkit-mask-image:linear-gradient(90deg,rgba(0,0,0,.85) 0%%,rgba(0,0,0,.3) 58%%,rgba(0,0,0,0) 88%%)}
.hair{position:absolute;left:0;right:0;bottom:0;height:4px;
  background:linear-gradient(90deg,rgba(197,164,126,0) 0%%,rgba(197,164,126,.85) 18%%,
             rgba(197,164,126,.2) 62%%,rgba(197,164,126,0) 100%%)}
.ring{position:absolute;right:-132px;top:96px;width:520px;height:520px;border-radius:50%%;
  border:1px solid rgba(197,164,126,.30)}
.ring::after{content:"";position:absolute;inset:44px;border-radius:50%%;border:1px solid rgba(197,164,126,.16)}
.coin{position:absolute;right:64px;bottom:56px;width:238px;height:238px;border-radius:50%%;
  background:radial-gradient(circle at 34%% 28%%,rgba(228,201,164,.22) 0%%,rgba(197,164,126,.07) 46%%,rgba(197,164,126,0) 70%%);
  border:1px solid rgba(197,164,126,.34);display:flex;flex-direction:column;
  align-items:center;justify-content:center;gap:2px}
.coin b{font-family:'SerifKR',serif;font-size:62px;font-weight:700;color:%(gold_l)s;line-height:1;
  letter-spacing:-.02em}
.coin span{font-size:14px;font-weight:600;letter-spacing:.22em;color:rgba(228,201,164,.82)}
.copy{position:absolute;left:84px;top:62px;width:720px;z-index:3}
.logo-row{display:flex;align-items:center;gap:18px;margin-bottom:44px}
.logo-row .br-logo{height:42px;display:block;overflow:visible}
.logo-row .rule{flex:1;height:1px;background:linear-gradient(90deg,rgba(197,164,126,.55),rgba(197,164,126,0))}
.eyebrow{display:flex;align-items:center;gap:12px;margin-bottom:20px;
  font-size:13px;font-weight:700;letter-spacing:.26em;color:%(gold_l)s;text-transform:uppercase}
.eyebrow::before{content:"";width:26px;height:1px;background:%(gold)s}
h1{font-family:'SerifKR',serif;font-weight:600;font-size:74px;line-height:1.24;letter-spacing:-.04em;color:#fff}
h1 em{font-style:normal;color:%(gold_l)s}
.sub{margin-top:26px;padding-top:22px;border-top:1px solid rgba(197,164,126,.34);
  font-size:24px;line-height:1.5;font-weight:600;color:rgba(246,243,237,.88);letter-spacing:-.01em}
.sub i{font-style:normal;color:%(gold)s;margin:0 10px}
.foot{position:absolute;left:84px;bottom:44px;font-size:16px;font-weight:600;
  letter-spacing:.06em;color:rgba(228,201,164,.88);z-index:3}
.foot span{color:rgba(246,243,237,.5);font-weight:500;margin-left:12px;letter-spacing:.02em}
</style></head><body>
<div class="canvas">
  <div class="deep"></div><div class="grid"></div>
  <div class="ring"></div>
  <div class="coin"><b>3년</b><span>MATURITY</span></div>
  <div class="copy">
    <div class="logo-row">
      <svg class="br-logo" viewBox="0 0 237.33 62.74"><defs>%(logo)s</defs><use href="#brLogo"/></svg>
      <span class="rule"></span>
    </div>
    <p class="eyebrow">Private Investment Association · 3호</p>
    <h1>내 소득세 절세금액<br><em>알아보기</em></h1>
    <p class="sub">벤처투자 소득공제<i>·</i>3년 만기 예상수익 계산</p>
  </div>
  <p class="foot">bellarich.co.kr/sim<span>벨라리치(주)</span></p>
  <div class="hair"></div>
</div>
</body></html>
""" % dict(fonts=FONT_CSS, logo=LOGO_LIGHT, navy=NAVY, gold=GOLD, gold_l=GOLD_L)


def main():
    BUILD.mkdir(parents=True, exist_ok=True)
    html_path = BUILD / 'og-sim.html'
    html_path.write_text(HTML, encoding='utf-8')
    png = BUILD / 'og-sim@2x.png'
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': 1200, 'height': 630}, device_scale_factor=2)
        pg.goto(html_path.as_uri(), wait_until='networkidle')
        pg.wait_for_timeout(300)
        pg.screenshot(path=str(png))
        b.close()
    im = Image.open(png).convert('RGB').resize((1200, 630), Image.LANCZOS)
    im.save(OUT, 'JPEG', quality=92, optimize=True, progressive=True)
    print('written', OUT, im.size, '%.0f KB' % (OUT.stat().st_size / 1024))


if __name__ == '__main__':
    main()
