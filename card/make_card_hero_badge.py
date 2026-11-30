#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Card hero for /card/ — 2026-11-30 자영님이 보낸 사진(하단 흰 배지 포함) 그대로.

자영님 지시(2026-11-30 17:23): "전자명함 이미지 위 이미지로 수정"
  · 사진 안에 이미 이름·직함·회사·BellaRich 로고가 흰 배지로 들어 있으므로
    페이지가 따로 그리던 idbox(반투명 이름 상자)는 없앴다.
  · 원본 비율 그대로, 크롭 없음. 배지 아래/옆의 연회색 배경만 흰색으로 이어 붙여서
    배지 흰색이 아래 연락처 블록(흰색)과 끊김 없이 붙게 한다.
  · 페이지 배경색은 사진 가장자리에서 샘플한다(card-hero.json).

  python3 card/make_card_hero_badge.py
"""
import json
import pathlib

import numpy as np
from PIL import Image, ImageDraw

ROOT = pathlib.Path('/workspace/bellarich-site')
SRC = ROOT / 'assets' / '_src_ceo-badge-1130.jpg'
OUT = ROOT / 'assets' / 'card-hero.webp'
META = ROOT / 'assets' / 'card-hero.json'

# 사진 안 흰 배지의 위치(원본 1080x1094 실측)
BADGE = (36, 822, 1044, 1091)   # left, top, right, bottom
RADIUS = 40
CUT_BOTTOM = 1090               # 배지 아래 1~3px 회색 테두리선은 자른다
FEATHER = (860, 900)            # 이 구간에서 배지 밖 배경을 흰색으로 녹인다
QUALITY = 92


def hexc(rgb):
    return '#%02x%02x%02x' % tuple(int(round(v)) for v in rgb)


def rounded_mask(size, box, radius):
    """4x 슈퍼샘플링으로 안티에일리어싱된 둥근 사각형 마스크."""
    ss = 4
    w, h = size
    m = Image.new('L', (w * ss, h * ss), 0)
    d = ImageDraw.Draw(m)
    x0, y0, x1, y1 = [v * ss for v in box]
    d.rounded_rectangle([x0, y0, x1, y1], radius=radius * ss, fill=255)
    return np.asarray(m.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255.0


def main():
    im = Image.open(SRC).convert('RGB')
    W, H = im.size
    assert (W, H) == (1080, 1094), (W, H)

    arr = np.asarray(im.crop((0, 0, W, CUT_BOTTOM))).astype(np.float32)
    h, w, _ = arr.shape

    mask = rounded_mask((w, h), (BADGE[0], BADGE[1], BADGE[2], BADGE[3]), RADIUS)

    # 배지 밖 + 배지 아래 영역만 흰색으로 (사진이 살아 있는 위쪽 구간은 그대로)
    f0, f1 = FEATHER
    ys = np.arange(h, dtype=np.float32)
    ramp = np.clip((ys - f0) / float(f1 - f0), 0.0, 1.0) ** 1.5
    alpha = (1.0 - mask) * ramp[:, None]
    out = arr * (1.0 - alpha[..., None]) + 255.0 * alpha[..., None]

    # 배지 아래 끝단(모서리 테두리·그림자)도 흰색으로 — 카드 아래 연락처 블록과 이음새 없이
    # (글씨는 y=1044 에서 끝난다)
    g = np.clip((ys - 1046.0) / 10.0, 0.0, 1.0)[:, None, None]
    out = out * (1.0 - g) + 255.0 * g
    out = np.clip(out, 0, 255).astype(np.uint8)

    img = Image.fromarray(out)

    # 페이지 배경색은 사진 가장자리에서 샘플 (위 / 중간 / 아래)
    a = np.asarray(img).astype(int)
    top = a[2:8, 2:8].reshape(-1, 3).mean(axis=0)
    mid = a[h // 2 - 3:h // 2 + 3, 2:8].reshape(-1, 3).mean(axis=0)
    l_mid = a[h // 2 - 3:h // 2 + 3, 20:60].reshape(-1, 3).mean(axis=0)
    r_mid = a[h // 2 - 3:h // 2 + 3, w - 60:w - 20].reshape(-1, 3).mean(axis=0)

    img.save(OUT, 'WEBP', quality=QUALITY, method=6)
    bytes_out = OUT.stat().st_size

    meta = {
        'src': str(SRC),
        'crop': [0, 0, W, CUT_BOTTOM],
        'crop_size': [W, CUT_BOTTOM],
        'w_ratio': round(W / float(W), 4),
        'canvas': [W, CUT_BOTTOM],
        'pad': [0, 0],
        'aspect': round(W / float(CUT_BOTTOM), 6),
        'badge': list(BADGE),
        'edge_top': hexc(top),
        'edge_mid': hexc(mid),
        'edge_mid_l': hexc(l_mid),
        'edge_mid_r': hexc(r_mid),
        'page_top': hexc(top),
        'page_mid': hexc(mid),
        'page_bot': '#ffffff',       # 배지 아래를 흰색으로 이어 붙였으므로
        'stage_h_at_390': round(390 * CUT_BOTTOM / float(W), 1),
        'bytes': bytes_out,
    }
    META.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding='utf-8')
    print('wrote', OUT, bytes_out, 'bytes;', meta['canvas'], meta['aspect'],
          '; page', meta['page_top'], meta['page_mid'], meta['page_bot'])


if __name__ == '__main__':
    main()
