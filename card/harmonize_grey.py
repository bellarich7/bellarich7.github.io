#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Studio-grey harmoniser for the /card/ portrait (source _src_ceo-badge-1130.jpg).

자영님 지시(2026-12-01 19:34):
  "사진 뒤에 배경 화면 회색... 내 인물 뒤 색깔하고 그 전체적인 회색 톤하고 좀 다르잖아.
   이거를 같은 톤으로 맞출 순 없어?"
  "어, 그거 눌렀을 때 안에 들어간 사진도 색깔이 차이가 있어. 거기도 맞춰 줘."

원인(원본 1080x1094 실측):
  · 스튜디오 배경이 좌·우에서 밝기가 다르다 — y=200 왼 150 / 오른 140,
    y=600 왼 126 / 오른 140, y=800 왼 115 / 오른 131. 가운데 인물 뒤 톤과 어긋나
    세로 경계·톤 차이로 보인다.
  · 배경 안에 x≈190, x≈870 세로 질감 경계가 있어 그 자리에 선이 보인다.

방식:
  1) 회색 배경 픽셀(저채도·중간 밝기)만 골라 행마다 배경 밝기 B(x,y)를 만들고,
     인물이 가로를 막은 구간은 양쪽 배경값을 선형 보간해 메운 뒤 크게 흐린다.
  2) 그 높이의 '전체 톤' T(y) = 배경 행 평균.
  3) 보정량 C = clip(T(y) - B(x,y)) 를 사진 전체에 더한다 — 저주파라 인물에는
     ±2 정도만 닿고 배경은 한 그라데이션으로 정리된다.
  4) 인물 실루엣(행별 좌우 범위) 바깥 배경은 T(y)+미세 노이즈로 다시 채워,
     원본 배경의 세로 질감 경계·얼룩까지 지운다. 인물 안쪽은 건드리지 않는다.
  5) 아래 흰 배지 구간은 보정량을 0으로 줄여 흰색·글씨를 그대로 둔다.

  python3 card/harmonize_grey.py            # 미리보기 저장
"""
import numpy as np
from PIL import Image, ImageFilter

WHITE_FADE = (806, 816)      # 이 구간에서 보정량 1 -> 0 (아래는 흰 배지)
SAT_MAX = 14                 # 저채도 = 회색 배경
LUM_MIN, LUM_MAX = 95, 208   # 중간 밝기만 (흰 배지·검은 정장 제외)
SMOOTH_X = 26.0              # 배경 모델 가로 블러 σ
SMOOTH_Y = 26.0              # 배경 모델 세로 블러 σ
CLAMP = 20.0                 # 보정량 상한(레벨) — 인물에 닿는 양을 억제
NOISE_SD = 2.0               # 새로 채운 배경에 넣는 미세 노이즈


def _blur1d(v, sigma, axis):
    if sigma <= 0:
        return v
    r = int(sigma * 3 + 0.5)
    x = np.arange(-r, r + 1, dtype=np.float64)
    k = np.exp(-0.5 * (x / sigma) ** 2)
    k /= k.sum()
    pad = [(0, 0)] * v.ndim
    pad[axis] = (r, r)
    vp = np.pad(v, pad, mode='reflect')
    return np.apply_along_axis(lambda m: np.convolve(m, k, mode='valid'), axis, vp)


def _longest_run(flags):
    """flags(True 구간) 중 가장 긴 구간의 (start, end) — 없으면 None."""
    xs = np.where(flags)[0]
    if len(xs) == 0:
        return None
    d = np.diff(xs)
    br = np.where(d > 1)[0]
    starts = np.concatenate(([0], br + 1))
    ends = np.concatenate((br, [len(xs) - 1]))
    i = int(np.argmax(xs[ends] - xs[starts]))
    return int(xs[starts[i]]), int(xs[ends[i]])


def _nonbg_extent(row_bg):
    """그 행에서 배경이 아닌 픽셀이 걸린 전체 구간 (첫, 끝). 전부 배경이면 None."""
    xs = np.where(~row_bg)[0]
    if len(xs) == 0:
        return None
    return int(xs[0]), int(xs[-1])


def background_model(arr, white_fade=WHITE_FADE):
    """회색 배경의 저주파 밝기 모델 B(x,y) (float HxW) 와 배경 마스크."""
    h, w, _ = arr.shape
    g = arr.mean(axis=2)
    sat = arr.max(axis=2) - arr.min(axis=2)
    mask = (sat < SAT_MAX) & (g > LUM_MIN) & (g < LUM_MAX)
    mask[int(white_fade[0]):] = False

    # 얼굴·목·셔츠의 밝은 픽셀이 회색으로 잘못 잡히므로, 행마다 인물이 있는
    # 구간(첫·마지막 비배경 픽셀)을 찾아 그 바깥 여백만 배경으로 인정한다.
    edge = mask.copy()
    for y in range(h):
        ext = _nonbg_extent(mask[y])
        if ext is None:
            continue
        edge[y, max(0, ext[0] - 1):min(w, ext[1] + 2)] = False
    mask = edge

    B = np.empty((h, w), np.float64)
    xs_all = np.arange(w)
    for y in range(h):
        xs = np.where(mask[y])[0]
        if len(xs) < 8:
            B[y] = np.nan
            continue
        B[y] = np.interp(xs_all, xs, g[y, xs])

    bad = np.isnan(B[:, 0])
    if bad.any():
        rows = np.where(~bad)[0]
        for y in np.where(bad)[0]:
            B[y] = B[rows[np.argmin(np.abs(rows - y))]]

    B = _blur1d(_blur1d(B, SMOOTH_X, axis=1), SMOOTH_Y, axis=0)
    return B, mask


def target_profile(B, mask):
    """그 높이의 전체 톤 T(y)."""
    h = B.shape[0]
    T = np.empty(h, np.float64)
    for y in range(h):
        m = mask[y]
        T[y] = B[y, m].mean() if m.sum() >= 8 else B[y].mean()
    return _blur1d(T[:, None], 24.0, axis=0)[:, 0]


def _median1d(v, win):
    k = win // 2
    out = v.copy()
    for i in range(len(v)):
        out[i] = np.median(v[max(0, i - k):min(len(v), i + k + 1)])
    return out


def subject_mask(arr, B, white_fade=WHITE_FADE, win=31):
    """인물 실루엣(행별 좌우 범위)을 부드럽게 만든 bool 맵 (True = 인물)."""
    h, w, _ = arr.shape
    g = arr.mean(axis=2)
    sat = arr.max(axis=2) - arr.min(axis=2)
    subj = (g < B - 15) | (sat > 16) | (g > B + 35)
    subj[int(white_fade[0]):] = False
    m = Image.fromarray((subj * 255).astype(np.uint8))
    m = m.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.MinFilter(7))
    subj = np.asarray(m) > 127

    s0 = np.full(h, np.nan)
    s1 = np.full(h, np.nan)
    for y in range(h):
        xs = np.where(subj[y])[0]
        if len(xs) > 30 and xs.max() - xs.min() > 29:
            s0[y], s1[y] = xs.min(), xs.max()

    ok = ~np.isnan(s0)
    if ok.sum() < 10:
        return np.zeros((h, w), bool)
    a0, a1 = _median1d(np.nan_to_num(s0), win), _median1d(np.nan_to_num(s1), win)
    idx = np.where(ok)[0]
    for arr_ in (a0, a1):
        for i in np.where(~ok)[0]:
            arr_[i] = arr_[idx[np.argmin(np.abs(idx - i))]]

    x = np.arange(w)[None, :]
    return (x >= a0[:, None]) & (x <= a1[:, None])


def harmonize(arr, white_fade=WHITE_FADE, clean_backdrop=True,
              span_ramp=10.0, noise_sd=NOISE_SD, seed=7):
    """arr: HxWx3. 반환 (보정된 float32 배열, 정보 dict).

    배경(인물 실루엣 바같)을 그 높이의 톤 T(y) + 미세 노이즈로 교체한다.
    인물(실루엣 안쪽)은 1px도 건드리지 않는다 — 원본의 얼굴·머리·정장 음영 그대로.
    """
    a = np.asarray(arr).astype(np.float64)
    h = a.shape[0]
    B, bmask = background_model(a, white_fade)
    T = target_profile(B, bmask)

    y0, y1 = white_fade
    ramp = np.clip((y1 - np.arange(h)) / float(y1 - y0), 0.0, 1.0)

    if not clean_backdrop:
        C = np.clip(T[:, None] - B, -CLAMP, CLAMP)
        C = _blur1d(_blur1d(C, 6.0, axis=1), 6.0, axis=0) * ramp[:, None]
        return np.clip(a + C[..., None], 0, 255).astype(np.float32), \
            {'correction_range': (float(C.min()), float(C.max()))}

    sm = subject_mask(a, B, white_fade)
    soft = Image.fromarray((sm * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.5))
    wa = 1.0 - np.asarray(soft).astype(np.float64) / 255.0
    wa *= ramp[:, None]
    rng = np.random.default_rng(seed)
    noise = rng.normal(0.0, noise_sd, (h, a.shape[1], 1))
    synth = T[:, None, None] + noise
    out = np.clip(a * (1.0 - wa[..., None]) + synth * wa[..., None], 0, 255).astype(np.float32)
    return out, {'bg_replaced_frac': float(wa.mean())}


def edge_report(a, label=''):
    g = np.asarray(a).astype(float).mean(axis=2)
    h, w = g.shape
    print(label, 'size', (w, h))
    for y in (5, 100, 200, 300, 400, 500, 600, 700, 800):
        if y >= h:
            continue
        L, R = g[y, :60].mean(), g[y, -60:].mean()
        print('  y=%3d  L %6.1f  R %6.1f  L-R %6.1f' % (y, L, R, L - R))


if __name__ == '__main__':
    import sys
    src = sys.argv[1] if len(sys.argv) > 1 else '/workspace/bellarich-site/assets/_src_ceo-badge-1130.jpg'
    out = sys.argv[2] if len(sys.argv) > 2 else '/workspace/bellarich-site/shots/card/grey-harom-final.jpg'
    im = Image.open(src).convert('RGB')
    a = np.asarray(im)
    edge_report(a, 'BEFORE')
    res, info = harmonize(a)
    edge_report(res, 'AFTER')
    print(info)
    Image.fromarray(res.astype(np.uint8)).save(out, 'JPEG', quality=93)
    print('wrote', out)
