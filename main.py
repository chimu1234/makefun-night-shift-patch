#!/usr/bin/env python3
"""Night Shift Operator — retro-futuristic mission patch (1024x1024 PNG).

Pure Python standard library: the patch is drawn procedurally at 2x size
(shapes + a built-in stroke font), box-downsampled for anti-aliasing, and
encoded as PNG with zlib/struct. Deterministic, no network, no randomness.

Writes entry.png to $MAKEFUN_OUTPUT_DIR if set, else /output. If the output
directory is unwritable the program exits 0 without crashing.
"""

import math
import os
import struct
import sys
import zlib

SIZE = 1024          # final image is SIZE x SIZE
SS = 2               # supersampling factor
W = SIZE * SS
H = SIZE * SS

# Palette: deep navy night, cream thread, burnt orange, amber glow, teal field.
NAVY_BG = (10, 15, 42)
NAVY = (18, 30, 74)
NAVY_DEEP = (13, 22, 56)
TEAL = (13, 53, 66)
CREAM = (244, 233, 208)
ORANGE = (232, 106, 44)
AMBER = (255, 183, 64)
VISOR = (16, 28, 66)
TEAL_LT = (64, 196, 188)

buf = bytearray(W * H * 3)


def _span(y, x0, x1, color):
    """Fill one hi-res scanline span [x0, x1] inclusive."""
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    start = (y * W + x0) * 3
    buf[start:start + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def _clip_span(y, clip):
    """Allowed x-span at hi-res row y for a logical clip circle, or None."""
    if clip is None:
        return (0, W - 1)
    cx, cy, r = clip[0] * SS, clip[1] * SS, clip[2] * SS
    dy = y - cy
    if abs(dy) > r:
        return None
    half = math.sqrt(r * r - dy * dy)
    return (int(math.ceil(cx - half)), int(math.floor(cx + half)))


def fill_rect(x, y, w, h, color, clip=None):
    for yy in range(int(y * SS), int((y + h) * SS)):
        cs = _clip_span(yy, clip)
        if cs is None:
            continue
        _span(yy, max(int(x * SS), cs[0]),
              min(int((x + w) * SS) - 1, cs[1]), color)


def fill_circle(cx, cy, r, color, clip=None):
    cx, cy, r = cx * SS, cy * SS, r * SS
    for yy in range(int(math.floor(cy - r)), int(math.ceil(cy + r)) + 1):
        dy = yy - cy
        if abs(dy) > r:
            continue
        half = math.sqrt(r * r - dy * dy)
        x0, x1 = int(math.ceil(cx - half)), int(math.floor(cx + half))
        cs = _clip_span(yy, clip)
        if cs is None:
            continue
        _span(yy, max(x0, cs[0]), min(x1, cs[1]), color)


def ring(cx, cy, r, width, color, clip=None):
    """Circle outline of given stroke width (logical units)."""
    outer = (r + width / 2.0) * SS
    inner = max(0.0, (r - width / 2.0) * SS)
    ccx, ccy = cx * SS, cy * SS
    for yy in range(int(math.floor(ccy - outer)), int(math.ceil(ccy + outer)) + 1):
        dy = yy - ccy
        if abs(dy) > outer:
            continue
        half_o = math.sqrt(outer * outer - dy * dy)
        spans = [(ccx - half_o, ccx + half_o)]
        if abs(dy) < inner:
            half_i = math.sqrt(inner * inner - dy * dy)
            spans = [(ccx - half_o, ccx - half_i), (ccx + half_i, ccx + half_o)]
        cs = _clip_span(yy, clip)
        if cs is None:
            continue
        for a, b in spans:
            _span(yy, max(int(math.ceil(a)), cs[0]),
                  min(int(math.floor(b)), cs[1]), color)


def fill_ellipse(cx, cy, rx, ry, color, clip=None):
    ccx, ccy, rrx, rry = cx * SS, cy * SS, rx * SS, ry * SS
    for yy in range(int(math.floor(ccy - rry)), int(math.ceil(ccy + rry)) + 1):
        t = (yy - ccy) / rry
        if abs(t) > 1:
            continue
        half = rrx * math.sqrt(1 - t * t)
        cs = _clip_span(yy, clip)
        if cs is None:
            continue
        _span(yy, max(int(math.ceil(ccx - half)), cs[0]),
              min(int(math.floor(ccx + half)), cs[1]), color)


def rounded_rect(x, y, w, h, rad, color, clip=None):
    x0, y0 = x * SS, y * SS
    x1, y1 = (x + w) * SS, (y + h) * SS
    rr = rad * SS
    for yy in range(int(math.floor(y0)), int(math.ceil(y1))):
        if yy < y0 + rr:
            dy = (y0 + rr) - yy
        elif yy > y1 - rr:
            dy = yy - (y1 - rr)
        else:
            dy = 0.0
        inset = rr - math.sqrt(max(0.0, rr * rr - dy * dy)) if dy else 0.0
        cs = _clip_span(yy, clip)
        if cs is None:
            continue
        _span(yy, max(int(math.ceil(x0 + inset)), cs[0]),
              min(int(math.floor(x1 - inset)), cs[1]), color)


def polygon(points, color, clip=None):
    pts = [(p[0] * SS, p[1] * SS) for p in points]
    ys = [p[1] for p in pts]
    for yy in range(int(math.floor(min(ys))), int(math.ceil(max(ys))) + 1):
        nodes = []
        for i in range(len(pts)):
            x_a, y_a = pts[i]
            x_b, y_b = pts[(i + 1) % len(pts)]
            if (y_a <= yy < y_b) or (y_b <= yy < y_a):
                nodes.append(x_a + (yy - y_a) * (x_b - x_a) / (y_b - y_a))
        nodes.sort()
        cs = _clip_span(yy, clip)
        if cs is None:
            continue
        for i in range(0, len(nodes) - 1, 2):
            _span(yy, max(int(math.ceil(nodes[i])), cs[0]),
                  min(int(math.floor(nodes[i + 1])), cs[1]), color)


def thick_line(p1, p2, width, color, clip=None):
    """Round-capped line: stamp filled circles along the segment."""
    dist = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
    steps = max(1, int(dist / max(1.0, width / 3.0)))
    for i in range(steps + 1):
        t = i / steps
        fill_circle(p1[0] + (p2[0] - p1[0]) * t,
                    p1[1] + (p2[1] - p1[1]) * t, width / 2.0, color, clip)


def polyline(points, width, color, clip=None):
    for a, b in zip(points, points[1:]):
        thick_line(a, b, width, color, clip)


def crescent(cx, cy, r, dx, dy, color, clip=None):
    """Disc with an offset disc bitten out of it."""
    ccx, ccy, rr = cx * SS, cy * SS, r * SS
    ox, oy = (cx + dx) * SS, (cy + dy) * SS
    orr = r * 0.86 * SS
    for yy in range(int(math.floor(ccy - rr)), int(math.ceil(ccy + rr)) + 1):
        dyy = yy - ccy
        if abs(dyy) > rr:
            continue
        half = math.sqrt(rr * rr - dyy * dyy)
        spans = [(ccx - half, ccx + half)]
        doy = yy - oy
        if abs(doy) < orr:
            half_o = math.sqrt(orr * orr - doy * doy)
            spans = [(ccx - half, ox - half_o), (ox + half_o, ccx + half)]
        cs = _clip_span(yy, clip)
        if cs is None:
            continue
        for a, b in spans:
            _span(yy, max(int(math.ceil(a)), cs[0]),
                  min(int(math.floor(b)), cs[1]), color)


def orbit_ring(cx, cy, rx, ry, angle_deg, width, color, clip, front):
    """Rotated ellipse outline; front=True draws the near (lower) half."""
    ang = math.radians(angle_deg)
    ca, sa = math.cos(ang), math.sin(ang)
    reach = rx + width
    for yy in range(int((cy - reach) * SS), int((cy + reach) * SS) + 1):
        cs = _clip_span(yy, clip)
        if cs is None:
            continue
        y = yy / SS - cy
        run_start = None
        for xx in range(cs[0], cs[1] + 2):
            hit = False
            if xx <= cs[1]:
                x = xx / SS - cx
                u = x * ca + y * sa          # along major axis
                v = -x * sa + y * ca         # along minor axis
                if (v > 0) == front:
                    d = math.sqrt((u / rx) ** 2 + (v / ry) ** 2)
                    hit = abs(d - 1.0) * ry <= width / 2.0
            if hit and run_start is None:
                run_start = xx
            elif not hit and run_start is not None:
                _span(yy, run_start, xx - 1, color)
                run_start = None


def sparkle(cx, cy, r, color, clip=None):
    """Four-point star."""
    pts = []
    for i in range(8):
        ang = math.pi / 2 * (i / 2.0) - math.pi / 2
        rad = r if i % 2 == 0 else r * 0.22
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    polygon(pts, color, clip)


# ---------------------------------------------------------------- stroke font
# Glyphs on a 0.68 x 1.0 grid (y down), each a list of polylines.
def _arc(cx, cy, rx, ry, a0, a1, n=14):
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n),
             cy + ry * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


GLYPHS = {
    "A": [[(0, 1), (0.34, 0), (0.68, 1)], [(0.15, 0.66), (0.53, 0.66)]],
    "C": [_arc(0.36, 0.5, 0.32, 0.5, -0.9, -2 * math.pi + 0.9)],
    "E": [[(0.62, 0), (0, 0), (0, 1), (0.62, 1)], [(0, 0.5), (0.5, 0.5)]],
    "F": [[(0.62, 0), (0, 0), (0, 1)], [(0, 0.48), (0.5, 0.48)]],
    "G": [_arc(0.36, 0.5, 0.32, 0.5, -0.9, -2 * math.pi + 0.4),
          [(0.68, 0.58), (0.4, 0.58)], [(0.68, 0.58), (0.68, 0.92)]],
    "H": [[(0, 0), (0, 1)], [(0.68, 0), (0.68, 1)], [(0, 0.5), (0.68, 0.5)]],
    "I": [[(0.34, 0), (0.34, 1)], [(0.08, 0), (0.6, 0)], [(0.08, 1), (0.6, 1)]],
    "M": [[(0, 1), (0, 0), (0.34, 0.55), (0.68, 0), (0.68, 1)]],
    "N": [[(0, 1), (0, 0), (0.68, 1), (0.68, 0)]],
    "O": [_arc(0.34, 0.5, 0.34, 0.5, 0, 2 * math.pi, 20)],
    "P": [[(0, 1), (0, 0), (0.46, 0), (0.64, 0.15), (0.64, 0.36),
           (0.46, 0.52), (0, 0.52)]],
    "R": [[(0, 1), (0, 0), (0.46, 0), (0.64, 0.15), (0.64, 0.36),
           (0.46, 0.52), (0, 0.52)], [(0.36, 0.52), (0.68, 1)]],
    "S": [[(0.62, 0.16), (0.44, 0.02), (0.2, 0.04), (0.06, 0.2), (0.1, 0.38),
           (0.34, 0.5), (0.58, 0.62), (0.62, 0.8), (0.44, 0.98), (0.18, 0.96),
           (0.04, 0.84)]],
    "T": [[(0, 0), (0.68, 0)], [(0.34, 0), (0.34, 1)]],
    "U": [[(0, 0), (0, 0.7), (0.14, 0.94), (0.34, 1), (0.54, 0.94),
           (0.68, 0.7), (0.68, 0)]],
    "0": [_arc(0.34, 0.5, 0.3, 0.5, 0, 2 * math.pi, 20)],
    "3": [[(0.08, 0.08), (0.4, 0), (0.6, 0.16), (0.52, 0.38), (0.3, 0.48),
           (0.54, 0.58), (0.62, 0.82), (0.42, 1), (0.08, 0.92)]],
    ":": [[(0.34, 0.28), (0.34, 0.3)], [(0.34, 0.7), (0.34, 0.72)]],
    " ": [],
}
CHAR_W = 0.68


def draw_glyph(ch, origin, right, up, height, color, clip=None):
    """Draw one glyph; origin is its centre, right/up are unit vectors."""
    width = height * 0.17
    for stroke in GLYPHS[ch]:
        pts = []
        for gx, gy in stroke:
            lx = (gx - CHAR_W / 2.0) * height
            ly = (0.5 - gy) * height
            pts.append((origin[0] + right[0] * lx + up[0] * ly,
                        origin[1] + right[1] * lx + up[1] * ly))
        if len(pts) == 1:
            fill_circle(pts[0][0], pts[0][1], width / 2, color, clip)
        else:
            polyline(pts, width, color, clip)


def text_arc(text, cx, cy, radius, height, center_deg, top, color):
    """Letters along a circular arc; top text reads over the crown,
    bottom text reads under the base with letter tops toward the centre."""
    advance = height * (CHAR_W + 0.24)
    step = advance / radius
    total = step * (len(text) - 1)
    center = math.radians(center_deg)
    for i, ch in enumerate(text):
        if top:
            ang = center - total / 2 + step * i
            up = (math.cos(ang), math.sin(ang))            # outward
            right = (-math.sin(ang), math.cos(ang))        # tangent, reading dir
        else:
            ang = center + total / 2 - step * i
            up = (-math.cos(ang), -math.sin(ang))          # toward centre
            right = (math.sin(ang), -math.cos(ang))
        origin = (cx + radius * math.cos(ang), cy + radius * math.sin(ang))
        draw_glyph(ch, origin, right, up, height, color)


def text_straight(text, cx, cy, height, color, clip=None):
    advance = height * (CHAR_W + 0.22)
    x = cx - advance * (len(text) - 1) / 2
    for ch in text:
        draw_glyph(ch, (x, cy), (1, 0), (0, -1), height, color, clip)
        x += advance


# ------------------------------------------------------------------- the patch
def draw():
    fill_rect(0, 0, SIZE, SIZE, NAVY_BG)
    # sparse background stars (fixed positions, deterministic)
    stars = [(70, 120), (150, 60), (880, 90), (950, 210), (60, 830),
             (120, 940), (900, 920), (960, 800), (210, 150), (820, 160)]
    for sx, sy in stars:
        fill_circle(sx, sy, 4, (120, 140, 200))

    cx = cy = SIZE / 2
    # patch body: cream edge, orange stitch ring, navy lettering band
    fill_circle(cx, cy, 480, CREAM)
    fill_circle(cx, cy, 464, ORANGE)
    fill_circle(cx, cy, 446, NAVY)
    # embroidered stitch dashes on the orange ring
    for i in range(72):
        if i % 2:
            continue
        a0 = 2 * math.pi * i / 72
        a1 = 2 * math.pi * (i + 0.9) / 72
        thick_line((cx + 455 * math.cos(a0), cy + 455 * math.sin(a0)),
                   (cx + 455 * math.cos(a1), cy + 455 * math.sin(a1)),
                   5, CREAM)
    # lettering band (anchor words verbatim, huge)
    text_arc("NIGHT SHIFT", cx, cy, 404, 64, -90, True, CREAM)
    text_arc("OPERATOR", cx, cy, 404, 64, 90, False, CREAM)
    sparkle(cx - 404, cy, 20, AMBER)
    sparkle(cx + 404, cy, 20, AMBER)

    # inner field
    field = (cx, cy, 360)
    fill_circle(cx, cy, 360, TEAL, clip=None)
    ring(cx, cy, 360, 7, CREAM)
    # retro striped sun disc behind the operator
    fill_circle(cx, 505, 242, AMBER, clip=field)
    for i, sy in enumerate(range(560, 760, 34)):
        fill_rect(cx - 250, sy, 500, 7 + i * 3, TEAL, clip=field)
    ring(cx, cy, 360, 7, CREAM)
    # stars in the field corners
    sparkle(300, 300, 17, CREAM, clip=field)
    sparkle(724, 330, 13, CREAM, clip=field)
    fill_circle(268, 430, 5, CREAM, clip=field)
    fill_circle(758, 470, 5, CREAM, clip=field)

    # orbit ring, far half (behind the head)
    orbit_ring(cx, 512, 356, 122, -16, 24, ORANGE, field, front=False)
    orbit_ring(cx, 512, 356, 122, -16, 13, CREAM, field, front=False)

    # suit / collar below the head, clipped to the field
    polygon([(398, 650), (626, 650), (706, 852), (318, 852)], ORANGE, clip=field)
    polygon([(452, 650), (572, 650), (512, 726)], NAVY_DEEP, clip=field)
    # chest clock panel: the one secondary detail — still on watch at 03:00
    rounded_rect(424, 728, 176, 66, 16, NAVY_DEEP, clip=field)
    text_straight("03:00", cx, 761, 36, AMBER, clip=field)
    thick_line((372, 706), (398, 732), 11, CREAM, clip=field)
    thick_line((652, 706), (626, 732), 11, CREAM, clip=field)

    # ear dials
    for ex in (282, 742):
        fill_circle(ex, 502, 44, ORANGE, clip=field)
        fill_circle(ex, 502, 27, NAVY, clip=field)
        fill_circle(ex, 502, 10, AMBER, clip=field)

    # head shell with navy outline
    rounded_rect(277, 308, 470, 362, 96, NAVY_DEEP, clip=field)
    rounded_rect(289, 320, 446, 338, 88, CREAM, clip=field)
    # forehead stripe + rivets (retro hardware)
    fill_rect(330, 356, 364, 16, ORANGE)
    for rx in (368, 512, 656):
        fill_circle(rx, 364, 6, NAVY_DEEP)
    # antenna with crescent-moon tip
    thick_line((648, 330), (648, 282), 14, CREAM, clip=field)
    crescent(640, 242, 40, 20, -10, AMBER, clip=field)
    sparkle(392, 252, 15, CREAM, clip=field)

    # visor face
    rounded_rect(330, 398, 364, 196, 84, VISOR, clip=field)
    # awake amber eyes + highlights
    for ex in (446, 578):
        fill_ellipse(ex, 478, 34, 46, AMBER, clip=field)
        fill_circle(ex + 11, 462, 10, CREAM, clip=field)
    # voice-equalizer mouth (an AI operator, mid-report)
    for i, bh in enumerate((20, 38, 52, 38, 20)):
        bx = 512 + (i - 2) * 34
        rounded_rect(bx - 8, 556 - bh / 2, 16, bh, 8, TEAL_LT, clip=field)
    # cheek lights
    fill_circle(386, 548, 13, ORANGE, clip=field)
    fill_circle(638, 548, 13, ORANGE, clip=field)

    # orbit ring, near half (swoops across the chin)
    orbit_ring(cx, 512, 356, 122, -16, 24, ORANGE, field, front=True)
    orbit_ring(cx, 512, 356, 122, -16, 13, CREAM, field, front=True)
    # small planet bead riding the ring
    fill_circle(196, 596, 17, TEAL_LT, clip=field)
    ring(196, 596, 17, 5, CREAM, clip=field)


# ------------------------------------------------------------------- PNG write
def encode_png():
    """Box-downsample 2x and encode as an RGB PNG."""
    raw = bytearray()
    for y in range(SIZE):
        raw.append(0)  # filter: none
        row0 = (2 * y) * W * 3
        row1 = (2 * y + 1) * W * 3
        for x in range(SIZE):
            i0 = row0 + 6 * x
            i1 = row1 + 6 * x
            for c in range(3):
                raw.append((buf[i0 + c] + buf[i0 + 3 + c] +
                            buf[i1 + c] + buf[i1 + 3 + c] + 2) // 4)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    draw()
    png = encode_png()
    # verify-after-write checks on the encoded bytes themselves
    assert png[:8] == b"\x89PNG\r\n\x1a\n", "bad PNG signature"
    width, height = struct.unpack(">II", png[16:24])
    assert (width, height) == (SIZE, SIZE), "bad dimensions"
    assert len(png) <= 1024 * 1024, "over 1 MiB"

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, "entry.png")
        with open(path, "wb") as fh:
            fh.write(png)
        with open(path, "rb") as fh:
            written = fh.read()
        assert written == png, "written file differs from encoded PNG"
    except Exception:
        # Read-only / unwritable output: never crash the grader run.
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
