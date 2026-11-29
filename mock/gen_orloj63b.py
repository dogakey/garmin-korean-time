#!/usr/bin/env python3
"""'천문 시계탑' 판 시안.
사용: gen_orloj63.py <출력.svg> [YYYY MM DD 시 분 초]  (입력 시각은 한국 시각, 계산은 UTC 순간)

반지름 구조(중심 227,227): 앤틱 금 링 211~219 / 24절기 띠 178~211(하지=12시, 칸=절기 기간) /
상아색 숫자 띠 136~178(바깥 가장자리 170~177에 분 눈금, 로마 숫자는 똑바로 세움) / 청색 하늘 <136.
구현 메모: 바늘 금속감은 그라데이션 없이 좌우 2톤 면으로 그린다(Connect IQ Dc에 그라데이션 칠이 없음)."""
import math, sys, datetime

C = 227
ORANGE = "#F0501E"
GOLD_L, GOLD_D, GOLD_LINE = "#F2DC97", "#B4893A", "#C9A55A"
NAVY = "#0a1233"
INK = "#101a45"
IVORY = "#F1E6B8"
SUN_R = 4.4          # 해 원판 반지름(빛살 끝은 2.55배, 남색 원창 안에 들어감)
SUN_RING_R = 171     # 해 원창 중심 반지름: 숫자 띠 바깥 눈금 위(절기 글자를 가리지 않음)
ROMAN = ["XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"]
WD = "월화수목금토일"
JEOLGI = ["춘분", "청명", "곡우", "입하", "소만", "망종", "하지", "소서", "대서", "입추", "처서", "백로",
          "추분", "한로", "상강", "입동", "소설", "대설", "동지", "소한", "대한", "입춘", "우수", "경칩"]
KST = datetime.timezone(datetime.timedelta(hours=9))


def pol(a, r):
    t = math.radians(a)
    return C + r * math.sin(t), C - r * math.cos(t)


def jd_utc(dt):
    return dt.timestamp() / 86400 + 2440587.5


def sun_longitude(dt):
    n = jd_utc(dt) - 2451545.0
    L = 280.460 + 0.9856474 * n
    g = math.radians(357.528 + 0.9856003 * n)
    return (L + 1.915 * math.sin(g) + 0.020 * math.sin(2 * g)) % 360


def moon_phase(dt):
    return ((jd_utc(dt) - 2451550.26) / 29.530588853) % 1.0


def lam_to_screen(lam):
    return (lam - 90) % 360   # 하지(90도)를 12시에


def star(x, y, r, op=1):
    k = r * .28
    pts = [(0, -r), (k, -k), (r, 0), (k, k), (0, r), (-k, k), (-r, 0), (-k, -k)]
    return f'<polygon points="{" ".join(f"{x+px:.1f},{y+py:.1f}" for px, py in pts)}" fill="{GOLD_L}" opacity="{op}"/>'


def moon(cx, cy, R, p):
    q = p if p < .5 else 1 - p
    rx = R * abs(math.cos(2 * math.pi * q))
    sweep = 0 if q < .25 else 1
    lit = f'M {cx} {cy-R} A {R} {R} 0 0 1 {cx} {cy+R} A {rx:.2f} {R} 0 0 {sweep} {cx} {cy-R} Z'
    flip = f' transform="translate({2*cx} 0) scale(-1 1)"' if p >= .5 else ''
    return (f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="#1b2a55"/><path d="{lit}" fill="{IVORY}"{flip}/>')


def two_tone(points):
    """좌우 대칭 다각형 반쪽 좌표(x>=0)를 받아 왼쪽은 밝은 금, 오른쪽은 어두운 금으로 칠한다."""
    right = " ".join(f"{x},{y}" for x, y in points)
    left = " ".join(f"{-x},{y}" for x, y in points)
    return (f'<polygon points="{left}" fill="{GOLD_L}" stroke="#1a1204" stroke-width="1.6" stroke-linejoin="round"/>'
            f'<polygon points="{right}" fill="{GOLD_D}" stroke="#1a1204" stroke-width="1.6" stroke-linejoin="round"/>')


def ring_two_tone(cy, r, w):
    return (f'<circle cx="0" cy="{cy}" r="{r}" fill="none" stroke="#1a1204" stroke-width="{w+3}"/>'
            f'<path d="M 0 {cy-r} A {r} {r} 0 0 0 0 {cy+r}" fill="none" stroke="{GOLD_L}" stroke-width="{w}"/>'
            f'<path d="M 0 {cy-r} A {r} {r} 0 0 1 0 {cy+r}" fill="none" stroke="{GOLD_D}" stroke-width="{w}"/>')


def build(dt_kst, bg_only=False):
    dt = dt_kst.replace(tzinfo=KST)
    h, m, s = dt_kst.hour, dt_kst.minute, dt_kst.second
    HA, MA, SA = (h % 12) * 30 + m * .5, m * 6 + s * .1, s * 6
    wd, date = dt_kst.weekday(), dt_kst.day
    lam, p = sun_longitude(dt), moon_phase(dt)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 454 454" width="908" height="908">',
         '''<defs>
<radialGradient id="sky" cx="50%" cy="45%" r="62%"><stop offset="0" stop-color="#1c3f94"/><stop offset=".6" stop-color="#0f2362"/><stop offset="1" stop-color="#070f33"/></radialGradient>
<radialGradient id="opal" cx="50%" cy="50%" r="50%"><stop offset=".75" stop-color="#E3DBBF"/><stop offset="1" stop-color="#CBC1A0"/></radialGradient>
<linearGradient id="antique" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#B0924E"/><stop offset=".5" stop-color="#6E5626"/><stop offset="1" stop-color="#A2843F"/></linearGradient>
</defs>''',
         '<rect width="454" height="454" fill="#000"/>',
         f'<circle cx="{C}" cy="{C}" r="227" fill="#04060d"/>',
         f'<circle cx="{C}" cy="{C}" r="219" fill="url(#antique)"/>',
         f'<circle cx="{C}" cy="{C}" r="211" fill="{NAVY}"/>']
    # 24절기 띠: 경계선=절기 시각(황경 15도마다), 글자=그 절기부터 다음 절기 전까지의 칸 가운데
    for i in range(24):
        a0 = lam_to_screen(i * 15)
        x1, y1 = pol(a0, 178); x2, y2 = pol(a0, 211)
        o.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{GOLD_LINE}" stroke-width="1" opacity=".55"/>')
        a = lam_to_screen(i * 15 + 7.5)
        x, y = pol(a, 194.5)
        rot = a + 180 if 90 < a < 270 else a
        o.append(f'<text transform="rotate({rot:.1f} {x:.1f} {y:.1f})" x="{x:.1f}" y="{y+5.2:.1f}" font-family="Noto Sans CJK KR, sans-serif" '
                 f'font-size="14" font-weight="bold" fill="{GOLD_LINE}" text-anchor="middle">{JEOLGI[i]}</text>')
    # 상아색 숫자 띠 + 바깥 가장자리 분 눈금
    o.append(f'<circle cx="{C}" cy="{C}" r="178" fill="url(#opal)"/>')
    for i in range(60):
        x1, y1 = pol(i * 6, 170 if i % 5 == 0 else 172.5); x2, y2 = pol(i * 6, 177)
        o.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{INK}" stroke-width="{2.2 if i%5==0 else 1}"/>')
    o.append(f'<circle cx="{C}" cy="{C}" r="168.5" fill="none" stroke="{INK}" stroke-width=".7" opacity=".5"/>')
    for k, t in enumerate(ROMAN):
        x, y = pol(k * 30, 153)
        tl = min(sum({"I": 8, "V": 14, "X": 14}[ch] for ch in t) * .8, 30)  # 넓은 숫자(VIII 등)를 띠 폭 안으로 눌러 넣음
        o.append(f'<text x="{x:.1f}" y="{y+7.4:.1f}" font-family="DejaVu Serif, serif" font-size="20" font-weight="bold" textLength="{tl:.1f}" lengthAdjust="spacingAndGlyphs" '
                 f'fill="{INK}" text-anchor="middle">{t}</text>')
    # 청색 하늘 + 손으로 배치한 금별(날짜 창·달·바늘 축 주변은 비움)
    o.append(f'<circle cx="{C}" cy="{C}" r="136" fill="url(#sky)"/>')
    for r in (211, 178, 136):
        o.append(f'<circle cx="{C}" cy="{C}" r="{r}" fill="none" stroke="{GOLD_LINE}" stroke-width="{1.6 if r==136 else 1.2}"/>')
    for a, r, sz in ((15, 105, 4), (40, 72, 2.5), (55, 118, 3), (130, 104, 3.5), (140, 58, 2.2), (225, 112, 3),
                     (240, 64, 2.5), (265, 102, 4), (292, 74, 2.5), (318, 114, 3), (338, 60, 2.2), (356, 90, 3)):
        x, y = pol(a, r)
        o.append(star(x, y, sz, .95))
    # 6시 달 위상
    mx, my = C, C + 84
    o.append(f'<circle cx="{mx}" cy="{my}" r="34" fill="#060d26" stroke="{GOLD_LINE}" stroke-width="2"/>')
    for dx, dy, sz in ((-22, -15, 2.2), (22, -10, 1.8), (14, 21, 2), (-19, 18, 1.6)):
        o.append(star(mx + dx, my + dy, sz, .9))
    if not bg_only:
        o.append(moon(mx, my, 17, p))
    # 3시 요일·날짜 창(얇은 테, 세리프)
    wx, wy, ww, wh = C + 36, C - 23, 80, 46
    dc = "#8CB8FF" if wd == 5 else "#FF7A6B" if wd == 6 else IVORY
    o.append(f'<rect x="{wx-1.5}" y="{wy-1.5}" width="{ww+3}" height="{wh+3}" rx="2" fill="{GOLD_LINE}"/>'
             f'<rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" rx="1.5" fill="#070b1c"/>'
             f'<line x1="{wx+33}" y1="{wy+5}" x2="{wx+33}" y2="{wy+wh-5}" stroke="{GOLD_LINE}" stroke-width=".8" opacity=".6"/>')
    if bg_only:
        o.append('</svg>')
        return "\n".join(o)
    o.append(f'<text x="{wx+16.5}" y="{wy+wh/2+9.5}" font-family="Noto Serif CJK KR, serif" font-size="27" font-weight="bold" fill="{dc}" text-anchor="middle">{WD[wd]}</text>'
             f'<text x="{wx+33+23.5}" y="{wy+wh/2+10.5}" font-family="DejaVu Serif, serif" font-size="29" font-weight="bold" fill="{IVORY}" text-anchor="middle">{date}</text>')
    # 태양 표시(금색만): 띠 안쪽 가장자리
    # 해 표지: 가는 빛살 해(A안), 해 높이 색, 해가 진 뒤에는 속이 어두운 해. 실물 크기에서 보이게 키움
    sx, sy = pol(lam_to_screen(lam), SUN_RING_R)
    o.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="12.5" fill="#060d26" stroke="{GOLD_LINE}" stroke-width="1.4"/>')
    sys.path.insert(0, __file__.rsplit("/", 1)[0])
    import gen_angbu_v8 as ga
    from sun_variants import sun_bold as sun_fine
    hr = dt_kst.hour + dt_kst.minute / 60
    alt = ga.sun_altitude(hr, ga.declination(lam))
    if alt > 0:
        o.append(sun_fine(sx, sy, SUN_R, ga.sun_color(alt), "#2b1f06", lw=1.0))
    else:
        o.append(sun_fine(sx, sy, SUN_R, "#3a2e14", GOLD_D, lw=1.0))
    # 시침: 줄기 + 작은 고리 + 창끝(끝 r=124, 숫자 띠 안쪽에서 멈춤)
    hour = (two_tone([(0, 22), (3.2, 18), (2.6, -58), (0, -58)]) + ring_two_tone(-67, 8, 3.6)
            + two_tone([(0, -75), (5.2, -82), (0, -124)]))
    o.append(f'<g transform="translate({C} {C}) rotate({HA})">{hour}</g>')
    # 분침: 끝 r=170(분 눈금과 만남), 마름모 장식은 하늘 위(r 100~122)
    minute = (two_tone([(0, 28), (3.2, 24), (1.5, -100), (0, -100)]) + two_tone([(0, -98), (6, -111), (0, -124)])
              + two_tone([(0, -122), (1.4, -126), (0, -170)]) + ring_two_tone(20, 4.5, 3))
    o.append(f'<g transform="translate({C} {C}) rotate({MA})">{minute}</g>')
    # 초침(주황): 끝 r=176, 막대사탕 r=108
    o.append(f'<g transform="translate({C} {C}) rotate({SA})"><rect x="-1.2" y="-176" width="2.4" height="228" fill="{ORANGE}"/>'
             f'<rect x="-3" y="18" width="6" height="34" fill="{ORANGE}"/><circle cx="0" cy="-108" r="5" fill="{ORANGE}"/>'
             f'<circle cx="0" cy="-108" r="2.2" fill="{IVORY}"/></g>')
    o.append(f'<circle cx="{C}" cy="{C}" r="8.5" fill="{GOLD_D}" stroke="#1a1204" stroke-width="1.2"/><circle cx="{C}" cy="{C}" r="3.6" fill="{ORANGE}"/>')
    o.append('</svg>')
    return "\n".join(o)


if __name__ == "__main__":
    bg_only = "--bg-only" in sys.argv[2:]
    a = [int(x) for x in sys.argv[2:] if not x.startswith("--")]
    dt = datetime.datetime(*(a if a else (2026, 11, 28, 10, 9, 36)))
    open(sys.argv[1], "w").write(build(dt, bg_only=bg_only))
    print("ok", sys.argv[1], "달 위상 %.3f" % moon_phase(dt.replace(tzinfo=KST)), "태양 황경 %.2f" % sun_longitude(dt.replace(tzinfo=KST)))
