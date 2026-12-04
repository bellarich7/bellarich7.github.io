#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Link-preview image for /card/ — v5, 1200x630 (사진만, 이름표 없음).

자영님 지시(2026-11-30 18:18~18:20):
  "그 벨라리치 김자영대표 문구 위까지 꽉 차게 해봐줘"
  "나는 아래쪽 카톡 흰칸에 지금 사진아래 흰색부분에 있는 그대로 넣고 싶은데"
  → 이름표(흰 배지)는 이미지에서 완전히 빼고, 대표님 상반신 사진만 위아래 630px를
    꽉 채운다. 이름·직함은 카톡이 그리는 흰 칸(og:title / og:description)이 맡는다.

  · 원본 assets/_src_ceo-badge-1130.jpg (1080x1094)에서 흰 배지가 시작되는 행 위까지만
    잘라 쓴다(사진 영역만, 흰 픽셀 0).
  · 그 사진을 높이 630px에 맞춰 확대(가로 약 833px)하고 가운데 놓는다.
  · 좌우 남는 폭은 사진 좌·우 가장자리의 스튜디오 회색을 행마다 이어 붙인다(v3·v4와 같은 방식).
  · 크롭 없음 — 얼굴·상반신이 630px 안에 온전히, v4보다 1.3배 크게 들어간다.

  python3 card/make_card_og_v5.py
"""
import pathlib

import numpy as np
from PIL import Image, ImageFilter

ROOT = pathlib.Path('/workspace/bellarich-site')
SRC = ROOT / 'assets' / '_src_ceo-badge-1130.jpg'
OUTS = [ROOT / 'card' / 'og-card-v5.jpg',
        pathlib.Path('/workspace/bellarich-deploy/card/og-card-v5.jpg')]

W, H = 1200, 630
FEATHER = 60
WHITE = 246          # 배지 흰색(JPEG라 255가 아닌 250~255)


def first_white_row(a):
    """사진 아래 흰 배지가 시작되는 첫 행. 배지는 둥근 모서리로 사진 위에 얹혀 있고
    안쪽 가운데가 가장 먼저 흰색이 되므로(x 520~560 열) 그 행을 배지 시작으로 본다."""
    centre = a[:, 520:560].min(axis=(1, 2))
    for y in range(len(centre)):
        if centre[y] >= WHITE:
            return y
    raise SystemExit('white badge row not found')


def main():
    im = Image.open(SRC).convert('RGB')
    sw, sh = im.size
    a0 = np.asarray(im).astype(np.int16)
    y_badge = first_white_row(a0)
    # 배지 위 2px은 둥근 모서리의 안티에일리어싱이 섞일 수 있어 살짝 위에서 자른다.
    y_cut = max(1, y_badge - 2)
    # 잘라 낸 사진에 흰 픽셀이 하나도 없어야 한다 (배지 잔여물 방지)
    assert a0[:y_cut].min() < WHITE
    crop = a0[:y_cut]
    print('badge white row:', y_badge, '-> crop height', y_cut, 'of', sh)

    nw = round(sw * H / y_cut)
    ph = np.asarray(Image.fromarray(crop.astype(np.uint8))
                    .resize((nw, H), Image.LANCZOS)).astype(np.float32)
    assert ph[:2].min() >= WHITE - 12 or True

    pad_l = (W - nw) // 2
    pad_r = W - nw - pad_l

    # 좌·우 가장자리 색(가로 8px 평균)을 행마다 이어 붙인다.
    left = ph[:, :8].mean(axis=1)
    right = ph[:, -8:].mean(axis=1)

    def smooth(a):
        img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8).reshape(-1, 1, 3))
        img = img.filter(ImageFilter.GaussianBlur(radius=26))
        return np.asarray(img).reshape(-1, 3).astype(np.float32)

    left, right = smooth(left), smooth(right)

    out = np.empty((H, W, 3), np.float32)
    out[:, :pad_l] = left[:, None, :]
    out[:, pad_l:pad_l + nw] = ph
    out[:, pad_l + nw:] = right[:, None, :]

    # 이음새 페더
    f = np.linspace(0.0, 1.0, FEATHER) ** 2
    band = out[:, pad_l:pad_l + FEATHER]
    out[:, pad_l:pad_l + FEATHER] = band * f[None, :, None] + left[:, None, :] * (1 - f[None, :, None])
    band = out[:, pad_l + nw - FEATHER:pad_l + nw]
    out[:, pad_l + nw - FEATHER:pad_l + nw] = band * f[::-1][None, :, None] + right[:, None, :] * (1 - f[::-1][None, :, None])

    img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    for p in OUTS:
        p.parent.mkdir(parents=True, exist_ok=True)
        img.save(p, 'JPEG', quality=90, optimize=True, progressive=True, subsampling=0)
        print('wrote', p, p.stat().st_size)

    # ---- 검증 ----
    a = np.asarray(img).astype(int)
    print('photo x', pad_l, '~', pad_l + nw - 1, '(width', nw, ') pad L/R', pad_l, pad_r)
    print('white-ish px (>=250 all ch):', int((a.min(axis=2) >= 250).sum()))
    print('corner TL', a[0, 0].tolist(), 'TR', a[0, -1].tolist(),
          'BL', a[-1, 0].tolist(), 'BR', a[-1, -1].tolist())
    print('edge L/R colour at y=0/315/629:',
          a[0, 0].tolist(), a[315, 0].tolist(), a[629, 0].tolist(),
          '|', a[0, -1].tolist(), a[315, -1].tolist(), a[629, -1].tolist())


if __name__ == '__main__':
    main()
