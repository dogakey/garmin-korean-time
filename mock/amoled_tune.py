#!/usr/bin/env python3
"""시계 AMOLED 색 보정: 이 시계 화면은 주황·금·상아 같은 따뜻한 색을 붉은 쪽(분홍)으로 보여 준다(실물 사진).
따뜻한 색의 색상각을 노랑 쪽으로 옮겨, 화면에서 의도한 색(베젤 주황, 금, 상아)으로 보이게 한다.
굽기 전 배경·비트맵과 기기 쪽 색 상수에 같은 변환을 쓴다.
사용: amoled_tune.py <입력.png> <출력.png> [--shift=16]"""
import sys
import numpy as np
from PIL import Image

SHIFT = float(next((a.split("=")[1] for a in sys.argv if a.startswith("--shift=")), "16"))


def tune_rgb(arr, shift=SHIFT):
    a = arr[..., :3].astype(np.float32) / 255.0
    mx, mn = a.max(-1), a.min(-1)
    d = mx - mn
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    h = np.zeros_like(mx)
    m = d > 1e-6
    rm = m & (mx == r); gm = m & (mx == g) & ~rm; bm = m & ~rm & ~gm
    h[rm] = ((g - b)[rm] / d[rm]) % 6
    h[gm] = (b - r)[gm] / d[gm] + 2
    h[bm] = (r - g)[bm] / d[bm] + 4
    h *= 60.0
    s = np.where(mx > 0, d / np.maximum(mx, 1e-6), 0)
    v = mx
    # 따뜻한 색(330°~75°)만, 가운데(0~50°)는 온전히, 양 끝은 서서히
    hh = (h + 30) % 360            # 330→0, 75→105
    w = np.clip(np.minimum(hh / 25.0, (105 - hh) / 25.0), 0, 1) * (hh <= 105)
    h = (h + shift * w) % 360
    c = v * s
    x = c * (1 - np.abs((h / 60) % 2 - 1))
    z = np.zeros_like(c)
    idx = (h // 60).astype(int) % 6
    rgb = np.stack([np.choose(idx, [c, x, z, z, x, c]), np.choose(idx, [x, c, c, x, z, z]), np.choose(idx, [z, z, x, c, c, x])], -1)
    out = rgb + (v - c)[..., None]
    res = arr.copy()
    res[..., :3] = np.clip(out * 255 + .5, 0, 255).astype(np.uint8)
    return res


# 참고 측정값: 어떤 AMOLED 화면은 흰 종이와 나란히 찍었을 때 초록 0.87, 파랑 0.94배로 보였다.
# 화면이 초록·파랑을 약하게 내므로, 그림 쪽에서 빨강·파랑을 줄여 맞춘다(초록은 그대로).
GAIN = (1.0, 1.0, 1.0)   # 기본은 보정 없음(화면의 255,255,255를 흰색으로 본다). 보정 예: (0.875, 1.0, 0.94)


def gain_rgb(arr, gain=GAIN):
    res = arr.copy()
    a = arr[..., :3].astype(np.float32)
    for i in range(3):
        a[..., i] *= gain[i]
    res[..., :3] = np.clip(a + .5, 0, 255).astype(np.uint8)
    return res


def gain_hex(hx, gain=GAIN):
    v = [int(hx[1:3], 16), int(hx[3:5], 16), int(hx[5:7], 16)]
    return "#%02X%02X%02X" % tuple(min(255, int(c * g + .5)) for c, g in zip(v, gain))


def tune_hex(hx, shift=SHIFT):
    v = np.array([[[int(hx[1:3], 16), int(hx[3:5], 16), int(hx[5:7], 16)]]], np.uint8)
    o = tune_rgb(v, shift)[0, 0]
    return "#%02X%02X%02X" % tuple(o)


if __name__ == "__main__":
    im = np.asarray(Image.open(sys.argv[1]).convert("RGBA"))
    Image.fromarray(tune_rgb(im)).save(sys.argv[2])
    for c in ("#F0501E", "#E3DBBF", "#F1E6B8", "#C9A55A", "#F2DC97", "#B4893A", "#D9461A"):
        print(c, "→", tune_hex(c))
