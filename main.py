"""A wordless Christmas Eve picture: Santa's reindeer caught napping.

Draws one 1024x1024 PNG with nothing but the standard library.
The reindeer is fast asleep in the snow, head on a gift sack, one
harness strap on and the other dangling loose with its bells, while
the loaded sleigh waits behind and Santa stands hands-on-hips.
No letters or numbers anywhere: sleep is shown with rising bubbles.
"""
import math
import os
import struct
import zlib

W = 1024
H = 1024
SS = 2  # supersampling factor for smooth edges
SW = W * SS
SH = H * SS

# palette: deep night, warm browns and reds, pale snow
SKY_TOP = (16, 24, 64)
SKY_LOW = (52, 74, 138)
MOON = (250, 240, 205)
MOON_SHADE = (232, 216, 170)
STAR = (255, 248, 220)
PINE_DARK = (18, 52, 58)
PINE = (24, 78, 70)
SNOW = (238, 244, 252)
SNOW_SHADE = (196, 214, 238)
SNOW_DEEP = (168, 192, 226)
FUR = (166, 104, 62)
FUR_DARK = (128, 76, 42)
FUR_LIGHT = (222, 178, 128)
CREAM = (246, 226, 190)
ANTLER = (110, 72, 44)
HOOF = (74, 48, 36)
NOSE = (232, 48, 56)
NOSE_GLOW = (255, 120, 110)
RED = (196, 36, 44)
RED_DARK = (150, 24, 36)
GOLD = (244, 188, 72)
GOLD_DARK = (196, 140, 40)
LEATHER = (120, 62, 34)
SKIN = (250, 204, 168)
WHITE = (252, 250, 246)
GREEN_GIFT = (46, 150, 96)
TEAL_GIFT = (44, 140, 168)
PURPLE_GIFT = (128, 84, 180)
PINK = (244, 150, 170)
OUTLINE = (46, 30, 40)


class Canvas:
    def __init__(self):
        self.px = bytearray(SW * SH * 3)

    def blend(self, x, y, color, alpha=1.0):
        if 0 <= x < SW and 0 <= y < SH:
            i = (y * SW + x) * 3
            if alpha >= 1.0:
                self.px[i] = color[0]
                self.px[i + 1] = color[1]
                self.px[i + 2] = color[2]
            else:
                a = alpha
                b = 1.0 - a
                self.px[i] = int(color[0] * a + self.px[i] * b)
                self.px[i + 1] = int(color[1] * a + self.px[i + 1] * b)
                self.px[i + 2] = int(color[2] * a + self.px[i + 2] * b)

    def gradient_sky(self):
        for y in range(SH):
            t = y / SH
            # ease so the horizon stays luminous
            t = t * t * 0.55 + t * 0.45
            r = int(SKY_TOP[0] + (SKY_LOW[0] - SKY_TOP[0]) * t)
            g = int(SKY_TOP[1] + (SKY_LOW[1] - SKY_TOP[1]) * t)
            b = int(SKY_TOP[2] + (SKY_LOW[2] - SKY_TOP[2]) * t)
            row = bytes((r, g, b)) * SW
            start = y * SW * 3
            self.px[start:start + SW * 3] = row

    def ellipse(self, cx, cy, rx, ry, color, rot=0.0, alpha=1.0):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        reach = max(rx, ry) + 2
        x0 = max(0, int(cx - reach))
        x1 = min(SW - 1, int(cx + reach))
        y0 = max(0, int(cy - reach))
        y1 = min(SH - 1, int(cy + reach))
        cosr = math.cos(rot)
        sinr = math.sin(rot)
        for y in range(y0, y1 + 1):
            dy = y - cy
            for x in range(x0, x1 + 1):
                dx = x - cx
                u = (dx * cosr + dy * sinr) / rx
                v = (-dx * sinr + dy * cosr) / ry
                if u * u + v * v <= 1.0:
                    self.blend(x, y, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, 0.0, alpha)

    def ring(self, cx, cy, r, width, color, alpha=1.0):
        cx, cy, r, width = cx * SS, cy * SS, r * SS, width * SS
        reach = r + width
        x0 = max(0, int(cx - reach))
        x1 = min(SW - 1, int(cx + reach))
        y0 = max(0, int(cy - reach))
        y1 = min(SH - 1, int(cy + reach))
        lo = (r - width) ** 2
        hi = (r + width) ** 2
        for y in range(y0, y1 + 1):
            dy = y - cy
            for x in range(x0, x1 + 1):
                d2 = (x - cx) ** 2 + dy * dy
                if lo <= d2 <= hi:
                    self.blend(x, y, color, alpha)

    def poly(self, points, color, alpha=1.0):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        y0 = max(0, int(min(ys)))
        y1 = min(SH - 1, int(max(ys)))
        n = len(pts)
        for y in range(y0, y1 + 1):
            nodes = []
            for i in range(n):
                x_a, y_a = pts[i]
                x_b, y_b = pts[(i + 1) % n]
                if (y_a <= y < y_b) or (y_b <= y < y_a):
                    nodes.append(x_a + (y - y_a) * (x_b - x_a) / (y_b - y_a))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                xa = max(0, int(nodes[i]))
                xb = min(SW - 1, int(nodes[i + 1]))
                for x in range(xa, xb + 1):
                    self.blend(x, y, color, alpha)

    def capsule(self, p1, p2, width, color, alpha=1.0):
        x1, y1 = p1[0] * SS, p1[1] * SS
        x2, y2 = p2[0] * SS, p2[1] * SS
        w = width * SS / 2.0
        x0 = max(0, int(min(x1, x2) - w - 2))
        x1b = min(SW - 1, int(max(x1, x2) + w + 2))
        y0 = max(0, int(min(y1, y2) - w - 2))
        y1b = min(SH - 1, int(max(y1, y2) + w + 2))
        dx = x2 - x1
        dy = y2 - y1
        length2 = dx * dx + dy * dy or 1.0
        w2 = w * w
        for y in range(y0, y1b + 1):
            for x in range(x0, x1b + 1):
                t = ((x - x1) * dx + (y - y1) * dy) / length2
                t = 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)
                ex = x1 + t * dx - x
                ey = y1 + t * dy - y
                if ex * ex + ey * ey <= w2:
                    self.blend(x, y, color, alpha)

    def path(self, points, width, color, alpha=1.0):
        for i in range(len(points) - 1):
            self.capsule(points[i], points[i + 1], width, color, alpha)

    def curve(self, p1, ctrl, p2, width, color, alpha=1.0, steps=28):
        pts = []
        for i in range(steps + 1):
            t = i / steps
            mt = 1.0 - t
            x = mt * mt * p1[0] + 2 * mt * t * ctrl[0] + t * t * p2[0]
            y = mt * mt * p1[1] + 2 * mt * t * ctrl[1] + t * t * p2[1]
            pts.append((x, y))
        self.path(pts, width, color, alpha)

    def sparkle(self, cx, cy, r, color, alpha=1.0):
        pts = []
        for i in range(8):
            ang = i * math.pi / 4.0
            rad = r if i % 2 == 0 else r * 0.32
            pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
        self.poly(pts, color, alpha)


def outlined_ellipse(c, cx, cy, rx, ry, color, rot=0.0, edge=5):
    c.ellipse(cx, cy, rx + edge, ry + edge, OUTLINE, rot)
    c.ellipse(cx, cy, rx, ry, color, rot)


def gift(c, cx, cy, w, h, box, ribbon, rot=0.0):
    cosr = math.cos(rot)
    sinr = math.sin(rot)

    def pt(dx, dy):
        return (cx + dx * cosr - dy * sinr, cy + dx * sinr + dy * cosr)

    hw, hh = w / 2.0, h / 2.0
    c.poly([pt(-hw - 4, -hh - 4), pt(hw + 4, -hh - 4),
            pt(hw + 4, hh + 4), pt(-hw - 4, hh + 4)], OUTLINE)
    c.poly([pt(-hw, -hh), pt(hw, -hh), pt(hw, hh), pt(-hw, hh)], box)
    c.poly([pt(-7, -hh), pt(7, -hh), pt(7, hh), pt(-7, hh)], ribbon)
    c.poly([pt(-hw, -6), pt(hw, -6), pt(hw, 6), pt(-hw, 6)], ribbon)
    # bow loops
    for side in (-1, 1):
        bx, by = pt(side * 16, -hh - 8)
        c.ellipse(bx, by, 17, 9, ribbon, rot + side * 0.6)


def pine(c, cx, base, height, color):
    w = height * 0.34
    c.poly([(cx - 8, base), (cx + 8, base), (cx + 6, base - height * 0.16),
            (cx - 6, base - height * 0.16)], LEATHER)
    for i in range(3):
        tier_base = base - height * (0.10 + 0.24 * i)
        tier_top = base - height * (0.48 + 0.24 * i)
        tier_w = w * (1.0 - 0.24 * i)
        c.poly([(cx - tier_w, tier_base), (cx + tier_w, tier_base),
                (cx, tier_top)], color)
    c.circle(cx, base - height * 0.99, 5, SNOW)


def bell(c, cx, cy, r=13):
    c.circle(cx, cy, r + 3, OUTLINE)
    c.circle(cx, cy, r, GOLD)
    c.circle(cx - r * 0.35, cy - r * 0.35, r * 0.32, (255, 232, 160))
    c.capsule((cx - r * 0.7, cy + r * 0.45), (cx + r * 0.7, cy + r * 0.45),
              4, GOLD_DARK)
    c.circle(cx, cy + r * 0.62, 3.5, OUTLINE)


def antler(c, base, lean, scale=1.0):
    # main beam sweeping up and back, with three tines
    bx, by = base
    beam = [(bx, by),
            (bx + lean * 26 * scale, by - 74 * scale),
            (bx + lean * 66 * scale, by - 138 * scale),
            (bx + lean * 118 * scale, by - 178 * scale)]
    c.path(beam, 17 * scale, OUTLINE)
    c.path(beam, 11 * scale, ANTLER)
    tines = [
        ((bx + lean * 18 * scale, by - 52 * scale),
         (bx - lean * 34 * scale, by - 96 * scale)),
        ((bx + lean * 52 * scale, by - 118 * scale),
         (bx + lean * 30 * scale, by - 182 * scale)),
        ((bx + lean * 92 * scale, by - 158 * scale),
         (bx + lean * 104 * scale, by - 224 * scale)),
    ]
    for p1, p2 in tines:
        c.capsule(p1, p2, 13 * scale, OUTLINE)
        c.capsule(p1, p2, 8 * scale, ANTLER)


def draw_scene(c):
    c.gradient_sky()

    # stars, fixed pattern so the picture is deterministic
    star_field = [
        (60, 70, 3), (210, 46, 2), (330, 92, 3), (470, 54, 2), (590, 110, 3),
        (700, 48, 2), (820, 96, 3), (940, 60, 2), (980, 180, 3), (880, 230, 2),
        (760, 180, 2), (640, 210, 3), (520, 160, 2), (410, 200, 2), (300, 170, 3),
        (90, 300, 2), (960, 320, 2), (560, 280, 2), (450, 300, 2), (720, 290, 2),
    ]
    for x, y, r in star_field:
        c.circle(x, y, r + 4, STAR, 0.25)
        c.circle(x, y, r, STAR)
    for x, y, r in [(392, 130, 16), (862, 150, 13), (150, 420, 11), (660, 330, 10)]:
        c.sparkle(x, y, r, STAR, 0.9)

    # big warm moon, top left
    c.circle(158, 152, 92, MOON)
    c.circle(126, 122, 16, MOON_SHADE, 0.7)
    c.circle(196, 188, 12, MOON_SHADE, 0.7)
    c.circle(178, 108, 9, MOON_SHADE, 0.6)

    # distant pines along the horizon
    for cx, base, height in [(36, 640, 300), (120, 626, 220), (906, 620, 260),
                             (978, 648, 330), (838, 612, 190)]:
        pine(c, cx, base, height, PINE_DARK)

    # decorated tree, left, kept small so the joke stays centre stage
    pine(c, 96, 700, 330, PINE)
    for x, y, col in [(78, 560, NOSE), (112, 596, GOLD), (66, 626, TEAL_GIFT),
                      (124, 652, PINK), (88, 664, GOLD), (104, 528, PINK)]:
        c.circle(x, y, 9, col, 0.35)
        c.circle(x, y, 5.5, col)
    c.sparkle(96, 356, 20, GOLD)

    # snow ground: two overlapping hills
    c.ellipse(240, 1010, 620, 330, SNOW_SHADE)
    c.ellipse(820, 1040, 640, 350, SNOW)
    c.ellipse(512, 1080, 760, 330, SNOW)
    # soft drifts and sparkle
    for cx, cy, rx in [(180, 900, 150), (560, 948, 190), (880, 900, 150)]:
        c.ellipse(cx, cy, rx, 30, SNOW_SHADE, 0, 0.55)
    for x, y in [(140, 830), (330, 960), (640, 880), (920, 820), (760, 960),
                 (470, 840), (240, 760)]:
        c.sparkle(x, y, 8, WHITE, 0.85)

    # ---- the waiting sleigh, back right, piled with gifts ----
    # warm glow so the sleigh reads against the night
    c.ellipse(800, 560, 240, 190, (255, 196, 110), 0, 0.16)
    # runners
    c.curve((612, 716), (760, 748), (952, 706), 13, OUTLINE)
    c.curve((612, 716), (760, 748), (952, 706), 8, GOLD)
    c.curve((640, 742), (790, 772), (940, 736), 11, OUTLINE)
    c.curve((640, 742), (790, 772), (940, 736), 7, GOLD_DARK)
    for x in (668, 786, 896):
        c.capsule((x, 716), (x - 8, 652), 12, OUTLINE)
        c.capsule((x, 716), (x - 8, 652), 7, GOLD_DARK)
    # sleigh body with a curled front
    body = [(624, 560), (700, 622), (842, 636), (936, 596), (962, 516),
            (922, 500), (900, 556), (820, 584), (706, 578), (648, 528)]
    c.poly([(x, y + 7) for x, y in body], OUTLINE)
    c.poly(body, RED)
    c.poly([(648, 528), (706, 578), (820, 584), (900, 556), (922, 500),
            (962, 516), (936, 560), (840, 606), (712, 600), (640, 552)],
           RED_DARK)
    # gold trim along the top edge and a curl at the prow
    c.path([(648, 528), (706, 578), (820, 584), (900, 556), (922, 500)],
           13, GOLD)
    c.ring(940, 500, 30, 9, OUTLINE)
    c.ring(940, 500, 30, 6, GOLD)
    c.circle(940, 500, 8, GOLD)
    # gift pile spilling over the top
    gift(c, 664, 512, 100, 86, GREEN_GIFT, GOLD, -0.10)
    gift(c, 866, 492, 112, 94, TEAL_GIFT, PINK, 0.07)
    gift(c, 828, 404, 94, 80, PURPLE_GIFT, GOLD, -0.05)
    gift(c, 922, 424, 74, 64, RED, CREAM, 0.14)
    # a teddy peeking from the pile: ears, head, muzzle
    c.circle(636, 420, 16, FUR_DARK)
    c.circle(682, 420, 16, FUR_DARK)
    c.circle(659, 448, 32, FUR)
    c.ellipse(659, 461, 16, 11, CREAM)
    c.circle(648, 442, 4.5, OUTLINE)
    c.circle(670, 442, 4.5, OUTLINE)
    c.ellipse(659, 455, 7, 5, OUTLINE)

    # ---- Santa, standing by the sleigh, hands on hips ----
    sx = 752
    # boots and legs
    c.capsule((sx - 26, 742), (sx - 30, 806), 30, OUTLINE)
    c.capsule((sx + 26, 742), (sx + 34, 806), 30, OUTLINE)
    c.capsule((sx - 26, 742), (sx - 30, 800), 22, RED_DARK)
    c.capsule((sx + 26, 742), (sx + 34, 800), 22, RED_DARK)
    c.ellipse(sx - 40, 812, 30, 13, OUTLINE)
    c.ellipse(sx + 44, 812, 30, 13, OUTLINE)
    # round belly in a red coat with white trim and a black belt
    outlined_ellipse(c, sx, 656, 74, 104, RED)
    c.ellipse(sx, 716, 62, 34, WHITE)
    c.poly([(sx - 70, 668), (sx + 70, 668), (sx + 66, 700), (sx - 66, 700)],
           OUTLINE)
    c.poly([(sx - 24, 672), (sx + 24, 672), (sx + 24, 696), (sx - 24, 696)],
           GOLD)
    c.poly([(sx - 14, 678), (sx + 14, 678), (sx + 14, 690), (sx - 14, 690)],
           OUTLINE)
    c.capsule((sx, 566), (sx, 664), 20, WHITE)
    # arms akimbo: elbows out, mittens on hips
    for side in (-1, 1):
        shoulder = (sx + side * 62, 592)
        elbow = (sx + side * 118, 648)
        hand = (sx + side * 66, 692)
        c.path([shoulder, elbow, hand], 40, OUTLINE)
        c.path([shoulder, elbow, hand], 31, RED)
        c.circle(hand[0], hand[1], 21, OUTLINE)
        c.circle(hand[0], hand[1], 17, WHITE)
    # pocket watch dangling from the belt: time is ticking, no numerals
    c.curve((sx + 44, 696), (sx + 96, 726), (sx + 92, 772), 5, GOLD_DARK)
    c.circle(sx + 92, 792, 24, OUTLINE)
    c.circle(sx + 92, 792, 20, GOLD)
    c.circle(sx + 92, 792, 15, WHITE)
    c.capsule((sx + 92, 792), (sx + 92, 780), 4, OUTLINE)
    c.capsule((sx + 92, 792), (sx + 101, 797), 4, OUTLINE)
    # head: beard first, then face, hat flopped sideways
    outlined_ellipse(c, sx, 520, 58, 66, WHITE)
    c.ellipse(sx, 500, 44, 40, SKIN)
    c.circle(sx - 30, 516, 13, PINK, 0.75)
    c.circle(sx + 30, 516, 13, PINK, 0.75)
    c.ellipse(sx, 518, 12, 10, (244, 170, 140))
    # raised eyebrows and a sideways glance at the reindeer
    c.capsule((sx - 30, 486), (sx - 10, 480), 7, WHITE)
    c.capsule((sx + 12, 480), (sx + 32, 486), 7, WHITE)
    c.circle(sx - 22, 496, 5, OUTLINE)
    c.circle(sx + 14, 496, 5, OUTLINE)
    # moustache over a flat, unimpressed mouth
    c.ellipse(sx - 18, 534, 22, 10, WHITE, 0.35)
    c.ellipse(sx + 18, 534, 22, 10, WHITE, -0.35)
    c.capsule((sx - 12, 550), (sx + 12, 550), 5, (150, 84, 70))
    # hat
    c.poly([(sx - 52, 472), (sx + 52, 472), (sx + 78, 392), (sx + 30, 430),
            (sx - 30, 442)], OUTLINE)
    c.poly([(sx - 46, 468), (sx + 46, 468), (sx + 70, 398), (sx + 28, 432),
            (sx - 28, 440)], RED)
    c.ellipse(sx, 470, 56, 16, WHITE)
    c.circle(sx + 76, 390, 19, OUTLINE)
    c.circle(sx + 76, 390, 16, WHITE)

    # ---- the reindeer, huge in the foreground, fast asleep ----
    # soft shadow where the body meets the snow
    c.ellipse(400, 872, 330, 58, SNOW_DEEP, 0, 0.65)
    # gift sack used as a pillow, squashed under the head
    outlined_ellipse(c, 196, 822, 132, 74, GREEN_GIFT, -0.06)
    c.ellipse(196, 800, 116, 52, (64, 170, 112), -0.06)
    c.path([(110, 780), (196, 842), (286, 786)], 12, GOLD)
    gift(c, 120, 742, 62, 52, PURPLE_GIFT, GOLD, -0.18)
    # far legs, darker, tucked along the snow
    c.path([(520, 806), (640, 852), (742, 846)], 52, OUTLINE)
    c.path([(520, 806), (640, 852), (742, 846)], 42, FUR_DARK)
    c.ellipse(762, 844, 34, 22, HOOF, -0.1)
    # body lying on its side, breathing-round belly
    outlined_ellipse(c, 428, 700, 292, 168, FUR, -0.07)
    c.ellipse(452, 762, 224, 104, FUR_LIGHT, -0.07)
    c.ellipse(330, 640, 150, 84, (182, 122, 76), -0.18)
    # fluffy tail at the back, one pale puff
    c.circle(698, 600, 34, OUTLINE)
    c.circle(698, 600, 28, CREAM)
    c.circle(714, 580, 20, CREAM)
    # near hind leg kicked up in the air, hoof flopped: deep sleep
    c.path([(596, 724), (676, 628), (648, 526)], 66, OUTLINE)
    c.path([(596, 724), (676, 628), (648, 526)], 54, FUR)
    c.path([(648, 526), (672, 478)], 44, OUTLINE)
    c.path([(648, 526), (672, 478)], 35, FUR_LIGHT)
    c.ellipse(684, 460, 30, 40, OUTLINE, 0.5)
    c.ellipse(684, 460, 24, 34, HOOF, 0.5)
    c.capsule((672, 440), (698, 478), 5, OUTLINE)
    # front leg draped over the belly, hoof dangling limp
    c.path([(300, 742), (392, 820), (486, 828)], 58, OUTLINE)
    c.path([(300, 742), (392, 820), (486, 828)], 47, FUR)
    c.ellipse(512, 826, 34, 24, OUTLINE, 0.15)
    c.ellipse(512, 826, 28, 19, HOOF, 0.15)
    c.capsule((506, 810), (518, 842), 5, OUTLINE)

    # neck rolling into the head resting on the sack
    c.path([(268, 652), (214, 716)], 128, OUTLINE)
    c.path([(268, 652), (214, 716)], 112, FUR)
    # antlers first so the head overlaps their bases
    antler(c, (238, 612), -1, 1.0)
    antler(c, (292, 600), 1, 0.88)
    # ear flopped flat against the sack
    c.ellipse(300, 676, 52, 24, OUTLINE, 0.55)
    c.ellipse(300, 676, 44, 18, FUR_DARK, 0.55)
    c.ellipse(302, 678, 30, 10, PINK, 0.55)
    # head on its side, cheek squashed into the pillow
    outlined_ellipse(c, 226, 700, 118, 92, FUR, 0.42)
    c.ellipse(196, 742, 84, 56, FUR_LIGHT, 0.42)
    # long muzzle pointing down-left, lips parted in a snore
    outlined_ellipse(c, 128, 776, 74, 48, CREAM, 0.42)
    c.ellipse(96, 806, 30, 18, (120, 62, 62), 0.42)
    c.ellipse(92, 800, 20, 10, PINK, 0.42)
    # the famous glowing nose, dimmed to a sleepy ember
    c.circle(72, 742, 46, NOSE_GLOW, 0.35)
    c.circle(72, 742, 30, OUTLINE)
    c.circle(72, 742, 25, NOSE)
    c.circle(62, 732, 8, (255, 190, 180))
    # closed eye: one blissful curved line, plus a rosy cheek
    c.curve((196, 688), (226, 706), (256, 690), 8, OUTLINE)
    c.circle(252, 736, 20, PINK, 0.55)
    # forelock tuft between the antlers
    c.ellipse(258, 612, 44, 26, FUR_DARK, -0.2)
    c.ellipse(238, 600, 30, 20, FUR_DARK, 0.3)

    # ---- harness, half on: the whole joke in two straps ----
    # strap one: buckled round the chest, bells in a neat row
    c.curve((330, 560), (268, 700), (348, 838), 34, OUTLINE)
    c.curve((330, 560), (268, 700), (348, 838), 26, RED)
    for x, y in [(306, 622), (292, 688), (306, 756)]:
        bell(c, x, y, 14)
    # strap two: unbuckled, sliding off the belly and pooling in the snow
    c.curve((470, 842), (540, 900), (640, 902), 30, OUTLINE)
    c.curve((470, 842), (540, 900), (640, 902), 22, RED_DARK)
    c.ellipse(676, 900, 52, 20, OUTLINE)
    c.ellipse(676, 900, 44, 14, RED)
    c.ellipse(676, 900, 26, 7, SNOW)
    for x, y in [(540, 894), (606, 904), (700, 886)]:
        bell(c, x, y, 13)
    # open buckle glinting at the loose end
    c.ring(452, 836, 17, 6, OUTLINE)
    c.ring(452, 836, 17, 4, GOLD)
    # slack reins drooping from the collar all the way to the sleigh
    c.curve((322, 580), (470, 760), (640, 620), 10, OUTLINE)
    c.curve((322, 580), (470, 760), (640, 620), 6, LEATHER)
    c.curve((330, 606), (500, 826), (648, 648), 9, OUTLINE)
    c.curve((330, 606), (500, 826), (648, 648), 5, LEATHER)

    # sleep bubbles rising from the nose, biggest holding a crescent
    for cx, cy, r in [(52, 676, 13), (78, 622, 19), (118, 556, 27)]:
        c.circle(cx, cy, r, (210, 232, 255), 0.30)
        c.ring(cx, cy, r, 3, (225, 240, 255), 0.85)
        c.circle(cx - r * 0.35, cy - r * 0.35, r * 0.22, WHITE, 0.9)
    c.circle(118, 556, 13, GOLD)
    c.circle(126, 550, 11, (96, 116, 170))

    # falling snow, a few soft flakes in front
    flakes = [(240, 300, 6), (430, 420, 5), (560, 240, 6), (760, 380, 5),
              (920, 460, 6), (340, 520, 5), (120, 520, 5), (660, 470, 4),
              (860, 300, 5), (500, 600, 4)]
    for x, y, r in flakes:
        c.circle(x, y, r, WHITE, 0.75)


def downsample(c):
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * SW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += c.px[i]
                    g += c.px[i + 1]
                    b += c.px[i + 2]
            n = SS * SS
            o = (y * W + x) * 3
            out[o] = r // n
            out[o + 1] = g // n
            out[o + 2] = b // n
    return out


def write_png(path, rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw.extend(rgb[y * stride:(y + 1) * stride])

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    canvas = Canvas()
    draw_scene(canvas)
    rgb = downsample(canvas)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), rgb)


if __name__ == "__main__":
    main()
