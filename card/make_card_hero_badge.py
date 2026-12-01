#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Card hero for /card/ — 2026-11-30 자영님이 보낸 사진(하단 흰 배지 포함) 그대로.

자영님 지시(2026-11-30 17:23): "전자명함 이미지 위 이미지로 수정"
  · 사진 안에 이미 이름·직함·회사·BellaRich 로고가 흰 배지로 들어 있으므로
    페이지가 따로 그리던 idbox(반투명 이름 상자)는 없앴다.
  · 원본 비율 그대로, 크롭 없음.

자영님 지시(2026-11-30 17:46): "사진 아래 흰색이 양 옆까지 꽉 차야지"
  · 배지 위·옆에 남아 있던 회색 여백을 없앤다. 배지 윗변(y=822)부터 사진 맨 아래까지
    x=0 ~ width 전 구간을 순수 흰색(#FFFFFF)으로 채운다. 둥근 모서리도 흰색에 묻혀
    사각 흰 띠 하나로 보이고, 아래 연락처 블록(흰색)과 좌우 끝선까지 이음새가 없다.
  · 이름·직함·회사·BellaRich 로고 글씨는 1px도 건드리지 않는다 — 배지 안에서
    흰색보다 어두운 픽셀(글씨·로고)만 원본 그대로 남기고 나머지 배지 바탕만 흰색으로 올린다.
  · 페이지 배경색은 사진 가장자리에서 샘플한다(card-hero.json).

  자영님 지시(2026-12-01 19:34): "그거 눌렀을 때 안에 들어간 사진도 색깔이 차이가 있어.
  거기도 맞춰 줘."
  · 원본 스튜디오 배경의 좌·우 톤 차이와 세로 질감 경계를 card/harmonize_grey.py 로
    한 그라데이션으로 정리한 뒤(card-hero 의 양옆이 인물 뒤 톤과 같아진다) 흰 배지를
    다시 채운다. 인물은 건드리지 않는다.

  python3 card/make_card_hero_badge.py
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import harmonize_grey  # noqa: E402

ROOT = pathlib.Path('/workspace/bellarich-site')
SRC = ROOT / 'assets' / '_src_ceo-badge-1130.jpg'
OUT = ROOT / 'assets' / 'card-hero.webp'
META = ROOT / 'assets' / 'card-hero.json'

# 사진 안 흰 배지의 위치(원본 1080x1094 실측)
BADGE = (36, 822, 1044, 1091)   # left, top, right, bottom
RADIUS = 40
CUT_BOTTOM = 1090               # 배지 아래 1~3px 회색 테두리선은 자른다
WHITE_FROM = 817                # 이 y부터 사진 맨 아래까지 양옆 끝까지 흰색 (배지 윗변 살짝 위)
WHITE_RAMP = 3.0                # 윗변 3px만 부드럽게 (가로선이 톱니처럼 보이지 않게)
EDGE_INSET = 8                  # 배지 테두리 그림자·안티에일리어싱은 글씨로 치지 않는다
KEEP_D = (35.0, 75.0)           # 255-최소채널 = 흰색에서 벗어난 정도. 35 이하=배지 바탕, 75 이상=글씨·로고
QUALITY = 93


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
    # 2026-12-01: 스튜디오 배경 톤·질감을 한 그라데이션으로 정리(인물은 그대로)
    arr, harom_info = harmonize_grey.harmonize(arr, white_fade=(WHITE_FROM - 11, WHITE_FROM - 1))
    print('harmonised background:', harom_info)
    h, w, _ = arr.shape

    # 배지 안쪽(둥근 사각형) — 아래 모서리는 사진 밖으로 빼서 바닥은 각지게 둔다.
    # 테두리에서 EDGE_INSET px 안쪽만 '글씨가 있을 수 있는 곳'으로 본다(테두리 그림자는 흰색으로).
    e = EDGE_INSET
    badge = rounded_mask((w, h), (BADGE[0] + e, BADGE[1] + e, BADGE[2] - e, h + RADIUS),
                         RADIUS - e)

    # 배지 안에서 '흰 바탕이 아닌 픽셀'만 남긴다: 글씨·로고는 그대로, 바탕은 흰색
    # (밝기 대신 흰색에서 벗어난 정도를 쓴다 — 금색 로고는 밝아도 색이 있으므로 살아남는다)
    dev = 255.0 - arr.min(axis=2)
    ink = np.clip((dev - KEEP_D[0]) / (KEEP_D[1] - KEEP_D[0]), 0.0, 1.0)
    ink = ink * ink * (3.0 - 2.0 * ink)              # smoothstep
    keep = badge * ink

    # 배지 윗변부터 아래로 갈수록 흰색을 꽉 채운다 (양옆 끝 = x 0 ~ w)
    ys = np.arange(h, dtype=np.float32)
    ramp = np.clip((ys - WHITE_FROM) / WHITE_RAMP, 0.0, 1.0)[:, None]
    white = ramp * (1.0 - keep)                       # 흰색으로 덮는 정도

    out = arr * (1.0 - white[..., None]) + 255.0 * white[..., None]
    out = np.clip(out, 0, 255)
    img = Image.fromarray(out.astype(np.uint8))

    # 마지막 1px까지 확실히 흰색 (밑단 회색 테두리·그림자 제거)
    d = ImageDraw.Draw(img)
    d.rectangle([0, h - 2, w - 1, h - 1], fill=(255, 255, 255))

    # 페이지 배경색은 사진 가장자리에서 샘플 (위 / 중간 — 배지 위 구간)
    a = np.asarray(img).astype(int)
    top = a[2:8, 2:8].reshape(-1, 3).mean(axis=0)
    mid = a[h // 2 - 3:h // 2 + 3, 2:8].reshape(-1, 3).mean(axis=0)
    l_mid = a[h // 2 - 3:h // 2 + 3, 20:60].reshape(-1, 3).mean(axis=0)
    r_mid = a[h // 2 - 3:h // 2 + 3, w - 60:w - 20].reshape(-1, 3).mean(axis=0)

    img.save(OUT, 'WEBP', quality=QUALITY, method=6)
    bytes_out = OUT.stat().st_size

    # 페이지 배경(.page) 그라데이션용 — 사진(배지 위) 가장자리 톤을 높이별로 샘플
    # (데스크톱에서 카드 양옆에 보이는 배경이 사진 배경과 같은 톤으로 이어진다)
    prof = []
    n = 4
    for i in range(n):
        y = int(round(i * (WHITE_FROM - 2) / float(n - 1)))
        band = a[max(0, y - 3):y + 4]
        edge = np.concatenate([band[:, :40].reshape(-1, 3), band[:, -40:].reshape(-1, 3)])
        prof.append(hexc(edge.mean(axis=0)))

    meta = {
        'src': str(SRC),
        'crop': [0, 0, W, CUT_BOTTOM],
        'crop_size': [W, CUT_BOTTOM],
        'w_ratio': round(W / float(W), 4),
        'canvas': [W, CUT_BOTTOM],
        'pad': [0, 0],
        'aspect': round(W / float(CUT_BOTTOM), 6),
        'badge': list(BADGE),
        'white_from': WHITE_FROM,
        'edge_top': hexc(top),
        'edge_mid': hexc(mid),
        'edge_mid_l': hexc(l_mid),
        'edge_mid_r': hexc(r_mid),
        'page_top': hexc(top),
        'page_mid': hexc(mid),
        'page_bot': '#ffffff',       # 배지 아래를 흰색으로 이어 붙였으므로
        'page_profile': prof,        # 위→아래 6단계 가장자리 톤
        'stage_h_at_390': round(390 * CUT_BOTTOM / float(W), 1),
        'bytes': bytes_out,
    }
    META.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding='utf-8')
    print('wrote', OUT, bytes_out, 'bytes;', meta['canvas'], meta['aspect'],
          '; white_from', WHITE_FROM, '; page', meta['page_top'], meta['page_mid'], meta['page_bot'])


if __name__ == '__main__':
    main()
