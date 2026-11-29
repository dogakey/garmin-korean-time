"""해 표지 후보 세 가지. 같은 함수 서명(x, y, r, fill, edge)."""
import math


def sun_fine(x, y, r, fill, edge="#1a140c", lw=1.0):
    """가는 빛살 16줄(긴 것·짧은 것 번갈아) + 작은 원판. 판화처럼 섬세하게. lw: 빛살 굵기 배율."""
    o = []
    for i in range(16):
        a = math.pi * i / 8
        r1, r2 = r * 1.35, r * (2.5 if i % 2 == 0 else 1.9)
        o.append(f'<line x1="{x + r1*math.sin(a):.2f}" y1="{y - r1*math.cos(a):.2f}" x2="{x + r2*math.sin(a):.2f}" y2="{y - r2*math.cos(a):.2f}" '
                 f'stroke="{fill}" stroke-width="{(.9 if i % 2 == 0 else .6) * lw:.2f}" stroke-linecap="round"/>')
    o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r*1.05:.2f}" fill="{fill}" stroke="{edge}" stroke-width=".8"/>')
    return "".join(o)


def sun_ring(x, y, r, fill, edge="#1a140c"):
    """천문 기호 ☉: 고리 + 가운데 원판."""
    return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r*1.75:.2f}" fill="{edge}" opacity=".55"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r*1.55:.2f}" fill="none" stroke="{fill}" stroke-width="1.5"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r*.75:.2f}" fill="{fill}"/>')


def sun_glow(x, y, r, fill, edge="#1a140c"):
    """원판 + 옅은 빛무리 두 겹, 빛살 없음. 보석처럼."""
    return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r*2.4:.2f}" fill="{fill}" opacity=".14"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r*1.7:.2f}" fill="{fill}" opacity=".26"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r*1.1:.2f}" fill="{fill}" stroke="{edge}" stroke-width=".9"/>'
            f'<circle cx="{x - r*.35:.1f}" cy="{y - r*.35:.1f}" r="{r*.32:.2f}" fill="#fff" opacity=".55"/>')


VARIANTS = {"fine": sun_fine, "ring": sun_ring, "glow": sun_glow}


def sun_bold(x, y, r, fill, edge="#1a140c", lw=1.0):
    """작은 화면용 해: 원판 + 가늘고 뾰족한 쐐기 빛살 16개(긴 8, 짧은 8). 쐐기 밑동이 넓어 실물 크기에서도 빛살이 보인다."""
    o = []
    for i in range(16):
        a = math.pi * i / 8
        long_ = i % 2 == 0
        r1, r2 = r * 1.25, r * (2.55 if long_ else 1.85)
        hw = (1.7 if long_ else 1.25) * lw            # 밑동 반폭(px)
        ca, sa = math.cos(a), math.sin(a)
        bx, by = x + r1 * sa, y - r1 * ca
        tx, ty = x + r2 * sa, y - r2 * ca
        px, py = ca * hw, sa * hw                      # 반지름에 수직
        o.append(f'<polygon points="{bx - px:.2f},{by - py:.2f} {tx:.2f},{ty:.2f} {bx + px:.2f},{by + py:.2f}" fill="{fill}" stroke="{edge}" stroke-width=".5" stroke-linejoin="round"/>')
    o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" fill="{fill}" stroke="{edge}" stroke-width=".9"/>')
    return "".join(o)


VARIANTS["bold"] = sun_bold
