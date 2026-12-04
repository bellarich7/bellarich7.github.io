import json
import sys
from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else 'file:///workspace/bellarich-site/card/index.html'
PFX = sys.argv[2] if len(sys.argv) > 2 else 'local'
OUT = sys.argv[3] if len(sys.argv) > 3 else '/workspace/bellarich-site/shots/card/'

JS = """() => {
  const r = e => { if(!e) return null; const b = e.getBoundingClientRect();
    return {t:+b.top.toFixed(1), h:+b.height.toFixed(1), w:+b.width.toFixed(1)}; };
  return {
    vw: innerWidth,
    overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    docH: document.documentElement.scrollHeight,
    card: r(document.querySelector('.card')),
    hero: r(document.querySelector('.hero__stage')),
    img: r(document.querySelector('.hero__photo img')),
    heroAR: (() => { const e = document.querySelector('.hero__stage'); return getComputedStyle(e).aspectRatio; })(),
    info: r(document.querySelector('.info')),
    rows: [...document.querySelectorAll('.info__row')].map(e => +e.getBoundingClientRect().height.toFixed(1)),
    links: [...document.querySelectorAll('.lk')].map(e => ({t: e.innerText.trim(), h: +e.getBoundingClientRect().height.toFixed(1)})),
    linkT: [...document.querySelectorAll('.lk__t')].map(e => getComputedStyle(e).fontSize + '/' + getComputedStyle(e).fontWeight),
    ic: [...document.querySelectorAll('.lk__ic')].map(e => { const b = e.getBoundingClientRect(); return [Math.round(b.width), Math.round(b.height)]; }),
    acts: r(document.querySelector('.acts')),
    foot: r(document.querySelector('.foot')),
    bodyBG: getComputedStyle(document.body).backgroundColor,
    themeColor: (document.querySelector('meta[name=theme-color]') || {}).content || null,
    h1: (document.querySelector('h1') || {}).textContent || null,
    counts: document.querySelectorAll('.lk').length + '/' + document.querySelectorAll('.sns').length + '/' +
            document.querySelectorAll('.info__row').length + '/' + document.querySelectorAll('.foot a').length
  };
}"""

with sync_playwright() as p:
    b = p.chromium.launch()
    for name, vw, vh, dsf, mob in (('m390', 390, 844, 2, True),
                                   ('m360', 360, 780, 2, True),
                                   ('pc1440', 1440, 900, 1, False)):
        ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=dsf,
                            is_mobile=mob, has_touch=mob)
        pg = ctx.new_page()
        errs = []
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(URL, wait_until='load')
        pg.wait_for_timeout(900)
        pg.evaluate("() => document.fonts && document.fonts.ready")
        pg.wait_for_timeout(500)
        print(name, json.dumps(pg.evaluate(JS), ensure_ascii=False))
        pg.screenshot(path=OUT + PFX + '-' + name + '-full.png', full_page=True)
        pg.screenshot(path=OUT + PFX + '-' + name + '-top.png')
        if errs:
            print('ERRORS', name, errs)
        ctx.close()
    b.close()
