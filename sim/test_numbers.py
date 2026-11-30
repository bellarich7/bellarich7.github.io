import json
from playwright.sync_api import sync_playwright

U = 'file:///workspace/bellarich-site/sim/index.html'

CASES = [
    # (과세표준, 출자금, 기대 환급, 기대 합계, 기대 수익률)
    (15000, 3000, '1,155만원', '1,455만원', '48.5%'),
    (15000, 5000, '1,694만원', '2,194만원', '43.9%'),
    (15000, 7000, '1,925만원', '2,625만원', '37.5%'),
    (15000, 10000, '2,271만원', '3,271만원', '32.7%'),
    (8000, 5000, '1,023만원', '1,523만원', '30.5%'),   # 3,000×26.4% + 1,400×16.5%
    (9000, 4000, '1,001만원', '1,401만원', '35.0%'),   # 200×38.5% + 3,500×26.4%
    (1000, 3000, '66만원', '366만원', '12.2%'),      # 과세표준 < 공제액 → 세금 전액(1,000×6.6%)
    (0, 3000, '0만원', '300만원', '10.0%'),
]

with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context(viewport={'width': 1280, 'height': 900})
    pg = c.new_page()
    pg.goto(U, wait_until='networkidle')
    ok = True
    for tax, inv, er, et, eq in CASES:
        pg.fill('#taxBase', str(tax))
        pg.fill('#invest', str(inv))
        pg.click('.cta')
        pg.wait_for_timeout(120)
        d = pg.evaluate("""() => ({
            r: document.querySelector('#rRefund').textContent.trim(),
            t: document.querySelector('#rTotal').textContent.trim(),
            q: document.querySelector('#rRate').textContent.trim(),
            y: document.querySelector('#rRateY').textContent.trim(),
            tax: [...document.querySelectorAll('#taxLines .eq')].map(e=>e.textContent.trim().replace(/\\s+/g,' '))
        })""")
        good = (d['r'] == er and d['t'] == et and d['q'] == eq)
        ok = ok and good
        print(('OK  ' if good else 'FAIL'), tax, inv, '→', d['r'], d['t'], d['q'], '연', d['y'])
        if not good:
            print('   기대:', er, et, eq)
        if tax in (8000, 9000, 1000):
            print('   ', d['tax'])

    # 0 / 빈값 안전성
    pg.fill('#invest', '0')
    pg.fill('#taxBase', '0')
    pg.click('.cta')
    pg.wait_for_timeout(120)
    print('0/0 →', pg.evaluate("""() => [document.querySelector('#rRefund').textContent,
        document.querySelector('#rTotal').textContent, document.querySelector('#rRate').textContent]"""))
    pg.fill('#invest', '')
    pg.click('.cta')
    pg.wait_for_timeout(120)
    print('빈값 →', pg.evaluate("""() => [document.querySelector('#rRefund').textContent,
        document.querySelector('#rTotal').textContent, document.querySelector('#rRate').textContent]"""))
    # 큰 수
    pg.fill('#invest', '50000')
    pg.fill('#taxBase', '120000')
    pg.click('.cta')
    pg.wait_for_timeout(150)
    print('5억/12억 →', pg.evaluate("""() => [document.querySelector('#rRefund').textContent,
        document.querySelector('#rTotal').textContent, document.querySelector('#rRate').textContent,
        document.querySelector('#rRefundSub').textContent]"""))
    c.close(); b.close()
print('ALL OK' if ok else 'SOME FAILED')
