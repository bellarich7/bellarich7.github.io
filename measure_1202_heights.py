#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-02 폰 솔루션 카드 높이 축소 검증 — 카드별 실제 높이/필요 높이(내용)/줄 수/넘침."""
import os, sys, threading, functools
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = 8781
URL = 'http://127.0.0.1:%d/index.html' % PORT

JS = """() => {
  const lines = el => { const rg = document.createRange(); rg.selectNodeContents(el);
    const rects = Array.from(rg.getClientRects());
    if (!rects.length) return 0;
    return new Set(rects.map(x => Math.round(x.top))).size; };
  const out = {vw: innerWidth, scrollW: document.documentElement.scrollWidth, btns: []};
  document.querySelectorAll('.solbtn').forEach(el => {
    const cs = getComputedStyle(el), r = el.getBoundingClientRect();
    const t = el.querySelector('.solbtn__t'), m = el.querySelector('.solbtn__more');
    const tr = t.getBoundingClientRect(), mr = m.getBoundingClientRect();
    const padT = parseFloat(cs.paddingTop), padB = parseFloat(cs.paddingBottom);
    // 내용이 요구하는 최소 높이 = (more 아래끝 - t 위끝) + 위/아래 패딩
    const need = (mr.bottom - tr.top) + padT + padB;
    out.btns.push({t: t.textContent.trim().replace(/\\s+/g,' '), h: +r.height.toFixed(1),
      need: +need.toFixed(1), tLines: lines(t), mLines: lines(m),
      tFs: getComputedStyle(t).fontSize, mFs: getComputedStyle(m).fontSize,
      overflow: el.scrollHeight > el.clientHeight + 1,
      overflowX: el.scrollWidth > el.clientWidth + 1,
      topGap: +(tr.top - r.top).toFixed(1), botGap: +(r.bottom - mr.bottom).toFixed(1)});
  });
  return out;
}"""

handler = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
srv = ThreadingHTTPServer(('127.0.0.1', PORT), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()

VPS = [('M320', 320, 640), ('M360', 360, 780), ('M390', 390, 844), ('T768', 768, 1024), ('PC1440', 1440, 1000)]
with sync_playwright() as p:
    b = p.chromium.launch()
    for label, w, h in VPS:
        ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=1)
        pg = ctx.new_page()
        pg.goto(URL, wait_until='networkidle')
        pg.wait_for_timeout(500)
        pg.evaluate("document.querySelectorAll('.rv').forEach(e=>e.classList.add('in'))")
        pg.wait_for_timeout(200)
        d = pg.evaluate(JS)
        hs = sorted(set(x['h'] for x in d['btns']))
        print('=====', label, 'scrollW', d['scrollW'], '| heights', hs,
              '| needMax', max(x['need'] for x in d['btns']))
        bad = [x for x in d['btns'] if x['overflow'] or x['overflowX'] or x['botGap'] < 0]
        print('  PROBLEM:', [(x['t'], x['h'], x['need'], x['botGap'], x['overflow'], x['overflowX']) for x in bad] or 'none')
        for x in d['btns']:
            print('   %-26s h=%-6s need=%-6s tL=%d mL=%d tFs=%-6s mFs=%-6s top=%-5s bot=%-5s' %
                  (x['t'][:26], x['h'], x['need'], x['tLines'], x['mLines'], x['tFs'], x['mFs'], x['topGap'], x['botGap']))
        ctx.close()
    b.close()
srv.shutdown()
