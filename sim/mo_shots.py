import os
from playwright.sync_api import sync_playwright
URL = 'file:///workspace/bellarich-site/sim/index.html'
OUT = '/workspace/bellarich-site/sim/shots'
with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=3, is_mobile=True, has_touch=True)
    pg = c.new_page(); pg.goto(URL, wait_until='networkidle'); pg.wait_for_timeout(800)
    pg.screenshot(path=OUT + '/mo-hero.png')
    pg.evaluate("window.scrollTo(0, document.querySelector('#result').offsetTop-10)")
    pg.wait_for_timeout(400)
    pg.screenshot(path=OUT + '/mo-result.png')
    pg.evaluate("window.scrollTo(0, document.querySelector('.tables').offsetTop-10)")
    pg.wait_for_timeout(400)
    pg.screenshot(path=OUT + '/mo-tables.png')
    pg.evaluate("window.scrollTo(0, document.querySelectorAll('.tcard')[1].offsetTop-10)")
    pg.wait_for_timeout(400)
    pg.screenshot(path=OUT + '/mo-tableb.png')
    # 5,000만원 테스트 후 결과 캡처
    pg.evaluate("window.scrollTo(0,0)")
    pg.click('#chipsInv .chip[data-v="5000"]')
    pg.click('#chipsTax .chip[data-v="30000"]')
    pg.wait_for_timeout(400)
    pg.evaluate("window.scrollTo(0, document.querySelector('#result').offsetTop-10)")
    pg.wait_for_timeout(400)
    pg.screenshot(path=OUT + '/mo-result-3eok.png')
    c.close(); b.close()
print('ok')
