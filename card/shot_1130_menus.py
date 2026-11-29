import json
import sys
from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else 'file:///workspace/bellarich-site/card/index.html'
PFX = sys.argv[2] if len(sys.argv) > 2 else 'local'
OUT = sys.argv[3] if len(sys.argv) > 3 else '/workspace/bellarich-site/shots/card/'

JS = """() => {
  const q = s => { const e = document.querySelector(s); if(!e) return null; const r = e.getBoundingClientRect();
    return {t:+r.top.toFixed(1), h:+r.height.toFixed(1), w:+r.width.toFixed(1)}; };
  const row = document.querySelector('.lk');
  const ic = document.querySelector('.lk__ic');
  const t = document.querySelector('.lk__t');
  const k = document.querySelector('.info__row--lg .info__k');
  const v = document.querySelector('.info__row--lg .info__v');
  const cs = e => e ? getComputedStyle(e) : null;
  const rects = [...document.querySelectorAll('.lk')].map(e => +e.getBoundingClientRect().height.toFixed(1));
  return {
    vw: window.innerWidth,
    overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    docH: document.documentElement.scrollHeight,
    linkRowH: rects,
    icon: ic ? {w:+ic.getBoundingClientRect().width.toFixed(1), h:+ic.getBoundingClientRect().height.toFixed(1), radius:cs(ic).borderRadius} : null,
    svg: (() => { const s = document.querySelector('.lk__ic svg'); if(!s) return null; const r = s.getBoundingClientRect(); return {w:+r.width.toFixed(1), h:+r.height.toFixed(1)}; })(),
    titleFont: t ? cs(t).fontSize + ' / ' + cs(t).fontWeight : null,
    infoKFont: k ? cs(k).fontSize + ' / ' + cs(k).fontWeight : null,
    infoVFont: v ? cs(v).fontSize : null,
    infoRowH: [...document.querySelectorAll('.info__row')].map(e => +e.getBoundingClientRect().height.toFixed(1)),
    links: q('.links'), sns: q('.sns'), acts: q('.acts'), foot: q('.foot')
  };
}"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                        is_mobile=True, has_touch=True,
                        user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(URL, wait_until='load')
    pg.wait_for_timeout(1200)
    pg.evaluate("() => document.fonts && document.fonts.ready")
    pg.wait_for_timeout(600)
    print('M390', json.dumps(pg.evaluate(JS), ensure_ascii=False))
    pg.screenshot(path=OUT + PFX + '-m390-full.png', full_page=True)
    el = pg.query_selector('.links')
    if el:
        el.screenshot(path=OUT + PFX + '-m390-links.png')
    ctx.close()

    ctx = b.new_context(viewport={'width': 360, 'height': 780}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg = ctx.new_page(); pg.goto(URL, wait_until='load'); pg.wait_for_timeout(1200)
    m = pg.evaluate(JS)
    print('M360', json.dumps({k: m[k] for k in ('overflowX', 'linkRowH', 'icon', 'titleFont', 'infoKFont', 'docH')}, ensure_ascii=False))
    ctx.close()

    ctx = b.new_context(viewport={'width': 1440, 'height': 900}, device_scale_factor=1)
    pg = ctx.new_page(); pg.goto(URL, wait_until='load'); pg.wait_for_timeout(1200)
    m = pg.evaluate(JS)
    print('PC1440', json.dumps({k: m[k] for k in ('overflowX', 'linkRowH', 'icon', 'svg', 'titleFont', 'infoKFont', 'infoRowH')}, ensure_ascii=False))
    el = pg.query_selector('.links')
    if el:
        el.screenshot(path=OUT + PFX + '-pc-links.png')
    ctx.close()
    b.close()
    print('ERRORS', errs)
