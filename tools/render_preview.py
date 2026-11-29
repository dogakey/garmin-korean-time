#!/usr/bin/env python3
"""1단계 산출물 대조 화면 및 비트맵 글꼴·달 위상 견본 생성 스크립트.
굽기 결과물(bg_*.png, *.fnt+*.png, moon_*.png)을 실제 앱 렌더링 로직과 동일한 좌표로 합성하고
시안 기준 그림(mock/dial_v11_1009.png, mock/dial_v63.png)과 나란히 붙인 비교 이미지를 만든다.
"""
import datetime
import json
import math
import re
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
MOCK_DIR = ROOT / "mock"
DRAWABLES_DIR = ROOT / "app" / "resources" / "drawables"
FONTS_DIR = ROOT / "app" / "resources" / "fonts"
TEST_DIR = ROOT / "test"
SPRITES_META_PATH = ROOT / "tools" / "angbu_sprites.json"

KST = datetime.timezone(datetime.timedelta(hours=9))
C = 227.0


class BMFont:
    """AngelCode BMFont 텍스트 형식(.fnt + 8비트 그레이스케일 .png) 로더."""

    def __init__(self, fnt_path: Path):
        self.chars = {}
        self.line_height = 0
        self.base = 0
        page_file = None
        for line in fnt_path.read_text(encoding="utf-8").splitlines():
            if line.startswith("common "):
                m = re.search(r"lineHeight=(\d+)", line)
                if m:
                    self.line_height = int(m.group(1))
                m = re.search(r"base=(\d+)", line)
                if m:
                    self.base = int(m.group(1))
            elif line.startswith("page "):
                m = re.search(r'file="([^"]+)"', line)
                if m:
                    page_file = m.group(1)
            elif line.startswith("char "):
                kv = {k: int(v) for k, v in re.findall(r"(\w+)=(-?\d+)", line)}
                self.chars[chr(kv["id"])] = kv
        self.atlas = Image.open(fnt_path.parent / page_file).convert("L")

    def measure_width(self, text: str) -> int:
        return sum(self.chars[ch]["xadvance"] for ch in text if ch in self.chars)

    def draw_text(self, canvas: Image.Image, x: float, y: float, text: str,
                  color: tuple[int, int, int], align: str = "left", vcenter: bool = False):
        w = self.measure_width(text)
        cx = x
        if align == "center":
            cx = x - w / 2.0
        elif align == "right":
            cx = x - w
        cy = y - self.line_height / 2.0 if vcenter else y

        pen_x = cx
        for ch in text:
            if ch not in self.chars:
                continue
            g = self.chars[ch]
            glyph_mask = self.atlas.crop((g["x"], g["y"], g["x"] + g["width"], g["y"] + g["height"]))
            tint = Image.new("RGB", glyph_mask.size, color)
            dx = int(round(pen_x + g["xoffset"]))
            dy = int(round(cy + g["yoffset"]))
            canvas.paste(tint, (dx, dy), glyph_mask)
            pen_x += g["xadvance"]


def hex_rgb(s: str) -> tuple[int, int, int]:
    s = s.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def rot_pts(pts, cx, cy, angle_deg, mirror_x=False, scale=1.0):
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    out = []
    for px, py in pts:
        if mirror_x:
            px = -px
        rx = (cx + px * ca - py * sa) * scale
        ry = (cy + px * sa + py * ca) * scale
        out.append((rx, ry))
    return out


def rot_pt(px, py, cx, cy, angle_deg, scale=1.0):
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    return ((cx + px * ca - py * sa) * scale, (cy + px * sa + py * ca) * scale)


def draw_two_tone_poly(draw, half_pts, cx, cy, angle_deg, col_l, col_r, col_edge, edge_w, scale=1.0):
    left = rot_pts(half_pts, cx, cy, angle_deg, True, scale)
    right = rot_pts(half_pts, cx, cy, angle_deg, False, scale)
    if edge_w > 0:
        full = left + list(reversed(right))
        w = max(1, int(round(edge_w * scale)))
        n = len(full)
        for i in range(n):
            draw.line([full[i], full[(i + 1) % n]], fill=col_edge, width=w)
    draw.polygon(left, fill=col_l)
    draw.polygon(right, fill=col_r)


def draw_two_tone_ring(draw, local_y, radius, stroke_w, cx, cy, angle_deg, col_l, col_r, col_edge, scale=1.0):
    rx, ry = rot_pt(0.0, local_y, cx, cy, angle_deg, scale)
    R = radius * scale
    bbox = [rx - R, ry - R, rx + R, ry + R]
    draw.ellipse(bbox, outline=col_edge, width=max(1, int(round((stroke_w + 3) * scale))))
    # PIL arc: 0 deg = 3시, 시계 방향 증가. 시계 방향 angle_deg 기준 12시는 -90 + angle_deg
    top_pil = -90.0 + angle_deg
    bot_pil = top_pil + 180.0
    w = max(1, int(round(stroke_w * scale)))
    # 오른쪽(top -> bot 시계방향) = col_r, 왼쪽(bot -> top+360 시계방향) = col_l
    draw.arc(bbox, start=top_pil, end=bot_pil, fill=col_r, width=w)
    draw.arc(bbox, start=bot_pil, end=top_pil + 360.0, fill=col_l, width=w)


def jd_utc(dt_kst: datetime.datetime) -> float:
    return dt_kst.timestamp() / 86400.0 + 2440587.5


def sun_longitude(jd: float) -> float:
    n = jd - 2451545.0
    l = 280.460 + 0.9856474 * n
    g = math.radians(357.528 + 0.9856003 * n)
    return (l + 1.915 * math.sin(g) + 0.020 * math.sin(2.0 * g)) % 360.0


def moon_phase(jd: float) -> float:
    return ((jd - 2451550.26) / 29.530588853) % 1.0


ANGBU_EPS = 23.44
ANGBU_BOWL_R = 150.0
ANGBU_POLE_Y = 0.35
ANGBU_RHO_S = 0.36
ANGBU_RHO_W = 0.98
ANGBU_SUN_STOPS = [
    (0.0, (0xD9, 0x85, 0x3A)),
    (10.0, (0xE3, 0xA5, 0x50)),
    (30.0, (0xEB, 0xC1, 0x70)),
    (50.0, (0xF0, 0xD8, 0x9A)),
    (76.0, (0xF6, 0xED, 0xCF)),
]


def sun_declination(sun_long_deg: float) -> float:
    s = math.sin(math.radians(ANGBU_EPS)) * math.sin(math.radians(sun_long_deg))
    s = max(-1.0, min(1.0, s))
    return math.degrees(math.asin(s))


def sun_altitude(local_hr: float, dec_deg: float, lat_deg: float = 37.5665,
                 lon_deg: float = 126.9780, tz_hours: float = 9.0) -> float:
    ha_rad = math.radians((local_hr + (lon_deg - tz_hours * 15.0) / 15.0 - 12.0) * 15.0)
    lat_rad = math.radians(lat_deg)
    dec_rad = math.radians(dec_deg)
    sin_alt = math.sin(lat_rad) * math.sin(dec_rad) + math.cos(lat_rad) * math.cos(dec_rad) * math.cos(ha_rad)
    sin_alt = max(-1.0, min(1.0, sin_alt))
    return math.degrees(math.asin(sin_alt))


def angbu_sun_color_rgb(alt_deg: float) -> tuple[int, int, int]:
    alt = max(0.0, min(76.0, alt_deg))
    for (a0, c0), (a1, c1) in zip(ANGBU_SUN_STOPS, ANGBU_SUN_STOPS[1:]):
        if alt <= a1:
            t = (alt - a0) / (a1 - a0)
            return tuple(int(round(x + (y - x) * t)) for x, y in zip(c0, c1))
    return (0xF6, 0xED, 0xCF)


def blend_rgb_tuple(fg: tuple[int, int, int], bg: tuple[int, int, int], alpha: float) -> tuple[int, int, int]:
    inv = 1.0 - alpha
    return tuple(int(round(f * alpha + b * inv)) for f, b in zip(fg, bg))


def angbu_grid_pt(hour: float, dec_deg: float) -> tuple[float, float]:
    k = (dec_deg + ANGBU_EPS) / (2.0 * ANGBU_EPS)
    rho = (ANGBU_RHO_W + (ANGBU_RHO_S - ANGBU_RHO_W) * k) * ANGBU_BOWL_R
    a = math.radians((hour - 12.0) * 15.0)
    return (C + rho * math.sin(a), C + ANGBU_POLE_Y * ANGBU_BOWL_R - rho * math.cos(a))


def noaa_sunrise_sunset(year: int, month: int, day: int, lat_deg=37.5665, lon_deg=126.9780, tz_offset_min=540.0):
    y, m = year, month
    if m <= 2:
        y -= 1
        m += 12
    a = math.floor(y / 100.0)
    b = 2.0 - a + math.floor(a / 4.0)
    jd0 = math.floor(365.25 * (y + 4716)) + math.floor(30.6001 * (m + 1)) + day + b - 1524.5
    jd = jd0 + 0.5 - (tz_offset_min / 1440.0)
    t = (jd - 2451545.0) / 36525.0

    l0 = (280.46646 + t * (36000.76983 + t * 0.0003032)) % 360.0
    m_deg = 357.52911 + t * (35999.05029 - 0.0001537 * t)
    m_rad = math.radians(m_deg)
    e = 0.016708634 - t * (0.000042037 + 0.0000001267 * t)
    c_deg = (math.sin(m_rad) * (1.914602 - t * (0.004817 + 0.000014 * t))
             + math.sin(2 * m_rad) * (0.019993 - 0.000101 * t)
             + math.sin(3 * m_rad) * 0.000289)
    true_long = l0 + c_deg
    omega = math.radians(125.04 - 1934.136 * t)
    app_long = math.radians(true_long - 0.00569 - 0.00478 * math.sin(omega))
    eps0 = 23.0 + (26.0 + ((21.448 - t * (46.815 + t * (0.00059 - t * 0.001813))) / 60.0)) / 60.0
    eps = math.radians(eps0 + 0.00256 * math.cos(omega))
    decl = math.asin(math.sin(eps) * math.sin(app_long))

    y_var = math.tan(eps / 2.0) ** 2
    l0_rad = math.radians(l0)
    eq_time = 4.0 * math.degrees(
        y_var * math.sin(2 * l0_rad)
        - 2 * e * math.sin(m_rad)
        + 4 * e * y_var * math.sin(m_rad) * math.cos(2 * l0_rad)
        - 0.5 * y_var * y_var * math.sin(4 * l0_rad)
        - 1.25 * e * e * math.sin(2 * m_rad)
    )
    lat_rad = math.radians(lat_deg)
    cos_ha = (math.cos(math.radians(90.833)) / (math.cos(lat_rad) * math.cos(decl))) - math.tan(lat_rad) * math.tan(decl)
    cos_ha = max(-1.0, min(1.0, cos_ha))
    ha_deg = math.degrees(math.acos(cos_ha))
    noon = 720.0 - 4.0 * lon_deg - eq_time + tz_offset_min
    return int(round(noon - ha_deg * 4.0)), int(round(noon + ha_deg * 4.0))


def hanji_time_word(now_min: int, sr_min: int, ss_min: int) -> str:
    if now_min < sr_min + 30:
        return "새벽녘"
    if now_min < 660:
        return "아침"
    if now_min < ss_min - 90:
        return "한낮"
    if now_min < ss_min + 30:
        return "해거름"
    if now_min < 1320:
        return "저녁"
    return "한밤"


def render_hanji_composite(dt_kst: datetime.datetime) -> Image.Image:
    base = Image.open(DRAWABLES_DIR / "bg_hanji.png").convert("RGB")
    font_wd = BMFont(FONTS_DIR / "hanji_wd_21.fnt")
    font_dig = BMFont(FONTS_DIR / "hanji_dig_24.fnt")
    font_seal = BMFont(FONTS_DIR / "hanji_seal_20.fnt")

    wd_str = "월화수목금토일"[dt_kst.weekday()]
    d_str = f"{dt_kst.day:02d}"
    ink = hex_rgb("#1f2328")
    orange = hex_rgb("#F0501E")
    seal_txt = hex_rgb("#FBF3EA")

    # 족자 글자
    scroll_cx, scroll_top = 305, 161
    font_wd.draw_text(base, scroll_cx, scroll_top + 11, wd_str, ink, align="center")
    font_dig.draw_text(base, scroll_cx, scroll_top + 44, d_str[0], ink, align="center")
    font_dig.draw_text(base, scroll_cx, scroll_top + 72, d_str[1], ink, align="center")

    # 낙관
    sr_min, ss_min = noaa_sunrise_sunset(dt_kst.year, dt_kst.month, dt_kst.day)
    word = hanji_time_word(dt_kst.hour * 60 + dt_kst.minute, sr_min, ss_min)
    nx, ny = 160, 277
    cs, gap, pad = 20.0, 2.5, 5.0
    sw = 30
    sh = int(round(pad * 2 + cs * len(word) + gap * (len(word) - 1)))
    rx, ry = nx - sw // 2, ny - sh // 2
    d_base = ImageDraw.Draw(base)
    d_base.rounded_rectangle([rx, ry, rx + sw, ry + sh], radius=3, fill=orange)
    d_base.rounded_rectangle([rx + 3, ry + 3, rx + sw - 3, ry + sh - 3], radius=2, outline=seal_txt, width=1)
    for j, ch in enumerate(word):
        cy = int(round(ny - sh / 2.0 + pad + j * (cs + gap)))
        font_seal.draw_text(base, nx, cy, ch, seal_txt, align="center")

    # 바늘 (4배 슈퍼샘플링으로 안티앨리어싱 합성)
    S = 4
    overlay = Image.new("RGBA", (454 * S, 454 * S), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)

    h, m, s = dt_kst.hour, dt_kst.minute, dt_kst.second
    ha = (h % 12) * 30.0 + m * 0.5
    ma = m * 6.0 + s * 0.1
    sa = s * 6.0

    hour_half = [
        (0.0, 12.0), (4.3, 12.0), (4.3, -66.12), (6.9, -63.12), (6.9, -69.12),
        (1.6, -70.12), (3.44, -73.78), (5.55, -77.43), (6.86, -81.09), (7.43, -84.75),
        (7.27, -88.40), (6.48, -92.06), (5.16, -95.72), (3.44, -99.37), (1.47, -103.03),
        (1.20, -106.69), (1.20, -110.34), (0.0, -114.0),
    ]
    min_half = [
        (0.0, 14.0), (3.1, 14.0), (3.1, -115.20), (5.7, -112.20), (5.7, -118.20),
        (1.6, -119.20), (2.27, -124.27), (3.66, -129.33), (4.52, -134.40), (4.89, -139.47),
        (4.79, -144.53), (4.27, -149.60), (3.40, -154.67), (2.27, -159.73), (1.20, -164.80),
        (1.20, -169.87), (1.20, -174.93), (0.0, -180.0),
    ]
    ink_l = hex_rgb("#3a4049") + (255,)
    ink_d = hex_rgb("#1f2328") + (255,)
    steel = hex_rgb("#c9ced6") + (255,)
    ridge = hex_rgb("#8a9098") + (255,)

    draw_two_tone_poly(od, hour_half, C, C, ha, ink_l, ink_d, steel, 2, S)
    od.line([rot_pt(0, 12, C, C, ha, S), rot_pt(0, -111, C, C, ha, S)], fill=ridge, width=S)
    bx, by = rot_pt(0, 15.4, C, C, ha, S)
    br = 3.4 * S
    od.ellipse([bx - br, by - br, bx + br, by + br], fill=ink_d, outline=steel, width=S)

    draw_two_tone_poly(od, min_half, C, C, ma, ink_l, ink_d, steel, 2, S)
    od.line([rot_pt(0, 14, C, C, ma, S), rot_pt(0, -177, C, C, ma, S)], fill=ridge, width=S)

    # 초침
    sec_poly = [(-0.8, 24.0), (0.8, 24.0), (0.8, -183.0), (-0.8, -183.0)]
    od.polygon(rot_pts(sec_poly, C, C, sa, False, S), fill=orange + (255,))
    tx, ty = rot_pt(0, 24.0, C, C, sa, S)
    od.ellipse([tx - 3 * S, ty - 3 * S, tx + 3 * S, ty + 3 * S], fill=orange + (255,))

    # 중심 캡
    cx_s, cy_s = C * S, C * S
    od.ellipse([cx_s - 6 * S, cy_s - 6 * S, cx_s + 6 * S, cy_s + 6 * S],
               fill=steel, outline=hex_rgb("#5e636b") + (255,), width=S)
    od.ellipse([cx_s - 2 * S, cy_s - 2 * S, cx_s + 2 * S, cy_s + 2 * S], fill=orange + (255,))

    hands_1x = overlay.resize((454, 454), Image.Resampling.LANCZOS)
    base.paste(hands_1x, (0, 0), hands_1x)
    return base


def render_orloj_composite(dt_kst: datetime.datetime) -> Image.Image:
    base = Image.open(DRAWABLES_DIR / "bg_orloj.png").convert("RGB")
    font_wd = BMFont(FONTS_DIR / "orloj_wd_27.fnt")
    font_dig = BMFont(FONTS_DIR / "orloj_dig_29.fnt")

    jd = jd_utc(dt_kst)
    lam = sun_longitude(jd)
    m_idx = int(round(moon_phase(jd) * 30.0)) % 30

    # 달 위상 비트맵
    moon_img = Image.open(DRAWABLES_DIR / f"moon_{m_idx:02d}.png").convert("RGB")
    base.paste(moon_img, (209, 293))

    # 3시 요일·날짜 창
    wd = dt_kst.weekday()
    wd_str = "월화수목금토일"[wd]
    ivory = hex_rgb("#F1E6B8")
    wd_col = hex_rgb("#8CB8FF") if wd == 5 else hex_rgb("#FF7A6B") if wd == 6 else ivory
    font_wd.draw_text(base, 280, 227, wd_str, wd_col, align="center", vcenter=True)
    font_dig.draw_text(base, 320, 227, str(dt_kst.day), ivory, align="center", vcenter=True)

    S = 4
    overlay = Image.new("RGBA", (454 * S, 454 * S), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)

    gold_l = hex_rgb("#F2DC97") + (255,)
    gold_d = hex_rgb("#B4893A") + (255,)
    edge = hex_rgb("#1a1204") + (255,)
    orange = hex_rgb("#F0501E") + (255,)

    # 태양 표시
    sun_screen = (lam - 90.0) % 360.0
    sr = math.radians(sun_screen)
    sx = (C + 179.0 * math.sin(sr)) * S
    sy = (C - 179.0 * math.cos(sr)) * S
    od.ellipse([sx - 6 * S, sy - 6 * S, sx + 6 * S, sy + 6 * S],
               fill=gold_l, outline=hex_rgb("#2b1f06") + (255,), width=int(round(1.2 * S)))

    h, m, s = dt_kst.hour, dt_kst.minute, dt_kst.second
    ha = (h % 12) * 30.0 + m * 0.5
    ma = m * 6.0 + s * 0.1
    sa = s * 6.0

    # 시침
    draw_two_tone_poly(od, [(0, 22), (3.2, 18), (2.6, -58), (0, -58)], C, C, ha, gold_l, gold_d, edge, 1.6, S)
    draw_two_tone_ring(od, -67.0, 8.0, 3.6, C, C, ha, gold_l, gold_d, edge, S)
    draw_two_tone_poly(od, [(0, -75), (5.2, -82), (0, -124)], C, C, ha, gold_l, gold_d, edge, 1.6, S)

    # 분침
    draw_two_tone_poly(od, [(0, 28), (3.2, 24), (1.5, -100), (0, -100)], C, C, ma, gold_l, gold_d, edge, 1.6, S)
    draw_two_tone_poly(od, [(0, -98), (6.0, -111), (0, -124)], C, C, ma, gold_l, gold_d, edge, 1.6, S)
    draw_two_tone_poly(od, [(0, -122), (1.4, -126), (0, -170)], C, C, ma, gold_l, gold_d, edge, 1.6, S)
    draw_two_tone_ring(od, 20.0, 4.5, 3.0, C, C, ma, gold_l, gold_d, edge, S)

    # 초침
    od.polygon(rot_pts([(-1.2, 52), (1.2, 52), (1.2, -176), (-1.2, -176)], C, C, sa, False, S), fill=orange)
    od.polygon(rot_pts([(-3.0, 52), (3.0, 52), (3.0, 18), (-3.0, 18)], C, C, sa, False, S), fill=orange)
    lx, ly = rot_pt(0, -108.0, C, C, sa, S)
    od.ellipse([lx - 5 * S, ly - 5 * S, lx + 5 * S, ly + 5 * S], fill=orange)
    od.ellipse([lx - 2.2 * S, ly - 2.2 * S, lx + 2.2 * S, ly + 2.2 * S], fill=ivory + (255,))

    # 중심 캡
    cx_s, cy_s = C * S, C * S
    od.ellipse([cx_s - 8.5 * S, cy_s - 8.5 * S, cx_s + 8.5 * S, cy_s + 8.5 * S],
               fill=gold_d, outline=edge, width=int(round(1.2 * S)))
    od.ellipse([cx_s - 3.6 * S, cy_s - 3.6 * S, cx_s + 3.6 * S, cy_s + 3.6 * S], fill=orange)

    hands_1x = overlay.resize((454, 454), Image.Resampling.LANCZOS)
    base.paste(hands_1x, (0, 0), hands_1x)
    return base


def render_angbu_composite(dt_kst: datetime.datetime) -> Image.Image:
    base = Image.open(DRAWABLES_DIR / "bg_angbu.png").convert("RGB")
    font_wd = BMFont(FONTS_DIR / "angbu_wd_18.fnt")
    font_dig = BMFont(FONTS_DIR / "angbu_dig_21.fnt")
    font_seal = BMFont(FONTS_DIR / "angbu_seal_17.fnt")

    wd_str = "월화수목금토일"[dt_kst.weekday()]
    d_str = f"{dt_kst.day:02d}"
    txt_col = hex_rgb("#E6E2D2")
    orange = hex_rgb("#F0501E")
    seal_txt = hex_rgb("#FBF3EA")

    # 날짜 패 (PLAQUE_CX=294, PLAQUE_TOP=249)
    plaque_cx, plaque_top = 294, 249
    font_wd.draw_text(base, plaque_cx, plaque_top + 4, wd_str, txt_col, align="center")
    font_dig.draw_text(base, plaque_cx - 7, plaque_top + 29, d_str[0], txt_col, align="center")
    font_dig.draw_text(base, plaque_cx + 7, plaque_top + 29, d_str[1], txt_col, align="center")

    S = 4
    # 해 표지·원호·그림자 선 (6~18시)
    sun_ov = Image.new("RGBA", (454 * S, 454 * S), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sun_ov)
    h, m, s = dt_kst.hour, dt_kst.minute, dt_kst.second
    hr = h + m / 60.0 + s / 3600.0
    if 6.0 <= hr <= 18.0:
        jd = jd_utc(dt_kst)
        lam = sun_longitude(jd)
        dec = sun_declination(lam)
        alt = sun_altitude(hr, dec)
        sc = angbu_sun_color_rgb(alt)
        arc_col = blend_rgb_tuple(sc, hex_rgb("#1E261E"), 0.72) + (255,)
        prev = angbu_grid_pt(5.0, dec)
        prev_in = ((prev[0] - C) ** 2 + (prev[1] - C) ** 2) <= ANGBU_BOWL_R ** 2
        for i in range(1, 57):
            t = 5.0 + 14.0 * i / 56.0
            cur = angbu_grid_pt(t, dec)
            cur_in = ((cur[0] - C) ** 2 + (cur[1] - C) ** 2) <= ANGBU_BOWL_R ** 2
            if prev_in and cur_in:
                sd.line([(prev[0] * S, prev[1] * S), (cur[0] * S, cur[1] * S)], fill=arc_col, width=S)
            prev, prev_in = cur, cur_in

        sx, sy = angbu_grid_pt(hr, dec)
        pole_y = C + ANGBU_POLE_Y * ANGBU_BOWL_R
        sd.line([(C * S, pole_y * S), (sx * S, sy * S)], fill=hex_rgb("#161C15") + (255,), width=2 * S)

        sun_r = 4.4
        for k in range(16):
            a = math.pi * k / 8.0
            r1 = sun_r * 1.35
            r2 = sun_r * (2.5 if k % 2 == 0 else 1.9)
            x1, y1 = (sx + r1 * math.sin(a)) * S, (sy - r1 * math.cos(a)) * S
            x2, y2 = (sx + r2 * math.sin(a)) * S, (sy - r2 * math.cos(a)) * S
            sd.line([(x1, y1), (x2, y2)], fill=sc + (255,), width=S)
        disc_r = round(sun_r * 1.05) * S
        sd.ellipse([sx * S - disc_r, sy * S - disc_r, sx * S + disc_r, sy * S + disc_r],
                   fill=sc + (255,), outline=hex_rgb("#1A140C") + (255,), width=S)

    sun_1x = sun_ov.resize((454, 454), Image.Resampling.LANCZOS)
    base.paste(sun_1x, (0, 0), sun_1x)

    # 낙관 (cs=17)
    sr_min, ss_min = noaa_sunrise_sunset(dt_kst.year, dt_kst.month, dt_kst.day)
    word = hanji_time_word(h * 60 + m, sr_min, ss_min)
    nx, ny = 160, 277
    cs, gap, pad = 17.0, 2.0, 4.5
    sw = 26
    sh = int(round(pad * 2 + cs * len(word) + gap * (len(word) - 1)))
    rx, ry = nx - sw // 2, ny - sh // 2
    d_base = ImageDraw.Draw(base)
    d_base.rounded_rectangle([rx, ry, rx + sw, ry + sh], radius=3, fill=orange)
    d_base.rounded_rectangle([rx + 2, ry + 2, rx + sw - 2, ry + sh - 2], radius=2, outline=seal_txt, width=1)
    for j, ch in enumerate(word):
        cy = int(round(ny - sh / 2.0 + pad + j * (cs + gap)))
        font_seal.draw_text(base, nx, cy, ch, seal_txt, align="center")

    # 바늘 (4배 슈퍼샘플링)
    overlay = Image.new("RGBA", (454 * S, 454 * S), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    ha = (h % 12) * 30.0 + m * 0.5
    ma = m * 6.0 + s * 0.1
    sa = s * 6.0

    hour_half = [
        (0.0, 12.0), (4.1, 12.0), (4.1, -67.26), (6.7, -64.26), (6.7, -70.26),
        (1.6, -71.26), (3.36, -75.15), (5.42, -79.05), (6.71, -82.94), (7.26, -86.84),
        (7.11, -90.73), (6.33, -94.63), (5.04, -98.53), (3.36, -102.42), (1.43, -106.31),
        (1.20, -110.21), (1.20, -114.10), (0.0, -118.0),
    ]
    min_half = [
        (0.0, 14.0), (2.9, 14.0), (2.9, -124.0), (5.5, -121.0), (5.5, -127.0),
        (1.6, -128.0), (2.19, -134.0), (3.53, -140.0), (4.37, -146.0), (4.73, -152.0),
        (4.63, -158.0), (4.12, -164.0), (3.28, -170.0), (2.19, -176.0), (1.20, -182.0),
        (1.20, -188.0), (1.20, -194.0), (0.0, -200.0),
    ]
    nickel_l = hex_rgb("#F2EFE6") + (255,)
    nickel_d = hex_rgb("#7A766B") + (255,)
    edge = hex_rgb("#0C0A07") + (255,)
    ridge = hex_rgb("#D3D1CB") + (255,)

    draw_two_tone_poly(od, hour_half, C, C, ha, nickel_l, nickel_d, edge, 2, S)
    od.line([rot_pt(0, 12, C, C, ha, S), rot_pt(0, -115, C, C, ha, S)], fill=ridge, width=S)
    bx, by = rot_pt(0, 15.3, C, C, ha, S)
    br = 3.3 * S
    od.ellipse([bx - br, by - br, bx + br, by + br], fill=nickel_d, outline=edge, width=S)

    draw_two_tone_poly(od, min_half, C, C, ma, nickel_l, nickel_d, edge, 2, S)
    od.line([rot_pt(0, 14, C, C, ma, S), rot_pt(0, -197, C, C, ma, S)], fill=ridge, width=S)

    # 초침
    sec_poly = [(-0.85, 24.0), (0.85, 24.0), (0.85, -205.0), (-0.85, -205.0)]
    od.polygon(rot_pts(sec_poly, C, C, sa, False, S), fill=orange + (255,))
    tx, ty = rot_pt(0, 24.0, C, C, sa, S)
    od.ellipse([tx - 3 * S, ty - 3 * S, tx + 3 * S, ty + 3 * S], fill=orange + (255,))

    # 중심 캡
    cx_s, cy_s = C * S, C * S
    od.ellipse([cx_s - 6 * S, cy_s - 6 * S, cx_s + 6 * S, cy_s + 6 * S],
               fill=nickel_l, outline=hex_rgb("#3A352C") + (255,), width=S)
    od.ellipse([cx_s - 2 * S, cy_s - 2 * S, cx_s + 2 * S, cy_s + 2 * S], fill=orange + (255,))

    hands_1x = overlay.resize((454, 454), Image.Resampling.LANCZOS)
    base.paste(hands_1x, (0, 0), hands_1x)
    return base


ANGBU_V10_R = 164.0
ANGBU_V10_ELEV = math.radians(58.0)
ANGBU_V10_SIN_E = math.sin(ANGBU_V10_ELEV)
ANGBU_V10_COS_E = math.cos(ANGBU_V10_ELEV)
ANGBU_V10_RY = ANGBU_V10_R * ANGBU_V10_SIN_E


def angbu_v10_shadow3(hr: float, dec_deg: float, lat_deg: float = 37.5665) -> tuple[float, float, float]:
    ha = math.radians((hr - 12.0) * 15.0)
    d = math.radians(dec_deg)
    phi = math.radians(lat_deg)
    sin_phi, cos_phi = math.sin(phi), math.cos(phi)
    sin_d, cos_d = math.sin(d), math.cos(d)
    sin_h, cos_h = math.sin(ha), math.cos(ha)
    svx = -cos_d * sin_h
    svy = sin_d * cos_phi - cos_d * cos_h * sin_phi
    svz = sin_d * sin_phi + cos_d * cos_h * cos_phi
    return (-ANGBU_V10_R * svx, -ANGBU_V10_R * svy, -ANGBU_V10_R * svz)


def angbu_v10_visible(p: tuple[float, float, float]) -> bool:
    return (p[1] * (-ANGBU_V10_COS_E) + p[2] * ANGBU_V10_SIN_E) < 0.0


def angbu_v10_project(p: tuple[float, float, float]) -> tuple[float, float]:
    return (C + p[0], C - (p[1] * ANGBU_V10_SIN_E + p[2] * ANGBU_V10_COS_E))


def angbu_v10_inside_rim(x: float, y: float, shrink: float = 0.0) -> bool:
    rx = ANGBU_V10_R - shrink
    ry = ANGBU_V10_RY - shrink
    return ((x - C) / rx) ** 2 + ((y - C) / ry) ** 2 <= 1.0


def hanji_time_word_index(now_min: int, sr_min: int, ss_min: int) -> int:
    if now_min < sr_min + 30:
        return 0
    if now_min < 660:
        return 1
    if now_min < ss_min - 90:
        return 2
    if now_min < ss_min + 30:
        return 3
    if now_min < 1320:
        return 4
    return 5


def render_angbu_v10_composite(dt_kst: datetime.datetime, show_second: bool = True) -> Image.Image:
    """AngbuRenderer.mc(v10)와 동일한 순서·좌표·투영식으로 454x454 화면을 미러 렌더한다."""
    meta = json.loads(SPRITES_META_PATH.read_text(encoding="utf-8"))
    base = Image.open(DRAWABLES_DIR / "bg_angbu.png").convert("RGBA")

    h, m, s = dt_kst.hour, dt_kst.minute, dt_kst.second
    hr = h + m / 60.0 + s / 3600.0
    jd = jd_utc(dt_kst)
    lam = sun_longitude(jd)
    dec = sun_declination(lam)
    alt = sun_altitude(hr, dec)

    # 1) 오늘 해 원호 + 해 표지 (sun_fine)
    S = 4
    sun_ov = Image.new("RGBA", (454 * S, 454 * S), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sun_ov)
    if 6.0 <= hr <= 18.0 and alt > 0.0:
        p_sun = angbu_v10_shadow3(hr, dec)
        if angbu_v10_visible(p_sun):
            sx, sy = angbu_v10_project(p_sun)
            if angbu_v10_inside_rim(sx, sy, 0.5):
                sc = angbu_sun_color_rgb(alt)
                arc_col = blend_rgb_tuple(sc, hex_rgb("#261E15"), 0.75) + (255,)
                has_prev = False
                prev_pt = (0.0, 0.0)
                for i in range(49):
                    t = 6.0 + 12.0 * i / 48.0
                    p = angbu_v10_shadow3(t, dec)
                    if angbu_v10_visible(p):
                        pt = angbu_v10_project(p)
                        if angbu_v10_inside_rim(pt[0], pt[1], 0.0):
                            if has_prev:
                                sd.line([(prev_pt[0] * S, prev_pt[1] * S), (pt[0] * S, pt[1] * S)],
                                        fill=arc_col, width=2 * S)
                            prev_pt = pt
                            has_prev = True
                        else:
                            has_prev = False
                    else:
                        has_prev = False

                sun_r = 4.4
                for k in range(16):
                    a = math.pi * k / 8.0
                    r1 = sun_r * 1.35
                    r2 = sun_r * (2.5 if k % 2 == 0 else 1.9)
                    x1, y1 = (sx + r1 * math.sin(a)) * S, (sy - r1 * math.cos(a)) * S
                    x2, y2 = (sx + r2 * math.sin(a)) * S, (sy - r2 * math.cos(a)) * S
                    sd.line([(x1, y1), (x2, y2)], fill=sc + (255,), width=S)
                disc_r = round(sun_r * 1.05) * S
                sd.ellipse([sx * S - disc_r, sy * S - disc_r, sx * S + disc_r, sy * S + disc_r],
                           fill=sc + (255,), outline=hex_rgb("#1A140C") + (255,), width=S)
    sun_1x = sun_ov.resize((454, 454), Image.Resampling.LANCZOS)
    base.alpha_composite(sun_1x)

    # 2) 요일·날짜 구면 알파 비트맵 (Gregorian.Info.day_of_week - 1: 0=일, 1=월, ..., 6=토)
    wd_idx = (dt_kst.weekday() + 1) % 7
    d10 = dt_kst.day // 10
    d01 = dt_kst.day % 10
    for item in (meta["wd"][wd_idx], meta["d10"][d10], meta["d01"][d01]):
        spr = Image.open(DRAWABLES_DIR / item["file"]).convert("RGBA")
        base.alpha_composite(spr, (item["x"], item["y"]))

    # 3) 시간대 낙관 구면 알파 비트맵
    sr_min, ss_min = noaa_sunrise_sunset(dt_kst.year, dt_kst.month, dt_kst.day)
    seal_idx = hanji_time_word_index(h * 60 + m, sr_min, ss_min)
    s_item = meta["seal"][seal_idx]
    seal_spr = Image.open(DRAWABLES_DIR / s_item["file"]).convert("RGBA")
    base.alpha_composite(seal_spr, (s_item["x"], s_item["y"]))

    # 4) 백동 비녀 시·분침 + 초침 + 중심 캡
    overlay = Image.new("RGBA", (454 * S, 454 * S), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    ha = (h % 12) * 30.0 + m * 0.5
    ma = m * 6.0 + s * 0.1
    sa = s * 6.0

    hour_half = [
        (0.0, 12.0), (4.1, 12.0), (4.1, -67.26), (6.7, -64.26), (6.7, -70.26),
        (1.6, -71.26), (3.36, -75.15), (5.42, -79.05), (6.71, -82.94), (7.26, -86.84),
        (7.11, -90.73), (6.33, -94.63), (5.04, -98.53), (3.36, -102.42), (1.43, -106.31),
        (1.20, -110.21), (1.20, -114.10), (0.0, -118.0),
    ]
    min_half = [
        (0.0, 14.0), (2.9, 14.0), (2.9, -124.0), (5.5, -121.0), (5.5, -127.0),
        (1.6, -128.0), (2.19, -134.0), (3.53, -140.0), (4.37, -146.0), (4.73, -152.0),
        (4.63, -158.0), (4.12, -164.0), (3.28, -170.0), (2.19, -176.0), (1.20, -182.0),
        (1.20, -188.0), (1.20, -194.0), (0.0, -200.0),
    ]
    nickel_l = hex_rgb("#F2EFE6") + (255,)
    nickel_d = hex_rgb("#7A766B") + (255,)
    edge = hex_rgb("#0C0A07") + (255,)
    ridge = hex_rgb("#D3D1CB") + (255,)
    orange = hex_rgb("#F0501E") + (255,)

    draw_two_tone_poly(od, hour_half, C, C, ha, nickel_l, nickel_d, edge, 2, S)
    od.line([rot_pt(0, 12, C, C, ha, S), rot_pt(0, -115, C, C, ha, S)], fill=ridge, width=S)
    bx, by = rot_pt(0, 15.3, C, C, ha, S)
    br = 3.3 * S
    od.ellipse([bx - br, by - br, bx + br, by + br], fill=nickel_d, outline=edge, width=S)

    draw_two_tone_poly(od, min_half, C, C, ma, nickel_l, nickel_d, edge, 2, S)
    od.line([rot_pt(0, 14, C, C, ma, S), rot_pt(0, -197, C, C, ma, S)], fill=ridge, width=S)

    if show_second:
        sec_poly = [(-0.85, 24.0), (0.85, 24.0), (0.85, -205.0), (-0.85, -205.0)]
        od.polygon(rot_pts(sec_poly, C, C, sa, False, S), fill=orange)
        tx, ty = rot_pt(0, 24.0, C, C, sa, S)
        od.ellipse([tx - 3 * S, ty - 3 * S, tx + 3 * S, ty + 3 * S], fill=orange)

    cx_s, cy_s = C * S, C * S
    od.ellipse([cx_s - 6 * S, cy_s - 6 * S, cx_s + 6 * S, cy_s + 6 * S],
               fill=nickel_l, outline=hex_rgb("#3A352C") + (255,), width=S)
    od.ellipse([cx_s - 2 * S, cy_s - 2 * S, cx_s + 2 * S, cy_s + 2 * S], fill=orange)

    hands_1x = overlay.resize((454, 454), Image.Resampling.LANCZOS)
    base.alpha_composite(hands_1x)
    return base.convert("RGB")


def make_angbu10_montage(cases: list[tuple[str, datetime.datetime]], out_path: Path, cols: int = 4):
    pad = 14
    hdr = 28
    cell = 454
    rows = math.ceil(len(cases) / cols)
    w = cols * cell + (cols + 1) * pad
    h = rows * (cell + hdr) + (rows + 1) * pad
    canvas = Image.new("RGB", (w, h), (22, 24, 28))
    d = ImageDraw.Draw(canvas)
    try:
        lbl_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)
    except Exception:
        lbl_font = ImageFont.load_default()
    for idx, (label, dt) in enumerate(cases):
        r, c = divmod(idx, cols)
        x = pad + c * (cell + pad)
        y = pad + r * (cell + hdr + pad)
        img = render_angbu_v10_composite(dt)
        d.text((x + cell // 2, y + 4), label, fill=(235, 235, 235), font=lbl_font, anchor="mt")
        canvas.paste(img, (x, y + hdr))
    canvas.save(out_path, optimize=True)
    print(f"montage saved: {out_path} ({len(cases)} scenes)")


def verify_angbu10_scenes():
    cases = [
        ("2026-11-28 10:09:36 (ref)", datetime.datetime(2026, 11, 28, 10, 9, 36, tzinfo=KST)),
        ("2026-06-21 07:00", datetime.datetime(2026, 6, 21, 7, 0, 0, tzinfo=KST)),
        ("2026-06-21 12:32", datetime.datetime(2026, 6, 21, 12, 32, 0, tzinfo=KST)),
        ("2026-06-21 15:00", datetime.datetime(2026, 6, 21, 15, 0, 0, tzinfo=KST)),
        ("2026-03-21 17:00", datetime.datetime(2026, 3, 21, 17, 0, 0, tzinfo=KST)),
        ("2026-09-23 07:30", datetime.datetime(2026, 9, 23, 7, 30, 0, tzinfo=KST)),
        ("2026-12-22 08:40", datetime.datetime(2026, 12, 22, 8, 40, 0, tzinfo=KST)),
        ("2026-12-22 16:30", datetime.datetime(2026, 12, 22, 16, 30, 0, tzinfo=KST)),
    ]
    print("--- Angbu v10 3D projection verification ---")
    for label, dt in cases:
        jd = jd_utc(dt)
        lam = sun_longitude(jd)
        dec = sun_declination(lam)
        hr = dt.hour + dt.minute / 60.0 + dt.second / 3600.0
        alt = sun_altitude(hr, dec)
        p = angbu_v10_shadow3(hr, dec)
        vis = angbu_v10_visible(p)
        sx, sy = angbu_v10_project(p)
        inr = angbu_v10_inside_rim(sx, sy, 0.5)
        shown = (6.0 <= hr <= 18.0) and (alt > 0.0) and vis and inr
        rgb = angbu_sun_color_rgb(alt)
        sr, ss = noaa_sunrise_sunset(dt.year, dt.month, dt.day)
        word = hanji_time_word(dt.hour * 60 + dt.minute, sr, ss)
        print(f"{label}: dec={dec:+.3f}deg, alt={alt:+.2f}deg, pt=({sx:.1f}, {sy:.1f}), "
              f"vis={vis}, in_rim={inr}, shown={shown}, color=#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}, seal={word}")


def make_side_by_side(mock_path: Path, preview_img: Image.Image, out_path: Path, title_l: str, title_r: str):
    mock_img = Image.open(mock_path).convert("RGB").resize((454, 454), Image.Resampling.LANCZOS)
    pad = 16
    hdr = 34
    w = 454 * 2 + pad * 3
    h = 454 + hdr + pad * 2
    canvas = Image.new("RGB", (w, h), (24, 26, 30))
    canvas.paste(mock_img, (pad, hdr + pad))
    canvas.paste(preview_img, (pad * 2 + 454, hdr + pad))
    d = ImageDraw.Draw(canvas)
    try:
        lbl_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16)
    except Exception:
        lbl_font = ImageFont.load_default()
    d.text((pad + 227, 14), title_l, fill=(235, 235, 235), font=lbl_font, anchor="mt")
    d.text((pad * 2 + 454 + 227, 14), title_r, fill=(235, 235, 235), font=lbl_font, anchor="mt")
    canvas.save(out_path, optimize=True)
    print(f"comparison saved: {out_path}")


def make_font_specimens(out_path: Path):
    rows = [
        ("hanji_wd_21 (21px, Hanji scroll weekday)", "hanji_wd_21.fnt", "월화수목금토일", (246, 241, 228), (31, 35, 40)),
        ("hanji_dig_24 (24px, Hanji scroll digits)", "hanji_dig_24.fnt", "0123456789", (246, 241, 228), (31, 35, 40)),
        ("hanji_seal_20 (20px, Hanji seal 13 chars)", "hanji_seal_20.fnt", "새벽녘아침한낮해거름저녁밤", (240, 80, 30), (251, 243, 234)),
        ("orloj_wd_27 (27px, Orloj window weekday)", "orloj_wd_27.fnt", "월화수목금토일", (7, 11, 28), (241, 230, 184)),
        ("orloj_dig_29 (29px, Orloj window digits)", "orloj_dig_29.fnt", "0123456789", (7, 11, 28), (241, 230, 184)),
    ]
    w, row_h = 760, 96
    canvas = Image.new("RGB", (w, row_h * len(rows) + 20), (30, 32, 38))
    d = ImageDraw.Draw(canvas)
    try:
        lbl_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
    except Exception:
        lbl_font = ImageFont.load_default()

    for idx, (label, fname, sample, bg, fg) in enumerate(rows):
        y0 = 10 + idx * row_h
        d.text((16, y0 + 4), label, fill=(220, 224, 230), font=lbl_font)
        box_y = y0 + 26
        box_h = 56
        d.rectangle([16, box_y, w - 16, box_y + box_h], fill=bg, outline=(120, 124, 130))
        bf = BMFont(FONTS_DIR / fname)
        # 1x 원크기
        bf.draw_text(canvas, 32, box_y + box_h / 2.0, sample, fg, align="left", vcenter=True)
        # 2x 확대 견본
        strip = Image.new("RGB", (bf.measure_width(sample) + 12, bf.line_height + 8), bg)
        bf.draw_text(strip, 6, 4, sample, fg, align="left")
        strip2 = strip.resize((strip.width * 2, strip.height * 2), Image.Resampling.NEAREST)
        max_w2 = w - 380
        if strip2.width > max_w2:
            strip2 = strip2.crop((0, 0, max_w2, strip2.height))
        if strip2.height > box_h - 4:
            strip2 = strip2.resize((int(strip2.width * (box_h - 4) / strip2.height), box_h - 4), Image.Resampling.NEAREST)
        canvas.paste(strip2, (360, box_y + (box_h - strip2.height) // 2))

    canvas.save(out_path, optimize=True)
    print(f"font specimens saved: {out_path}")


def make_moon_specimens(out_path: Path):
    cols, rows = 10, 3
    cell_w, cell_h = 54, 62
    canvas = Image.new("RGB", (cols * cell_w + 16, rows * cell_h + 16), (10, 14, 30))
    d = ImageDraw.Draw(canvas)
    try:
        lbl_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
    except Exception:
        lbl_font = ImageFont.load_default()
    for i in range(30):
        r, c = divmod(i, cols)
        x = 8 + c * cell_w + (cell_w - 36) // 2
        y = 8 + r * cell_h + 4
        m_img = Image.open(DRAWABLES_DIR / f"moon_{i:02d}.png").convert("RGB")
        canvas.paste(m_img, (x, y))
        d.text((8 + c * cell_w + cell_w // 2, y + 40), f"{i:02d}", fill=(200, 210, 230), font=lbl_font, anchor="mt")
    canvas.save(out_path, optimize=True)
    print(f"moon specimens saved: {out_path}")


def verify_astro_math():
    """검증용 기준 시각에 대해 천문·일출일몰 계산 결과를 출력한다."""
    tests = [
        ("기준 시각", datetime.datetime(2026, 11, 28, 10, 9, 36, tzinfo=KST)),
        ("춘분 경계", datetime.datetime(2026, 3, 20, 23, 46, 0, tzinfo=KST)),
        ("동지 경계", datetime.datetime(2026, 12, 22, 5, 50, 0, tzinfo=KST)),
        ("보름 무렵", datetime.datetime(2026, 11, 24, 12, 0, 0, tzinfo=KST)),
        ("그믐 무렵", datetime.datetime(2026, 12, 9, 12, 0, 0, tzinfo=KST)),
    ]
    print("--- AstroCalc formula verification ---")
    for name, dt in tests:
        jd = jd_utc(dt)
        lam = sun_longitude(jd)
        scr = (lam - 90.0) % 360.0
        mp = moon_phase(jd)
        midx = int(round(mp * 30.0)) % 30
        print(f"{name} ({dt.strftime('%Y-%m-%d %H:%M:%S KST')}): JD={jd:.5f}, sun_long={lam:.3f}deg (screen={scr:.3f}deg), moon_phase={mp:.4f} (idx={midx:02d})")

    for y, m, d in ((2026, 11, 28), (2027, 6, 21)):
        sr, ss = noaa_sunrise_sunset(y, m, d)
        print(f"Seoul NOAA {y}-{m:02d}-{d:02d}: sunrise={sr//60:02d}:{sr%60:02d} ({sr}m), sunset={ss//60:02d}:{ss%60:02d} ({ss}m)")

    print("--- Angbu sun color & position verification ---")
    angbu_cases = [
        ("기준 시각 (2026-11-28 10:09:36)", datetime.datetime(2026, 11, 28, 10, 9, 36, tzinfo=KST)),
        ("하지 12:32 (2026-06-21 12:32:00)", datetime.datetime(2026, 6, 21, 12, 32, 0, tzinfo=KST)),
        ("동지 08:40 (2026-12-22 08:40:00)", datetime.datetime(2026, 12, 22, 8, 40, 0, tzinfo=KST)),
        ("18시 이후 (2026-11-28 18:01:00)", datetime.datetime(2026, 11, 28, 18, 1, 0, tzinfo=KST)),
    ]
    for label, dt in angbu_cases:
        jd = jd_utc(dt)
        lam = sun_longitude(jd)
        dec = sun_declination(lam)
        hr = dt.hour + dt.minute / 60.0 + dt.second / 3600.0
        alt = sun_altitude(hr, dec)
        rgb = angbu_sun_color_rgb(alt)
        sx, sy = angbu_grid_pt(hr, dec)
        shown = 6.0 <= hr <= 18.0
        print(f"{label}: lam={lam:.3f}deg, dec={dec:.3f}deg, alt={alt:.3f}deg, "
              f"color=#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X} {rgb}, pt=({sx:.1f}, {sy:.1f}), shown={shown}")


def main():
    TEST_DIR.mkdir(parents=True, exist_ok=True)
    dt = datetime.datetime(2026, 11, 28, 10, 9, 36, tzinfo=KST)

    angbu10_img = render_angbu_v10_composite(dt)
    angbu10_path = TEST_DIR / "preview_angbu10_100936.png"
    angbu10_img.save(angbu10_path, optimize=True)
    print(f"angbu10 preview saved: {angbu10_path}")
    make_side_by_side(
        MOCK_DIR / "dial_angbu10.png",
        angbu10_img,
        TEST_DIR / "compare_angbu10.png",
        "Mock Reference (dial_angbu10.png)",
        "v10 Mirror Render (bg_angbu + warped sprites + sun_fine + hands)",
    )
    scenes_7 = [
        ("06-21 07:00", datetime.datetime(2026, 6, 21, 7, 0, 0, tzinfo=KST)),
        ("06-21 12:32", datetime.datetime(2026, 6, 21, 12, 32, 0, tzinfo=KST)),
        ("06-21 15:00", datetime.datetime(2026, 6, 21, 15, 0, 0, tzinfo=KST)),
        ("03-21 17:00", datetime.datetime(2026, 3, 21, 17, 0, 0, tzinfo=KST)),
        ("09-23 07:30", datetime.datetime(2026, 9, 23, 7, 30, 0, tzinfo=KST)),
        ("12-22 08:40", datetime.datetime(2026, 12, 22, 8, 40, 0, tzinfo=KST)),
        ("12-22 16:30", datetime.datetime(2026, 12, 22, 16, 30, 0, tzinfo=KST)),
    ]
    make_angbu10_montage(scenes_7, TEST_DIR / "angbu10_scenes.png", cols=4)
    date_checks = [
        ("2026-12-01 10:09:36 (Tue 01)", datetime.datetime(2026, 12, 1, 10, 9, 36, tzinfo=KST)),
        ("2026-12-31 10:09:36 (Thu 31)", datetime.datetime(2026, 12, 31, 10, 9, 36, tzinfo=KST)),
    ]
    make_angbu10_montage(date_checks, TEST_DIR / "angbu10_dates.png", cols=2)
    verify_angbu10_scenes()

    if "--angbu-only" not in sys.argv[1:]:
        hanji_img = render_hanji_composite(dt)
        hanji_path = TEST_DIR / "preview_hanji_100936.png"
        hanji_img.save(hanji_path, optimize=True)

        orloj_img = render_orloj_composite(dt)
        orloj_path = TEST_DIR / "preview_orloj_100936.png"
        orloj_img.save(orloj_path, optimize=True)

        make_side_by_side(MOCK_DIR / "dial_v11_1009.png", hanji_img, TEST_DIR / "compare_hanji.png",
                          "Mock Reference (dial_v11_1009.png)", "Stage 1 Composite (bg_hanji + BMFont + hands)")
        make_side_by_side(MOCK_DIR / "dial_v63.png", orloj_img, TEST_DIR / "compare_orloj.png",
                          "Mock Reference (dial_v63.png)", "Stage 1 Composite (bg_orloj + BMFont + moon + hands)")
        make_font_specimens(TEST_DIR / "font_specimens.png")
        make_moon_specimens(TEST_DIR / "moon_specimens.png")
        verify_astro_math()


if __name__ == "__main__":
    main()
