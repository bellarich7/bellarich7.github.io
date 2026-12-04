#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Link-preview image for /card/ — 1200x630, 새 사진(배지 포함) 그대로.

좌우는 사진 가장자리 회색을 그대로 옆으로 이어 붙여 한 장면처럼 만든다(색 보정 없음).
  python3 card/make_card_og_badge.py
"""
import pathlib
import numpy as np
from PIL import Image, ImageFilter

ROOT = pathlib.Path('/workspace/bellarich-site')
SRC = ROOT / 'assets' / '_src_ceo-badge-1130.jpg'  # 원본 그대로 — 아래 흰색 처리를 하지 않은 상태
OUTS = [ROOT / 'card' / 'og-card-v3.jpg',
        pathlib.Path('/workspace/bellarich-deploy/card/og-card-v3.jpg')]

W, H = 1200, 630
FEATHER = 60


def main():
    im = Image.open(SRC).convert('RGB').crop((0, 0, 1080, 1090))
    sw, sh = im.size
    nh = H
    nw = round(sw * H / sh)
    ph = np.asarray(im.resize((nw, nh), Image.LANCZOS)).astype(np.float32)

    pad_l = (W - nw) // 2
    pad_r = W - nw - pad_l
    left = ph[:, :8].mean(axis=1)
    right = ph[:, -8:].mean(axis=1)

    # 가장자리 색을 세로로 크게 스무딩 — 이어 붙인 부분에 줄무늬가 남지 않게
    def smooth(a):
        img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8).reshape(-1, 1, 3))
        img = img.filter(ImageFilter.GaussianBlur(radius=26))
        return np.asarray(img).reshape(-1, 3).astype(np.float32)

    left = smooth(left)
    right = smooth(right)

    # 사진 아래(배지 뒤)는 원본에서 흰 배지+옅은 그림자라 가장자리 색이 갑자기 밝아진다.
    # 좌우 배경은 사진이 끝나는 높이의 회색을 아래로 그대로 이어 배지가 스튜디오 배경 위에 뜬 것처럼.
    y0 = int(round(886 * H / 1090.0)) - 42
    for arr in (left, right):
        arr[y0:] = arr[y0]
    left, right = smooth(left), smooth(right)

    out = np.empty((nh, W, 3), np.float32)
    out[:, :pad_l] = left[:, None, :]
    out[:, pad_l:pad_l + nw] = ph
    out[:, pad_l + nw:] = right[:, None, :]

    f = np.linspace(0.0, 1.0, FEATHER) ** 2
    band = out[:, pad_l:pad_l + FEATHER]
    out[:, pad_l:pad_l + FEATHER] = band * f[None, :, None] + left[:, None, :] * (1 - f[None, :, None])
    band = out[:, pad_l + nw - FEATHER:pad_l + nw]
    out[:, pad_l + nw - FEATHER:pad_l + nw] = band * f[::-1][None, :, None] + right[:, None, :] * (1 - f[::-1][None, :, None])

    img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    for p in OUTS:
        p.parent.mkdir(parents=True, exist_ok=True)
        img.save(p, 'JPEG', quality=90, optimize=True, progressive=True)
        print('wrote', p, p.stat().st_size)


if __name__ == '__main__':
    main()
