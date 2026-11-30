#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Link-preview image for /card/ — v4, 1200x630.

자영님 지시(2026-11-30 18:04): "이미지에 흰색부분 양옆이 계속 잘리잖아"
  · 페이지 히어로(assets/card-hero.webp)는 이미 이름표 윗변부터 사진 맨 아래까지
    양옆 끝까지 순수 흰색이지만, 링크 미리보기(og-card-v3)는 사진을 세로에 맞춰
    가운데 놓고 좌우를 회색으로 채워 배지 양옆에 회색이 남아 있었다.
  · v4는 card-hero.webp 한 장을 그대로 베이스로 쓴다.
      - 흰 띠가 시작되는 y 위: 좌우 여백은 사진 좌·우 가장자리의 스튜디오 회색을
        세로로 이어 붙인다(색 보정 없음, v3와 같은 방식).
      - 흰 띠가 시작되는 y 부터 바닥까지: x=0 ~ 1200 전 구간 순수 흰색(#FFFFFF).
        이름표 양옆에 회색이 1px도 남지 않는다.
      - 이름표 안 글씨·로고는 사진 그대로 살린다(사진 안 흰 띠를 덮어쓰지 않는다).
  · 크롭 없음, 원본 비율 그대로.

  python3 card/make_card_og_v4.py
"""
import pathlib

import numpy as np
from PIL import Image, ImageFilter

ROOT = pathlib.Path('/workspace/bellarich-site')
SRC = ROOT / 'assets' / 'card-hero.webp'
OUTS = [ROOT / 'card' / 'og-card-v4.jpg',
        pathlib.Path('/workspace/bellarich-deploy/card/og-card-v4.jpg')]

W, H = 1200, 630
FEATHER = 60
WHITE = 250      # card-hero.webp의 흰 띠는 webp 압축으로 253~255


def first_white_row(a):
    """사진 좌·우 가장자리가 흰색이 되는 첫 행 (띠 안 글씨는 무시)."""
    e = np.concatenate([a[:, :6], a[:, -6:]], axis=1)
    white = e.min(axis=(1, 2)) >= WHITE
    # 마지막 행부터 거슬러 올라가며 흰색이 끊기지 않는 구간의 시작
    y = len(white) - 1
    while y > 0 and white[y - 1]:
        y -= 1
    assert white[y:].all(), 'white band not solid at edges'
    return y


def main():
    im = Image.open(SRC).convert('RGB')
    sw, sh = im.size
    nw = round(sw * H / sh)
    ph = np.asarray(im.resize((nw, H), Image.LANCZOS)).astype(np.float32)
    y_white = first_white_row(ph)

    pad_l = (W - nw) // 2
    pad_r = W - nw - pad_l

    # 좌·우 가장자리 색(가로 8px 평균)을 행마다. 흰 띠 위(회색 구간)만 스무딩하고,
    # 띠 아래는 흰색으로 확정한다 — 스무딩이 흰색을 위로 끌어올려 회색을 흐리지 않게.
    left = ph[:, :8].mean(axis=1)
    right = ph[:, -8:].mean(axis=1)

    def smooth_grey(a):
        seg = a[:y_white]
        img = Image.fromarray(np.clip(seg, 0, 255).astype(np.uint8).reshape(-1, 1, 3))
        img = img.filter(ImageFilter.GaussianBlur(radius=26))
        out = np.full((H, 3), 255.0, np.float32)
        out[:y_white] = np.asarray(img).reshape(-1, 3).astype(np.float32)
        return out

    left, right = smooth_grey(left), smooth_grey(right)

    out = np.empty((H, W, 3), np.float32)
    out[:, :pad_l] = left[:, None, :]
    out[:, pad_l:pad_l + nw] = ph
    out[:, pad_l + nw:] = right[:, None, :]

    # 사진 가장자리로 옮겨 붙는 이음새를 부드럽게 (띠 위 회색 구간에만 의미 있음)
    f = np.linspace(0.0, 1.0, FEATHER) ** 2
    band = out[:, pad_l:pad_l + FEATHER]
    out[:, pad_l:pad_l + FEATHER] = band * f[None, :, None] + left[:, None, :] * (1 - f[None, :, None])
    band = out[:, pad_l + nw - FEATHER:pad_l + nw]
    out[:, pad_l + nw - FEATHER:pad_l + nw] = band * f[::-1][None, :, None] + right[:, None, :] * (1 - f[::-1][None, :, None])

    # 흰 띠 아래 좌우 여백은 1200px 끝까지 순수 흰색
    out[y_white:, :pad_l] = 255.0
    out[y_white:, pad_l + nw:] = 255.0
    # 사진 안 띠의 가장자리(흰색)도 255로 맞춰 좌우와 이음새 없이
    inside = out[y_white:, pad_l:pad_l + nw]
    white_in = inside.min(axis=2) >= WHITE
    inside[white_in] = 255.0

    img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    for p in OUTS:
        p.parent.mkdir(parents=True, exist_ok=True)
        img.save(p, 'JPEG', quality=90, optimize=True, progressive=True, subsampling=0)
        print('wrote', p, p.stat().st_size)

    # ---- 검증 ----
    a = np.asarray(img).astype(int)
    below = a[y_white:]
    side = np.concatenate([below[:, :pad_l], below[:, pad_l + nw:]], axis=1)
    print('white band from y =', y_white, '/', H,
          '; band height', H - y_white, 'px')
    print('side px below band: min', side.min(), 'max', side.max(),
          '; not-white(<250):', int((side.min(axis=2) < 250).sum()))
    # 배지 왼쪽(사진 안, 이름표 바깥)도 흰색인지 — 이름표 왼쪽 x 40px 띠
    strip_l = a[y_white + 10:y_white + 120, pad_l:pad_l + 20]
    strip_r = a[y_white + 10:y_white + 120, pad_l + nw - 20:pad_l + nw]
    print('inside band near photo edge L/R min:', strip_l.min(), strip_r.min())
    print('grey above band  L', a[y_white - 40, 3].tolist(), 'R', a[y_white - 40, -4].tolist())
    print('band top row (y-1) L', a[y_white - 1, 3].tolist(), 'R', a[y_white - 1, -4].tolist())


if __name__ == '__main__':
    main()
