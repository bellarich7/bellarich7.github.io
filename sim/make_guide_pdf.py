#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""3호 출자안내서 7페이지 PNG → PDF(assets/bellarich-3ho-guide.pdf)를 만듭니다.

    python3 make_guide_pdf.py

원본: downloads/벨라리치3호_출자안내서/01_표지.png ~ 07_문의안내.png (2880×1620)
결과: sim/assets/bellarich-3ho-guide.pdf (16:9, 페이지당 원본 해상도 그대로, 목차 7개)
"""
import os

import pymupdf

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(ROOT, 'downloads', '벨라리치3호_출자안내서')
OUT = os.path.join(HERE, 'assets', 'bellarich-3ho-guide.pdf')

PAGES = [
    ('01_표지.png', '표지'),
    ('02_출자안내서.png', '출자안내서'),
    ('03_소득공제혜택.png', '소득공제 혜택'),
    ('04_수익률표.png', '수익률표'),
    ('05_운용구조.png', '운용구조'),
    ('06_보호장치.png', '보호장치'),
    ('07_문의안내.png', '문의 안내 (Q&A)'),
]

W_PT, H_PT = 960, 540   # 2880×1620px @216dpi = 16:9


def main():
    doc = pymupdf.open()
    for name, _ in PAGES:
        path = os.path.join(SRC, name)
        if not os.path.isfile(path):
            raise SystemExit('missing: %s' % path)
        page = doc.new_page(width=W_PT, height=H_PT)
        page.insert_image(pymupdf.Rect(0, 0, W_PT, H_PT), filename=path)
    doc.set_metadata({
        'title': '벨라리치 개인투자조합 3호 출자안내서',
        'author': '벨라리치(주)',
        'subject': '벨라리치 개인투자조합 3호 출자안내서 (전 7페이지)',
        'keywords': '벨라리치, 개인투자조합 3호, 출자안내서, 벤처투자 소득공제',
    })
    doc.set_toc([[1, title, i + 1] for i, (_, title) in enumerate(PAGES)])
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    doc.save(OUT, deflate=True, deflate_images=True, deflate_fonts=True, garbage=4)
    doc.close()

    # 검증 — 페이지 수·페이지 크기·임베드 이미지 해상도
    chk = pymupdf.open(OUT)
    assert chk.page_count == len(PAGES), chk.page_count
    for i, page in enumerate(chk):
        assert abs(page.rect.width - W_PT) < .01 and abs(page.rect.height - H_PT) < .01
        imgs = page.get_images(full=True)
        assert len(imgs) == 1, (i, imgs)
        xref = imgs[0][0]
        info = chk.extract_image(xref)
        assert (info['width'], info['height']) == (2880, 1620), (i, info['width'], info['height'])
    print('pages', chk.page_count, '/ toc', len(chk.get_toc()),
          '/ size %.2f MB' % (os.path.getsize(OUT) / 1024 / 1024))
    chk.close()
    print('written', OUT)


if __name__ == '__main__':
    main()
