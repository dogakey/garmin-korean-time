#!/usr/bin/env python3
"""우리 고유 모양의 바늘. 모두 좌우 대칭 다각형(반쪽 좌표)이라 Connect IQ에서 두 톤 면으로 그릴 수 있다.
- binyeo: 비녀(연봉잠) — 가는 대 + 마디 + 연꽃 봉오리 머리, 꼬리에 구슬.
- cheoma: 처마 — 밑동은 넓고 양옆이 오목하게(안허리 곡선) 좁아져 뾰족한 끝.
- willow: 버들잎(비교용).
사용: hands_kr.py <출력.svg>  (세 종류 견본)"""
import math, sys

INK_L, INK_D = "#3a4049", "#1f2328"


def bud(y0, y1, w):
    """연꽃 봉오리 반쪽: y0(밑)에서 부풀었다가 y1(끝)에서 뾰족해짐."""
    pts = []
    for i in range(13):
        t = i / 12
        y = y0 + (y1 - y0) * t
        x = w * math.sin(math.pi * min(1, t * 1.25)) ** .8 * (1 - t) ** .35 if t < 1 else 0
        pts.append((round(max(x, 1.4 if t < .02 else x), 2), round(y, 2)))
    pts[-1] = (0, y1)
    return pts


def concave(y0, y1, w0, wtip=0, k=2.2):
    pts = []
    for i in range(11):
        t = i / 10
        pts.append((round(wtip + (w0 - wtip) * (1 - t) ** k, 2), round(y0 + (y1 - y0) * t, 2)))
    pts[-1] = (0, y1)
    return pts


def poly2(half, edge="url(#steel)", ew=1.4):
    l = " ".join(f"{-x},{y}" for x, y in half)
    r = " ".join(f"{x},{y}" for x, y in half)
    return (f'<polygon points="{l}" fill="{INK_L}" stroke="{edge}" stroke-width="{ew}" stroke-linejoin="round"/>'
            f'<polygon points="{r}" fill="{INK_D}" stroke="{edge}" stroke-width="{ew}" stroke-linejoin="round"/>')


def binyeo2(length, bud_w, shaft_w, shaft_ratio, tail, bead_r, light=None, dark=None, edge="url(#steel)", ridge="#8a9098", ridge_op=1):
    """비녀 바늘 v2: 바깥 테 한 줄(가운데 축 이중선 없음), 대 굵게, 봉오리 끝까지 먹색 유지, 시·분침을 봉오리 비율로 구분."""
    shaft_top = -length * shaft_ratio
    bud_pts = bud(shaft_top - 4, -length, bud_w)
    bud_pts = [(max(x, 1.2) if y > -length + 2 else x, y) for x, y in bud_pts]
    shaft = [(0, tail), (shaft_w, tail), (shaft_w, shaft_top)]
    knot = [(shaft_w + 2.6, shaft_top + 3), (shaft_w + 2.6, shaft_top - 3)]
    half = shaft + knot + [(max(1.6, bud_pts[0][0]), shaft_top - 4)] + bud_pts[1:]
    full = " ".join(f"{-x:.2f},{y:.2f}" for x, y in half) + " " + " ".join(f"{x:.2f},{y:.2f}" for x, y in reversed(half))
    l = " ".join(f"{-x:.2f},{y:.2f}" for x, y in half)
    r = " ".join(f"{x:.2f},{y:.2f}" for x, y in half)
    light, dark = light or INK_L, dark or INK_D
    s = (f'<polygon points="{full}" fill="none" stroke="{edge}" stroke-width="1.9" stroke-linejoin="round"/>'
         f'<polygon points="{l}" fill="{light}"/><polygon points="{r}" fill="{dark}"/>')
    if ridge:
        s += f'<line x1="0" y1="{tail}" x2="0" y2="{-length + 3}" stroke="{ridge}" stroke-width=".5" opacity="{ridge_op}"/>'
    if bead_r:
        s += f'<circle cx="0" cy="{tail + bead_r}" r="{bead_r}" fill="{dark}" stroke="{edge}" stroke-width=".9"/>'
    return s


def binyeo(length, w, tail=22):
    return binyeo2(length, w, w * .36, .52, tail - 6, w * .62)


def cheoma(length, w, tail=22):
    s = poly2([(0, tail), (w * .7, tail - 3), (w * 1.05, 4)] + concave(0, -length, w * 1.05, w * .12, 1.5)[1:])
    return s


def willow(length, w, tail=20):
    half = [(0, tail), (w * .35, tail - 4), (w, -length * .30), (w * .55, -length * .70), (0, -length)]
    return poly2(half)


KIND = {"binyeo": binyeo, "cheoma": cheoma, "willow": willow}


def hand(kind, angle, cx, cy, length, w, flt="shh"):
    return f'<g transform="translate({cx} {cy}) rotate({angle})" filter="url(#{flt})">{KIND[kind](length, w)}</g>'


def hand2(angle, cx, cy, flt="shh", **kw):
    return f'<g transform="translate({cx} {cy}) rotate({angle})" filter="url(#{flt})">{binyeo2(**kw)}</g>'


if __name__ == "__main__":
    import gen_hanji as hj
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 660 300" width="1320" height="600">', hj.DEFS,
         '<rect width="660" height="300" fill="#EDE6D5"/>']
    for i, (k, name) in enumerate((("binyeo", "비녀(연봉잠)"), ("cheoma", "처마"), ("willow", "버들잎(지금)"))):
        x = 110 + i * 220
        o.append(hand(k, 0, x - 26, 250, 132, 8.5) + hand(k, 0, x + 26, 250, 190, 6.2))
        o.append(f'<text x="{x}" y="292" font-family="Song Myung" font-size="15" fill="#1f2328" text-anchor="middle">{name}</text>')
    o.append('</svg>')
    open(sys.argv[1], "w").write("\n".join(o))
    print("ok", sys.argv[1])
