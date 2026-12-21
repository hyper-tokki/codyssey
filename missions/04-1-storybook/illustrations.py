"""페이지별 삽화(SVG) 생성 스크립트.

story.md에 기록한 삽화 프롬프트와 같은 구도·색·캐릭터 묘사를
재현 가능한 SVG 벡터 그림으로 구현한다. 외부 이미지 생성 계정 없이
`python3 illustrations.py` 로 언제든 같은 삽화를 다시 만들 수 있다.

캐릭터 일관성 규칙 (docs/planning.md):
- 하이퍼토끼: 하얀 털, 긴 귀(안쪽 연분홍), 보라색 후드티, 노란 별 펜던트
- 느긋이: 연두색 등껍질 동그란 무늬, 작은 안경, 연분홍 홍조
- 반짝이: 노란빛 동그란 몸, 투명한 날개 두 장
- 스타일: flat vector, pastel colors, rounded shapes, soft night sky
"""

from __future__ import annotations

import math
import random
from pathlib import Path

W, H = 800, 600
OUT_DIR = Path(__file__).resolve().parent / "images"

PURPLE = "#6c5ce7"
PURPLE_DARK = "#5546c9"
YELLOW = "#ffd93d"
PINK = "#ffb8d9"
CHEEK = "#ffd6e8"
INK = "#2d2a45"


def star_points(cx: float, cy: float, r_out: float, r_in: float | None = None) -> str:
    r_in = r_in if r_in is not None else r_out * 0.45
    pts = []
    for i in range(10):
        r = r_out if i % 2 == 0 else r_in
        a = -math.pi / 2 + i * math.pi / 5
        pts.append(f"{cx + r * math.cos(a):.1f},{cy + r * math.sin(a):.1f}")
    return " ".join(pts)


def sparkle(cx: float, cy: float, r: float, color: str = "#fff3b0", opacity: float = 0.95) -> str:
    return (
        f'<path d="M{cx},{cy - r} Q{cx + r * 0.18},{cy - r * 0.18} {cx + r},{cy} '
        f'Q{cx + r * 0.18},{cy + r * 0.18} {cx},{cy + r} '
        f'Q{cx - r * 0.18},{cy + r * 0.18} {cx - r},{cy} '
        f'Q{cx - r * 0.18},{cy - r * 0.18} {cx},{cy - r} Z" '
        f'fill="{color}" opacity="{opacity}"/>'
    )


def stars(count: int, seed: int, ymax: int = 380) -> str:
    rng = random.Random(seed)
    out = []
    for _ in range(count):
        x, y = rng.uniform(15, W - 15), rng.uniform(15, ymax)
        r = rng.uniform(1.6, 3.6)
        out.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.1f}" fill="#ffffff" opacity="{rng.uniform(0.55, 1):.2f}"/>')
    for _ in range(max(3, count // 8)):
        x, y = rng.uniform(40, W - 40), rng.uniform(30, ymax - 40)
        out.append(sparkle(x, y, rng.uniform(7, 12)))
    return "".join(out)


def moon(cx: float = 668, cy: float = 104, r: float = 46) -> str:
    # 두 원의 차집합(evenodd)으로 초승달 모양을 만든다
    inner_cx, inner_cy, inner_r = cx + r * 0.48, cy - r * 0.28, r * 0.84
    outer = f"M{cx - r},{cy} a{r},{r} 0 1,0 {2 * r},0 a{r},{r} 0 1,0 {-2 * r},0"
    inner = (
        f"M{inner_cx - inner_r},{inner_cy} a{inner_r},{inner_r} 0 1,0 {2 * inner_r},0 "
        f"a{inner_r},{inner_r} 0 1,0 {-2 * inner_r},0"
    )
    return f'<path d="{outer} {inner}" fill="#ffeeb0" fill-rule="evenodd"/>'


def hills(back: str = "#3f7d5a", front: str = "#2f6b4a", base: int = 600) -> str:
    return (
        f'<path d="M0,452 Q200,392 420,438 T800,420 L800,{base} L0,{base} Z" fill="{back}"/>'
        f'<path d="M0,512 Q260,462 520,502 T800,492 L800,{base} L0,{base} Z" fill="{front}"/>'
    )


def tree(x: float, y: float, s: float = 1.0, leaf: str = "#35704f") -> str:
    return (
        f'<g transform="translate({x},{y}) scale({s})">'
        f'<rect x="-9" y="-70" width="18" height="78" rx="8" fill="#7a5230"/>'
        f'<circle cx="0" cy="-118" r="58" fill="{leaf}"/>'
        f'<circle cx="-46" cy="-84" r="40" fill="{leaf}"/>'
        f'<circle cx="46" cy="-84" r="40" fill="{leaf}"/>'
        f'<circle cx="-18" cy="-132" r="7" fill="#ff8fab"/>'
        f'<circle cx="24" cy="-104" r="7" fill="#ff8fab"/>'
        f'<circle cx="2" cy="-82" r="7" fill="#ffd93d"/>'
        "</g>"
    )


def rabbit(x: float, y: float, s: float = 1.0, flip: bool = False, pose: str = "stand") -> str:
    """하이퍼토끼. (x, y)는 발밑 중심, s는 배율."""
    sx = -s if flip else s
    ears_tilt = -14 if pose == "run" else 0
    arms = {
        "stand": (
            f'<ellipse cx="-44" cy="-78" rx="13" ry="30" fill="{PURPLE_DARK}" transform="rotate(18 -44 -78)"/>'
            f'<ellipse cx="44" cy="-78" rx="13" ry="30" fill="{PURPLE_DARK}" transform="rotate(-18 44 -78)"/>'
        ),
        "run": (
            f'<ellipse cx="-50" cy="-92" rx="12" ry="30" fill="{PURPLE_DARK}" transform="rotate(52 -50 -92)"/>'
            f'<ellipse cx="48" cy="-70" rx="12" ry="30" fill="{PURPLE_DARK}" transform="rotate(-46 48 -70)"/>'
        ),
        "sit": (
            f'<ellipse cx="-42" cy="-52" rx="12" ry="26" fill="{PURPLE_DARK}" transform="rotate(24 -42 -52)"/>'
            f'<ellipse cx="42" cy="-52" rx="12" ry="26" fill="{PURPLE_DARK}" transform="rotate(-24 42 -52)"/>'
        ),
        "jump": (
            f'<ellipse cx="-48" cy="-116" rx="12" ry="30" fill="{PURPLE_DARK}" transform="rotate(38 -48 -116)"/>'
            f'<ellipse cx="48" cy="-116" rx="12" ry="30" fill="{PURPLE_DARK}" transform="rotate(-38 48 -116)"/>'
        ),
        "shield": (
            f'<ellipse cx="-30" cy="-128" rx="12" ry="28" fill="{PURPLE_DARK}" transform="rotate(48 -30 -128)"/>'
            f'<ellipse cx="30" cy="-128" rx="12" ry="28" fill="{PURPLE_DARK}" transform="rotate(-48 30 -128)"/>'
        ),
    }[pose]
    feet_y = -6 if pose != "sit" else -4
    return f"""
<g transform="translate({x},{y}) scale({sx},{s})">
  <g transform="rotate({ears_tilt} 0 -168)">
    <ellipse cx="-22" cy="-212" rx="15" ry="52" fill="#ffffff" transform="rotate(-9 -22 -212)"/>
    <ellipse cx="22" cy="-212" rx="15" ry="52" fill="#ffffff" transform="rotate(9 22 -212)"/>
    <ellipse cx="-22" cy="-212" rx="7" ry="36" fill="{PINK}" transform="rotate(-9 -22 -212)"/>
    <ellipse cx="22" cy="-212" rx="7" ry="36" fill="{PINK}" transform="rotate(9 22 -212)"/>
  </g>
  <ellipse cx="-26" cy="{feet_y}" rx="24" ry="10" fill="#ffffff"/>
  <ellipse cx="26" cy="{feet_y}" rx="24" ry="10" fill="#ffffff"/>
  <path d="M-46,-118 Q0,-138 46,-118 L52,-26 Q52,-8 34,-8 L-34,-8 Q-52,-8 -52,-26 Z" fill="{PURPLE}"/>
  <ellipse cx="0" cy="-52" rx="27" ry="36" fill="#8f83f0"/>
  {arms}
  <circle cx="-44" cy="-52" r="11" fill="#ffffff"/>
  <circle cx="44" cy="-52" r="11" fill="#ffffff"/>
  <path d="M-20,-122 Q0,-108 20,-122" fill="none" stroke="#4a3fb0" stroke-width="5" stroke-linecap="round"/>
  <polygon points="{star_points(0, -104, 13)}" fill="{YELLOW}" stroke="#e8a93d" stroke-width="2"/>
  <circle cx="0" cy="-162" r="46" fill="#ffffff"/>
  <circle cx="-17" cy="-166" r="5" fill="{INK}"/>
  <circle cx="17" cy="-166" r="5" fill="{INK}"/>
  <circle cx="-15.5" cy="-168" r="1.8" fill="#ffffff"/>
  <circle cx="18.5" cy="-168" r="1.8" fill="#ffffff"/>
  <ellipse cx="0" cy="-152" rx="6" ry="4.5" fill="#ff8fab"/>
  <path d="M-9,-141 Q0,-134 9,-141" fill="none" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>
  <circle cx="-30" cy="-148" r="8" fill="{CHEEK}"/>
  <circle cx="30" cy="-148" r="8" fill="{CHEEK}"/>
</g>"""


def turtle(x: float, y: float, s: float = 1.0, flip: bool = False) -> str:
    sx = -s if flip else s
    return f"""
<g transform="translate({x},{y}) scale({sx},{s})">
  <ellipse cx="-34" cy="-6" rx="17" ry="8" fill="#8fce6e"/>
  <ellipse cx="30" cy="-6" rx="17" ry="8" fill="#8fce6e"/>
  <path d="M-58,-8 Q-58,-66 0,-66 Q58,-66 58,-8 Z" fill="#5da85c"/>
  <path d="M-46,-10 Q-46,-54 0,-54 Q46,-54 46,-10 Z" fill="#79c26f"/>
  <circle cx="-22" cy="-34" r="11" fill="#4c944e"/>
  <circle cx="14" cy="-42" r="13" fill="#4c944e"/>
  <circle cx="30" cy="-20" r="9" fill="#4c944e"/>
  <circle cx="-4" cy="-18" r="8" fill="#4c944e"/>
  <circle cx="66" cy="-34" r="21" fill="#a5d98d"/>
  <circle cx="72" cy="-38" r="3.6" fill="{INK}"/>
  <circle cx="73.4" cy="-39.4" r="1.3" fill="#ffffff"/>
  <circle cx="72" cy="-38" r="10" fill="none" stroke="{INK}" stroke-width="2.6"/>
  <path d="M62,-40 L50,-44" stroke="{INK}" stroke-width="2.6" stroke-linecap="round"/>
  <path d="M66,-24 Q72,-20 78,-24" fill="none" stroke="{INK}" stroke-width="2.6" stroke-linecap="round"/>
  <circle cx="58" cy="-26" r="5.5" fill="{CHEEK}"/>
</g>"""


def firefly(x: float, y: float, s: float = 1.0, glow: float = 1.0) -> str:
    return f"""
<g transform="translate({x},{y}) scale({s})">
  <circle cx="0" cy="0" r="{64 * glow:.0f}" fill="#ffe97a" opacity="0.20"/>
  <circle cx="0" cy="0" r="{40 * glow:.0f}" fill="#ffe97a" opacity="0.30"/>
  <ellipse cx="-24" cy="-22" rx="24" ry="11" fill="#ffffff" opacity="0.55" transform="rotate(-32 -24 -22)"/>
  <ellipse cx="24" cy="-22" rx="24" ry="11" fill="#ffffff" opacity="0.55" transform="rotate(32 24 -22)"/>
  <circle cx="0" cy="0" r="24" fill="{YELLOW}"/>
  <circle cx="0" cy="8" r="15" fill="#fff3b0"/>
  <circle cx="-8" cy="-6" r="3.4" fill="{INK}"/>
  <circle cx="8" cy="-6" r="3.4" fill="{INK}"/>
  <path d="M-6,3 Q0,8 6,3" fill="none" stroke="{INK}" stroke-width="2.6" stroke-linecap="round"/>
  <circle cx="-15" cy="2" r="5" fill="{CHEEK}"/>
  <circle cx="15" cy="2" r="5" fill="{CHEEK}"/>
</g>"""


def cloud(x: float, y: float, s: float = 1.0, color: str = "#4a4570", opacity: float = 1.0) -> str:
    return f"""
<g transform="translate({x},{y}) scale({s})" opacity="{opacity}">
  <ellipse cx="0" cy="0" rx="120" ry="44" fill="{color}"/>
  <ellipse cx="-70" cy="14" rx="78" ry="34" fill="{color}"/>
  <ellipse cx="72" cy="14" rx="84" ry="36" fill="{color}"/>
  <ellipse cx="-24" cy="-30" rx="72" ry="40" fill="{color}"/>
  <ellipse cx="44" cy="-24" rx="60" ry="34" fill="{color}"/>
</g>"""


def house(x: float, y: float, s: float = 1.0) -> str:
    return f"""
<g transform="translate({x},{y}) scale({s})">
  <rect x="-120" y="-190" width="240" height="190" rx="18" fill="#8a5a44"/>
  <path d="M-148,-182 L0,-286 L148,-182 Z" fill="#5d3a5e"/>
  <rect x="72" y="-262" width="34" height="64" rx="6" fill="#7a4a3a"/>
  <circle cx="-38" cy="-118" r="46" fill="#ffe9a8"/>
  <circle cx="-38" cy="-118" r="46" fill="none" stroke="#5d3a5e" stroke-width="10"/>
  <path d="M-84,-118 L8,-118 M-38,-164 L-38,-72" stroke="#5d3a5e" stroke-width="7"/>
  <path d="M52,0 L52,-96 Q52,-122 78,-122 Q104,-122 104,-96 L104,0 Z" fill="#5d3a5e"/>
  <circle cx="92" cy="-58" r="5" fill="{YELLOW}"/>
</g>"""


def carrot(x: float, y: float, s: float = 1.0) -> str:
    return f"""
<g transform="translate({x},{y}) scale({s})">
  <path d="M0,-34 Q-16,-58 -24,-72 M0,-34 Q0,-62 2,-78 M0,-34 Q16,-56 26,-68"
        fill="none" stroke="#4c944e" stroke-width="7" stroke-linecap="round"/>
  <path d="M-17,-36 Q0,-46 17,-36 Q12,4 0,34 Q-12,4 -17,-36 Z" fill="#ff9f43"/>
  <path d="M-10,-16 L6,-16 M-7,2 L8,2" stroke="#e07b2a" stroke-width="4" stroke-linecap="round"/>
</g>"""


def dewdrops(seed: int = 7) -> str:
    rng = random.Random(seed)
    out = []
    for _ in range(26):
        x, y = rng.uniform(30, 770), rng.uniform(486, 578)
        out.append(f'<path d="M{x:.0f},{y - 9:.0f} Q{x + 6:.0f},{y + 2:.0f} {x:.0f},{y + 7:.0f} '
                   f'Q{x - 6:.0f},{y + 2:.0f} {x:.0f},{y - 9:.0f} Z" fill="#bfe8ff" opacity="0.9"/>')
        out.append(sparkle(x + 9, y - 8, 5, "#ffffff", 0.9))
    return "".join(out)


def grass(seed: int = 3, color: str = "#3e8a5c") -> str:
    rng = random.Random(seed)
    out = []
    for _ in range(40):
        x, y = rng.uniform(10, 790), rng.uniform(500, 592)
        h = rng.uniform(14, 30)
        out.append(f'<path d="M{x:.0f},{y:.0f} Q{x - 5:.0f},{y - h:.0f} {x - 9:.0f},{y - h - 6:.0f} '
                   f'M{x + 6:.0f},{y:.0f} Q{x + 8:.0f},{y - h:.0f} {x + 14:.0f},{y - h - 4:.0f}" '
                   f'fill="none" stroke="{color}" stroke-width="4" stroke-linecap="round"/>')
    return "".join(out)


def svg_doc(body: str, day: bool = False) -> str:
    sky = (
        '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#aee3ff"/><stop offset="1" stop-color="#e8f9ff"/></linearGradient>'
        if day else
        '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#2d2a55"/><stop offset="1" stop-color="#6c5ce7"/></linearGradient>'
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
        f"<defs>{sky}</defs>"
        f'<rect width="{W}" height="{H}" fill="url(#sky)"/>'
        f"{body}</svg>\n"
    )


def scene_cover() -> str:
    body = (
        stars(90, seed=11) + moon()
        + hills() + tree(96, 512, 1.05) + tree(716, 500, 0.85)
        + grass(5)
        + rabbit(392, 548, 1.12)
        + turtle(548, 552, 0.95)
        + firefly(252, 392, 0.9)
    )
    return svg_doc(body)


def scene_01() -> str:
    motion = "".join(
        f'<path d="M{x},{y} L{x + 92},{y}" stroke="#ffffff" stroke-width="9" stroke-linecap="round" opacity="0.75"/>'
        for x, y in [(96, 300), (64, 348), (110, 396), (78, 444)]
    )
    body = (
        '<circle cx="692" cy="96" r="52" fill="#ffd93d"/>'
        '<circle cx="692" cy="96" r="76" fill="#ffd93d" opacity="0.25"/>'
        + cloud(180, 104, 0.62, "#ffffff", 0.95) + cloud(520, 72, 0.45, "#ffffff", 0.9)
        + hills("#69b87c", "#4c9a63")
        + tree(84, 500, 1.0, "#4c9a63") + tree(726, 492, 0.9, "#4c9a63")
        + '<path d="M0,600 Q300,512 800,556 L800,600 Z" fill="#e8cf9f"/>'
        + motion
        + rabbit(430, 548, 1.18, pose="run")
        + carrot(648, 556, 0.9) + carrot(706, 568, 0.7) + carrot(150, 570, 0.75)
        + grass(9, "#57a86b")
    )
    return svg_doc(body, day=True)


def scene_02() -> str:
    body = (
        stars(4, seed=21)  # 별빛이 거의 없는 밤하늘
        + cloud(620, 110, 0.8, "#3a3663", 0.9)
        + hills() + tree(724, 514, 0.95)
        + house(268, 566, 1.06)
        # 창문 안 하이퍼토끼 얼굴 (놀란 표정)
        + '<g transform="translate(228,442) scale(0.62)">'
          '<ellipse cx="-22" cy="-96" rx="14" ry="46" fill="#ffffff" transform="rotate(-9 -22 -96)"/>'
          '<ellipse cx="22" cy="-96" rx="14" ry="46" fill="#ffffff" transform="rotate(9 22 -96)"/>'
          '<ellipse cx="-22" cy="-96" rx="6.5" ry="32" fill="#ffb8d9" transform="rotate(-9 -22 -96)"/>'
          '<ellipse cx="22" cy="-96" rx="6.5" ry="32" fill="#ffb8d9" transform="rotate(9 22 -96)"/>'
          '<circle cx="0" cy="-34" r="44" fill="#ffffff"/>'
          '<circle cx="-16" cy="-40" r="5.5" fill="#2d2a45"/>'
          '<circle cx="16" cy="-40" r="5.5" fill="#2d2a45"/>'
          '<ellipse cx="0" cy="-26" rx="6" ry="4.5" fill="#ff8fab"/>'
          '<ellipse cx="0" cy="-12" rx="7" ry="9" fill="#2d2a45"/>'
          '<circle cx="-29" cy="-22" r="8" fill="#ffd6e8"/>'
          '<circle cx="29" cy="-22" r="8" fill="#ffd6e8"/></g>'
        + rabbit(560, 556, 0.98, pose="run")
        + grass(13)
    )
    return svg_doc(body)


def scene_03() -> str:
    pond = (
        '<ellipse cx="612" cy="540" rx="148" ry="40" fill="#4a7fd6"/>'
        '<ellipse cx="612" cy="532" rx="128" ry="30" fill="#6ba3e8"/>'
        '<path d="M540,532 Q580,522 620,532 M600,548 Q640,540 682,548" fill="none" '
        'stroke="#cfe6ff" stroke-width="5" stroke-linecap="round"/>'
    )
    body = (
        stars(3, seed=31) + cloud(240, 96, 0.85, "#3a3663", 0.92)
        + hills() + tree(238, 540, 1.5)
        + pond
        + rabbit(392, 556, 1.02, pose="sit")
        + grass(17)
    )
    return svg_doc(body)


def scene_04() -> str:
    body = (
        stars(10, seed=41) + cloud(660, 92, 0.7, "#3a3663", 0.9)
        + hills() + tree(92, 516, 1.0) + tree(722, 506, 0.88)
        + '<path d="M0,600 Q360,522 800,560 L800,600 Z" fill="#5d7a52"/>'
        + rabbit(338, 554, 1.08)
        + turtle(528, 556, 1.0, flip=True)
        + grass(19)
    )
    return svg_doc(body)


def scene_05() -> str:
    body = (
        stars(26, seed=51) + moon(120, 96, 38)
        + hills() + tree(742, 512, 0.92)
        + '<path d="M0,600 Q320,516 800,552 L800,600 Z" fill="#5d7a52"/>'
        + dewdrops()
        + rabbit(548, 552, 1.08, flip=True)
        + turtle(292, 558, 0.96)
        + grass(23)
    )
    return svg_doc(body)


def scene_06() -> str:
    rays = "".join(
        f'<path d="M{470 + 86 * math.cos(a):.0f},{252 + 86 * math.sin(a):.0f} '
        f'L{470 + 128 * math.cos(a):.0f},{252 + 128 * math.sin(a):.0f}" '
        f'stroke="#ffe97a" stroke-width="8" stroke-linecap="round" opacity="0.85"/>'
        for a in [i * math.pi / 6 for i in range(12)]
    )
    body = (
        stars(30, seed=61)
        + hills() + tree(88, 520, 0.95)
        + rays
        + firefly(470, 252, 1.35, glow=1.7)
        + rabbit(330, 556, 1.08, pose="shield")
        + turtle(584, 558, 0.96, flip=True)
        + grass(29)
    )
    return svg_doc(body)


def scene_07() -> str:
    leak = (
        '<path d="M470,238 L352,470 L470,470 Z" fill="#fff3b0" opacity="0.20"/>'
        '<path d="M560,226 L486,470 L612,470 Z" fill="#fff3b0" opacity="0.16"/>'
        + sparkle(500, 300, 13) + sparkle(438, 356, 9) + sparkle(566, 340, 10)
    )
    body = (
        stars(18, seed=71)
        + '<circle cx="512" cy="168" r="86" fill="#fff3b0" opacity="0.30"/>'
        + cloud(512, 178, 1.28, "#4a4570")
        + leak
        + hills() + tree(86, 518, 0.95)
        + rabbit(338, 556, 1.06)
        + turtle(512, 560, 0.94)
        + firefly(640, 420, 0.85, glow=0.7)
        + grass(37)
    )
    return svg_doc(body)


def scene_08() -> str:
    body = (
        stars(120, seed=81) + moon(512, 150, 54)
        + cloud(150, 150, 0.92, "#4a4570", 0.95)
        + cloud(700, 210, 0.78, "#4a4570", 0.92)
        + hills() + tree(84, 520, 0.95) + tree(728, 508, 0.85)
        + rabbit(384, 520, 1.1, pose="jump")
        + turtle(552, 558, 0.96)
        + firefly(238, 404, 0.95)
        + sparkle(300, 300, 14) + sparkle(560, 330, 12) + sparkle(452, 240, 10)
        + grass(43)
    )
    return svg_doc(body)


def scene_09() -> str:
    body = (
        stars(110, seed=91) + moon()
        + hills() + tree(92, 516, 1.0) + tree(720, 504, 0.88)
        + grass(47)
        + rabbit(356, 552, 1.04, pose="sit")
        + turtle(516, 556, 0.94)
        + firefly(626, 448, 0.9)
    )
    return svg_doc(body)


SCENES = {
    "cover.svg": scene_cover,
    "page-01.svg": scene_01,
    "page-02.svg": scene_02,
    "page-03.svg": scene_03,
    "page-04.svg": scene_04,
    "page-05.svg": scene_05,
    "page-06.svg": scene_06,
    "page-07.svg": scene_07,
    "page-08.svg": scene_08,
    "page-09.svg": scene_09,
}


def generate(out_dir: Path = OUT_DIR) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for name, fn in SCENES.items():
        path = out_dir / name
        path.write_text(fn(), encoding="utf-8")
        written.append(path)
    return written


if __name__ == "__main__":
    for p in generate():
        print(p.name, p.stat().st_size, "bytes")
