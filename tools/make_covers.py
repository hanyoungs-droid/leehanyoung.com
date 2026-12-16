#!/usr/bin/env python3
"""프로젝트 대표 이미지(단순 선 그림 SVG)를 static/images/projects/ 에 만든다.

    python3 tools/make_covers.py

실제 사진이 생기면 같은 폴더에 넣고 content/topics.json 의 image.src 만 바꾸면 된다.
"""
import math
from pathlib import Path

OUT = Path(__file__).parent.parent / "static/images/projects"
INK, ACC, BG, SOFT = "#111417", "#1746D1", "#EEF1F3", "#C9D0D6"
S = f'fill="none" stroke="{INK}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"'
A = f'fill="none" stroke="{ACC}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"'
G = f'fill="none" stroke="{SOFT}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"'


def arcs(cx, cy, radii, start=-45, end=45, style=A):
    out = []
    for r in radii:
        x1, y1 = cx + r * math.cos(math.radians(start)), cy + r * math.sin(math.radians(start))
        x2, y2 = cx + r * math.cos(math.radians(end)), cy + r * math.sin(math.radians(end))
        out.append(f'<path d="M{x1:.0f} {y1:.0f} A{r} {r} 0 0 1 {x2:.0f} {y2:.0f}" {style}/>')
    return "".join(out)


def poly(points, style=S):
    return f'<polyline points="{" ".join(f"{x:.0f},{y:.0f}" for x, y in points)}" {style}/>'


def ring():
    return (f'<ellipse cx="520" cy="337" rx="150" ry="150" {S}/><ellipse cx="520" cy="337" rx="104" ry="104" {S}/>'
            + arcs(700, 337, [50, 100, 150]))


def band():
    return (f'<rect x="300" y="287" width="520" height="100" rx="50" {S}/><rect x="470" y="262" width="180" height="150" rx="24" fill="{BG}" stroke="{INK}" stroke-width="7"/>'
            + poly([(500, 337), (530, 337), (548, 305), (572, 369), (590, 337), (620, 337)], A)
            + arcs(850, 337, [40, 85]))


def radar():
    dots = "".join(f'<circle cx="{x}" cy="{y}" r="11" fill="{ACC}"/>' for x, y in [(690, 250), (510, 430), (640, 400)])
    return ("".join(f'<circle cx="600" cy="337" r="{r}" {G if r < 200 else S}/>' for r in (70, 135, 200))
            + f'<line x1="600" y1="337" x2="741" y2="196" {S}/>' + dots)


def otoscope():
    return (f'<circle cx="600" cy="337" r="190" {S}/><circle cx="600" cy="337" r="120" {G}/>'
            f'<ellipse cx="620" cy="350" rx="70" ry="58" {A}/><line x1="600" y1="100" x2="600" y2="147" {S}/>'
            f'<line x1="600" y1="527" x2="600" y2="574" {S}/><line x1="363" y1="337" x2="410" y2="337" {S}/><line x1="790" y1="337" x2="837" y2="337" {S}/>')


def eeg():
    def wave(y, amp, freq, style):
        return poly([(250 + i * 10, y + amp * math.sin(i / freq) * math.cos(i / 9)) for i in range(71)], style)
    return wave(240, 45, 1.6, G) + wave(337, 70, 2.4, A) + wave(434, 40, 3.5, S)


def sound():
    hs = [60, 120, 200, 150, 260, 180, 110, 220, 140, 80, 50]
    return "".join(
        f'<line x1="{330 + i * 54}" y1="{337 - h / 2:.0f}" x2="{330 + i * 54}" y2="{337 + h / 2:.0f}" {A if i in (4, 7) else S}/>'
        for i, h in enumerate(hs))


def phones():
    return (f'<rect x="430" y="150" width="190" height="375" rx="28" {S}/><line x1="495" y1="188" x2="555" y2="188" {S}/>'
            f'<rect x="600" y="210" width="190" height="375" rx="28" fill="{BG}" stroke="{ACC}" stroke-width="7"/>'
            + poly([(655, 400), (685, 430), (740, 365)], A))


def monitor():
    return (f'<rect x="330" y="150" width="540" height="330" rx="20" {S}/><line x1="600" y1="480" x2="600" y2="545" {S}/><line x1="500" y1="545" x2="700" y2="545" {S}/>'
            + poly([(380, 390), (450, 340), (510, 365), (580, 260), (650, 310), (720, 230), (820, 280)], A)
            + f'<line x1="380" y1="430" x2="820" y2="430" {G}/>')


def p2p():
    def cam(x):
        return f'<rect x="{x}" y="287" width="150" height="100" rx="16" {S}/><circle cx="{x + 75}" cy="337" r="26" {S}/>'
    return (cam(240) + cam(810)
            + f'<line x1="400" y1="337" x2="800" y2="337" stroke="{ACC}" stroke-width="7" stroke-dasharray="4 22" stroke-linecap="round"/>'
            + f'<circle cx="600" cy="200" r="34" {G}/><line x1="420" y1="300" x2="572" y2="218" {G}/><line x1="780" y1="300" x2="628" y2="218" {G}/>')


def multiviewer():
    tri = lambda cx, cy, st: f'<path d="M{cx - 18} {cy - 24} L{cx + 24} {cy} L{cx - 18} {cy + 24} Z" {st}/>'
    return (f'<rect x="300" y="140" width="600" height="395" rx="20" {S}/><line x1="600" y1="140" x2="600" y2="535" {S}/><line x1="300" y1="337" x2="900" y2="337" {S}/>'
            + tri(450, 238, A) + tri(750, 238, S) + tri(450, 436, S) + tri(750, 436, S))


def handoff():
    def doc(x, st):
        return (f'<rect x="{x}" y="200" width="200" height="275" rx="16" {st}/>'
                + "".join(f'<line x1="{x + 40}" y1="{y}" x2="{x + 160}" y2="{y}" {G}/>' for y in (270, 320, 370, 420)))
    return doc(290, S) + doc(710, A) + f'<line x1="530" y1="337" x2="670" y2="337" {S}/>' + poly([(640, 307), (670, 337), (640, 367)])


def multiagent():
    pts = [(380, 220), (820, 220), (600, 500)]
    return ("".join(f'<line x1="600" y1="320" x2="{x}" y2="{y}" {G}/>' for x, y in pts)
            + "".join(f'<circle cx="{x}" cy="{y}" r="52" fill="{BG}" stroke="{INK}" stroke-width="7"/>' for x, y in pts)
            + f'<circle cx="600" cy="320" r="66" fill="{BG}" stroke="{ACC}" stroke-width="7"/>')


def wol():
    return (f'<circle cx="470" cy="337" r="150" {S}/>' + poly([(470, 240), (470, 337), (540, 380)])
            + f'<path d="M742 262 A105 105 0 1 0 858 262" {A}/><line x1="800" y1="215" x2="800" y2="330" {A}/>')


def budget():
    rows = "".join(f'<line x1="330" y1="{y}" x2="870" y2="{y}" {G}/>' for y in (250, 320, 390, 460))
    return (f'<rect x="330" y="160" width="540" height="355" rx="16" {S}/>' + rows
            + f'<line x1="520" y1="160" x2="520" y2="515" {G}/><line x1="700" y1="160" x2="700" y2="515" {G}/>'
            + f'<rect x="700" y="320" width="170" height="70" fill="none" stroke="{ACC}" stroke-width="7"/>')


def jetson():
    pins = "".join(f'<line x1="{x}" y1="505" x2="{x}" y2="545" {S}/>' for x in range(380, 840, 40))
    return (f'<rect x="320" y="170" width="560" height="335" rx="18" {S}/><rect x="500" y="250" width="200" height="175" rx="10" {A}/>'
            + "".join(f'<line x1="{x}" y1="{y1}" x2="{x}" y2="{y2}" {A}/>' for x in (540, 600, 660) for y1, y2 in ((225, 250), (425, 450)))
            + f'<circle cx="390" cy="240" r="16" {G}/><circle cx="810" cy="240" r="16" {G}/>' + pins)


COVERS = {
    "ring-wifi-firmware": ring, "band-ble": band, "ble-radar": radar,
    "otoscope-reading": otoscope, "eeg-meditation": eeg, "healing-sound": sound,
    "mobile-app-os-update": phones, "wearable-mac-monitor": monitor,
    "wifi-camera-p2p": p2p, "mac-multi-viewer": multiviewer,
    "handoff-docs": handoff, "multi-agent-roles": multiagent,
    "wol-scheduler": wol, "budget-automation": budget, "jetson-console": jetson,
}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for slug, draw in COVERS.items():
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 675" width="1200" height="675">'
               f'<rect width="1200" height="675" fill="{BG}"/>{draw()}</svg>\n')
        (OUT / f"{slug}.svg").write_text(svg, encoding="utf-8")
    print(f"{len(COVERS)}개 이미지 -> {OUT}")
