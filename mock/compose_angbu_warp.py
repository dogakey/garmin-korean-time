#!/usr/bin/env python3
"""앙부일구: 낙관·요일날짜·절기 이름을 솥 안쪽 구면에 실제로 입혀(픽셀마다 투영) 합성한다.
층: 바탕(gen_angbu_v8 layer=base) → 구면에 입힌 글자판 → 바늘(layer=hands).
기기에서는 같은 방식으로 미리 구운 비트맵을 쓴다(자리가 고정이므로 휨도 고정).
사용: compose_angbu_warp.py <출력.png> [YYYY MM DD 시 분 초] [--elev=62]"""
import sys, os, math, datetime, subprocess, tempfile
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_angbu_v8 as g
import glyphs
import gen_hanji as hj

C, R = g.C, g.R
CHROME = os.environ.get("CHROME") or ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
                                      if sys.platform == "darwin" else "google-chrome")
SS = 8          # 평면 글자판 렌더 배율
OUT = 2         # 출력 배율(908px)


def chrome(svg, w, h, png):
    with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False) as f:
        f.write(svg)
    subprocess.run([CHROME, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                    "--default-background-color=00000000", f"--screenshot={png}", f"--window-size={w},{h}",
                    f"file://{f.name}"], capture_output=True)
    os.unlink(f.name)
    return Image.open(png).convert("RGBA")


def flat(inner, w, h, defs=""):
    """평면 좌표(가운데 0,0, 단위=화면 px)로 그린 조각을 SS배로 렌더."""
    W, H = int(w * SS), int(h * SS)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-w/2} {-h/2} {w} {h}" width="{W}" height="{H}">'
           f'{defs}{inner}</svg>')
    return chrome(svg, W, H, tempfile.mktemp(suffix=".png"))


def surface_point(x, y):
    sE, cE = math.sin(g.ELEV), math.cos(g.ELEV)
    px = x - C
    u = C - y
    q2 = R * R - px * px
    w = -np.sqrt(np.maximum(q2 - u * u, 0.0))
    return np.stack([px, u * sE - w * cE, u * cE + w * sE], -1)


def frame(x0, y0):
    P0 = surface_point(np.array(x0), np.array(y0))
    n = P0 / R
    e1 = np.array([1.0, 0, 0]) - n[0] * n
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(n, e1)
    sE, cE = math.sin(g.ELEV), math.cos(g.ELEV)
    if -(e2[1] * sE + e2[2] * cE) < 0:      # 화면 아래쪽을 +v로
        e2 = -e2
    return P0, e1, e2


def warp_onto(base, img, x0, y0, w, h):
    """평면 조각 img(가로 w, 세로 h 화면 px)를 화면 (x0, y0)에 구면을 따라 입힌다."""
    P0, e1, e2 = frame(x0, y0)
    rad = max(w, h) * 0.8 + 6
    X0, X1 = int((x0 - rad) * OUT), int((x0 + rad) * OUT)
    Y0, Y1 = int((y0 - rad) * OUT), int((y0 + rad) * OUT)
    xs, ys = np.meshgrid(np.arange(X0, X1) + .5, np.arange(Y0, Y1) + .5)
    P = surface_point(xs / OUT, ys / OUT)
    d = P - P0
    u = d @ e1
    v = d @ e2
    src = np.asarray(img).astype(np.float32)
    H, W = src.shape[:2]
    sx = (u + w / 2) * SS
    sy = (v + h / 2) * SS
    ok = (sx >= 0) & (sx < W - 1) & (sy >= 0) & (sy < H - 1)
    sxi = np.clip(sx, 0, W - 1.001); syi = np.clip(sy, 0, H - 1.001)
    x_0 = sxi.astype(int); y_0 = syi.astype(int); fx = (sxi - x_0)[..., None]; fy = (syi - y_0)[..., None]
    samp = (src[y_0, x_0] * (1 - fx) * (1 - fy) + src[y_0, x_0 + 1] * fx * (1 - fy)
            + src[y_0 + 1, x_0] * (1 - fx) * fy + src[y_0 + 1, x_0 + 1] * fx * fy)
    samp[~ok] = 0
    dst = np.asarray(base).astype(np.float32)
    region = dst[Y0:Y1, X0:X1]
    a = samp[..., 3:4] / 255.0
    region[..., :3] = region[..., :3] * (1 - a) + samp[..., :3] * a
    region[..., 3:4] = np.maximum(region[..., 3:4], samp[..., 3:4])
    dst[Y0:Y1, X0:X1] = region
    return Image.fromarray(dst.astype(np.uint8), "RGBA")


def build(dt, out):
    tmp = tempfile.mkdtemp()
    base = chrome(g.build(dt, "base"), 908, 908, f"{tmp}/base.png")
    hands = chrome(g.build(dt, "hands"), 908, 908, f"{tmp}/hands.png")
    wd, day = dt.weekday(), dt.day
    bx, by = 0.195 * R, 0.72 * g.RY
    # 요일·날짜 패
    pw, ph = 30, 66
    plaque = (f'<rect x="{-pw/2-1.5}" y="{-ph/2-1.5}" width="{pw+3}" height="{ph+3}" rx="2" fill="#000" opacity=".45"/>'
              f'<rect x="{-pw/2}" y="{-ph/2}" width="{pw}" height="{ph}" rx="1.5" fill="#15130e" stroke="{g.BRASS}" stroke-width="1.2"/>'
              f'<line x1="{-pw/2+5}" y1="{-ph/2+29}" x2="{pw/2-5}" y2="{-ph/2+29}" stroke="{g.BRASS}" stroke-width=".7" opacity=".65"/>'
              + glyphs.render(g.WD[wd], -10, -ph / 2 + 4.5, 20, "#E6E2D2")
              + glyphs.render_digits(f"{day:02d}", 0, -ph / 2 + 34, 24, "#E6E2D2", gap=1.5))
    base = warp_onto(base, flat(plaque, pw + 6, ph + 6), C + bx, C + by, pw + 6, ph + 6)
    # 낙관
    word = hj.time_word(dt)
    cs, gap, pad = 19.5, 2, 4.5
    sh = pad * 2 + cs * len(word) + gap * (len(word) - 1); sw = cs + pad * 2
    seal = (f'<rect x="{-sw/2}" y="{-sh/2}" width="{sw}" height="{sh}" rx="3" fill="{g.ORANGE}"/>'
            f'<rect x="{-sw/2+2.4}" y="{-sh/2+2.4}" width="{sw-4.8}" height="{sh-4.8}" rx="1.5" fill="none" stroke="#FBF3EA" stroke-width=".9"/>')
    for j, ch in enumerate(word):
        seal += glyphs.render(ch, -cs / 2, -sh / 2 + pad + j * (cs + gap), cs, "#FBF3EA")
    stamp = ('<defs><filter id="stamp" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence type="fractalNoise" baseFrequency=".9" '
             'numOctaves="2" seed="3" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="1.6"/></filter></defs>')
    seal_img = flat(f'<g transform="rotate(-2)" filter="url(#stamp)" opacity=".82">{seal}</g>', sw + 8, sh + 8, stamp)
    base = warp_onto(base, seal_img, C - bx, C + by, sw + 8, sh + 8)
    # 절기 이름: 해가 지나지 않는 쪽(동지선 위, 하지선 아래)에, 날짜 패를 피해 안쪽으로
    for word2, dd in (("동지", -g.EPS), ("하지", g.EPS)):
        x, y = g.shadow(g.LABEL_HR[word2], dd)
        half = g.LABEL_SZ / 2
        ly = (y - g.LABEL_GAP - half) if dd < 0 else (y + g.LABEL_GAP + half)
        lw, lh = g.LABEL_SZ * 2.3, g.LABEL_SZ * 1.35
        lab = "".join(glyphs.render(ch, -g.LABEL_SZ * 1.07 + j * g.LABEL_SZ * 1.12, -half, g.LABEL_SZ, "#D8BC84") for j, ch in enumerate(word2))
        base = warp_onto(base, flat(lab, lw, lh), x, ly, lw, lh)
    base.alpha_composite(hands)
    base.convert("RGB").save(out)


if __name__ == "__main__":
    a = [int(x) for x in sys.argv[2:] if not x.startswith("--")]
    dt = datetime.datetime(*(a if a else (2026, 11, 28, 10, 9, 36)))
    build(dt, sys.argv[1])
    print("ok", sys.argv[1])
