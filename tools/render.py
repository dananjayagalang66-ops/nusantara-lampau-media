"""Nusantara Lampau motion-graphics renderer.
Usage: python3 render.py spec.json out.mp4
Spec: see build_*.py files. 1080x1920, 30 fps, text kept inside Instagram safe zone.
"""
import cairocffi as cairo, json, math, random, subprocess, sys, os

W, H, FPS = 1080, 1920, 30
SAFE_TOP, SUB_Y = 300, 1190          # label at y=300, subtitles centred ~62% height
CONTENT_TOP, CONTENT_BOT = 380, 1110
GOLD = (0.93, 0.74, 0.33); CREAM = (0.96, 0.93, 0.86); WHITE = (1, 1, 1)
PALETTES = {
    "maroon": ((0.30, 0.07, 0.06), (0.09, 0.02, 0.02)),
    "red":    ((0.42, 0.09, 0.06), (0.12, 0.03, 0.02)),
    "navy":   ((0.10, 0.18, 0.27), (0.03, 0.06, 0.10)),
    "brown":  ((0.25, 0.16, 0.07), (0.07, 0.04, 0.02)),
    "gold":   ((0.33, 0.23, 0.08), (0.08, 0.05, 0.02)),
    "night":  ((0.12, 0.10, 0.14), (0.03, 0.03, 0.05)),
    "ocean":  ((0.04, 0.24, 0.32), (0.01, 0.06, 0.09)),
    "deep":   ((0.05, 0.12, 0.25), (0.01, 0.03, 0.07)),
    "teal":   ((0.04, 0.29, 0.28), (0.01, 0.07, 0.07)),
    "slate":  ((0.16, 0.20, 0.24), (0.04, 0.05, 0.07)),
}
# style knobs (overridable per spec: accent, hlbg, cardbg, title_font, transition, pattern, dust)
HLBG = (0.55, 0.38, 0.12); CARDBG = (0.13, 0.09, 0.07); TITLE_SERIF = False

def ease(x):
    x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3

def font(cr, size, bold=True, serif=False, italic=False):
    fam = "Lora" if serif else "Poppins"
    cr.select_font_face(fam, cairo.FONT_SLANT_ITALIC if italic else cairo.FONT_SLANT_NORMAL,
                        cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(size)

def text_w(cr, s):
    return cr.text_extents(s)[4]

def wrap(cr, s, maxw):
    words, lines, cur = s.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if text_w(cr, t) <= maxw or not cur: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def ctext(cr, s, cx, y, rgb, a=1.0):
    cr.set_source_rgba(*rgb, a); cr.move_to(cx - text_w(cr, s) / 2, y); cr.show_text(s)

def rrect(cr, x, y, w, h, r):
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cr.close_path()

# ---------------- icons (drawn centred at 0,0, ~200px) ----------------
def ic_crown(cr, a):
    cr.set_source_rgba(*GOLD, a)
    cr.move_to(-110, 60); cr.line_to(-110, -30); cr.line_to(-55, 10); cr.line_to(0, -70)
    cr.line_to(55, 10); cr.line_to(110, -30); cr.line_to(110, 60); cr.close_path(); cr.fill()
    rrect(cr, -115, 70, 230, 30, 6); cr.fill()
    for x in (-110, 0, 110):
        cr.arc(x, -40 if x else -80, 13, 0, 2 * math.pi); cr.fill()

def ic_mandala(cr, a):
    cr.set_source_rgba(*GOLD, a * 0.35); cr.set_line_width(3)
    for i in range(8):
        cr.save(); cr.rotate(i * math.pi / 4); cr.scale(1, 0.32)
        cr.arc(0, -330, 330, 0, 2 * math.pi); cr.restore(); cr.stroke()

def ic_ship(cr, a):
    cr.set_source_rgba(*CREAM, a)
    cr.move_to(-150, 30); cr.line_to(150, 30); cr.line_to(110, 85); cr.line_to(-115, 85); cr.close_path(); cr.fill()
    cr.set_source_rgba(0.55, 0.35, 0.2, a); cr.rectangle(-6, -150, 12, 185); cr.fill()
    cr.set_source_rgba(*CREAM, a); cr.move_to(0, -150); cr.line_to(110, 15); cr.line_to(0, 15); cr.close_path(); cr.fill()
    cr.move_to(-8, -120); cr.line_to(-95, 15); cr.line_to(-8, 15); cr.close_path(); cr.fill()

def ic_waves(cr, a, t):
    cr.set_line_width(5); cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for k in range(3):
        cr.set_source_rgba(0.55, 0.75, 0.9, a * (0.6 - k * 0.15))
        y = 105 + k * 28; cr.move_to(-230, y)
        for x in range(-230, 231, 10):
            cr.line_to(x, y + 8 * math.sin(x / 30 + t * 2 + k))
        cr.stroke()

def ic_cannon(cr, a, t):
    cr.set_source_rgba(0.85, 0.82, 0.78, a * 0.5)
    for i in range(4):
        r = 28 + 14 * ((t * 0.8 + i * 0.25) % 1); x = 120 + 70 * ((t * 0.8 + i * 0.25) % 1)
        cr.arc(x, -95 - 40 * ((t * 0.8 + i * 0.25) % 1), r, 0, 2 * math.pi); cr.fill()
    cr.save(); cr.rotate(-0.45); cr.set_source_rgba(*GOLD, a); rrect(cr, -150, -32, 260, 64, 28); cr.fill(); cr.restore()
    cr.set_source_rgba(0.55, 0.35, 0.2, a); cr.arc(-40, 45, 55, 0, 2 * math.pi); cr.fill()
    cr.set_source_rgba(*GOLD, a); cr.arc(-40, 45, 14, 0, 2 * math.pi); cr.fill()

def ic_torch(cr, a, t):
    cr.set_source_rgba(0.55, 0.35, 0.2, a); cr.rectangle(-10, -20, 20, 150); cr.fill()
    f = 1 + 0.08 * math.sin(t * 12)
    cr.set_source_rgba(0.95, 0.55, 0.15, a); cr.save(); cr.scale(f, 1)
    cr.move_to(0, -150); cr.curve_to(55, -80, 45, -20, 0, -20); cr.curve_to(-45, -20, -55, -80, 0, -150); cr.fill(); cr.restore()
    cr.set_source_rgba(1, 0.85, 0.4, a); cr.move_to(0, -95); cr.curve_to(22, -60, 18, -28, 0, -28); cr.curve_to(-18, -28, -22, -60, 0, -95); cr.fill()

def ic_letter(cr, a):
    cr.set_source_rgba(*CREAM, a); rrect(cr, -190, -120, 380, 240, 12); cr.fill()
    cr.set_source_rgba(0.6, 0.12, 0.1, a); cr.arc(0, 75, 34, 0, 2 * math.pi); cr.fill()
    cr.set_source_rgba(0.35, 0.28, 0.2, a * 0.5); cr.set_line_width(6)
    for y in (-70, -35, 0):
        cr.move_to(-140, y); cr.line_to(140, y); cr.stroke()

def ic_temple(cr, a):  # monument / candi silhouette
    cr.set_source_rgba(*GOLD, a)
    for i, (w, h) in enumerate([(300, 40), (240, 40), (180, 40), (120, 40), (60, 50)]):
        y = 90 - sum(x[1] for x in [(300, 40), (240, 40), (180, 40), (120, 40), (60, 50)][:i + 1])
        cr.rectangle(-w / 2, y, w, h); cr.fill()
    cr.move_to(-20, -110); cr.line_to(0, -170); cr.line_to(20, -110); cr.close_path(); cr.fill()

def ic_stone(cr, a):  # prasasti: upright inscribed stone
    cr.set_source_rgba(0.62, 0.66, 0.68, a)
    cr.move_to(-95, 130); cr.curve_to(-120, 20, -110, -110, -20, -150); cr.curve_to(70, -165, 120, -60, 105, 130); cr.close_path(); cr.fill()
    cr.set_source_rgba(0.25, 0.30, 0.33, a * 0.8); cr.set_line_width(5); cr.set_line_cap(cairo.LINE_CAP_ROUND)
    random.seed(3)
    for y in range(-95, 115, 26):
        x = -70 + (8 if y < -60 else 0)
        while x < 70:
            l = random.uniform(8, 22); cr.move_to(x, y); cr.line_to(min(x + l, 72), y + random.uniform(-3, 3)); x += l + 9
        cr.stroke()

def ic_tree(cr, a):  # taman: tree + small plants
    cr.set_source_rgba(0.45, 0.32, 0.2, a); cr.rectangle(-12, -10, 24, 140); cr.fill()
    for (x, y, r) in [(0, -80, 80), (-65, -30, 55), (65, -30, 55), (0, -150, 50)]:
        cr.set_source_rgba(0.35, 0.72, 0.55, a * 0.9); cr.arc(x, y, r, 0, 2 * math.pi); cr.fill()
    cr.set_source_rgba(0.55, 0.85, 0.65, a)
    for x in (-150, -120, 120, 150):
        cr.move_to(x, 130); cr.curve_to(x - 20, 90, x - 10, 70, x, 60); cr.curve_to(x + 10, 70, x + 20, 90, x, 130); cr.fill()

def ic_lontar(cr, a):  # naskah / kitab: stacked palm-leaf manuscripts
    for i in range(3):
        y = 40 - i * 45
        cr.set_source_rgba(0.85, 0.78, 0.60, a * (1 - i * 0.15)); rrect(cr, -200 + i * 10, y, 400 - i * 20, 36, 8); cr.fill()
        cr.set_source_rgba(0.40, 0.30, 0.18, a * 0.6); cr.set_line_width(3)
        cr.move_to(-160 + i * 10, y + 18); cr.line_to(160 - i * 10, y + 18); cr.stroke()
    cr.set_source_rgba(0.6, 0.2, 0.15, a); cr.set_line_width(5); cr.move_to(-120, -110); cr.line_to(-120, 110); cr.stroke()
    cr.move_to(120, -110); cr.line_to(120, 110); cr.stroke()

ICONS = {"stone": ic_stone, "tree": ic_tree, "lontar": ic_lontar, "crown": ic_crown, "ship": ic_ship, "letter": ic_letter, "temple": ic_temple}
ANIM_ICONS = {"cannon": ic_cannon, "torch": ic_torch}

def figure(cr, x, y, s, rgb, a, crown=False):
    cr.set_source_rgba(*rgb, a)
    cr.arc(x, y - 62 * s, 17 * s, 0, 2 * math.pi); cr.fill()
    cr.move_to(x - 15 * s, y - 40 * s); cr.line_to(x + 15 * s, y - 40 * s)
    cr.line_to(x + 24 * s, y + 20 * s); cr.line_to(x - 24 * s, y + 20 * s); cr.close_path(); cr.fill()
    if crown:
        cr.set_source_rgba(*GOLD, a)
        cr.move_to(x - 16 * s, y - 82 * s); cr.line_to(x - 16 * s, y - 100 * s); cr.line_to(x - 6 * s, y - 90 * s)
        cr.line_to(x, y - 104 * s); cr.line_to(x + 6 * s, y - 90 * s); cr.line_to(x + 16 * s, y - 100 * s)
        cr.line_to(x + 16 * s, y - 82 * s); cr.close_path(); cr.fill()

# ---------------- elements ----------------
def draw_el(cr, el, t, fade_out):
    at = el.get("at", 0); p = ease((t - at) / 0.5)
    if p <= 0: return
    a = p * fade_out; dy = (1 - p) * 40
    kind = el["type"]; y = el.get("y", 700) + dy
    if kind == "big":
        font(cr, el.get("size", 150)); ctext(cr, el["text"], W / 2, y, GOLD, a)
    elif kind == "title":
        font(cr, el.get("size", 82), serif=TITLE_SERIF); lines = wrap(cr, el["text"], W - 180)
        hl = el.get("highlight", "").lower()
        for i, ln in enumerate(lines):
            ly = y + i * el.get("size", 82) * 1.18
            if hl and hl in ln.lower():
                pre, word = ln[:ln.lower().index(hl)], ln[ln.lower().index(hl):ln.lower().index(hl) + len(hl)]
                post = ln[ln.lower().index(hl) + len(hl):]
                x0 = W / 2 - text_w(cr, ln) / 2
                cr.set_source_rgba(*WHITE, a); cr.move_to(x0, ly); cr.show_text(pre)
                xw = x0 + text_w(cr, pre); ww = text_w(cr, word)
                cr.set_source_rgba(*HLBG, a * 0.55); rrect(cr, xw - 10, ly - el.get("size", 82) * 0.82, ww + 20, el.get("size", 82) * 1.05, 14); cr.fill()
                cr.set_source_rgba(*GOLD, a); cr.move_to(xw, ly); cr.show_text(word)
                cr.set_source_rgba(*WHITE, a); cr.move_to(xw + ww, ly); cr.show_text(post)
            else:
                ctext(cr, ln, W / 2, ly, WHITE, a)
    elif kind == "italic":
        font(cr, el.get("size", 54), bold=True, serif=True, italic=True)
        for i, ln in enumerate(wrap(cr, el["text"], W - 200)):
            ctext(cr, ln, W / 2, y + i * el.get("size", 54) * 1.25, el.get("rgb", CREAM), a)
    elif kind == "card":
        w, h = el.get("w", 760), el.get("h", 300); x = W / 2 - w / 2
        light = el.get("light", False)
        cr.set_source_rgba(0, 0, 0, a * 0.35); rrect(cr, x + 8, y + 12, w, h, 26); cr.fill()
        cr.set_source_rgba(*(CREAM if light else CARDBG), a); rrect(cr, x, y, w, h, 26); cr.fill()
        if not light:
            cr.set_source_rgba(*GOLD, a * 0.6); cr.set_line_width(3); rrect(cr, x, y, w, h, 26); cr.stroke()
        tc = (0.25, 0.15, 0.08) if light else WHITE
        font(cr, el.get("tsize", 60), serif=light)
        for i, ln in enumerate(wrap(cr, el["title"], w - 80)):
            ctext(cr, ln, W / 2, y + 95 + i * el.get("tsize", 60) * 1.15, tc, a)
        if el.get("sub"):
            font(cr, 40, bold=False, serif=light, italic=light)
            n = len(wrap(cr, el["title"], w - 80)) if False else 0
            sy = y + h - 70 - 50 * (len(wrap(cr, el["sub"], w - 80)) - 1)
            for i, ln in enumerate(wrap(cr, el["sub"], w - 80)):
                ctext(cr, ln, W / 2, sy + i * 50, (0.45, 0.35, 0.25) if light else GOLD, a)
    elif kind == "timeline":
        rows = el["rows"]; x = 110; w = W - 220
        for i, r in enumerate(rows):
            rp = ease((t - r["at"]) / 0.45)
            if rp <= 0: continue
            ra = rp * fade_out; ry = y + i * 125 + (1 - rp) * 30
            cr.set_source_rgba(0.13, 0.09, 0.07, ra * 0.95); rrect(cr, x, ry, w, 100, 18); cr.fill()
            cr.set_source_rgba(*GOLD, ra * 0.55); cr.set_line_width(2.5); rrect(cr, x, ry, w, 100, 18); cr.stroke()
            font(cr, 40); cr.set_source_rgba(*GOLD, ra); cr.move_to(x + 34, ry + 64); cr.show_text(r["date"])
            font(cr, 40, bold=False); cr.set_source_rgba(*WHITE, ra); cr.move_to(x + 240, ry + 64)
            cr.show_text(r["text"])
    elif kind == "icon":
        cr.save(); cr.translate(W / 2 + el.get("x", 0), y); s = el.get("scale", 1.0) * (0.85 + 0.15 * p); cr.scale(s, s)
        n = el["name"]
        if n == "crown": ic_mandala(cr, a)
        if n in ICONS: ICONS[n](cr, a)
        elif n in ANIM_ICONS: ANIM_ICONS[n](cr, a, t)
        if n == "ship": ic_waves(cr, a, t)
        cr.restore()
    elif kind == "people":
        n = el.get("n", 9); gap = el.get("gap", 88); s = el.get("scale", 1.0)
        march = el.get("march", 0) * max(0, t - at); dim = 1.0
        if el.get("fade_at") is not None: dim = 1 - ease((t - el["fade_at"]) / 1.5) * 0.85
        for i in range(n):
            xx = W / 2 + (i - (n - 1) / 2) * gap
            bob = 4 * math.sin(t * 5 + i) if el.get("march") else 0
            figure(cr, xx, y - march + bob, s, CREAM, a * dim, crown=(i == n // 2 and el.get("crown", True)))
    elif kind == "fleet":
        for i, (dx, dy2, sc) in enumerate([(-250, 40, 0.5), (0, 0, 0.62), (250, 40, 0.5)]):
            cr.save(); cr.translate(W / 2 + dx + 30 * math.sin(t * 0.6 + i), y + dy2); cr.scale(sc * (0.85 + 0.15 * p), sc * (0.85 + 0.15 * p))
            ic_ship(cr, a); ic_waves(cr, a, t + i); cr.restore()
    elif kind == "numbadge":
        n, tot = el["n"], el.get("of", 5); r = el.get("r", 78); cx = W / 2
        cr.set_source_rgba(*GOLD, a); cr.set_line_width(6); cr.new_sub_path(); cr.arc(cx, y, r, -math.pi / 2, -math.pi / 2 + 2 * math.pi * p); cr.stroke()
        cr.new_path(); cr.set_source_rgba(*CARDBG, a * 0.9); cr.arc(cx, y, r - 8, 0, 2 * math.pi); cr.fill()
        font(cr, int(r * 1.1)); ext = cr.text_extents(str(n)); ctext(cr, str(n), cx, y + ext[3] / 2 - 4, GOLD, a)
        for k in range(tot):
            dx = cx + (k - (tot - 1) / 2) * 44; dyy = y + r + 40
            cr.new_path(); cr.set_source_rgba(*GOLD, a * (1.0 if k < n else 0.25)); cr.arc(dx, dyy, 9, 0, 2 * math.pi); cr.fill()
    elif kind == "map":
        draw_map(cr, el, t, a, y)
    elif kind == "logo":
        img = el["_img"]; sz = el.get("size", 420)
        cr.save(); cr.translate(W / 2 - sz / 2, y); cr.scale(sz / img.get_width(), sz / img.get_height())
        cr.arc(img.get_width() / 2, img.get_height() / 2, img.get_width() / 2, 0, 2 * math.pi); cr.clip()
        cr.set_source_surface(img, 0, 0); cr.paint_with_alpha(a); cr.restore()

# schematic map of western Nusantara (approx lon/lat outlines, hand-made, not a copyrighted map)
LANDS = {
 "Sumatra": [(95.3,5.6),(97.9,4.6),(100.0,2.6),(101.5,1.7),(103.8,-0.8),(104.5,-1.9),(106.0,-3.0),(105.8,-5.8),(104.5,-5.9),(102.3,-4.0),(100.4,-1.0),(99.0,1.5),(97.5,2.9),(95.9,4.5)],
 "Semenanjung": [(98.6,10.5),(99.2,8.0),(100.3,6.5),(100.4,5.0),(101.0,3.0),(102.5,2.0),(103.5,1.3),(104.2,1.4),(103.4,3.8),(103.4,5.5),(102.2,6.2),(101.2,6.9),(100.5,8.0),(99.9,9.5),(99.6,10.5)],
 "Jawa": [(105.2,-6.8),(106.5,-6.0),(108.5,-6.4),(110.5,-6.9),(112.5,-6.9),(114.4,-7.7),(114.4,-8.6),(110.0,-8.1),(106.5,-7.4)],
 "Kalimantan": [(109.0,1.5),(109.6,-1.0),(110.5,-3.0),(114.5,-3.5),(116.3,-1.5),(117.6,1.0),(118.5,4.5),(116.7,6.9),(115.5,5.0),(113.5,3.5),(111.0,1.7)],
}
def draw_map(cr, el, t, a, y):
    lon0, lon1, lat0, lat1 = el.get("box", [94, 120, -9.5, 11])
    sc = el.get("px", 34); w = (lon1 - lon0) * sc; x0 = W / 2 - w / 2; y0 = y
    P = lambda lo, la: (x0 + (lo - lon0) * sc, y0 + (lat1 - la) * sc)
    cr.set_source_rgba(*GOLD, a * 0.25); cr.set_line_width(2); rrect(cr, x0 - 10, y0 - 10, w + 20, (lat1 - lat0) * sc + 20, 20); cr.stroke()
    for name, pts in LANDS.items():
        cr.move_to(*P(*pts[0]))
        for q in pts[1:]: cr.line_to(*P(*q))
        cr.close_path(); cr.set_source_rgba(0.80, 0.86, 0.82, a * 0.85); cr.fill_preserve()
        cr.set_source_rgba(*GOLD, a * 0.6); cr.set_line_width(2); cr.stroke()
    for (lo, la, txt, dx) in el.get("labels", []):
        px, py = P(lo, la); font(cr, el.get("lsize", 30), bold=False, serif=True, italic=True)
        tw = text_w(cr, txt); cr.set_source_rgba(*CARDBG, a * 0.8); rrect(cr, px + dx - 10, py - 30, tw + 20, 42, 10); cr.fill()
        cr.set_source_rgba(*WHITE, a); cr.move_to(px + dx, py); cr.show_text(txt)
    for (lo, la, txt) in el.get("dots", []):
        px, py = P(lo, la); pr = 10 + 4 * math.sin(t * 4)
        cr.new_path(); cr.set_source_rgba(1, 0.55, 0.35, a); cr.arc(px, py, pr, 0, 2 * math.pi); cr.fill()
        font(cr, 32); cr.set_source_rgba(*WHITE, a); cr.move_to(px + 18, py + 10); cr.show_text(txt)
    if el.get("route"):
        pts = [P(*q) for q in el["route"]]; prog = ease((t - el.get("route_at", el.get("at", 0))) / 2.5)
        if prog > 0:
            segs = list(zip(pts, pts[1:])); L = [math.hypot(b[0] - a0[0], b[1] - a0[1]) for a0, b in segs]; tot = sum(L) * prog
            cr.set_source_rgba(*GOLD, a); cr.set_line_width(6); cr.set_dash([18, 12], -t * 40); cr.move_to(*pts[0])
            for (a0, b), l in zip(segs, L):
                if tot <= 0: break
                f = min(1, tot / l); cr.line_to(a0[0] + (b[0] - a0[0]) * f, a0[1] + (b[1] - a0[1]) * f); tot -= l
            cr.stroke(); cr.set_dash([])
        for (lo, la, txt) in el.get("ends", []):
            px, py = P(lo, la); font(cr, 34); tw = text_w(cr, txt)
            cr.set_source_rgba(*CARDBG, a * 0.85); rrect(cr, px - tw / 2 - 16, py - 38, tw + 32, 52, 12); cr.fill()
            ctext(cr, txt, px, py, GOLD, a)

def main(spec_path, out):
    spec = json.load(open(spec_path)); base = os.path.dirname(os.path.abspath(spec_path))
    global GOLD, HLBG, CARDBG, TITLE_SERIF
    if spec.get("accent"): GOLD = tuple(spec["accent"])
    if spec.get("hlbg"): HLBG = tuple(spec["hlbg"])
    if spec.get("cardbg"): CARDBG = tuple(spec["cardbg"])
    TITLE_SERIF = spec.get("title_font") == "serif"
    transition = spec.get("transition", "fade"); pattern = spec.get("pattern"); use_dust = spec.get("dust", True)
    dur = spec["duration"]; scenes = spec["scenes"]; subs = spec["subs"]
    for sc in scenes:
        for el in sc["elements"]:
            if el["type"] == "logo":
                el["_img"] = cairo.ImageSurface.create_from_png(os.path.join(base, el["src"]))
    random.seed(7)
    dust = [(random.uniform(0, W), random.uniform(0, H), random.uniform(1.5, 4), random.uniform(5, 18)) for _ in range(70)]
    # static vignette layer
    vig = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); vc = cairo.Context(vig)
    g = cairo.RadialGradient(W / 2, H * 0.42, 250, W / 2, H * 0.42, 1250)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.6); vc.set_source(g); vc.paint()
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(surf)
    audio = os.path.join(base, spec["audio"]); music = spec.get("music")
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", audio]
    if music:
        cmd += ["-i", os.path.join(base, music), "-filter_complex",
                "[1:a]aresample=48000,volume=1.0[v];[2:a]aresample=48000,volume=0.22[m];[v][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]",
                "-map", "0:v", "-map", "[a]"]
    else:
        cmd += ["-map", "0:v", "-map", "1:a"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
            "-t", str(dur), "-movflags", "+faststart", out]
    stills = os.environ.get("STILLS")
    ff = None if stills else subprocess.Popen(cmd, stdin=subprocess.PIPE)
    label = "NUSANTARA LAMPAU  \u00b7  " + spec["topic"].upper()
    times = [float(x) for x in stills.split(",")] if stills else [fi / FPS for fi in range(int(dur * FPS))]
    for t in times:
        idx = max(i for i, s in enumerate(scenes) if s["t0"] <= t or i == 0)
        sc = scenes[idx]
        # background with crossfade from previous palette
        def bg(pal, alpha):
            top, bot = PALETTES[pal]; gr = cairo.LinearGradient(0, 0, 0, H)
            gr.add_color_stop_rgba(0, *top, alpha); gr.add_color_stop_rgba(1, *bot, alpha); cr.set_source(gr); cr.paint()
        prev = scenes[idx - 1]["bg"] if idx > 0 else sc["bg"]
        if transition == "wipe" and idx > 0:
            bg(prev, 1); pw = ease((t - sc["t0"]) / 0.9) * (W + 200)
            cr.save(); cr.move_to(0, 0); cr.line_to(pw - 100, 0)
            for yy in range(0, H + 1, 40): cr.line_to(pw - 100 + 60 * math.sin(yy / 140 + t * 3), yy)
            cr.line_to(0, H); cr.close_path(); cr.clip(); bg(sc["bg"], 1); cr.restore()
        else:
            bg(prev, 1); bg(sc["bg"], ease((t - sc["t0"]) / 0.8) if idx > 0 else 1)
        cr.set_source_surface(vig, 0, 0); cr.paint()
        if pattern == "waves":
            cr.set_line_width(2)
            for k in range(14):
                yb = 150 + k * 130; cr.set_source_rgba(*GOLD, 0.05 + 0.02 * (k % 3)); cr.move_to(0, yb)
                for xx in range(0, W + 1, 20): cr.line_to(xx, yb + 14 * math.sin(xx / 90 + t * 0.8 + k))
                cr.stroke()
        for (x, y, r, sp) in (dust if use_dust else []):
            yy = (y - t * sp) % H; cr.set_source_rgba(1, 0.85, 0.6, 0.10 + 0.08 * math.sin(t + x)); cr.arc(x, yy, r, 0, 2 * math.pi); cr.fill()
        # label pill (inside safe zone)
        font(cr, 30); lw = text_w(cr, label)
        cr.set_source_rgba(0, 0, 0, 0.35); rrect(cr, W / 2 - lw / 2 - 28, SAFE_TOP - 44, lw + 56, 64, 32); cr.fill()
        ctext(cr, label, W / 2, SAFE_TOP, GOLD, 0.95)
        # elements; fade out at scene end
        t1 = scenes[idx + 1]["t0"] if idx + 1 < len(scenes) else dur
        fo = 1 - ease((t - (t1 - 0.35)) / 0.35)
        for el in sc["elements"]:
            draw_el(cr, el, t, fo)
        # subtitle
        cur = [s for s in subs if s[0] <= t < s[1]]
        if cur:
            font(cr, 44); lines = wrap(cr, cur[0][2], W - 200)
            for i, ln in enumerate(lines):
                yy = SUB_Y + (i - (len(lines) - 1)) * 62
                tw = text_w(cr, ln)
                cr.set_source_rgba(0, 0, 0, 0.62); rrect(cr, W / 2 - tw / 2 - 24, yy - 46, tw + 48, 62, 14); cr.fill()
                ctext(cr, ln, W / 2, yy, WHITE)
        surf.flush()
        if stills: surf.write_to_png(f"{out}_{t:05.1f}.png")
        else: ff.stdin.write(bytes(surf.get_data()))
    if ff: ff.stdin.close(); ff.wait()

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
