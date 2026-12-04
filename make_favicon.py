#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Builds the site favicon set from the official BellaRich logo.

Source of truth: assets/logo-symbol.html (the building-silhouette "Bella Rich"
wordmark that the homepage header/hero draws). Navbar "BR" mark is retired.

Layout: navy square (the homepage hero tone, #0B1933), logo reversed —
skyline + "Bella" white, "Rich" gold — filling 94.5% of the width so the
wordmark stays as large as a 3.78:1 mark can be inside a 1:1 canvas.

Outputs (all 1:1):
  favicon.ico                16·32·48·64·96·192 frames (Google wants 48-multiples)
  assets/icon-32.png         32   (legacy links)
  assets/icon-48.png         48
  assets/icon-96.png         96
  assets/icon-144.png        144
  assets/icon-192.png        192
  assets/icon-512.png        512
  assets/apple-touch-icon.png 180 (iOS rounds it itself, so keep it full-bleed)

Run:  LD_LIBRARY_PATH=/workspace/.chromedeps/root/usr/lib/x86_64-linux-gnu \
        python3 bellarich-site/make_favicon.py
      (Chromium is needed only to rasterise the SVG once at 2048px; every
       smaller size is a high-quality downscale of that master.)
"""
import os
import re

from PIL import Image
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, 'assets')
SYMBOL = os.path.join(ASSETS, 'logo-symbol.html')

NAVY = '#0B1933'
WHITE = '#FFFFFF'
GOLD = '#E4B477'
WIDTH_FRAC = 0.945
VB_W, VB_H = 237.33, 62.74
ASPECT = VB_W / VB_H
MASTER = 2048

ICO_SIZES = [16, 32, 48, 64, 96, 192]
PNG_SIZES = [32, 48, 96, 144, 192, 512]
APPLE = 180


def build_svg():
    sym = open(SYMBOL, encoding='utf-8').read()
    sym = sym.replace('var(--br-blk,#0B1933)', WHITE)
    sym = sym.replace('var(--br-let,#FFFFFF)', NAVY)
    sym = sym.replace('var(--br-gold,#E4B477)', GOLD)
    sym = sym.replace('<g id="brLogo">', '<g>')
    lw = 100.0 * WIDTH_FRAC
    lh = lw / ASPECT
    x = (100.0 - lw) / 2
    y = (100.0 - lh) / 2
    s = lw / VB_W
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
        'viewBox="0 0 100 100">'
        '<rect x="0" y="0" width="100" height="100" fill="%s"/>'
        '<g transform="translate(%.4f %.4f) scale(%.6f)">%s</g>'
        '</svg>' % (MASTER, MASTER, NAVY, x, y, s, sym)
    )


def master_png(path):
    svg = build_svg()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={'width': MASTER, 'height': MASTER},
                                device_scale_factor=1)
        page.set_content('<html><body style="margin:0;padding:0">%s</body></html>' % svg)
        page.screenshot(path=path, clip={'x': 0, 'y': 0,
                                         'width': MASTER, 'height': MASTER})
        browser.close()


def main():
    tmp_master = os.path.join(HERE, 'tmp', '_favicon_master.png')
    os.makedirs(os.path.dirname(tmp_master), exist_ok=True)
    master_png(tmp_master)
    base = Image.open(tmp_master).convert('RGB')

    for size in PNG_SIZES:
        out = os.path.join(ASSETS, 'icon-%d.png' % size)
        base.resize((size, size), Image.LANCZOS).save(out, optimize=True)
        print('wrote', out)
    apple = os.path.join(ASSETS, 'apple-touch-icon.png')
    base.resize((APPLE, APPLE), Image.LANCZOS).save(apple, optimize=True)
    print('wrote', apple)

    frames = [base.resize((s, s), Image.LANCZOS).convert('RGBA') for s in ICO_SIZES]
    ico = os.path.join(HERE, 'favicon.ico')
    frames[-1].save(ico, format='ICO', sizes=[(s, s) for s in ICO_SIZES],
                    append_images=frames[:-1])
    print('wrote', ico)


if __name__ == '__main__':
    main()
