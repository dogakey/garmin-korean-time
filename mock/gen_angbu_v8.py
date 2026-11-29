#!/usr/bin/env python3
"""앙부일구 v7 시안 — 남쪽 위에서 비스듬히 내려다본 오목한 솥.
시선을 극축에 수직(남쪽에서 90-위도 = 52.4도 내려다봄)으로 두면 절기선(적위 원)이
모두 수평 직선이 되고, 그림자는 오늘 절기선을 따라 아침 왼쪽에서 저녁 오른쪽으로 간다.
- 솥 테두리(수평 원)는 가로 타원, 솥 바깥 아랫면은 반지름 R 원의 아래쪽으로 보인다.
- 영침 끝(구 중심)이 바늘 축(C, C). 그림자 끝 = 해 방향 반대쪽 구면 점.
- 시각선은 표준시 기준(정오선에 12:00), 해 높이 색만 실제 태양시로 계산한다.
사용: gen_angbu_v7.py <출력.svg> [YYYY MM DD 시 분 초]"""
import math, sys, datetime
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import glyphs, hands_kr
import gen_hanji as hj
from gen_orloj63 import sun_longitude, KST
from sun_variants import sun_bold
from gen_angbu_v6 import declination, sun_altitude, sun_color, sun_icon, ptstr, EPS, LAT

C = 227
ORANGE = "#F0501E"
SILVER_L, SILVER_D = "#E8E5DA", "#8E8A80"
NICKEL_L, NICKEL_D = "#F2EFE6", "#7A766B"
BRASS = "#9E824F"
GOLD = "#C9A55A"
WD = "월화수목금토일"
R = 164                                  # 솥 안쪽 반지름(px)
PHI = math.radians(LAT)
ELEV = math.radians(float(next((a.split("=")[1] for a in sys.argv if a.startswith("--elev=")), "58")))
RY = R * math.sin(ELEV)                  # 테두리 타원 세로 반지름
UP = (0.0, math.sin(ELEV), math.cos(ELEV))       # 화면 위쪽 방향(북·위)
VIEW = (0.0, -math.cos(ELEV), math.sin(ELEV))    # 솥에서 눈 쪽(남·위)
LIP = 13                                 # 테두리 두께
SUN_R = 6.5                              # 해 원판 반지름(빛살 끝 2.5배). 실제 시계 크기에서 알아보이게
SUN_LW = 1.7                             # 빛살 굵기 배율
LABEL_SZ = 15                            # 절기 이름 글자 크기
LABEL_GAP = 6                            # 절기선에서 글자 가장자리까지. 해가 그 시각선을 지나는 동지·하지 무렵 몇 분만 빛무리가 닿는다
LABEL_HR = {"동지": 13.6, "하지": 14.5}     # 절기 이름을 놓을 시각선(날짜 패 오른쪽)
H0, H1 = 6, 18                           # 보이는 시각선(시각각 ±90도 안쪽만 먼 벽에 맺힌다)


def shadow3(hr, dec):
    """표준시 hr, 적위 dec → 그림자 끝 3D 점(동 x, 북 y, 위 z). 해 방향의 반대쪽 구면 점."""
    H = math.radians((hr - 12) * 15)
    d = math.radians(dec)
    p = (0.0, math.cos(PHI), math.sin(PHI))
    m = (0.0, -math.sin(PHI), math.cos(PHI))
    sv = [math.sin(d) * p[i] + math.cos(d) * (math.cos(H) * m[i] - math.sin(H) * (1.0, 0, 0)[i]) for i in range(3)]
    return [-R * c for c in sv]


def visible(hr, dec):
    """먼 벽(눈 반대쪽)에 맺히는 점만 보인다."""
    P = shadow3(hr, dec)
    return sum(P[i] * VIEW[i] for i in range(3)) < 0


def shadow(hr, dec):
    P = shadow3(hr, dec)
    return C + P[0], C - sum(P[i] * UP[i] for i in range(3))


def inside_rim(x, y, shrink=0.0):
    return ((x - C) / (R - shrink)) ** 2 + ((y - C) / (RY - shrink)) ** 2 <= 1


DEFS = f'''<defs>
<linearGradient id="bezel" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#5E492A"/><stop offset=".5" stop-color="#3A2C18"/><stop offset="1" stop-color="#4E3B21"/></linearGradient>
<radialGradient id="inner" cx="66%" cy="72%" r="72%"><stop offset="0" stop-color="#4A3C2B"/><stop offset=".58" stop-color="#261E15"/><stop offset="1" stop-color="#100C08"/></radialGradient>
<radialGradient id="litwall" cx="68%" cy="76%" r="52%"><stop offset="0" stop-color="#B08A58" stop-opacity=".68"/><stop offset=".55" stop-color="#7A603E" stop-opacity=".22"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>
<radialGradient id="shadewall" cx="30%" cy="12%" r="70%"><stop offset="0" stop-color="#000" stop-opacity=".7"/><stop offset=".6" stop-color="#000" stop-opacity=".25"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>
<radialGradient id="ao" cx="50%" cy="50%" r="50%"><stop offset=".78" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".65"/></radialGradient>
<linearGradient id="nearwall" x1="0" y1="0" x2="0" y2="1"><stop offset=".82" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".18"/></linearGradient>
<linearGradient id="outer" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6A5236"/><stop offset=".55" stop-color="#3E3020"/><stop offset="1" stop-color="#1A140D"/></linearGradient>
<linearGradient id="outerx" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#8C6B46" stop-opacity=".38"/><stop offset=".28" stop-color="#B88E5E" stop-opacity=".28"/><stop offset=".55" stop-color="#000" stop-opacity=".10"/><stop offset="1" stop-color="#000" stop-opacity=".78"/></linearGradient>
<linearGradient id="lip" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6E4A34"/><stop offset=".5" stop-color="#5A3A28"/><stop offset="1" stop-color="#7A5238"/></linearGradient>
<filter id="patina" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".05" numOctaves="4" seed="7"/><feColorMatrix type="matrix" values="0 0 0 0 .45  0 0 0 0 .40  0 0 0 0 .30  0 0 0 -1.6 1.1"/><feComposite in2="SourceGraphic" operator="in"/></filter>
<filter id="grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".65" numOctaves="2" seed="4"/><feColorMatrix type="saturate" values="0"/><feComposite in2="SourceGraphic" operator="in"/></filter>
<filter id="shh" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="2" dy="2.6" stdDeviation="2" flood-color="#000" flood-opacity=".65"/></filter>
<filter id="sh" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="1" dy="1.4" stdDeviation=".8" flood-color="#000" flood-opacity=".55"/></filter>
<filter id="blur6"><feGaussianBlur stdDeviation="6"/></filter>
<filter id="blur2"><feGaussianBlur stdDeviation="2.2"/></filter>
<filter id="blur1"><feGaussianBlur stdDeviation="1.2"/></filter>
<filter id="blur4"><feGaussianBlur stdDeviation="4"/></filter>
<filter id="stamp" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="3" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="1.6"/></filter>
<clipPath id="rimc"><ellipse cx="{C}" cy="{C}" rx="{R}" ry="{RY:.1f}"/></clipPath>
</defs>'''


def surf_matrix(x, y):
    """화면 점 (x, y)에 보이는 솥 안쪽 면의 접평면 → 화면 아핀 행렬 (a, b, c, d).
    면 위에 납작하게 붙인 것처럼 낙관·날짜 패를 기울이고 줄인다."""
    px = x - C
    u = C - y
    q2 = R * R - px * px
    w = -math.sqrt(max(q2 - u * u, 0.0))
    sE, cE = math.sin(ELEV), math.cos(ELEV)
    P = (px, u * sE - w * cE, u * cE + w * sE)
    n = [v / R for v in P]
    e1 = [1 - n[0] * n[0], -n[0] * n[1], -n[0] * n[2]]
    L1 = math.sqrt(sum(v * v for v in e1)); e1 = [v / L1 for v in e1]
    e2 = [n[1] * e1[2] - n[2] * e1[1], n[2] * e1[0] - n[0] * e1[2], n[0] * e1[1] - n[1] * e1[0]]
    scr = lambda v: (v[0], -(v[1] * sE + v[2] * cE))
    a, b = scr(e1); c, d = scr(e2)
    if d < 0:
        c, d = -c, -d
    return a, b, c, d


def build(dt, layer="all"):
    h, m, s = dt.hour, dt.minute, dt.second
    HA, MA, SA = (h % 12) * 30 + m * .5, m * 6 + s * .1, s * 6
    wd, day = dt.weekday(), dt.day
    lam = sun_longitude(dt.replace(tzinfo=KST))
    dec = declination(lam)
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 454 454" width="908" height="908">', DEFS,
         '<rect width="454" height="454" fill="#000"/>',
         f'<circle cx="{C}" cy="{C}" r="227" fill="#0b0a08"/>',
         f'<circle cx="{C}" cy="{C}" r="218" fill="url(#bezel)"/>',
         f'<circle cx="{C}" cy="{C}" r="212" fill="#1A150F"/>',
         f'<circle cx="{C}" cy="{C}" r="218" fill="#fff" filter="url(#grain)" opacity=".06"/>',
         f'<circle cx="{C}" cy="{C}" r="212" fill="none" stroke="{BRASS}" stroke-width="1.2"/>']
    for i in range(60):
        f5 = i % 5 == 0
        a = math.radians(i * 6)
        r1, r2 = (199 if f5 else 202), 207
        o.append(f'<line x1="{C + r1 * math.sin(a):.1f}" y1="{C - r1 * math.cos(a):.1f}" x2="{C + r2 * math.sin(a):.1f}" '
                 f'y2="{C - r2 * math.cos(a):.1f}" stroke="{SILVER_L}" stroke-width="{1.6 if f5 else .75}" opacity=".8"/>')
    def bar(a, dx=0, w=4.6):
        return (f'<g transform="translate({C} {C}) rotate({a}) translate({dx} 0)" filter="url(#sh)">'
                f'<rect x="{-w/2}" y="-193" width="{w/2}" height="17" fill="{SILVER_L}"/>'
                f'<rect x="0" y="-193" width="{w/2}" height="17" fill="{SILVER_D}"/>'
                f'<rect x="{-w/2}" y="-193" width="{w}" height="17" fill="none" stroke="#14100a" stroke-width=".7"/></g>')
    for k in range(1, 12):
        o.append(bar(k * 30))
    o.append(bar(0, -4.5)); o.append(bar(0, 4.5))
    # 솥 바깥 아랫면: 반지름 R+LIP 원의 아래 반쪽 + 테두리 타원 위 반쪽 윤곽
    Ro = R + LIP
    RYo = RY + LIP * math.sin(ELEV)
    o.append(f'<ellipse cx="{C}" cy="{C + Ro + 6}" rx="{Ro * .8:.0f}" ry="10" fill="#000" opacity=".6" filter="url(#blur6)"/>')
    o.append(f'<path d="M {C - Ro} {C} A {Ro} {Ro} 0 0 0 {C + Ro} {C} A {Ro} {RYo:.1f} 0 0 0 {C - Ro} {C} Z" fill="url(#outer)"/>')
    o.append(f'<path d="M {C - Ro} {C} A {Ro} {Ro} 0 0 0 {C + Ro} {C} A {Ro} {RYo:.1f} 0 0 0 {C - Ro} {C} Z" fill="url(#outerx)"/>')
    # 테두리 윗면(입술): 바깥 타원과 안쪽 타원 사이
    o.append(f'<ellipse cx="{C}" cy="{C}" rx="{Ro}" ry="{RYo:.1f}" fill="url(#lip)" stroke="#2a1a10" stroke-width=".8"/>')
    o.append(f'<ellipse cx="{C}" cy="{C}" rx="{Ro - .8}" ry="{RYo - .8:.1f}" fill="none" stroke="#C08A60" stroke-width=".7" opacity=".55"/>')
    o.append(f'<path d="M {C-R} {C} A {R} {RY:.1f} 0 0 1 {C+R} {C}" fill="none" stroke="#1a0f08" stroke-width="2" opacity=".8"/>'
             f'<path d="M {C+R} {C} A {R} {RY:.1f} 0 0 1 {C-R} {C}" fill="none" stroke="#D9A57A" stroke-width="1.6" opacity=".7"/>')
    # 솥 안: 먼 벽(위)은 밝고 가까운 벽(아래)은 테두리 그늘
    o.append(f'<ellipse cx="{C}" cy="{C}" rx="{R}" ry="{RY:.1f}" fill="url(#inner)"/>')
    o.append(f'<rect width="454" height="454" fill="#000" filter="url(#patina)" clip-path="url(#rimc)" opacity=".16"/>')
    o.append(f'<ellipse cx="{C}" cy="{C}" rx="{R}" ry="{RY:.1f}" fill="url(#nearwall)"/>')
    # 오목면 음영: 빛이 왼쪽 위에서 오면 안쪽은 왼쪽 위 벽이 그늘, 오른쪽 아래 벽이 밝다(볼록면과 반대)
    o.append(f'<ellipse cx="{C}" cy="{C}" rx="{R}" ry="{RY:.1f}" fill="url(#shadewall)"/>')
    o.append(f'<ellipse cx="{C}" cy="{C}" rx="{R}" ry="{RY:.1f}" fill="url(#litwall)"/>')
    o.append(f'<ellipse cx="{C}" cy="{C}" rx="{R}" ry="{RY:.1f}" fill="url(#ao)"/>')
    # 테두리가 드리운 초승달 그늘(빛: 왼쪽 위). 오목한 그릇에서만 생기는 날 선 그늘
    sdx, sdy = 34, 28
    o.append(f'<g clip-path="url(#rimc)"><path fill-rule="evenodd" d="M {C-R-60} {C-RY-60} H {C+R+60} V {C+RY+60} H {C-R-60} Z '
             f'M {C+sdx-R} {C+sdy} A {R} {RY:.1f} 0 1 0 {C+sdx+R} {C+sdy} A {R} {RY:.1f} 0 1 0 {C+sdx-R} {C+sdy} Z" fill="#050403" opacity=".62" filter="url(#blur4)"/></g>')
    # 빛 받는 쪽(오른쪽 아래) 안쪽 벽의 반사광
    o.append(f'<g clip-path="url(#rimc)"><path d="M {C+R*.15} {C+RY-2} A {R-6} {RY-6:.1f} 0 0 0 {C+R-4} {C+RY*.15:.1f}" fill="none" stroke="#C9A06A" stroke-width="10" opacity=".22" filter="url(#blur4)"/>'
             f'<path d="M {C+R*.35} {C+RY-3} A {R-3} {RY-3:.1f} 0 0 0 {C+R-2} {C+RY*.35:.1f}" fill="none" stroke="#E8C48A" stroke-width="2" opacity=".35" filter="url(#blur2)"/></g>')
    # 솥 바닥점(구의 맨 아래)
    bz = C + R * math.cos(ELEV)
    o.append(f'<ellipse cx="{C}" cy="{bz:.1f}" rx="7" ry="{7*math.sin(ELEV):.1f}" fill="#0a0806" stroke="#5a4630" stroke-width=".6" opacity=".35"/>')
    # 먼 쪽 입술 안쪽 벽: 테두리 두께가 보이는 얇은 띠
    o.append(f'<g clip-path="url(#rimc)"><path d="M {C-R} {C} A {R} {RY:.1f} 0 0 1 {C+R} {C}" fill="none" stroke="#6E4A34" stroke-width="9" opacity=".55"/>'
             f'<path d="M {C-R} {C} A {R} {RY:.1f} 0 0 1 {C+R} {C}" fill="none" stroke="#000" stroke-width="2" opacity=".5" transform="translate(0 4)"/></g>')
    # 위쪽 입술 밑 얇은 그늘(테두리 두께가 먼 벽에 드리움)
    o.append(f'<g clip-path="url(#rimc)"><ellipse cx="{C}" cy="{C + 7}" rx="{R + 4}" ry="{RY + 4:.1f}" fill="none" stroke="#000" stroke-width="10" opacity=".55" filter="url(#blur6)"/></g>')
    # 금입사 격자: 절기선 13줄(수평), 시각선(15분마다, 시는 굵게)
    g = [f'<g clip-path="url(#rimc)" fill="none" stroke="{GOLD}" stroke-linecap="round">']
    n = 48
    for i in range(13):
        d = declination(270 + 15 * i)
        major = i in (0, 6, 12)
        pts = [shadow(H0 + (H1 - H0) * t / n, d) for t in range(n + 1) if visible(H0 + (H1 - H0) * t / n, d)]
        g.append(f'<polyline points="{ptstr(pts)}" stroke-width="{.9 if major else .45}" opacity="{.7 if major else .4}"/>')
    for q in range((H1 - H0) * 4 + 1):
        hr = H0 + q / 4
        full = q % 4 == 0
        pts = [shadow(hr, -EPS + 2 * EPS * t / 24) for t in range(25) if visible(hr, -EPS + 2 * EPS * t / 24)]
        if len(pts) < 2:
            continue
        g.append(f'<polyline points="{ptstr(pts)}" stroke-width="{.9 if full else .35}" opacity="{.7 if full else .3}"/>')
    g.append('</g>')
    o.append("".join(g))
    # 격자도 같은 빛을 받는다: 그늘 쪽 금선은 어둡게
    o.append(f'<ellipse cx="{C}" cy="{C}" rx="{R}" ry="{RY:.1f}" fill="url(#shadewall)" opacity=".55"/>')
    o.append(f'<g clip-path="url(#rimc)"><path fill-rule="evenodd" d="M {C-R-60} {C-RY-60} H {C+R+60} V {C+RY+60} H {C-R-60} Z '
             f'M {C+34-R} {C+28} A {R} {RY:.1f} 0 1 0 {C+34+R} {C+28} A {R} {RY:.1f} 0 1 0 {C+34-R} {C+28} Z" fill="#050403" opacity=".38" filter="url(#blur4)"/></g>')
    boxes = layer == "all"
    # 절기 이름: 해가 지나지 않는 바깥쪽에 둔다(동지선 위, 하지선 아래). 해 표지 빛무리(12px)보다 멀리.
    for word, d in ((("동지", -EPS), ("하지", EPS)) if boxes else ()):
        x, y = shadow(15.0, d)
        y0 = y - 18 - 10.5 if d < 0 else y + 18
        lx, ly = x, y0 + 5
        a_, b_, c_, d_ = surf_matrix(lx, ly)
        lab = "".join(glyphs.render(ch, -11 + j * 11.5, -5, 10.5, "#CDB27A") for j, ch in enumerate(word))
        o.append(f'<g transform="matrix({a_:.4f} {b_:.4f} {c_:.4f} {d_:.4f} {lx:.1f} {ly:.1f})">{lab}</g>')
    # 영침이 솥 안쪽 벽에 드리운 그림자: 끝으로 갈수록 영침에서 벌어져 깊이를 보여 준다
    o.append(f'<path d="M {C+1} {C + RYo - 4:.1f} Q {C+4} {C + RY*.45:.1f} {C+10} {C+14}" fill="none" stroke="#000" stroke-width="3.2" opacity=".35" filter="url(#blur2)"/>')
    # 영침: 남쪽 테두리에서 솥 중심(바늘 축)까지, 극축을 따라 화면 위로
    o.append(f'<g filter="url(#sh)"><polygon points="{C-2.4},{C + RYo:.1f} {C+2.4},{C + RYo:.1f} {C+.6},{C} {C-.6},{C}" fill="#2A2620" stroke="#0e0c08" stroke-width=".7"/>'
             f'<rect x="{C-6}" y="{C + RYo - 3:.1f}" width="12" height="6" rx="1.5" fill="#3a3026" stroke="#0e0c08" stroke-width=".7"/></g>')
    # 낙관·요일날짜: 하지선 아래, 가까운 벽(비어 있는 바닥)
    by = 0.72 * RY
    bx = 0.195 * R
    pcx, pcy = C + bx, C + by
    pw, ph = 30, 66
    px, py = pcx - pw / 2, pcy - ph / 2
    # 그림자: 해가 떠 있고 먼 벽에 맺힐 때만
    hr = h + m / 60 + s / 3600
    alt = sun_altitude(hr, dec)
    if layer != "bg" and H0 <= hr <= H1 and alt > 0:
        sx, sy = shadow(hr, dec)
        if visible(hr, dec) and inside_rim(sx, sy, 0.5):
            sc = sun_color(alt)
            pts = [shadow(H0 + (H1 - H0) * t / n, dec) for t in range(n + 1) if visible(H0 + (H1 - H0) * t / n, dec)]
            o.append(f'<polyline points="{ptstr(pts)}" fill="none" stroke="{sc}" stroke-width="1.5" opacity=".75" clip-path="url(#rimc)"/>')
            o.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{SUN_R*2.7:.1f}" fill="{sc}" opacity=".2"/>' + sun_bold(sx, sy, SUN_R, sc, lw=1.0))
    a_, b_, c_, d_ = surf_matrix(pcx, pcy)
    if boxes: o.append(f'<g transform="matrix({a_:.4f} {b_:.4f} {c_:.4f} {d_:.4f} {pcx:.1f} {pcy:.1f})">'
             f'<rect x="{-pw/2-1.5}" y="{-ph/2-1.5}" width="{pw+3}" height="{ph+3}" rx="2" fill="#000" opacity=".45"/>'
             f'<rect x="{-pw/2}" y="{-ph/2}" width="{pw}" height="{ph}" rx="1.5" fill="#15130e" stroke="{BRASS}" stroke-width="1.2"/>'
             f'<line x1="{-pw/2+5}" y1="{-ph/2+29}" x2="{pw/2-5}" y2="{-ph/2+29}" stroke="{BRASS}" stroke-width=".7" opacity=".65"/>'
             + glyphs.render(WD[wd], -10, -ph / 2 + 4.5, 20, "#E6E2D2")
             + glyphs.render_digits(f"{day:02d}", 0, -ph / 2 + 34, 24, "#E6E2D2", gap=1.5) + '</g>')
    word = hj.time_word(dt)
    cs, gap, pad = 19.5, 2, 4.5
    sh = pad * 2 + cs * len(word) + gap * (len(word) - 1); sw = cs + pad * 2
    nx, ny = C - bx, C + by
    seal = (f'<rect x="{-sw/2}" y="{-sh/2}" width="{sw}" height="{sh}" rx="3" fill="{ORANGE}"/>'
            f'<rect x="{-sw/2+2.4}" y="{-sh/2+2.4}" width="{sw-4.8}" height="{sh-4.8}" rx="1.5" fill="none" stroke="#FBF3EA" stroke-width=".9"/>')
    for j, ch in enumerate(word):
        seal += glyphs.render(ch, -cs / 2, -sh / 2 + pad + j * (cs + gap), cs, "#FBF3EA")
    a_, b_, c_, d_ = surf_matrix(nx, ny)
    # 오목면에 찍힌 도장: 면을 따라 기울고, 그늘 쪽(왼쪽)이라 조금 어둡게
    if boxes: o.append(f'<g transform="matrix({a_:.4f} {b_:.4f} {c_:.4f} {d_:.4f} {nx:.1f} {ny:.1f}) rotate(-2)" filter="url(#stamp)" opacity=".8">{seal}</g>')
    if layer in ("base", "bg"):
        o.append('</svg>')
        return "\n".join(o)
    hands_start = len(o)
    o.append(hands_kr.hand2(HA, C, C, length=118, bud_w=8.6, shaft_w=4.1, shaft_ratio=.57, tail=12, bead_r=3.3,
                            light=NICKEL_L, dark=NICKEL_D, edge="#0c0a07", ridge="#FFFFFF", ridge_op=.4))
    o.append(hands_kr.hand2(MA, C, C, length=200, bud_w=5.6, shaft_w=2.9, shaft_ratio=.62, tail=14, bead_r=0,
                            light=NICKEL_L, dark=NICKEL_D, edge="#0c0a07", ridge="#FFFFFF", ridge_op=.4))
    o.append(f'<g transform="translate({C} {C}) rotate({SA})" filter="url(#sh)"><rect x="-.85" y="-205" width="1.7" height="229" fill="{ORANGE}"/>'
             f'<circle cx="0" cy="24" r="3.1" fill="{ORANGE}"/></g>')
    o.append(f'<circle cx="{C}" cy="{C}" r="6.3" fill="{NICKEL_L}" stroke="#3a352c" stroke-width=".9"/><circle cx="{C}" cy="{C}" r="2.2" fill="{ORANGE}"/>')
    o.append('</svg>')
    if layer == "hands":
        return "\n".join([o[0], DEFS] + o[hands_start:])
    return "\n".join(o)


if __name__ == "__main__":
    a = [int(x) for x in sys.argv[2:] if not x.startswith("--")]
    dt = datetime.datetime(*(a if a else (2026, 11, 28, 10, 9, 36)))
    open(sys.argv[1], "w").write(build(dt))
    print("ok", sys.argv[1])
