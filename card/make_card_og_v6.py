#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Link-preview image for /card/ — v6, 1200x630 (사진만, 좌우 배경 톤 완전 일치).

자영님 지시(2026-12-01 19:34):
  "사진 뒤에 배경 화면 회색, 회색 배경 색을 내 인물 뒤 색깔하고 그 전체적인 회색 톤하고
   좀 다르잖아. 이거를 같은 톤으로 맞출 순 없어?"
  "그거 눌렀을 때 안에 들어간 사진도 색깔이 차이가 있어. 거기도 맞춰 줘."

v5의 문제: 원본 스튜디오 배경이 좌·우에서 밝기가 다르고(최대 16레벨),
배경 안에 x≈190·x≈870 세로 질감 경계가 있어 그 자리에 선이 보였다.
  → card/harmonize_grey.py 로 배경을 한 그라데이션 T(y)로 정리한 뒤,
    좌우 여백도 같은 T(y)로 채워 사진과 여백의 경계가 보이지 않게 한다.

  · 원본 assets/_src_ceo-badge-1130.jpg(1080x1094)에서 흰 배지가 시작되는 행 위까지만 쓴다.
  · 배경 정리(harmonize) → 높이 630px로 확대(가로 약 833px) → 가운데 놓는다.
  · 좌우 남는 폭(약 183px)은 그 높이의 배경 톤 T(y) + 같은 세기 노이즈로 채운다.
    (v5처럼 가장자리 색을 늘어놓지 않고, 사진 배경과 같은 함수로 채워 톤이 정확히 같다)

  python3 card/make_card_og_v6.py
"""
import pathlib
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import harmonize_grey  # noqa: E402

ROOT = pathlib.Path('/workspace/bellarich-site')
SRC = ROOT / 'assets' / '_src_ceo-badge-1130.jpg'
OUTS = [ROOT / 'card' / 'og-card-v6.jpg',
        pathlib.Path('/workspace/bellarich-deploy/card/og-card-v6.jpg')]

OW, OH = 1200, 630
WHITE = 246                 # 배지 흰색(JPEG라 255가 아닌 250~255)
NOISE_SD = harmonize_grey.NOISE_SD


def first_white_row(a):
    """사진 아래 흰 배지가 시작되는 첫 행."""
    centre = a[:, 520:560].min(axis=(1, 2))
    for y in range(len(centre)):
        if centre[y] >= WHITE:
            return y
    raise SystemExit('white badge row not found')


def main():
    im = Image.open(SRC).convert('RGB')
    a0 = np.asarray(im)
    sh, sw, _ = a0.shape
    y_badge = first_white_row(a0.astype(np.int16))
    y_cut = max(1, y_badge - 2)

    # 배지 위 사진만. 아래 흰 배지는 잘라 내므로 배경을 끝까지 정리한다.
    crop = a0[:y_cut]
    far_fade = (y_cut + 50, y_cut + 150)      # 잘려 나가는 구간 — 페이드 없음
    res, info = harmonize_grey.harmonize(crop, white_fade=far_fade)
    print('harmonise', info, 'crop', crop.shape)

    nw = round(sw * OH / y_cut)
    ph = np.asarray(Image.fromarray(res.astype(np.uint8))
                    .resize((nw, OH), Image.LANCZOS)).astype(np.float32)

    pad_l = (OW - nw) // 2
    pad_r = OW - nw - pad_l

    # 이 높이의 배경 톤 T(y) — 원본 행 기준으로 계산한 뒤 630행으로 리샘플
    B, mask = harmonize_grey.background_model(crop.astype(np.float64), white_fade=far_fade)
    T = harmonize_grey.target_profile(B, mask)
    T630 = np.interp(np.linspace(0, y_cut - 1, OH), np.arange(y_cut), T)

    rng = np.random.default_rng(11)
    pad = T630[:, None, None] + rng.normal(0.0, NOISE_SD, (OH, OW, 1))

    out = np.empty((OH, OW, 3), np.float32)
    out[:, :pad_l] = pad[:, :pad_l]
    out[:, pad_l:pad_l + nw] = ph
    out[:, pad_l + nw:] = pad[:, pad_l + nw:]

    # 이음새 페더 (사진 쪽 배경도 같은 T(y)+노이즈라 아주 짧게)
    FEATHER = 12
    f = np.linspace(0.0, 1.0, FEATHER)[None, :, None]
    band = out[:, pad_l:pad_l + FEATHER]
    out[:, pad_l:pad_l + FEATHER] = band * f + pad[:, pad_l:pad_l + FEATHER] * (1 - f)
    band = out[:, pad_l + nw - FEATHER:pad_l + nw]
    out[:, pad_l + nw - FEATHER:pad_l + nw] = band * f[:, ::-1] + \
        pad[:, pad_l + nw - FEATHER:pad_l + nw] * (1 - f[:, ::-1])

    img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    for p in OUTS:
        p.parent.mkdir(parents=True, exist_ok=True)
        img.save(p, 'JPEG', quality=92, optimize=True, progressive=True, subsampling=0)
        print('wrote', p, p.stat().st_size)

    # ---- 검증 ----
    g = np.asarray(img).astype(float).mean(axis=2)
    print('photo x', pad_l, '~', pad_l + nw - 1, '(width', nw, ') pad L/R', pad_l, pad_r)
    for y in (5, 100, 200, 300, 400, 500, 620):
        seam_l = g[y, pad_l:pad_l + 6].mean() - g[y, pad_l - 26:pad_l - 8].mean()
        seam_r = g[y, pad_l + nw - 13:pad_l + nw - 1].mean() - g[y, pad_l + nw + 8:pad_l + nw + 26].mean()
        print('  y=%3d  padL %6.1f  photoL %6.1f  d %5.2f  | photoR %6.1f  padR %6.1f  d %5.2f'
              % (y, g[y, :pad_l].mean(), g[y, pad_l:pad_l + 40].mean(), seam_l,
                 g[y, pad_l + nw - 40:pad_l + nw].mean(), g[y, pad_l + nw:].mean(), seam_r))
    col = g[0:120].mean(axis=0)
    d = np.abs(np.diff(col))
    print('  biggest column jumps (top rows):',
          [(int(x), round(float(d[x]), 2)) for x in np.argsort(d)[-4:][::-1]])
    print('  corner/edge colour TL', np.asarray(img)[0, 0].tolist(),
          'TR', np.asarray(img)[0, -1].tolist(),
          'BL', np.asarray(img)[-1, 0].tolist(), 'BR', np.asarray(img)[-1, -1].tolist())


if __name__ == '__main__':
    main()
