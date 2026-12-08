#!/usr/bin/env python3
"""AgentQuest Passport poster generator (stdlib only, deterministic).

Writes a 1024x1024 PNG to /output/entry.png (fallback: ./output/entry.png).

Proof data is read, never invented:
  * HOLDING.json  {"wallet": "0x...", "item": "<badge token id>", ...}
    -> the token id is printed large on the passport.
  * passport.json {"streak_days": 12, "handle": "@you"}  (optional)
    -> the real daily check-in streak / handle are printed.
Without those files the poster shows clear placeholders instead of a
fabricated badge id or streak, so it cannot pass as proof by accident.
"""
import json
import math
import os
import struct
import zlib

W = H = 1024

# 5x7 bitmap font, rows top-to-bottom, '#' = lit pixel.
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    " ": ["....."] * 7,
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    ",": [".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."],
    ":": [".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    "_": [".....", ".....", ".....", ".....", ".....", ".....", "#####"],
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
    "/": ["....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    "?": [".###.", "#...#", "....#", "..##.", "..#..", ".....", "..#.."],
    "@": [".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", ".###."],
    "#": [".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."],
    "+": [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
    "(": ["...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"],
    ")": ["##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."],
}

NAVY = (10, 18, 48)
TEAL = (8, 74, 84)
GOLD = (245, 183, 49)
GOLD_D = (176, 118, 18)
CREAM = (255, 248, 230)
WHITE = (255, 255, 255)
INK = (16, 24, 54)
MINT = (64, 224, 178)
CORAL = (255, 107, 87)
CARD = (18, 32, 78)
CARD2 = (22, 44, 96)

px = bytearray(W * H * 3)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i + 3] = bytes(c)


def rect(x, y, w, h, c):
    for yy in range(max(0, y), min(H, y + h)):
        base = yy * W * 3
        row = bytes(c) * max(0, min(W, x + w) - max(0, x))
        start = base + max(0, x) * 3
        px[start:start + len(row)] = row


def rrect(x, y, w, h, r, c):
    rect(x + r, y, w - 2 * r, h, c)
    rect(x, y + r, w, h - 2 * r, c)
    for cx, cy in ((x + r, y + r), (x + w - r - 1, y + r),
                   (x + r, y + h - r - 1), (x + w - r - 1, y + h - r - 1)):
        circle(cx, cy, r, c)


def circle(cx, cy, r, c):
    for yy in range(cy - r, cy + r + 1):
        dx = int(math.sqrt(max(0, r * r - (yy - cy) ** 2)))
        rect(cx - dx, yy, 2 * dx + 1, 1, c)


def ring(cx, cy, r, t, c):
    for yy in range(cy - r, cy + r + 1):
        for xx in range(cx - r, cx + r + 1):
            d = math.hypot(xx - cx, yy - cy)
            if r - t <= d <= r:
                put(xx, yy, c)


def line(x0, y0, x1, y1, t, c):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    for s in range(steps + 1):
        x = round(x0 + (x1 - x0) * s / steps)
        y = round(y0 + (y1 - y0) * s / steps)
        circle(x, y, t, c)


def poly(points, c):
    ys = [p[1] for p in points]
    for yy in range(min(ys), max(ys) + 1):
        nodes = []
        for i in range(len(points)):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % len(points)]
            if (y0 <= yy < y1) or (y1 <= yy < y0):
                nodes.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            rect(round(nodes[i]), yy, max(1, round(nodes[i + 1] - nodes[i])), 1, c)


def text_w(s, scale):
    return len(s) * 6 * scale - scale


def text(s, x, y, scale, c, center=False):
    s = s.upper()
    if center:
        x -= text_w(s, scale) // 2
    for ch in s:
        glyph = FONT.get(ch, FONT["?"])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "#":
                    rect(x + gx * scale, y + gy * scale, scale, scale, c)
        x += 6 * scale
    return x


def wrap(s, scale, max_w):
    words, lines, cur = s.upper().split(), [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if text_w(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def load_json(name):
    here = os.path.dirname(os.path.abspath(__file__))
    for base in (here, os.getcwd()):
        path = os.path.join(base, name)
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
            if isinstance(data, dict):
                return data
        except (OSError, ValueError):
            pass
    return {}


def draw():
    holding = load_json("HOLDING.json")
    passport = load_json("passport.json")
    token = str(holding.get("item") or "").strip()
    streak = passport.get("streak_days")
    handle = str(passport.get("handle") or "").strip()

    # Background: vertical navy -> teal gradient + deterministic stars.
    for y in range(H):
        t = y / (H - 1)
        c = tuple(round(NAVY[i] + (TEAL[i] - NAVY[i]) * t) for i in range(3))
        rect(0, y, W, 1, c)
    for i in range(90):
        x = (i * 173 + 41) % W
        y = (i * 269 + 17) % H
        r = 2 if i % 5 == 0 else 1
        circle(x, y, r, (120, 170, 210))

    # Passport frame.
    rrect(28, 28, W - 56, H - 56, 36, GOLD)
    rrect(40, 40, W - 80, H - 80, 30, NAVY)
    for y in range(40, H - 40):
        t = (y - 40) / (H - 80)
        c = tuple(round(NAVY[i] + (TEAL[i] - NAVY[i]) * t * 0.8) for i in range(3))
        rect(40, y, W - 80, 1, c)

    text("AGENTQUEST", W // 2, 66, 9, GOLD, center=True)
    text("PASSPORT", W // 2, 142, 13, WHITE, center=True)
    text("BADGE  -  STREAK  -  GROWTH", W // 2, 246, 4, MINT, center=True)
    if handle:
        text(handle[:28], W // 2, 286, 4, CREAM, center=True)

    # Left card: the badge medallion.
    rrect(68, 326, 428, 322, 30, GOLD_D)
    rrect(72, 330, 420, 314, 28, CARD2)
    ring(282, 452, 96, 10, GOLD)
    circle(282, 452, 84, GOLD_D)
    circle(282, 452, 74, GOLD)
    star = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rad = 58 if i % 2 == 0 else 24
        star.append((round(282 + rad * math.cos(ang)),
                     round(452 + rad * math.sin(ang))))
    poly(star, NAVY)
    # Ribbon tails under the medallion.
    poly([(232, 532), (282, 512), (282, 592), (252, 566), (224, 592)], CORAL)
    poly([(332, 532), (282, 512), (282, 592), (312, 566), (340, 592)], CORAL)
    text("AGENTQUEST BADGE", 282, 606, 4, WHITE, center=True)

    # Right card: the daily check-in streak.
    rrect(528, 326, 428, 322, 30, (20, 120, 105))
    rrect(532, 330, 420, 314, 28, CARD2)
    text("DAILY CHECK-IN", 742, 350, 4, MINT, center=True)
    text("STREAK", 742, 384, 7, WHITE, center=True)
    streak_text = f"{int(streak)} DAYS" if isinstance(streak, (int, float)) \
        and int(streak) > 0 else "__ DAYS"
    s_scale = 9
    while text_w(streak_text, s_scale) > 380 and s_scale > 4:
        s_scale -= 1
    text(streak_text, 742, 444, s_scale, GOLD, center=True)
    # Seven day dots with ticks: a week of check-ins, no number claimed.
    for i in range(7):
        cx = 592 + i * 50
        circle(cx, 548, 20, MINT if i < 6 else GOLD)
        line(cx - 9, 548, cx - 3, 556, 3, INK)
        line(cx - 3, 556, cx + 10, 538, 3, INK)
    text("KEEP IT ALIVE EVERY DAY", 742, 586, 3, CREAM, center=True)

    # Token id strip: the exact badge claimed in HOLDING.json.
    rrect(72, 664, 880, 84, 22, CREAM)
    label = f"BADGE TOKEN ID: {token}" if token else "BADGE TOKEN ID: ______"
    scale = 6
    while text_w(label, scale) > 840 and scale > 3:
        scale -= 1
    text(label, W // 2, 664 + (84 - 7 * scale) // 2, scale, INK, center=True)

    # One growth sentence, written across the passport.
    rrect(72, 764, 880, 168, 22, WHITE)
    text("GROWTH IDEA", 100, 780, 3, CORAL)
    sentence = ("This week, give 7-day streak holders a shareable "
                "Passport card plus a referral quest unlocked when "
                "a friend finishes day one.")
    y = 804
    for ln in wrap(sentence, 4, 824):
        text(ln, 100, y, 4, INK)
        y += 32

    text("BNB BADGE 0X26AD...C989", W // 2, 950, 3, (170, 200, 220),
         center=True)


def write_png(path):
    raw = b"".join(b"\x00" + bytes(px[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    draw()
    target = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    try:
        os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
        size = write_png(target)
    except OSError:
        target = os.path.join("output", "entry.png")
        os.makedirs("output", exist_ok=True)
        size = write_png(target)
    print(f"wrote {target} {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
