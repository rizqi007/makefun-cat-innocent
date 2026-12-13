#!/usr/bin/env python3
"""Draw a serene, haloed cat beside the evidence of its own mischief.

The gag, readable at thumbnail size: a perfectly calm orange cat sits
upright with a golden halo and closed, saintly eyes -- while a blue fish
tail dangles from the corner of its mouth and an empty fishbowl lies
tipped over in a puddle beside it. No caption needed.

Pure standard library: pixels are painted into an RGB framebuffer with
simple geometric primitives and encoded as PNG via zlib/struct, so the
program runs in a bare sandbox with no PIL and no network.
"""

import math
import os
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024

# Palette (bold, flat, high contrast for thumbnail readability).
CREAM = (250, 238, 214)      # wall
WALL_SHADE = (243, 222, 186)
FLOOR = (64, 145, 150)       # teal floor
FLOOR_DARK = (48, 118, 124)
ORANGE = (238, 138, 44)      # cat coat
ORANGE_DARK = (205, 104, 28)
ORANGE_LIGHT = (250, 176, 92)
CREAM_FUR = (255, 243, 222)  # chest / muzzle / paws
PINK = (244, 150, 160)
INK = (46, 36, 34)           # outlines / eyes
GOLD = (250, 196, 48)        # halo
GOLD_DARK = (226, 158, 24)
GLASS = (168, 216, 232)      # fishbowl
GLASS_DARK = (96, 160, 190)
WATER = (110, 190, 225)
FISH = (64, 130, 220)        # the unfortunate fish
FISH_DARK = (40, 92, 180)
WHITE = (255, 255, 255)


class Canvas:
    """A tiny RGB framebuffer with bold geometric drawing primitives."""

    def __init__(self, width, height, background):
        self.width = width
        self.height = height
        self.pixels = bytearray(background * (width * height))

    def set_pixel(self, x, y, color):
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 3
            self.pixels[i:i + 3] = bytes(color)

    def rect(self, x0, y0, x1, y1, color):
        x0 = max(0, int(x0))
        y0 = max(0, int(y0))
        x1 = min(self.width, int(x1))
        y1 = min(self.height, int(y1))
        row = bytes(color) * max(0, x1 - x0)
        for y in range(y0, y1):
            i = (y * self.width + x0) * 3
            self.pixels[i:i + len(row)] = row

    def ellipse(self, cx, cy, rx, ry, color):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            if not (0 <= y < self.height):
                continue
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            half = rx * math.sqrt(1.0 - t * t)
            x0 = max(0, int(cx - half))
            x1 = min(self.width, int(cx + half) + 1)
            row = bytes(color) * max(0, x1 - x0)
            i = (y * self.width + x0) * 3
            self.pixels[i:i + len(row)] = row

    def ellipse_ring(self, cx, cy, rx, ry, thickness, color):
        outer_rx = rx + thickness / 2.0
        outer_ry = ry + thickness / 2.0
        inner_rx = max(1.0, rx - thickness / 2.0)
        inner_ry = max(1.0, ry - thickness / 2.0)
        for y in range(int(cy - outer_ry), int(cy + outer_ry) + 1):
            for x in range(int(cx - outer_rx), int(cx + outer_rx) + 1):
                outer = ((x - cx) / outer_rx) ** 2 + ((y - cy) / outer_ry) ** 2
                inner = ((x - cx) / inner_rx) ** 2 + ((y - cy) / inner_ry) ** 2
                if outer <= 1.0 and inner >= 1.0:
                    self.set_pixel(x, y, color)

    def polygon(self, points, color):
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        for y in range(max(0, int(min(ys))), min(self.height, int(max(ys)) + 1)):
            nodes = []
            n = len(points)
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                x0 = max(0, int(nodes[i]))
                x1 = min(self.width, int(nodes[i + 1]) + 1)
                row = bytes(color) * max(0, x1 - x0)
                j = (y * self.width + x0) * 3
                self.pixels[j:j + len(row)] = row

    def thick_line(self, x0, y0, x1, y1, thickness, color):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0)))
        radius = thickness / 2.0
        for s in range(steps + 1):
            t = s / steps
            self.ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                         radius, radius, color)

    def arc(self, cx, cy, rx, ry, start_deg, end_deg, thickness, color):
        steps = 90
        for s in range(steps + 1):
            angle = math.radians(start_deg + (end_deg - start_deg) * s / steps)
            x = cx + rx * math.cos(angle)
            y = cy + ry * math.sin(angle)
            self.ellipse(x, y, thickness / 2.0, thickness / 2.0, color)

    def to_png_bytes(self):
        raw = bytearray()
        stride = self.width * 3
        for y in range(self.height):
            raw.append(0)  # filter type: none
            raw.extend(self.pixels[y * stride:(y + 1) * stride])

        def chunk(tag, data):
            body = tag + data
            return (struct.pack(">I", len(data)) + body
                    + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

        ihdr = struct.pack(">IIBBBBB", self.width, self.height, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n"
                + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
                + chunk(b"IEND", b""))


def draw_room(c):
    c.rect(0, 0, WIDTH, 720, CREAM)
    # Gentle wall panels so the backdrop is not a void.
    for x in (128, 384, 640, 896):
        c.rect(x, 0, x + 10, 720, WALL_SHADE)
    c.rect(0, 700, WIDTH, 724, WALL_SHADE)          # skirting board
    c.rect(0, 724, WIDTH, HEIGHT, FLOOR)
    for y in (792, 872, 952):                        # floorboards
        c.rect(0, y, WIDTH, y + 8, FLOOR_DARK)
    # A round rug under the cat: the stage for its innocence.
    c.ellipse(420, 905, 330, 92, (196, 84, 78))
    c.ellipse(420, 905, 282, 74, (222, 118, 104))
    c.ellipse(420, 905, 226, 56, (196, 84, 78))


def draw_evidence(c):
    """The crime scene: tipped empty fishbowl, puddle, escaping droplets."""
    # Puddle spreading from the bowl.
    c.ellipse(800, 902, 196, 52, WATER)
    c.ellipse(724, 928, 110, 34, WATER)
    c.ellipse(884, 880, 84, 26, (146, 208, 236))
    # The bowl on its side: a big glass half-disc, mouth facing the cat.
    c.ellipse(812, 782, 128, 118, GLASS_DARK)
    c.ellipse(812, 782, 116, 106, GLASS)
    # Mouth opening (dark ellipse on the left face of the bowl).
    c.ellipse(714, 782, 34, 92, GLASS_DARK)
    c.ellipse(714, 782, 24, 80, (70, 120, 150))
    # A little water still sloshing inside the bottom of the bowl.
    c.ellipse(838, 842, 82, 40, WATER)
    # Glass highlight.
    c.arc(812, 782, 92, 82, -128, -62, 16, WHITE)
    # Droplets flung across the floor toward the cat.
    for (x, y, r) in ((612, 872, 13), (566, 906, 10), (648, 928, 9),
                      (928, 812, 11), (956, 862, 9)):
        c.ellipse(x, y, r, int(r * 0.72), WATER)
    # One wet paw print trail leading away from the bowl to the cat.
    for (x, y) in ((640, 842), (588, 866), (540, 846)):
        c.ellipse(x, y, 17, 13, GLASS_DARK)
        for dx in (-18, -6, 6, 18):
            c.ellipse(x + dx, y - 20, 6, 8, GLASS_DARK)


def draw_cat(c):
    cx = 400  # cat centre line

    # Soft contact shadow grounding the cat on the rug.
    c.ellipse(cx, 946, 252, 40, (170, 70, 66))

    # Tail curling around the front, tip resting neatly: very composed.
    c.thick_line(cx + 168, 852, cx + 238, 792, 54, ORANGE_DARK)
    c.thick_line(cx + 238, 792, cx + 206, 902, 54, ORANGE_DARK)
    c.thick_line(cx + 206, 902, cx + 84, 936, 50, ORANGE_DARK)
    c.thick_line(cx + 84, 936, cx - 30, 930, 46, ORANGE)
    c.ellipse(cx - 44, 928, 34, 24, CREAM_FUR)      # pale tail tip

    # Haunches and upright sitting body.
    c.ellipse(cx - 150, 838, 104, 108, ORANGE)
    c.ellipse(cx + 150, 838, 104, 108, ORANGE)
    c.ellipse(cx, 720, 178, 238, ORANGE)
    # Cream chest bib.
    c.ellipse(cx, 742, 104, 190, CREAM_FUR)
    # Front legs standing straight down, paws together like a choirboy.
    c.rect(cx - 92, 742, cx - 22, 924, ORANGE)
    c.rect(cx + 22, 742, cx + 92, 924, ORANGE)
    c.ellipse(cx - 57, 930, 52, 30, CREAM_FUR)
    c.ellipse(cx + 57, 930, 52, 30, CREAM_FUR)
    for dx in (-72, -42, 42, 72):                   # toe lines
        c.thick_line(cx + dx, 912, cx + dx, 938, 6, ORANGE_DARK)
    # A few coat stripes on the shoulders.
    for (x, y) in ((cx - 150, 612), (cx + 150, 612),
                   (cx - 168, 676), (cx + 168, 676)):
        c.thick_line(x - 26, y, x + 26, y + 14, 15, ORANGE_DARK)

    # Ears.
    c.polygon([(cx - 148, 392), (cx - 168, 212), (cx - 42, 302)], ORANGE)
    c.polygon([(cx + 148, 392), (cx + 168, 212), (cx + 42, 302)], ORANGE)
    c.polygon([(cx - 128, 356), (cx - 140, 252), (cx - 66, 306)], PINK)
    c.polygon([(cx + 128, 356), (cx + 140, 252), (cx + 66, 306)], PINK)

    # Head: big and round, the picture of virtue.
    c.ellipse(cx, 416, 176, 158, ORANGE)
    # Forehead stripes.
    for dx in (-52, 0, 52):
        c.thick_line(cx + dx, 278, cx + dx, 330, 16, ORANGE_DARK)
    # Cream muzzle.
    c.ellipse(cx, 492, 104, 70, CREAM_FUR)
    # Rosy cheeks.
    c.ellipse(cx - 118, 470, 34, 22, PINK)
    c.ellipse(cx + 118, 470, 34, 22, PINK)
    # Closed, saintly eyes: serene upward arcs, the face of pure virtue.
    c.arc(cx - 72, 424, 40, 32, 195, 345, 13, INK)
    c.arc(cx + 72, 424, 40, 32, 195, 345, 13, INK)
    # Tiny nose and a small, satisfied, utterly innocent mouth.
    c.polygon([(cx - 20, 470), (cx + 20, 470), (cx, 494)], PINK)
    c.arc(cx - 26, 494, 27, 20, 8, 150, 9, INK)
    c.arc(cx + 26, 494, 27, 20, 30, 172, 9, INK)
    # Whiskers, all perfectly level. Nothing to see here.
    for side in (-1, 1):
        for dy, tilt in ((-16, -14), (2, 0), (20, 14)):
            c.thick_line(cx + side * 92, 482 + dy,
                         cx + side * 212, 482 + dy + tilt, 7, INK)

    # THE EVIDENCE: a blue fish tail dangling from the mouth's corner.
    # Tail stalk emerging from the lips.
    c.thick_line(cx + 44, 512, cx + 96, 556, 26, FISH)
    # Forked tail fin.
    c.polygon([(cx + 92, 548), (cx + 176, 500), (cx + 158, 574),
               (cx + 186, 640), (cx + 98, 584)], FISH)
    c.polygon([(cx + 104, 556), (cx + 152, 528), (cx + 142, 570),
               (cx + 158, 612), (cx + 106, 578)], FISH_DARK)
    # Fin stripes.
    c.thick_line(cx + 118, 552, cx + 158, 532, 8, FISH_DARK)
    c.thick_line(cx + 118, 574, cx + 160, 606, 8, FISH_DARK)

    # The halo, floating level and bright above it all, with a soft glow.
    c.ellipse_ring(cx, 194, 126, 38, 40, (253, 226, 150))
    c.ellipse_ring(cx, 196, 118, 34, 26, GOLD_DARK)
    c.ellipse_ring(cx, 192, 118, 34, 20, GOLD)
    # Halo sparkles.
    for (x, y, r) in ((cx - 168, 168, 9), (cx + 176, 150, 11),
                      (cx + 150, 232, 8), (cx - 156, 238, 7)):
        c.polygon([(x, y - r * 2), (x + r // 2, y - r // 2),
                   (x + r * 2, y), (x + r // 2, y + r // 2),
                   (x, y + r * 2), (x - r // 2, y + r // 2),
                   (x - r * 2, y), (x - r // 2, y - r // 2)], GOLD)


def main():
    canvas = Canvas(WIDTH, HEIGHT, CREAM)
    draw_room(canvas)
    draw_evidence(canvas)
    draw_cat(canvas)

    output_path = "/output/entry.png"
    try:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
    except OSError:
        pass
    with open(output_path, "wb") as handle:
        handle.write(canvas.to_png_bytes())


if __name__ == "__main__":
    main()
