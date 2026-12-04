#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Card hero for /card/ — 2026-12-01 자영님이 보낸 사진의 이름표(둥근 흰 카드) 그대로.

이력
----
2026-11-30 17:23 "전자명함 이미지 위 이미지로 수정"
  · 사진 안에 이름·직함·회사·BellaRich 로고가 흰 배지로 들어 있으므로 페이지가
    따로 그리던 idbox(반투명 이름 상자)는 없앴다. 원본 비율 그대로, 크롭 없음.
2026-11-30 17:46 "사진 아래 흰색이 양 옆까지 꽉 차야지"
  · 배지 위·옆 회색 여백을 없애고 배지 윗변(y=822)부터 사진 맨 아래까지 전 구간을
    순수 흰색으로 채웠다 → 흰 이름표가 직선 띠로 보였다.
2026-12-01 19:34 "그거 눌렀을 때 안에 들어간 사진도 색깔이 차이가 있어. 거기도 맞춰 줘."
  · 스튜디오 배경 좌·우 톤 차이와 세로 질감 경계를 card/harmonize_grey.py 로
    한 그라데이션으로 정리했다(인물은 그대로).

2026-12-01 20:2x  (이번 수정)
  자영님: "전자명함 안에 이 밑에 김자영 들어가는 그 흰색 부분은 이 모양으로 해줘."
  (첨부: attachments/2026-12-01/Screenshot_20261130_165725_KakaoTalk-456370ff0b614919966e5ba364d900a3.jpg
   = 원본 _src_ceo-badge-1130.jpg 와 픽셀 단위로 동일)
  · 17:46 의 전 구간 흰색 채우기를 되돌린다. 이름표는 원본 그대로 —
    좌우 여백(36~1044px)을 둔 둥근 모서리(반경 40px) 흰 카드 4면 + 은은한 그림자.
  · 회색 배경은 harmonize_grey 로 맞춘 톤을 그대로 유지하고, 이름표(흰 카드)는
    1px도 건드리지 않는다. 배지 위/옆 회색만 정리된 상태로 남는다.
  · 사진은 원본 캔버스(1080x1094) 전체 — 카드 아래 모서리와 그림자까지 살린다.

  python3 card/make_card_hero_badge.py
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import harmonize_grey  # noqa: E402

ROOT = pathlib.Path('/workspace/bellarich-site')
SRC = ROOT / 'assets' / '_src_ceo-badge-1130.jpg'
OUT = ROOT / 'assets' / 'card-hero.webp'
META = ROOT / 'assets' / 'card-hero.json'

# 사진 안 흰 이름표 카드의 위치(원본 1080x1094 실측) — 참고값, 픽셀은 원본 그대로 둔다
BADGE = (36, 822, 1044, 1091)   # left, top, right, bottom
RADIUS = 40
BADGE_TOP = BADGE[1]
CUT_BOTTOM = 1094               # 원본 캔버스 전체 (카드 아래 모서리·그림자 유지)
HARMONIZE_FADE = (806, 816)     # 이 구간에서 보정량 1 -> 0 (아래는 흰 카드·글씨)
QUALITY = 93


def hexc(rgb):
    return '#%02x%02x%02x' % tuple(int(round(v)) for v in rgb)


def main():
    im = Image.open(SRC).convert('RGB')
    W, H = im.size
    assert (W, H) == (1080, 1094), (W, H)

    arr = np.asarray(im.crop((0, 0, W, CUT_BOTTOM))).astype(np.float32)
    # 스튜디오 배경 톤·질감만 한 그라데이션으로 정리. 이름표 카드(822 아래)는
    # 보정량 0 이라 원본 그대로 — 둥근 모서리·그림자·글씨 모두 손대지 않는다.
    arr, harom_info = harmonize_grey.harmonize(
        arr, white_fade=HARMONIZE_FADE)
    print('harmonised background:', harom_info)
    h, w, _ = arr.shape

    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

    # 페이지 배경색은 사진 가장자리에서 샘플 (위 / 중간 — 이름표 위 구간)
    a = np.asarray(img).astype(int)
    top = a[2:8, 2:8].reshape(-1, 3).mean(axis=0)
    mid = a[h // 2 - 3:h // 2 + 3, 2:8].reshape(-1, 3).mean(axis=0)
    l_mid = a[h // 2 - 3:h // 2 + 3, 20:60].reshape(-1, 3).mean(axis=0)
    r_mid = a[h // 2 - 3:h // 2 + 3, w - 60:w - 20].reshape(-1, 3).mean(axis=0)

    img.save(OUT, 'WEBP', quality=QUALITY, method=6)
    bytes_out = OUT.stat().st_size

    # 페이지 배경(.page) 그라데이션용 — 이름표 위 회색 구간의 가장자리 톤을 높이별로 샘플
    # (데스크톱에서 카드 양옆에 보이는 배경이 사진 배경과 같은 톤으로 이어진다)
    prof = []
    n = 4
    for i in range(n):
        y = int(round(i * (HARMONIZE_FADE[0] - 4) / float(n - 1)))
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
        'badge_radius': RADIUS,
        'badge_tone': 'rounded-card',   # 2026-12-01: 4면 둥근 흰 카드(좌우 여백·그림자)
        'white_from': CUT_BOTTOM,       # 사진은 흰 띠로 덮지 않는다 (그라데이션 기준점 = 사진 끝)
        'edge_top': hexc(top),
        'edge_mid': hexc(mid),
        'edge_mid_l': hexc(l_mid),
        'edge_mid_r': hexc(r_mid),
        'page_top': hexc(top),
        'page_mid': hexc(mid),
        'page_bot': '#ffffff',          # 카드 본문(연락처 블록)이 흰색
        'page_profile': prof,           # 위→아래 4단계 가장자리 톤
        'stage_h_at_390': round(390 * CUT_BOTTOM / float(W), 1),
        'bytes': bytes_out,
    }
    META.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding='utf-8')
    print('wrote', OUT, bytes_out, 'bytes;', meta['canvas'], meta['aspect'],
          '; badge', BADGE, 'r', RADIUS, '; page', meta['page_top'], meta['page_mid'], meta['page_bot'])


if __name__ == '__main__':
    main()
