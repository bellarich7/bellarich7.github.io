#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""개인투자조합 3호 소득공제·수익률 시뮬레이터(/sim/)를 만듭니다.

_sim.src.html 의 __TABLE_A__ / __TABLE_B__ / __SPRITE__ 자리를 채워 index.html 을 만들고,
bellarich-deploy/ 가 있으면 그쪽 sim/ 으로 복사합니다.

    python3 build_sim.py
"""
import os
import re
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
SRC = os.path.join(HERE, '_sim.src.html')
OUT = os.path.join(HERE, 'index.html')
DEPLOY = os.path.join(os.path.dirname(SITE), 'bellarich-deploy')

W = 10000  # 1만원

# 소득공제 구간 — 3,000만원 이하 100% / 3,000~5,000만원 70% / 5,000만원 초과 30%
TIERS = [(3000, 1.0), (5000, 0.7), (float('inf'), 0.3)]

# 종합소득 과세표준 구간 (지방소득세 10% 포함 실효세율)
BR = [  # (from, to, 실효세율, 표시)
    (0, 1400, 0.066, '1,400만원 이하'),
    (1400, 5000, 0.165, '1,400만원 ~ 5,000만원'),
    (5000, 8800, 0.264, '5,000만원 ~ 8,800만원'),
    (8800, 15000, 0.385, '8,800만원 ~ 1.5억원'),
    (15000, 30000, 0.418, '1.5억원 ~ 3억원'),
    (30000, 50000, 0.440, '3억원 ~ 5억원'),
    (50000, 100000, 0.462, '5억원 ~ 10억원'),
    (100000, float('inf'), 0.495, '10억원 초과'),
]

# 표 A에 싣는 과세표준 구간(안내서 04_수익률표 기준 3구간)과 투자금액 4종
A_BANDS = [8800, 15000, 30000]   # 구간 아래 경계
A_INV = [3000, 5000, 7000, 10000]


def nf(n):
    return format(int(n), ',')


def eok(man):
    man = int(man)
    if man >= 10000:
        e = man // 10000
        r = man % 10000
        return '%d억%s' % (e, (' ' + nf(r) + '만원') if r else '원')
    return nf(man) + '만원'


def pct_txt(r):
    v = r * 100
    return ('%d' % round(v)) + '%' if abs(v - round(v)) < 0.05 else '%.1f%%' % v


def deduction(inv):
    """출자금(만원) → 소득공제금액(만원, 정확값)"""
    left, total, prev = inv, 0.0, 0
    for cap_to, rate in TIERS:
        cap = float('inf') if cap_to == float('inf') else cap_to - prev
        amt = min(left, cap)
        if amt > 0:
            total += amt * rate
            left -= amt
        prev = cap_to
        if left <= 0:
            break
    return total


def refund(inv, rate):
    """출자금(만원) → 세금환급(만원, 버림 — 안내서 표와 같은 표기)"""
    return int(deduction(inv) * rate + 1e-9)


def table_a():
    out = []
    for i, band in enumerate(A_BANDS):
        top = A_BANDS[i + 1] if i + 1 < len(A_BANDS) else float('inf')
        rate = BR[i + 3][2]           # 8800/15000/30000 → 38.5 / 41.8 / 44.0
        label = BR[i + 3][3]
        rows = []
        for inv in A_INV:
            d = deduction(inv)
            rows.append(
                '          <tr data-inv="%d"><td>%s</td><td>%s</td><td>%s</td>'
                '<td class="hl">%s</td></tr>'
                % (inv, eok(inv), eok(round(d)), pct_txt(d / inv), nf(refund(inv, rate)) + '만원'))
        out.append(
            '        <div class="tsec" data-from="%d" data-to="%s">\n'
            '          <p class="tcap">과세표준 <b>%s</b> <span>소득세율 %s · 지방소득세 포함</span></p>\n'
            '          <table class="t" data-kind="refund">\n'
            '            <thead><tr><th style="width:26%%">벤처투자금액</th><th style="width:26%%">소득공제금액</th>'
            '<th style="width:18%%">소득공제율</th><th style="width:30%%">세금환급(감면)</th></tr></thead>\n'
            '            <tbody>\n%s\n            </tbody>\n'
            '          </table>\n'
            '        </div>'
            % (band, ('inf' if top == float('inf') else top), label, pct_txt(rate), '\n'.join(rows)))
    return '\n'.join(out)


def table_b():
    rows = []
    for f, t, rate, label in BR:
        rows.append(
            '          <tr data-from="%d" data-to="%s"><td>%s</td><td>%s</td>'
            '<td class="hl">%s</td></tr>'
            % (f, ('inf' if t == float('inf') else t), label,
               pct_txt(rate / 1.1), pct_txt(rate)))
    return ('        <table class="t" data-kind="rate">\n'
            '          <thead><tr><th style="width:46%">과세표준 구간</th><th style="width:27%">소득세율</th>'
            '<th style="width:27%">지방소득세 포함<span>실효세율</span></th></tr></thead>\n'
            '          <tbody>\n' + '\n'.join(rows) + '\n          </tbody>\n'
            '        </table>')


def sprite():
    """플랜 상세 페이지에 박혀 있는 벨라리치 로고 SVG 스프라이트를 그대로 가져옵니다."""
    for path in (os.path.join(SITE, 'plan', 'tax', 'index.html'),
                 os.path.join(DEPLOY, 'plan', 'tax', 'index.html')):
        if os.path.isfile(path):
            html = open(path, encoding='utf-8').read()
            m = re.search(r'<svg class="br-sprite".*?</svg>', html, re.S)
            if m:
                return m.group(0)
    raise SystemExit('logo sprite not found')


def check_numbers():
    # 기본값: 과세표준 1억 5,000만원 / 출자 3,000만원 → 환급 1,155 · 10% 300 · 합계 1,455 · 48.5% · 연 16.2%
    cases = {3000: (1155, 300, 1455, 48.5, 16.2),
             5000: (1694, 500, 2194, 43.9, 14.6),
             7000: (1925, 700, 2625, 37.5, 12.5),
             10000: (2271, 1000, 3271, 32.7, 10.9)}
    for inv, (ref, plus, total, rate, yrate) in cases.items():
        r = refund(inv, 0.385)
        p = inv * 0.1
        t = r + p
        assert r == ref, (inv, r, ref)
        assert t == total, (inv, t, total)
        assert round(t / inv * 100, 1) == rate, (inv, t / inv * 100, rate)
        assert round(t / inv * 100 / 3, 1) == yrate, (inv, yrate)
    assert deduction(3000) == 3000 and deduction(5000) == 4400
    assert deduction(7000) == 5000 and deduction(10000) == 5900
    print('check: 기본값·투자금액별 수치 = 안내서 표(04_수익률표)와 일치')


def main():
    check_numbers()
    html = open(SRC, encoding='utf-8').read()
    html = html.replace('__SPRITE__', sprite())
    html = html.replace('__TABLE_A__', table_a())
    html = html.replace('__TABLE_B__', table_b())
    left = re.findall(r'__[A-Z0-9_]+__', html)
    if left:
        raise SystemExit('unreplaced placeholder(s): %s' % sorted(set(left)))
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(html)
    print('written', OUT, len(html.encode('utf-8')), 'bytes')
    if os.path.isdir(DEPLOY):
        dst = os.path.join(DEPLOY, 'sim')
        os.makedirs(dst, exist_ok=True)
        shutil.copyfile(OUT, os.path.join(dst, 'index.html'))
        # 자료실 이미지(sim/assets/)도 함께 배포 — guide-1/2.png 파일만 갈아끼우면 됩니다
        src_assets = os.path.join(HERE, 'assets')
        if os.path.isdir(src_assets):
            dst_assets = os.path.join(dst, 'assets')
            os.makedirs(dst_assets, exist_ok=True)
            for name in sorted(os.listdir(src_assets)):
                p = os.path.join(src_assets, name)
                if os.path.isfile(p):
                    shutil.copyfile(p, os.path.join(dst_assets, name))
            print('copied assets ->', dst_assets)
        print('copied to', dst)
    else:
        print('deploy folder not found — skipped copy')


if __name__ == '__main__':
    main()
