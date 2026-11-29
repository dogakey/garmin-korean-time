#!/usr/bin/env python3
"""가민 454×454 원형 AMOLED 시계판 정적 에셋 굽기 스크립트.
- 정적 배경 PNG 3장 (454x454, RGB565 플로이드-스타인버그 디더링)
- 앙부일구 v10 구면 투영 알파 PNG 비트맵 27장 (요일 7 + 날짜 십의 자리 4 + 일의 자리 10 + 낙관 6)
- 판본체 BMFont 3종 (창호 요일 21px/숫자 24px/낙관 20px)
- 천문 판 창 BMFont 2종 (Noto Serif CJK KR 27px, DejaVu Serif 29px)
- 천문 판 달 위상 30장 (36x36, 반지름 17px, 배경 #060d26)
- 런처 아이콘 (70x70)
"""
import datetime
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
MOCK_DIR = ROOT / "mock"
DRAWABLES_DIR = ROOT / "app" / "resources" / "drawables"
FONTS_DIR = ROOT / "app" / "resources" / "fonts"
TEST_DIR = ROOT / "test"
SPRITES_META_PATH = ROOT / "tools" / "angbu_sprites.json"

sys.path.insert(0, str(MOCK_DIR))
import amoled_tune
import compose_angbu_warp as caw
import gen_angbu_v8 as g8
import gen_hanji
import gen_orloj63
import gen_orloj63b
import glyphs

CHROME = os.environ.get("CHROME") or next(
    (c for c in ("google-chrome", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
     if c == "google-chrome" or os.path.exists(c)), "google-chrome")
if sys.platform == "darwin" and CHROME == "google-chrome" and os.path.exists("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"):
    CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
# 이 시계 화면은 초록·파랑을 약하게 낸다(흰색이 분홍빛). 구운 그림의 빨강·파랑을 줄여 맞춘다(amoled_tune.GAIN).

# 앙부일구 낙관·날짜 자리와 크기(시안 compose_angbu_warp.py와 같음)
ANGBU_BX, ANGBU_BY = 0.195, 0.72
ANGBU_PW, ANGBU_PH = 30, 66
ANGBU_SEAL_CS = 19.5


def tune(img: Image.Image) -> Image.Image:
    """화면 보정. 알파는 그대로 둔다."""
    mode = img.mode
    arr = np.asarray(img.convert("RGBA"))
    out = Image.fromarray(amoled_tune.gain_rgb(arr), "RGBA")
    return out if mode == "RGBA" else out.convert(mode)


def render_svg_chrome(svg_text: str, width: int, height: int, rgba: bool = False) -> Image.Image:
    """headless Chrome으로 SVG를 지정 크기의 PNG로 렌더링해 PIL Image로 반환한다."""
    with tempfile.TemporaryDirectory() as td:
        svg_path = Path(td) / "in.svg"
        png_path = Path(td) / "out.png"
        svg_path.write_text(svg_text, encoding="utf-8")
        cmd = [
            CHROME,
            "--headless=new",
            "--no-sandbox",
            "--disable-gpu",
            "--hide-scrollbars",
        ]
        if rgba:
            cmd.append("--default-background-color=00000000")
        cmd.extend([
            f"--screenshot={png_path}",
            f"--window-size={width},{height}",
            f"file://{svg_path}",
        ])
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not png_path.exists():
            raise RuntimeError(f"Chrome render failed: {res.stderr}")
        img = Image.open(png_path).convert("RGBA" if rgba else "RGB")
        if img.size != (width, height):
            img = img.crop((0, 0, width, height))
        return img


def dither_rgb565(img: Image.Image) -> Image.Image:
    """16비트 AMOLED(RGB565) 색 깊이에 맞춰 플로이드-스타인버그 디더링을 적용한다."""
    w, h = img.size
    px = img.convert("RGB").load()
    buf = [[[float(px[x, y][c]) for c in range(3)] for x in range(w)] for y in range(h)]
    levels = (31.0, 63.0, 31.0)
    out = Image.new("RGB", (w, h))
    opx = out.load()
    for y in range(h):
        row = buf[y]
        nrow = buf[y + 1] if y + 1 < h else None
        for x in range(w):
            old = row[x]
            new_rgb = [0, 0, 0]
            for c in range(3):
                v = max(0.0, min(255.0, old[c]))
                q = round(v * levels[c] / 255.0) * (255.0 / levels[c])
                qi = int(round(q))
                new_rgb[c] = qi
                err = v - q
                if x + 1 < w:
                    row[x + 1][c] += err * (7.0 / 16.0)
                if nrow is not None:
                    if x > 0:
                        nrow[x - 1][c] += err * (3.0 / 16.0)
                    nrow[x][c] += err * (5.0 / 16.0)
                    if x + 1 < w:
                        nrow[x + 1][c] += err * (1.0 / 16.0)
            opx[x, y] = (new_rgb[0], new_rgb[1], new_rgb[2])
    return out


def render_flat_rgba(inner: str, w: float, h: float, defs: str = "") -> Image.Image:
    """compose_angbu_warp.flat과 동일한 평면 조각(SS배)을 투명 배경 RGBA로 렌더."""
    ss = caw.SS
    W, H = int(w * ss), int(h * ss)
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-w/2} {-h/2} {w} {h}" '
        f'width="{W}" height="{H}">{defs}{inner}</svg>'
    )
    return render_svg_chrome(svg, W, H, rgba=True)


def warp_sprite_1x(flat_img: Image.Image, x0: float, y0: float, w: float, h: float) -> tuple[Image.Image, int, int]:
    """평면 조각을 구면에 픽셀 투영(908 스케일)한 뒤 454 스케일로 축소해 알파 크롭과 (x, y)를 반환한다."""
    out_scale = caw.OUT
    ss = caw.SS
    P0, e1, e2 = caw.frame(x0, y0)
    rad = max(w, h) * 0.8 + 6
    X0 = max(0, (int((x0 - rad) * out_scale) // 2) * 2)
    X1 = min(908, ((int((x0 + rad) * out_scale) + 1) // 2) * 2)
    Y0 = max(0, (int((y0 - rad) * out_scale) // 2) * 2)
    Y1 = min(908, ((int((y0 + rad) * out_scale) + 1) // 2) * 2)
    xs, ys = np.meshgrid(np.arange(X0, X1) + 0.5, np.arange(Y0, Y1) + 0.5)
    P = caw.surface_point(xs / out_scale, ys / out_scale)
    d = P - P0
    u = d @ e1
    v = d @ e2
    src = np.asarray(flat_img).astype(np.float32)
    H, W = src.shape[:2]
    sx = (u + w / 2.0) * ss
    sy = (v + h / 2.0) * ss
    ok = (sx >= 0) & (sx < W - 1) & (sy >= 0) & (sy < H - 1)
    sxi = np.clip(sx, 0, W - 1.001)
    syi = np.clip(sy, 0, H - 1.001)
    x_0 = sxi.astype(int)
    y_0 = syi.astype(int)
    fx = (sxi - x_0)[..., None]
    fy = (syi - y_0)[..., None]
    samp = (
        src[y_0, x_0] * (1.0 - fx) * (1.0 - fy)
        + src[y_0, x_0 + 1] * fx * (1.0 - fy)
        + src[y_0 + 1, x_0] * (1.0 - fx) * fy
        + src[y_0 + 1, x_0 + 1] * fx * fy
    )
    samp[~ok] = 0.0
    patch_2x = Image.fromarray(np.clip(np.round(samp), 0, 255).astype(np.uint8), "RGBA")
    patch_1x = patch_2x.resize(((X1 - X0) // 2, (Y1 - Y0) // 2), Image.Resampling.LANCZOS)
    bbox = patch_1x.getchannel("A").getbbox()
    if bbox is None:
        raise RuntimeError(f"Empty warped sprite at ({x0}, {y0})")
    bx0, by0, bx1, by1 = bbox
    cropped = patch_1x.crop((bx0, by0, bx1, by1))
    ox = X0 // 2 + bx0
    oy = Y0 // 2 + by0
    return cropped, ox, oy


def bake_angbu_v10_bg(dt: datetime.datetime):
    """앙부일구 배경(layer=bg + 구면 투영 패 테두리 + 절기 이름)을 454x454 디더링 PNG로 굽는다."""
    base = render_svg_chrome(g8.build(dt, "bg"), 908, 908, rgba=True)
    bx, by = ANGBU_BX * g8.R, ANGBU_BY * g8.RY
    pw, ph = ANGBU_PW, ANGBU_PH
    plaque_frame = (
        f'<rect x="{-pw/2-1.5}" y="{-ph/2-1.5}" width="{pw+3}" height="{ph+3}" rx="2" fill="#000" opacity=".45"/>'
        f'<rect x="{-pw/2}" y="{-ph/2}" width="{pw}" height="{ph}" rx="1.5" fill="#15130e" stroke="{g8.BRASS}" stroke-width="1.2"/>'
        f'<line x1="{-pw/2+5}" y1="{-ph/2+29}" x2="{pw/2-5}" y2="{-ph/2+29}" stroke="{g8.BRASS}" stroke-width=".7" opacity=".65"/>'
    )
    base = caw.warp_onto(base, render_flat_rgba(plaque_frame, pw + 6, ph + 6), g8.C + bx, g8.C + by, pw + 6, ph + 6)
    for word2, dd in (("동지", -g8.EPS), ("하지", g8.EPS)):
        x, y = g8.shadow(g8.LABEL_HR[word2], dd)
        half = g8.LABEL_SZ / 2
        ly = (y - g8.LABEL_GAP - half) if dd < 0 else (y + g8.LABEL_GAP + half)
        lw, lh = g8.LABEL_SZ * 2.3, g8.LABEL_SZ * 1.35
        lab = "".join(glyphs.render(ch, -g8.LABEL_SZ * 1.07 + j * g8.LABEL_SZ * 1.12, -half, g8.LABEL_SZ, "#D8BC84")
                      for j, ch in enumerate(word2))
        base = caw.warp_onto(base, render_flat_rgba(lab, lw, lh), x, ly, lw, lh)
    img_1x = tune(base.convert("RGB").resize((454, 454), Image.Resampling.LANCZOS))
    dithered = dither_rgb565(img_1x)
    out_path = DRAWABLES_DIR / "bg_angbu.png"
    dithered.save(out_path, optimize=True)
    print(f"bg baked: {out_path} ({out_path.stat().st_size} bytes)")


def bake_angbu_v10_sprites():
    """앙부일구 v10 구면 투영 알파 PNG 비트맵(요일 7, 십의 자리 4, 일의 자리 10, 낙관 6)을 굽는다."""
    bx, by = ANGBU_BX * g8.R, ANGBU_BY * g8.RY
    pcx, pcy = g8.C + bx, g8.C + by
    nx, ny = g8.C - bx, g8.C + by
    pw, ph = ANGBU_PW, ANGBU_PH
    meta = {"wd": [], "d10": [], "d01": [], "seal": []}
    total_bytes = 0

    # 요일 7장 (Gregorian.Info.day_of_week - 1 순서: 0=일, 1=월, ..., 6=토)
    wd_specs = [
        ("sun", "일"), ("mon", "월"), ("tue", "화"), ("wed", "수"),
        ("thu", "목"), ("fri", "금"), ("sat", "토"),
    ]
    for code, ch in wd_specs:
        inner = glyphs.render(ch, -10, -ph / 2 + 4.5, 20, "#E6E2D2")
        flat_img = render_flat_rgba(inner, pw + 6, ph + 6)
        spr, ox, oy = warp_sprite_1x(flat_img, pcx, pcy, pw + 6, ph + 6)
        fname = f"angbu_wd_{code}.png"
        out_path = DRAWABLES_DIR / fname
        tune(spr).save(out_path, optimize=True)
        total_bytes += out_path.stat().st_size
        meta["wd"].append({"code": code, "char": ch, "file": fname, "x": ox, "y": oy, "w": spr.width, "h": spr.height})

    # 날짜 십의 자리(0~3)와 일의 자리(0~9): render_digits 두 자리 배치와 동일 중심 좌표
    half_step = (60.0 * 0.24 + 1.5) / 2.0
    for d in range(4):
        inner = glyphs.render_digits(str(d), -half_step, -ph / 2 + 34, 24, "#E6E2D2", gap=1.5)
        flat_img = render_flat_rgba(inner, pw + 6, ph + 6)
        spr, ox, oy = warp_sprite_1x(flat_img, pcx, pcy, pw + 6, ph + 6)
        fname = f"angbu_d10_{d}.png"
        out_path = DRAWABLES_DIR / fname
        tune(spr).save(out_path, optimize=True)
        total_bytes += out_path.stat().st_size
        meta["d10"].append({"digit": d, "file": fname, "x": ox, "y": oy, "w": spr.width, "h": spr.height})

    for d in range(10):
        inner = glyphs.render_digits(str(d), half_step, -ph / 2 + 34, 24, "#E6E2D2", gap=1.5)
        flat_img = render_flat_rgba(inner, pw + 6, ph + 6)
        spr, ox, oy = warp_sprite_1x(flat_img, pcx, pcy, pw + 6, ph + 6)
        fname = f"angbu_d01_{d}.png"
        out_path = DRAWABLES_DIR / fname
        tune(spr).save(out_path, optimize=True)
        total_bytes += out_path.stat().st_size
        meta["d01"].append({"digit": d, "file": fname, "x": ox, "y": oy, "w": spr.width, "h": spr.height})

    # 낙관 6장 (0=새벽녘, 1=아침, 2=한낮, 3=해거름, 4=저녁, 5=한밤)
    seal_words = ["새벽녘", "아침", "한낮", "해거름", "저녁", "한밤"]
    stamp_defs = (
        '<defs><filter id="stamp" x="-10%" y="-10%" width="120%" height="120%">'
        '<feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="3" result="n"/>'
        '<feDisplacementMap in="SourceGraphic" in2="n" scale="1.6"/></filter></defs>'
    )
    cs, gap, pad = ANGBU_SEAL_CS, 2, 4.5
    for idx, word in enumerate(seal_words):
        sh = pad * 2 + cs * len(word) + gap * (len(word) - 1)
        sw = cs + pad * 2
        seal = (
            f'<rect x="{-sw/2}" y="{-sh/2}" width="{sw}" height="{sh}" rx="3" fill="{g8.ORANGE}"/>'
            f'<rect x="{-sw/2+2.4}" y="{-sh/2+2.4}" width="{sw-4.8}" height="{sh-4.8}" rx="1.5" fill="none" stroke="#FBF3EA" stroke-width=".9"/>'
        )
        for j, ch in enumerate(word):
            seal += glyphs.render(ch, -cs / 2, -sh / 2 + pad + j * (cs + gap), cs, "#FBF3EA")
        inner = f'<g transform="rotate(-2)" filter="url(#stamp)" opacity=".82">{seal}</g>'
        flat_img = render_flat_rgba(inner, sw + 8, sh + 8, stamp_defs)
        spr, ox, oy = warp_sprite_1x(flat_img, nx, ny, sw + 8, sh + 8)
        fname = f"angbu_seal_{idx}.png"
        out_path = DRAWABLES_DIR / fname
        tune(spr).save(out_path, optimize=True)
        total_bytes += out_path.stat().st_size
        meta["seal"].append({"index": idx, "word": word, "file": fname, "x": ox, "y": oy, "w": spr.width, "h": spr.height})

    SPRITES_META_PATH.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    count = len(meta["wd"]) + len(meta["d10"]) + len(meta["d01"]) + len(meta["seal"])
    print(f"angbu v10 sprites baked: {count} files ({total_bytes} bytes), meta={SPRITES_META_PATH}")


def bake_backgrounds(only_angbu: bool = False):
    """정적 배경을 454x454 디더링 PNG로 굽는다."""
    dt = datetime.datetime(2026, 11, 28, 10, 9, 36)
    bake_angbu_v10_bg(dt)
    if not only_angbu:
        targets = [
            ("bg_hanji.png", gen_hanji.build(dt, bg_only=True)),
            ("bg_orloj.png", gen_orloj63b.build(dt, bg_only=True)),
        ]
        for name, svg_text in targets:
            img_2x = render_svg_chrome(svg_text, 908, 908)
            img_1x = tune(img_2x.resize((454, 454), Image.Resampling.LANCZOS))
            dithered = dither_rgb565(img_1x)
            out_path = DRAWABLES_DIR / name
            dithered.save(out_path, optimize=True)
            print(f"bg baked: {out_path} ({out_path.stat().st_size} bytes)")


def bake_launcher_icon():
    """70x70 런처 아이콘 생성."""
    bg = Image.open(DRAWABLES_DIR / "bg_hanji.png").resize((70, 70), Image.Resampling.LANCZOS)
    out_path = DRAWABLES_DIR / "launcher_icon.png"
    bg.save(out_path, optimize=True)
    print(f"icon baked: {out_path} ({out_path.stat().st_size} bytes)")


def write_bmfont(name: str, face: str, size: int, line_height: int, base: int,
                 glyph_imgs: list[tuple[str, Image.Image, int, int, int]]):
    """글자별 그레이스케일(흰 글자/검정 바탕) 이미지를 모아 BMFont .fnt + .png를 저장한다.
    glyph_imgs 항목: (char, L-mode Image, xoffset, yoffset, xadvance)
    """
    pad = 2
    cols = min(8, len(glyph_imgs))
    max_w = max(im.width for _, im, _, _, _ in glyph_imgs)
    max_h = max(im.height for _, im, _, _, _ in glyph_imgs)
    cell_w = max_w + pad * 2
    cell_h = max_h + pad * 2
    rows = math.ceil(len(glyph_imgs) / cols)
    atlas_w = cell_w * cols
    atlas_h = cell_h * rows
    atlas = Image.new("L", (atlas_w, atlas_h), 0)

    png_name = f"{name}.png"
    fnt_name = f"{name}.fnt"
    lines = [
        f'info face="{face}" size={size} bold=0 italic=0 charset="" unicode=1 stretchH=100 smooth=1 aa=1 padding=0,0,0,0 spacing=1,1 outline=0',
        f'common lineHeight={line_height} base={base} scaleW={atlas_w} scaleH={atlas_h} pages=1 packed=0 alphaChnl=0 redChnl=4 greenChnl=4 blueChnl=4',
        f'page id=0 file="{png_name}"',
        f'chars count={len(glyph_imgs)}',
    ]

    for idx, (ch, im, xoff, yoff, xadv) in enumerate(glyph_imgs):
        r, c = divmod(idx, cols)
        ax = c * cell_w + pad
        ay = r * cell_h + pad
        atlas.paste(im, (ax, ay))
        lines.append(
            f'char id={ord(ch)} x={ax} y={ay} width={im.width} height={im.height} '
            f'xoffset={xoff} yoffset={yoff} xadvance={xadv} page=0 chnl=15'
        )

    atlas_path = FONTS_DIR / png_name
    fnt_path = FONTS_DIR / fnt_name
    atlas.save(atlas_path, optimize=True)
    fnt_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"font baked: {fnt_path} + {atlas_path} ({len(glyph_imgs)} chars, {atlas_w}x{atlas_h})")


def bake_glyphs_hangul_font(name: str, chars: str, size: int):
    """glyphs.py의 한글 판본체 좌표를 그대로 2배 렌더링해 BMFont로 굽는다."""
    margin = 2
    box = size + margin * 2
    scale = 2
    svg_w = box * len(chars)
    svg_h = box
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {svg_w} {svg_h}" width="{svg_w*scale}" height="{svg_h*scale}">',
        f'<rect width="{svg_w}" height="{svg_h}" fill="#000"/>',
    ]
    for i, ch in enumerate(chars):
        parts.append(glyphs.render(ch, i * box + margin, margin, size, "#FFFFFF"))
    parts.append("</svg>")
    sheet_2x = render_svg_chrome("\n".join(parts), svg_w * scale, svg_h * scale)
    sheet_1x = tune(sheet_2x.resize((svg_w, svg_h), Image.Resampling.LANCZOS)).convert("L")

    glyph_imgs = []
    for i, ch in enumerate(chars):
        crop = sheet_1x.crop((i * box, 0, (i + 1) * box, box))
        # xoffset=-margin, yoffset=-margin so drawing at (x, y) aligns (0,0) with glyphs.render(ch, x, y, size)
        glyph_imgs.append((ch, crop, -margin, -margin, size))
    write_bmfont(name, name, size, size, size, glyph_imgs)


def bake_glyphs_digit_font(name: str, height: int):
    """glyphs.py의 판본체 숫자(0~9)를 2배 렌더링해 BMFont로 굽는다."""
    chars = "0123456789"
    k = height / 100.0
    adv = int(round(60 * k))
    margin = 3
    cell_w = adv + margin * 2
    cell_h = height + margin * 2
    scale = 2
    svg_w = cell_w * len(chars)
    svg_h = cell_h
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {svg_w} {svg_h}" width="{svg_w*scale}" height="{svg_h*scale}">',
        f'<rect width="{svg_w}" height="{svg_h}" fill="#000"/>',
    ]
    for i, ch in enumerate(chars):
        cx = i * cell_w + cell_w / 2.0
        parts.append(glyphs.render_digits(ch, cx, margin, height, "#FFFFFF"))
    parts.append("</svg>")
    sheet_2x = render_svg_chrome("\n".join(parts), svg_w * scale, svg_h * scale)
    sheet_1x = sheet_2x.resize((svg_w, svg_h), Image.Resampling.LANCZOS).convert("L")

    glyph_imgs = []
    for i, ch in enumerate(chars):
        crop = sheet_1x.crop((i * cell_w, 0, (i + 1) * cell_w, cell_h))
        glyph_imgs.append((ch, crop, -margin, -margin, adv))
    write_bmfont(name, name, height, height, height, glyph_imgs)


def bake_svg_text_font(name: str, chars: str, font_family: str, font_size: int,
                       cell_w: int, cell_h: int, baseline_y: float):
    """천문 판 창 글자(Noto Serif CJK KR / DejaVu Serif)를 시안과 동일한 SVG 렌더링으로 BMFont 굽기."""
    scale = 2
    svg_w = cell_w * len(chars)
    svg_h = cell_h
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {svg_w} {svg_h}" width="{svg_w*scale}" height="{svg_h*scale}">',
        f'<rect width="{svg_w}" height="{svg_h}" fill="#000"/>',
    ]
    for i, ch in enumerate(chars):
        cx = i * cell_w + cell_w / 2.0
        parts.append(
            f'<text x="{cx:.2f}" y="{baseline_y:.2f}" font-family="{font_family}" '
            f'font-size="{font_size}" font-weight="bold" fill="#FFFFFF" text-anchor="middle">{ch}</text>'
        )
    parts.append("</svg>")
    sheet_2x = render_svg_chrome("\n".join(parts), svg_w * scale, svg_h * scale)
    sheet_1x = sheet_2x.resize((svg_w, svg_h), Image.Resampling.LANCZOS).convert("L")

    glyph_imgs = []
    for i, ch in enumerate(chars):
        crop = sheet_1x.crop((i * cell_w, 0, (i + 1) * cell_w, cell_h))
        bbox = crop.getbbox()
        if bbox:
            x0, y0, x1, y1 = bbox
            trimmed = crop.crop((x0, 0, x1, cell_h))
            # 숫자 2자리 배치 간격이 자연스럽도록 좌우 1px 여백 포함
            gw = trimmed.width
            xadv = gw + 2
            glyph_imgs.append((ch, trimmed, 1, 0, xadv))
        else:
            glyph_imgs.append((ch, crop, 0, 0, cell_w))
    write_bmfont(name, name, font_size, cell_h, int(round(baseline_y)), glyph_imgs)


def bake_fonts(only_angbu: bool = False):
    if only_angbu:
        return
    bake_glyphs_hangul_font("hanji_wd_21", "월화수목금토일", 21)
    bake_glyphs_digit_font("hanji_dig_24", 24)
    bake_glyphs_hangul_font("hanji_seal_20", "새벽녘아침한낮해거름저녁밤", 20)
    # 천문 판 창: gen_orloj63.py 기준 Noto Serif CJK KR 27px, DejaVu Serif 29px
    bake_svg_text_font("orloj_wd_27", "월화수목금토일", "Noto Serif CJK KR, serif", 27, 34, 36, 28.0)
    bake_svg_text_font("orloj_dig_29", "0123456789", "DejaVu Serif, serif", 29, 26, 36, 29.0)


def bake_moons():
    """천문 판 달 위상 30장(00~29)을 36x36 PNG(반지름 17px, 배경 #060d26)로 굽는다."""
    box = 36
    scale = 2
    cols = 10
    rows = 3
    svg_w = box * cols
    svg_h = box * rows
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {svg_w} {svg_h}" width="{svg_w*scale}" height="{svg_h*scale}">',
        f'<rect width="{svg_w}" height="{svg_h}" fill="#060d26"/>',
    ]
    for i in range(30):
        r, c = divmod(i, cols)
        cx = c * box + box / 2.0
        cy = r * box + box / 2.0
        p = i / 30.0
        parts.append(gen_orloj63.moon(cx, cy, 17, p))
    parts.append("</svg>")
    sheet_2x = render_svg_chrome("\n".join(parts), svg_w * scale, svg_h * scale)
    sheet_1x = sheet_2x.resize((svg_w, svg_h), Image.Resampling.LANCZOS)

    total_bytes = 0
    for i in range(30):
        r, c = divmod(i, cols)
        crop = sheet_1x.crop((c * box, r * box, (c + 1) * box, (r + 1) * box))
        out_path = DRAWABLES_DIR / f"moon_{i:02d}.png"
        crop.save(out_path, optimize=True)
        total_bytes += out_path.stat().st_size
    print(f"moons baked: 30 files in {DRAWABLES_DIR} (total {total_bytes} bytes)")


def main():
    only_angbu = "--angbu-only" in sys.argv[1:]
    DRAWABLES_DIR.mkdir(parents=True, exist_ok=True)
    FONTS_DIR.mkdir(parents=True, exist_ok=True)
    bake_backgrounds(only_angbu=only_angbu)
    bake_angbu_v10_sprites()
    if not only_angbu:
        bake_launcher_icon()
        bake_fonts(only_angbu=False)
        bake_moons()


if __name__ == "__main__":
    main()
