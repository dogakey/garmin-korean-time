#!/usr/bin/env python3
"""요일 일곱 글자(월화수목금토일) 전용 글자 — 훈민정음 해례본 판본체를 바탕으로 직접 설계.
획은 고른 굵기의 직선, ㅇ은 정원, 모음은 점(아래아식)과 선의 조합. 100×100 칸 기준 좌표.
render(ch, x, y, size, color) 로 SVG 조각을 만든다. 기기에서는 이 글자들을 비트맵으로 구워 쓴다.
사용: glyphs.py <출력.svg>  (일곱 글자 견본)"""
import sys

W = 8.5            # 획 굵기
DOT = 6.2          # 점 반지름

L = lambda x1, y1, x2, y2: ("L", x1, y1, x2, y2)
O = lambda cx, cy, r: ("O", cx, cy, r)
D = lambda cx, cy: ("D", cx, cy)


def rieul(x0, x1, y0, y1):
    ym = (y0 + y1) / 2
    return [L(x0 - W/2, y0, x1, y0), L(x1, y0, x1, ym), L(x1 + W/2, ym, x0 - W/2, ym), L(x0, ym, x0, y1), L(x0 - W/2, y1, x1 + W/2, y1)]


def box(x0, y0, x1, y1):
    return [L(x0 - W/2, y0, x1 + W/2, y0), L(x0, y0, x0, y1), L(x1, y0, x1, y1), L(x0 - W/2, y1, x1 + W/2, y1)]


def bieup(x0, x1, y0, y1):
    return [L(x0, y0, x0, y1), L(x1, y0, x1, y1), L(x0, (y0 + y1) / 2, x1, (y0 + y1) / 2), L(x0 - W/2, y1, x1 + W/2, y1)]


def nieun(x, y0, y1, x1):
    return [L(x, y0, x, y1), L(x - W/2, y1, x1, y1)]


YEO = [L(82, 4, 82, 56), D(66, 18), D(66, 40)]          # ㅕ(받침 있는 글자의 오른쪽 위)
A_UP = lambda: [L(74, 3, 74, 58), D(88, 30)]           # ㅏ(받침 있는 글자)
AE = [L(64, 4, 64, 96), D(77, 50), L(90, 4, 90, 96)]   # ㅐ
EO = [D(68, 50), L(84, 4, 84, 96)]                     # ㅓ(받침 없는 글자)

G = {
    "토": [L(20, 9, 80, 9), L(24, 9, 24, 50), L(24, 30, 76, 30), L(20, 50, 80, 50), D(50, 65), L(8, 80, 92, 80)],
    "수": [L(50, 7, 17, 54), L(50, 7, 83, 54), L(8, 66, 92, 66), D(50, 84)],
    "목": [L(24, 7, 76, 7), L(28, 7, 28, 33), L(72, 7, 72, 33), L(24, 33, 76, 33), D(50, 45), L(8, 56, 92, 56),
           L(22, 71, 78, 71), L(76, 71, 76, 96)],
    "금": [L(22, 8, 78, 8), L(76, 8, 76, 34), L(8, 49, 92, 49), L(24, 63, 76, 63), L(28, 63, 28, 94), L(72, 63, 72, 94), L(24, 94, 76, 94)],
    "일": [O(34, 25, 17), L(76, 4, 76, 52)] + rieul(26, 76, 60, 97),
    "월": [O(31, 16, 11.5), L(8, 36, 56, 36), D(32, 47), L(78, 3, 78, 52), D(65, 22)] + rieul(24, 78, 60, 97),
    "화": [D(31, 7), L(12, 20, 50, 20), O(31, 41, 12), D(31, 64), L(6, 77, 56, 77), L(76, 5, 76, 96), D(90, 46)],
    # 낙관 낱말용(새벽녘·아침·한낮·해거름·저녁·한밤)
    "새": [L(28, 16, 6, 84), L(28, 16, 50, 84)] + AE,
    "벽": bieup(12, 46, 6, 52) + YEO + [L(18, 70, 78, 70), L(78, 70, 78, 96)],
    "녘": nieun(12, 6, 50, 52) + YEO + [L(18, 66, 78, 66), L(78, 66, 78, 96), L(22, 81, 78, 81)],
    "아": [O(34, 50, 23), L(76, 6, 76, 94), D(90, 50)],
    "침": [D(30, 6), L(10, 18, 50, 18), L(30, 18, 10, 52), L(30, 18, 50, 52), L(78, 4, 78, 58)] + box(24, 68, 76, 96),
    "한": [D(30, 5), L(12, 16, 48, 16), O(30, 36, 11)] + A_UP() + nieun(22, 66, 94, 80),
    "낮": nieun(12, 6, 48, 50) + A_UP() + [L(20, 66, 80, 66), L(50, 66, 22, 97), L(50, 66, 78, 97)],
    "해": [D(28, 12), L(8, 28, 48, 28), O(28, 60, 15)] + AE,
    "거": [L(6, 20, 52, 20), L(52, 20, 52, 82)] + EO,
    "름": rieul(24, 76, 4, 40) + [L(8, 55, 92, 55)] + box(24, 68, 76, 96),
    "저": [L(6, 20, 52, 20), L(30, 20, 7, 84), L(30, 20, 51, 84)] + EO,
    "녁": nieun(12, 6, 50, 52) + YEO + [L(18, 70, 78, 70), L(78, 70, 78, 96)],
    "밤": bieup(12, 46, 6, 52) + A_UP() + box(24, 68, 76, 96),
    # 천문판 절기 넷(춘분·하지·추분·동지)
    "춘": [D(50, 5), L(22, 15, 78, 15), L(50, 15, 24, 40), L(50, 15, 76, 40), L(8, 52, 92, 52), D(50, 63)] + nieun(24, 72, 96, 80),
    "분": bieup(28, 72, 4, 36) + [L(8, 48, 92, 48), D(50, 60)] + nieun(24, 70, 96, 80),
    "하": [D(30, 9), L(10, 25, 50, 25), O(30, 58, 15), L(76, 4, 76, 96), D(90, 50)],
    "지": [L(6, 22, 54, 22), L(30, 22, 8, 84), L(30, 22, 52, 84), L(80, 4, 80, 96)],
    "추": [D(50, 6), L(22, 18, 78, 18), L(50, 18, 20, 54), L(50, 18, 80, 54), L(8, 68, 92, 68), D(50, 86)],
    "동": [L(22, 6, 78, 6), L(26, 6, 26, 32), L(22, 32, 78, 32), D(50, 43), L(8, 55, 92, 55), O(50, 79, 15)],
}


# 숫자 0~9: 같은 판본체 문법(고른 획, 원·타원 기반 곡선, 평평한 획 끝). 60×100 칸 기준.
DW = 12
DIG = {
    "0": [("P", "M 7 32 A 23 23 0 0 1 53 32 V 68 A 23 23 0 0 1 7 68 Z")],
    "1": [("P", "M 16 14 H 35 V 94")],
    "2": [("P", "M 8 31 A 22 22 0 1 1 47 45 L 9 91 H 55")],
    "3": [("P", "M 8 8 H 50 L 27 42 A 25 25 0 1 1 6 84")],
    "4": [("P", "M 41 94 V 6 L 6 66 H 57")],
    "5": [("P", "M 52 8 H 14 V 45 A 25 25 0 1 1 6 86")],
    "6": [("E", 30, 69, 22, 22), ("P", "M 43 6 L 11 59")],
    "7": [("P", "M 6 8 H 54 L 23 94")],
    "8": [("E", 30, 27, 17, 18), ("E", 30, 70, 22, 23)],
    "9": [("E", 30, 31, 22, 22), ("P", "M 49 41 L 17 94")],
}


def render_digits(text, x, y, height, color="#1f2328", gap=4):
    """숫자열을 그린다. x는 가운데 기준."""
    k = height / 100
    total = len(text) * 60 * k + (len(text) - 1) * gap
    x0 = x - total / 2
    o = []
    for i, ch in enumerate(text):
        o.append(f'<g transform="translate({x0 + i * (60 * k + gap):.2f} {y}) scale({k})" fill="none" stroke="{color}" stroke-width="{DW * (1.15 if height < 40 else 1)}" stroke-linecap="butt" stroke-linejoin="miter">')
        for e in DIG[ch]:
            if e[0] == "E":
                o.append(f'<ellipse cx="{e[1]}" cy="{e[2]}" rx="{e[3]}" ry="{e[4]}"/>')
            else:
                o.append(f'<path d="{e[1]}"/>')
        o.append('</g>')
    return "".join(o)


def render(ch, x, y, size, color="#1f2328"):
    k = size / 100
    w = W * (1.25 if size < 40 else 1)     # 작은 크기에서 획이 가늘어 보이는 것을 보정
    dot = DOT * (1.12 if size < 40 else 1)
    o = [f'<g transform="translate({x} {y}) scale({k})">']
    for e in G[ch]:
        if e[0] == "L":
            o.append(f'<line x1="{e[1]}" y1="{e[2]}" x2="{e[3]}" y2="{e[4]}" stroke="{color}" stroke-width="{w}" stroke-linecap="butt"/>')
        elif e[0] == "O":
            o.append(f'<circle cx="{e[1]}" cy="{e[2]}" r="{e[3]}" fill="none" stroke="{color}" stroke-width="{w}"/>')
        else:
            o.append(f'<circle cx="{e[1]}" cy="{e[2]}" r="{dot}" fill="{color}"/>')
    o.append('</g>')
    return "".join(o)


if __name__ == "__main__":
    o = ['<svg xmlns="http://www.w3.org/2000/svg" width="1640" height="780" viewBox="0 0 820 390"><rect width="820" height="390" fill="#EFE9DB"/>']
    for i, ch in enumerate("월화수목금토일"):
        col = "#2A55B8" if ch == "토" else "#B3261E" if ch == "일" else "#1f2328"
        o.append(render(ch, 18 + i * 114, 14, 96, col))
        o.append(f'<rect x="{30 + i*114}" y="140" width="40" height="40" fill="#FBF8F0" stroke="#b9b2a2" stroke-width=".8"/>')
        o.append(render(ch, 38 + i * 114, 148, 24, col))
    for i, d in enumerate("0123456789"):
        o.append(render_digits(d, 46 + i * 78, 222, 80))
    o.append(f'<rect x="300" y="330" width="96" height="46" fill="#FBF8F0" stroke="#b9b2a2" stroke-width=".8"/>')
    o.append(render("토", 305, 339, 28, "#2A55B8") + '<line x1="338" y1="336" x2="338" y2="370" stroke="#b9b2a2" stroke-width=".8"/>' + render_digits("28", 367, 337, 32, gap=3))
    o.append('</svg>')
    open(sys.argv[1], "w").write("\n".join(o))
    print("ok", sys.argv[1])
