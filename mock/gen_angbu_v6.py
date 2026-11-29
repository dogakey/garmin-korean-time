#!/usr/bin/env python3
"""연작 세 번째 판 '앙부일구' — 위에서 내려다본 오목한 청동 해시계.
- 영침: 6시 가장자리에서 그릇 안쪽 극(POLE)까지. 격자는 극 위쪽으로 펼친다.
- 은입사 절기선 13줄(동지~하지, 극 중심 원호)과 시각선(5~19시, 극에서 퍼짐). 아침 그림자는 왼쪽.
- 그림자 끝: 오늘 적위 원호 위 지금 시각 자리. 극에서 그 점까지 옅은 그림자 선. 낮에만 보인다.
- 아래쪽: 왼쪽 낙관(연작 공통 자리), 오른쪽 요일·날짜 패로 영침을 사이에 두고 마주 본다.
사용: gen_angbu.py <출력.svg> [YYYY MM DD 시 분 초] [--bg-only]"""
import math, sys, datetime
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import glyphs, hands_kr
import gen_hanji as hj
from gen_orloj63 import sun_longitude, KST

C = 227
ORANGE = "#F0501E"
SILVER_L, SILVER_D = "#E8E5DA", "#8E8A80"
NICKEL_L, NICKEL_D = "#F2EFE6", "#7A766B"
BRASS = "#9E824F"
WD = "월화수목금토일"
R = 150                     # 그릇 반지름
EPS = 23.44
POLE_Y = 0.35               # 극 세로 위치(R 배수, 아래쪽 +)
RHO_S, RHO_W = 0.36, 0.98   # 하지·동지 원호 반지름(R 배수). 동지 원호 꼭대기가 그릇 안에 들어오게
H0, H1 = 5, 19              # 시각선 범위
LABELS = "--labels" in sys.argv


def pol(a, r):
    t = math.radians(a)
    return C + r * math.sin(t), C - r * math.cos(t)


def grid_pt(hour, dec):
    """시각과 적위를 그릇 위 점으로. 극에서 위로 올린 선이 정오, 아침은 왼쪽."""
    k = (dec + EPS) / (2 * EPS)
    rho = (RHO_W + (RHO_S - RHO_W) * k) * R
    a = math.radians((hour - 12) * 15)
    return C + rho * math.sin(a), C + POLE_Y * R - rho * math.cos(a)


def declination(lam):
    return math.degrees(math.asin(math.sin(math.radians(EPS)) * math.sin(math.radians(lam))))


LAT, LON = 37.5665, 126.9780
SUN_STOPS = [(0, (0xD9, 0x85, 0x3A)), (10, (0xE3, 0xA5, 0x50)), (30, (0xEB, 0xC1, 0x70)), (50, (0xF0, 0xD8, 0x9A)), (76, (0xF6, 0xED, 0xCF))]


def sun_altitude(hr, dec):
    """hr: 한국 표준시(시). 경도 보정만 한 평균 태양시로 고도(도)를 구한다."""
    H = math.radians((hr + (LON - 135) / 15 - 12) * 15)
    p, d = math.radians(LAT), math.radians(dec)
    return math.degrees(math.asin(math.sin(p) * math.sin(d) + math.cos(p) * math.cos(d) * math.cos(H)))


def sun_color(alt):
    """해 높이가 낮을수록 호박색, 높을수록 백금색."""
    alt = max(0, min(76, alt))
    for (a0, c0), (a1, c1) in zip(SUN_STOPS, SUN_STOPS[1:]):
        if alt <= a1:
            t = (alt - a0) / (a1 - a0)
            return "#%02X%02X%02X" % tuple(round(x + (y - x) * t) for x, y in zip(c0, c1))
    return "#F6EDCF"


def sun_icon(x, y, r, fill, edge="#1a140c", rays=8):
    """해 표지: 원판 + 뾰족한 빛살. 빛살 끝 반지름 r*2.1."""
    pts = []
    for i in range(rays * 2):
        a = math.pi * i / rays
        rr = r * 2.1 if i % 2 == 0 else r * 1.15
        pts.append(f"{x + rr * math.sin(a):.1f},{y - rr * math.cos(a):.1f}")
    return (f'<polygon points="{" ".join(pts)}" fill="{fill}" stroke="{edge}" stroke-width=".7" stroke-linejoin="round"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}" stroke="{edge}" stroke-width=".9"/>')


def ptstr(pts):
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)


from sun_variants import sun_fine as sun_icon  # 해 표지 A안

DEFS = '''<defs>
<radialGradient id="bowl" cx="42%" cy="38%" r="70%"><stop offset="0" stop-color="#2E382C"/><stop offset=".6" stop-color="#1E261E"/><stop offset="1" stop-color="#111612"/></radialGradient>
<radialGradient id="lip" cx="60%" cy="64%" r="60%"><stop offset=".86" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".5"/></radialGradient>
<linearGradient id="bezel" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#5E492A"/><stop offset=".5" stop-color="#3A2C18"/><stop offset="1" stop-color="#4E3B21"/></linearGradient>
<filter id="patina" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".06" numOctaves="4" seed="7"/><feColorMatrix type="matrix" values="0 0 0 0 .35  0 0 0 0 .55  0 0 0 0 .45  0 0 0 -1.6 1.1"/><feComposite in2="SourceGraphic" operator="in"/></filter>
<filter id="grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".65" numOctaves="2" seed="4"/><feColorMatrix type="saturate" values="0"/><feComposite in2="SourceGraphic" operator="in"/></filter>
<filter id="shh" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="2" dy="2.6" stdDeviation="2" flood-color="#000" flood-opacity=".65"/></filter>
<filter id="sh" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="1" dy="1.4" stdDeviation=".8" flood-color="#000" flood-opacity=".55"/></filter>
<filter id="stamp" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="3" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="1.6"/></filter>
<clipPath id="bowlc"><circle cx="227" cy="227" r="150"/></clipPath>
</defs>'''


def build(dt, bg_only=False):
    h, m, s = dt.hour, dt.minute, dt.second
    HA, MA, SA = (h % 12) * 30 + m * .5, m * 6 + s * .1, s * 6
    wd, day = dt.weekday(), dt.day
    lam = sun_longitude(dt.replace(tzinfo=KST))
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 454 454" width="908" height="908">', DEFS,
         '<rect width="454" height="454" fill="#000"/>',
         f'<circle cx="{C}" cy="{C}" r="227" fill="#0b0a08"/>',
         f'<circle cx="{C}" cy="{C}" r="218" fill="url(#bezel)"/>',
         f'<circle cx="{C}" cy="{C}" r="212" fill="#241D14"/>',
         f'<circle cx="{C}" cy="{C}" r="218" fill="#fff" filter="url(#grain)" opacity=".06"/>',
         f'<circle cx="{C}" cy="{C}" r="212" fill="none" stroke="{BRASS}" stroke-width="1.2"/>']
    # 분 눈금(띠 바깥), 12방위 2톤 은입사 막대(12시는 둘)
    for i in range(60):
        f5 = i % 5 == 0
        x1, y1 = pol(i * 6, 199 if f5 else 202); x2, y2 = pol(i * 6, 207)
        o.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{SILVER_L}" stroke-width="{1.6 if f5 else .75}" opacity=".8"/>')

    def bar(a, dx=0, w=4.6):
        return (f'<g transform="translate({C} {C}) rotate({a}) translate({dx} 0)" filter="url(#sh)">'
                f'<rect x="{-w/2}" y="-193" width="{w/2}" height="17" fill="{SILVER_L}"/>'
                f'<rect x="0" y="-193" width="{w/2}" height="17" fill="{SILVER_D}"/>'
                f'<rect x="{-w/2}" y="-193" width="{w}" height="17" fill="none" stroke="#14100a" stroke-width=".7"/></g>')
    for k in range(1, 12):
        o.append(bar(k * 30))
    o.append(bar(0, -4.5)); o.append(bar(0, 4.5))
    # 그릇
    o.append(f'<circle cx="{C}" cy="{C}" r="{R+6}" fill="#2a2016" stroke="{BRASS}" stroke-width="1.2"/>')
    o.append(f'<circle cx="{C}" cy="{C}" r="{R}" fill="url(#bowl)"/>')
    o.append(f'<rect width="454" height="454" fill="#000" filter="url(#patina)" clip-path="url(#bowlc)" opacity=".14"/>')
    o.append(f'<circle cx="{C}" cy="{C}" r="{R}" fill="url(#lip)"/>')
    # 은입사 격자
    g = ['<g clip-path="url(#bowlc)" fill="none" stroke="#B8B4A4" stroke-linecap="round">']
    n = 56
    for i in range(13):                       # 동지(황경 270) → 하지(90)
        dec = declination(270 + 15 * i)
        major = i in (0, 6, 12)
        g.append(f'<polyline points="{ptstr(grid_pt(H0 + t * (H1 - H0) / n, dec) for t in range(n + 1))}" '
                 f'stroke-width="{.95 if major else .45}" opacity="{.55 if major else .28}"/>')
    for hr in range(H0, H1 + 1):
        major = hr % 3 == 0
        g.append(f'<polyline points="{ptstr(grid_pt(hr, -EPS + 2 * EPS * t / 30) for t in range(31))}" '
                 f'stroke-width="{.95 if major else .45}" opacity="{.55 if major else .28}"/>')
    g.append('</g>')
    o.append("".join(g))
    # 절기 이름(선택): 정오선 오른쪽, 하지·동지 원호 바로 안쪽
    if LABELS:
        for word, dec in (("하지", EPS), ("동지", -EPS)):
            x, y = grid_pt(12, dec)
            for j, ch in enumerate(word):
                o.append(glyphs.render(ch, x + 4 + j * 14.3, y + 4, 13, "#CFCAB6"))
    # 영침: 6시 가장자리에서 극까지
    py0 = C + POLE_Y * R
    o.append(f'<g filter="url(#sh)"><polygon points="{C-2},{C+R+4} {C+2},{C+R+4} {C+.5},{py0} {C-.5},{py0}" fill="#B9A06A" stroke="#2a1f10" stroke-width=".7"/>'
             f'<rect x="{C-5}" y="{C+R}" width="10" height="4" rx="1" fill="#8a6a3a" stroke="#2a1f10" stroke-width=".7"/></g>')
    # 낙관·요일날짜 자리: 춘분~추분(적위 0 이상)에는 해 궤적이 기본 자리를 지나므로 아래로 내린다
    dec = declination(lam)
    bx, by = (62, 96) if dec >= 0 else (-hj.SEAL[0], hj.SEAL[1])
    pcx, pcy = C + bx, C + by
    pw, ph = 30, 56
    px, py = pcx - pw / 2, pcy - ph / 2
    plaque = (f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="1.5" fill="#15130e" stroke="{BRASS}" stroke-width="1.2"/>'
              f'<line x1="{px+5}" y1="{py+25}" x2="{px+pw-5}" y2="{py+25}" stroke="{BRASS}" stroke-width=".7" opacity=".65"/>')
    if bg_only:
        o.append('</svg>')
        return "\n".join(o)
    # 그림자(낮에만): 원호·그림자 선·해를 먼저 그리고, 패와 낙관을 그 위에 덮는다
    hr = h + m / 60 + s / 3600
    if 6 <= hr <= 18:
        sx, sy = grid_pt(hr, dec)
        sc = sun_color(sun_altitude(hr, dec))
        o.append(f'<polyline points="{ptstr(grid_pt(H0 + t * (H1 - H0) / n, dec) for t in range(n + 1))}" fill="none" stroke="{sc}" stroke-width="1.4" opacity=".72" clip-path="url(#bowlc)"/>')
        o.append(f'<line x1="{C}" y1="{py0}" x2="{sx:.1f}" y2="{sy:.1f}" stroke="#0a0e09" stroke-width="1.6" opacity=".42"/>')
        o.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="12" fill="{sc}" opacity=".22"/>' + sun_icon(sx, sy, 4.4, sc))
    d = f"{day:02d}"
    o.append(plaque + glyphs.render(WD[wd], pcx - 9, py + 4, 18, "#E6E2D2")
             + glyphs.render_digits(d, pcx, py + 29, 21, "#E6E2D2", gap=1.5))
    # 낙관(패와 영침 기준 좌우 대칭)
    word = hj.time_word(dt)
    cs, gap, pad = 17, 2, 4.5
    sh = pad * 2 + cs * len(word) + gap * (len(word) - 1); sw = cs + pad * 2
    nx, ny = C - bx, C + by
    seal = (f'<rect x="{nx-sw/2}" y="{ny-sh/2}" width="{sw}" height="{sh}" rx="3" fill="{ORANGE}"/>'
            f'<rect x="{nx-sw/2+2.4}" y="{ny-sh/2+2.4}" width="{sw-4.8}" height="{sh-4.8}" rx="1.5" fill="none" stroke="#FBF3EA" stroke-width=".9"/>')
    for j, ch in enumerate(word):
        seal += glyphs.render(ch, nx - cs / 2, ny - sh / 2 + pad + j * (cs + gap), cs, "#FBF3EA")
    o.append(f'<g transform="rotate(-2 {nx} {ny})" filter="url(#stamp)" opacity=".88">{seal}</g>')
    # 바늘(백동 비녀) + 연작 공통 초침·중심캡
    o.append(hands_kr.hand2(HA, C, C, length=118, bud_w=8.6, shaft_w=4.1, shaft_ratio=.57, tail=12, bead_r=3.3,
                            light=NICKEL_L, dark=NICKEL_D, edge="#0c0a07", ridge="#FFFFFF", ridge_op=.4))
    o.append(hands_kr.hand2(MA, C, C, length=200, bud_w=5.6, shaft_w=2.9, shaft_ratio=.62, tail=14, bead_r=0,
                            light=NICKEL_L, dark=NICKEL_D, edge="#0c0a07", ridge="#FFFFFF", ridge_op=.4))
    o.append(f'<g transform="translate({C} {C}) rotate({SA})" filter="url(#sh)"><rect x="-.85" y="-205" width="1.7" height="229" fill="{ORANGE}"/>'
             f'<circle cx="0" cy="24" r="3.1" fill="{ORANGE}"/></g>')
    o.append(f'<circle cx="{C}" cy="{C}" r="6.3" fill="{NICKEL_L}" stroke="#3a352c" stroke-width=".9"/><circle cx="{C}" cy="{C}" r="2.2" fill="{ORANGE}"/>')
    o.append('</svg>')
    return "\n".join(o)


if __name__ == "__main__":
    bg_only = "--bg-only" in sys.argv[2:]
    a = [int(x) for x in sys.argv[2:] if not x.startswith("--")]
    dt = datetime.datetime(*(a if a else (2026, 11, 28, 10, 9, 36)))
    open(sys.argv[1], "w").write(build(dt, bg_only=bg_only))
    print("ok", sys.argv[1])
