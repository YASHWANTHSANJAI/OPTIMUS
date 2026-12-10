#!/usr/bin/env python
"""
OPTIMUS DECK  -  the Qt interface of Optimus (v16)

One window that is the face of the whole app: a live dashboard (radar,
pie charts, segmented gauges, graphs), a console, voice and orb controls,
settings and a full style studio. It runs as its own process so its
animation never competes with the voice assistant, and it talks to the
assistant over a local socket.

  python optimus_deck.py --demo      preview with sample data (no assistant)

Needs:  pip install PySide6-Essentials
"""
import colorsys
import json
import math
import os
import random
import sys
import time
import traceback
from datetime import datetime

APP_DIR = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(APP_DIR, "fonts")
STYLE_FILE = os.path.join(APP_DIR, "deck_style.json")
LOG_FILE = os.path.join(APP_DIR, "deck.log")


def log_error(where=""):
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write("[%s] %s\n%s\n" % (datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                      where, traceback.format_exc()))
    except Exception:
        pass


from PySide6.QtCore import (Qt, QTimer, QRectF, QPointF, QRect, QPoint, QSize,
                            QEvent, QElapsedTimer)
from PySide6.QtGui import (QPainter, QColor, QPen, QBrush, QFont, QFontDatabase,
                           QPixmap, QImage, QPainterPath, QLinearGradient,
                           QRadialGradient, QConicalGradient, QPolygonF,
                           QTransform, QCursor, QFontMetricsF, QShortcut,
                           QKeySequence, QGuiApplication)
from PySide6.QtWidgets import (QApplication, QWidget, QMainWindow, QStackedWidget,
                               QVBoxLayout, QHBoxLayout, QGridLayout, QPushButton,
                               QLabel, QLineEdit, QTextBrowser, QScrollArea,
                               QComboBox, QFontComboBox, QSlider, QCheckBox,
                               QColorDialog, QFileDialog, QFrame, QSizePolicy)
from PySide6.QtNetwork import QTcpSocket

DW, DH = 1920.0, 1040.0          # the design space the dashboard is drawn in

# ----------------------------------------------------------------- themes
# name: (main colour, second colour, background glow, background dark)
THEMES = {
    "Blueprint": ("#9db8dd", "#4f86c6", "#0c3a6b", "#050c1a"),
    "Cyan Ice": ("#3fd8ff", "#1d7bff", "#06304a", "#02060d"),
    "Arctic": ("#e6f1ff", "#9cc4ee", "#12304f", "#04080f"),
    "Sapphire": ("#5b8cff", "#2a4fd6", "#0a1e5a", "#030612"),
    "Ocean": ("#4fd1ff", "#0a7bd0", "#04304a", "#01060c"),
    "Teal": ("#2fe0d0", "#14a39a", "#053a3a", "#020a0c"),
    "Mint": ("#9bffd4", "#4cd0a0", "#0b3a2c", "#030a08"),
    "Emerald": ("#2ee6a6", "#0fa968", "#06382a", "#020a07"),
    "Matrix": ("#3dff6a", "#12b83a", "#04260c", "#010401"),
    "Lime": ("#b6ff3b", "#5fd400", "#1f3a04", "#050801"),
    "Aurora": ("#7dffb2", "#7d7dff", "#0b2a3a", "#04060f"),
    "Toxic": ("#d2ff3a", "#7a00ff", "#1a2a04", "#05040a"),
    "Gold": ("#ffd24a", "#d99a00", "#3d2c03", "#0a0701"),
    "Amber": ("#ffb02e", "#ff7a1a", "#40240a", "#0a0502"),
    "Copper": ("#e8a06a", "#a8602c", "#3a2010", "#090503"),
    "Sunset": ("#ff8a5c", "#ff4d7d", "#4a1630", "#0b0309"),
    "Ember": ("#ff6a3d", "#c2380f", "#401408", "#0a0302"),
    "Crimson": ("#ff4d5e", "#c2182b", "#400a12", "#0a0204"),
    "Rose": ("#ff5fa2", "#c2185b", "#40102c", "#0a0308"),
    "Neon Pink": ("#ff3df2", "#a100ff", "#35084a", "#07020c"),
    "Violet": ("#a58bff", "#6a45e8", "#24104f", "#05030c"),
    "Ultraviolet": ("#c58bff", "#7a2cff", "#2a0b55", "#06020d"),
    "Midnight": ("#8aa0c8", "#4b5f8c", "#0d1626", "#03050a"),
    "Steel": ("#c9d4e0", "#7f8da0", "#1b222b", "#050608"),
    "Graphite": ("#d0d4da", "#8b929c", "#222427", "#060607"),
    "Mono White": ("#ffffff", "#a8a8a8", "#1c1c1c", "#050505"),
}
BG_STYLES = ["Blueprint grid", "Theme gradient", "Radial glow", "Circuit",
             "Hex lattice", "Starfield", "Aurora blobs", "Scanlines",
             "Deep black", "Image file"]
PANEL_STYLES = ["Tech frame", "Chamfer", "Box", "Glass", "Brackets", "Minimal"]
GRIDS = ["Grid", "Dots", "None"]
CORES = ["Segmented", "Optimus", "Reactor", "Radar", "Orbit", "Pulse",
         "Readout", "Minimal"]
DEFAULT_STYLE = {
    "theme": "Blueprint", "c1": "#9db8dd", "c2": "#4f86c6",
    "bgstyle": "Blueprint grid", "bgimage": "",
    "font_ui": "Rajdhani", "font_num": "Orbitron", "font_mono": "Share Tech Mono",
    "scale": 1.0, "panel": "Tech frame", "core": "Segmented", "grid": "Grid",
    "lines": 1.0, "glow": 0.6, "fill": 0.4, "speed": 1.0, "particles": 40,
    "fps": 60, "showfps": False, "left": True, "right": True, "bottom": True,
    "rulers": True, "window": "Maximized", "renderer": "CPU",
    "segments": 40, "bright": 1.0,
}


class Style:
    """Every look-and-feel choice. Saved in deck_style.json."""

    def __init__(self):
        self.d = dict(DEFAULT_STYLE)
        self.load()

    def load(self):
        try:
            with open(STYLE_FILE, encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                for k, v in data.items():
                    if k in DEFAULT_STYLE and type(v) == type(DEFAULT_STYLE[k]):
                        self.d[k] = v
                    elif k in DEFAULT_STYLE and isinstance(DEFAULT_STYLE[k], float) \
                            and isinstance(v, int):
                        self.d[k] = float(v)
        except Exception:
            pass

    def save(self):
        try:
            tmp = STYLE_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.d, f, indent=1)
            os.replace(tmp, STYLE_FILE)
        except Exception:
            pass

    def __getitem__(self, k):
        return self.d[k]

    def reset(self):
        self.d = dict(DEFAULT_STYLE)


def qc(color, alpha=1.0):
    c = QColor(color)
    c.setAlphaF(max(0.0, min(1.0, alpha)))
    return c


def mixc(a, b, t):
    a, b = QColor(a), QColor(b)
    t = max(0.0, min(1.0, t))
    return QColor(int(a.red() + (b.red() - a.red()) * t),
                  int(a.green() + (b.green() - a.green()) * t),
                  int(a.blue() + (b.blue() - a.blue()) * t))


class Pal:
    """Colours worked out from the style."""

    def __init__(self, st):
        name = st["theme"]
        if name in THEMES:
            c1, c2, g1, g2 = THEMES[name]
        else:
            c1, c2 = st["c1"], st["c2"]
            g1 = mixc("#000000", c2, 0.28).name()
            g2 = mixc("#000000", c2, 0.05).name()
        self.c1, self.c2 = QColor(c1), QColor(c2)
        self.g1, self.g2 = QColor(g1), QColor(g2)
        self.text = mixc("#f4f7fb", self.c1, 0.10)
        self.dim = mixc("#8d97a3", self.c1, 0.35)
        self.warn = QColor("#ffb84a")
        self.bad = QColor("#ff5a6e")
        self.good = mixc(self.c1, "#ffffff", 0.2)

    def load(self, pct):
        """Main colour that warms to amber / red as load climbs."""
        if pct < 70:
            return self.c1
        if pct < 88:
            return mixc(self.c1, self.warn, (pct - 70) / 18.0)
        return mixc(self.warn, self.bad, min(1.0, (pct - 88) / 10.0))


# ----------------------------------------------------------------- fonts
BUNDLED = []


def load_bundled_fonts():
    """Load every .ttf/.otf in the fonts folder (the Optimus font pack)."""
    BUNDLED.clear()
    if not os.path.isdir(FONT_DIR):
        return
    for name in sorted(os.listdir(FONT_DIR)):
        if name.lower().endswith((".ttf", ".otf")):
            fid = QFontDatabase.addApplicationFont(os.path.join(FONT_DIR, name))
            if fid >= 0:
                for fam in QFontDatabase.applicationFontFamilies(fid):
                    if fam not in BUNDLED:
                        BUNDLED.append(fam)


def have_font(family):
    return family in QFontDatabase.families()


def fmt_dur(sec):
    sec = int(max(0, sec or 0))
    if sec < 60:
        return "%ds" % sec
    h, m = divmod(sec // 60, 60)
    return ("%dh %02dm" % (h, m)) if h else "%dm" % m


def fmt_bytes(n):
    n = float(n or 0)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return ("%.0f %s" if n >= 100 or unit == "B" else "%.1f %s") % (n, unit)
        n /= 1024.0


def fmt_clock(stamp):
    return datetime.fromtimestamp(stamp).strftime("%I:%M %p").lstrip("0")


def fnum(v, default=0.0):
    try:
        v = float(v)
        return v if v == v and abs(v) != float("inf") else default
    except Exception:
        return default


# ================================================================ drawing kit
class Art:
    """Everything that draws a piece of the HUD, in design coordinates."""

    def __init__(self, style):
        self.st = style
        self.fonts = {}
        self.refresh()

    def refresh(self):
        self.pal = Pal(self.st)
        self.fonts = {}
        ui = self.st["font_ui"]
        num = self.st["font_num"]
        mono = self.st["font_mono"]
        self.fam = {"ui": ui if have_font(ui) else "Segoe UI",
                    "num": num if have_font(num) else "Consolas",
                    "mono": mono if have_font(mono) else "Consolas"}
        self.k = float(self.st["scale"])
        self.lwm = float(self.st["lines"])
        self.glow = float(self.st["glow"])
        self.bright = float(self.st["bright"])

    # ---- basics
    def font(self, kind, px, bold=False, sp=0.0):
        key = (kind, round(px * self.k, 1), bold, sp)
        f = self.fonts.get(key)
        if f is None:
            f = QFont(self.fam.get(kind, "Segoe UI"))
            f.setPixelSize(max(6, int(round(px * self.k))))
            f.setBold(bold)
            if sp:
                f.setLetterSpacing(QFont.AbsoluteSpacing, sp)
            f.setHintingPreference(QFont.PreferNoHinting)
            self.fonts[key] = f
        return f

    def text(self, p, x, y, s, px=13, col=None, align="l", kind="ui",
             bold=False, sp=0.0):
        p.setFont(self.font(kind, px, bold, sp))
        p.setPen(col if col is not None else self.pal.text)
        h = px * self.k * 2.0
        if align == "l":
            r = QRectF(x, y - h / 2, 2400, h)
            fl = Qt.AlignLeft | Qt.AlignVCenter
        elif align == "r":
            r = QRectF(x - 2400, y - h / 2, 2400, h)
            fl = Qt.AlignRight | Qt.AlignVCenter
        else:
            r = QRectF(x - 1200, y - h / 2, 2400, h)
            fl = Qt.AlignHCenter | Qt.AlignVCenter
        p.drawText(r, fl, s)

    def tw(self, s, px=13, kind="ui", bold=False, sp=0.0):
        return QFontMetricsF(self.font(kind, px, bold, sp)).horizontalAdvance(s)

    def pen(self, col, w=1.0, cap=Qt.FlatCap, join=Qt.MiterJoin):
        pn = QPen(col)
        pn.setWidthF(max(0.5, w * self.lwm))
        pn.setCapStyle(cap)
        pn.setJoinStyle(join)
        return pn

    def stroke(self, p, path, col, w=1.4, glow=True):
        """Stroke a path with an optional soft glow underneath."""
        if glow and self.glow > 0.02:
            g = QColor(col)
            g.setAlphaF(min(1.0, 0.22 * self.glow * col.alphaF()))
            p.setPen(self.pen(g, w * 3.4, Qt.RoundCap, Qt.RoundJoin))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
        p.setPen(self.pen(col, w, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)

    def line(self, p, x0, y0, x1, y1, col, w=1.0):
        p.setPen(self.pen(col, w))
        p.drawLine(QPointF(x0, y0), QPointF(x1, y1))

    def rect(self, p, x, y, w, h, fill=None, line=None, lw=1.0):
        p.setBrush(fill if fill is not None else Qt.NoBrush)
        p.setPen(self.pen(line, lw) if line is not None else Qt.NoPen)
        p.drawRect(QRectF(x, y, w, h))

    def arc(self, p, cx, cy, r, start, span, col, w=2.0, glow=True):
        path = QPainterPath()
        path.arcMoveTo(QRectF(cx - r, cy - r, 2 * r, 2 * r), start)
        path.arcTo(QRectF(cx - r, cy - r, 2 * r, 2 * r), start, span)
        self.stroke(p, path, col, w, glow)

    def circle(self, p, cx, cy, r, col, w=1.0, fill=None):
        p.setBrush(fill if fill is not None else Qt.NoBrush)
        p.setPen(self.pen(col, w) if col is not None else Qt.NoPen)
        p.drawEllipse(QPointF(cx, cy), r, r)

    # ---- frames
    def frame_path(self, x, y, w, h, style, mirror=False):
        path = QPainterPath()
        if style == "Tech frame":
            a, b = 12.0, 36.0
            if mirror:
                a, b = b, a
            pts = [(x + a, y), (x + w - b, y), (x + w, y + b), (x + w, y + h - a),
                   (x + w - a, y + h), (x + b, y + h), (x, y + h - b), (x, y + a)]
            # the notch on the long diagonal, like a real HUD frame
        elif style == "Chamfer":
            c = 16.0
            pts = [(x + c, y), (x + w - c, y), (x + w, y + c), (x + w, y + h - c),
                   (x + w - c, y + h), (x + c, y + h), (x, y + h - c), (x, y + c)]
        elif style == "Glass":
            path.addRoundedRect(QRectF(x, y, w, h), 14, 14)
            return path
        else:
            path.addRect(QRectF(x, y, w, h))
            return path
        path.moveTo(*pts[0])
        for q in pts[1:]:
            path.lineTo(*q)
        path.closeSubpath()
        return path

    def frame(self, p, x, y, w, h, mirror=False, hot=0.0, rulers=True):
        pal, st = self.pal, self.st["panel"]
        c1 = pal.c1
        edge = mixc(c1, "#ffffff", 0.25 * hot)
        fa = float(self.st["fill"])
        if st == "Minimal":
            self.line(p, x, y + 1, x + w, y + 1, qc(c1, 0.5 + 0.4 * hot), 1.2)
            self.line(p, x, y + 1, x + 26, y + 1, qc(c1, 1.0), 2.4)
            return
        path = self.frame_path(x, y, w, h, st, mirror)
        grad = QLinearGradient(x, y, x, y + h)
        grad.setColorAt(0, qc(mixc(pal.g1, c1, 0.12), fa))
        grad.setColorAt(1, qc(mixc(pal.g2, c1, 0.04), fa * 0.85))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(grad))
        if st != "Brackets":
            p.drawPath(path)
        if st == "Brackets":
            k = 22.0
            for cx_, cy_, dx, dy in ((x, y, 1, 1), (x + w, y, -1, 1),
                                     (x, y + h, 1, -1), (x + w, y + h, -1, -1)):
                pp = QPainterPath()
                pp.moveTo(cx_ + dx * k, cy_)
                pp.lineTo(cx_, cy_)
                pp.lineTo(cx_, cy_ + dy * k)
                self.stroke(p, pp, qc(edge, 0.95), 2.0)
            return
        self.stroke(p, path, qc(edge, 0.55 + 0.4 * hot), 1.5, glow=hot > 0.01 or st == "Tech frame")
        if st in ("Tech frame", "Chamfer"):
            inner = self.frame_path(x + 6, y + 6, w - 12, h - 12, st, mirror)
            p.setPen(self.pen(qc(c1, 0.16 + 0.1 * hot), 1.0))
            p.setBrush(Qt.NoBrush)
            p.drawPath(inner)
        if rulers and self.st["rulers"] and st in ("Tech frame", "Chamfer") and h > 150:
            n = int((h - 90) / 11)
            for i in range(n):
                yy = y + 46 + i * 11
                ln = 7 if i % 4 == 0 else 4
                self.line(p, x + 9, yy, x + 9 + ln, yy, qc(c1, 0.42), 1.0)
                self.line(p, x + w - 9, yy, x + w - 9 - ln, yy, qc(c1, 0.42), 1.0)
        if st == "Tech frame":   # bright corner ticks on the big cuts
            a, b = (12.0, 36.0) if not mirror else (36.0, 12.0)
            self.line(p, x + w - b, y, x + w, y + b, qc(mixc(c1, "#ffffff", 0.3), 0.9), 2.2)
            self.line(p, x + b, y + h, x, y + h - b, qc(mixc(c1, "#ffffff", 0.3), 0.9), 2.2)

    def title(self, p, x, y, label, right=""):
        self.text(p, x, y, label.upper(), 13, self.pal.c1, "l", "ui", True, 2.4)
        if right:
            self.text(p, x + 0, y, "", 10)
        return

    # ---- widgets
    def seg_hbar(self, p, x, y, w, h, frac, n=20, col=None, gap=2.5):
        pal = self.pal
        frac = max(0.0, min(1.0, frac))
        sw = (w - gap * (n - 1)) / n
        lit = frac * n
        for i in range(n):
            on = max(0.0, min(1.0, lit - i))
            base = col or pal.load(100.0 * (i + 0.5) / n * 0.95)
            c = mixc(qc(pal.c2, 1).name(), base, 0.55 + 0.45 * i / max(1, n - 1))
            if on <= 0:
                p.setBrush(qc(pal.c1, 0.10))
            else:
                p.setBrush(qc(mixc(c, "#ffffff", 0.15 * on), 0.35 + 0.65 * on))
            p.setPen(Qt.NoPen)
            p.drawRect(QRectF(x + i * (sw + gap), y, sw, h))

    def stripe_bar(self, p, x, y, w, h, frac, col=None):
        pal = self.pal
        col = col or pal.c1
        p.setPen(self.pen(qc(pal.c1, 0.5), 1.0))
        p.setBrush(qc(pal.c1, 0.08))
        p.drawRect(QRectF(x, y, w, h))
        fw = max(0.0, min(1.0, frac)) * (w - 4)
        if fw > 1:
            p.setPen(Qt.NoPen)
            g = QLinearGradient(x, 0, x + w, 0)
            g.setColorAt(0, qc(pal.c2, 0.9))
            g.setColorAt(1, qc(col, 0.95))
            p.setBrush(QBrush(g))
            p.drawRect(QRectF(x + 2, y + 2, fw, h - 4))
            p.setPen(self.pen(qc("#000000", 0.28), 1.0))
            sx = x + 2
            while sx < x + 2 + fw:
                p.drawLine(QPointF(sx, y + h - 2), QPointF(min(sx + 5, x + 2 + fw), y + 2))
                sx += 9

    def core_bars(self, p, x, y, w, h, loads, cols=2):
        pal = self.pal
        n = len(loads)
        if n == 0:
            return
        per = int(math.ceil(n / float(cols)))
        row_h = min(12.0, h / per)
        colw = (w - 14.0 * (cols - 1)) / cols
        for i, v in enumerate(loads):
            c, r = divmod(i, per)
            bx = x + c * (colw + 14)
            by = y + r * row_h
            v = max(0.0, min(100.0, fnum(v)))
            p.setPen(Qt.NoPen)
            p.setBrush(qc(pal.c1, 0.10))
            p.drawRect(QRectF(bx, by, colw, row_h - 3))
            p.setBrush(qc(pal.load(v), 0.85))
            p.drawRect(QRectF(bx, by, colw * v / 100.0, row_h - 3))

    def vbars(self, p, x, y, w, h, items):
        """items: (label, 0..1, text, colour)."""
        pal = self.pal
        n = len(items)
        if not n:
            return
        slot = w / float(n)
        bw = min(34.0, slot * 0.55)
        for i in range(1, 4):
            yy = y + h * i / 4.0
            p.setPen(self.pen(qc(pal.c1, 0.10), 1.0))
            p.drawLine(QPointF(x, yy), QPointF(x + w, yy))
        for i, (label, frac, text, col) in enumerate(items):
            bx = x + slot * i + (slot - bw) / 2
            frac = max(0.0, min(1.0, frac))
            p.setPen(Qt.NoPen)
            p.setBrush(qc(pal.c1, 0.09))
            p.drawRect(QRectF(bx, y, bw, h))
            segs = 14
            sh = h / segs
            lit = frac * segs
            for s_ in range(segs):
                on = max(0.0, min(1.0, lit - s_))
                if on > 0:
                    p.setBrush(qc(col, 0.35 + 0.6 * on))
                    p.drawRect(QRectF(bx + 2, y + h - (s_ + 1) * sh + 1.5, bw - 4, sh - 3))
            self.text(p, bx + bw / 2, y - 12, text, 13, pal.text, "c", "num", False)
            self.text(p, bx + bw / 2, y + h + 14, label, 10, pal.dim, "c", "ui", True, 1.5)

    def seg_ring(self, p, cx, cy, ro, ri, frac, n=24, col=None, start=-90.0, span=360.0):
        pal = self.pal
        frac = max(0.0, min(1.0, frac))
        lit = frac * n
        step = span / n
        gap = 3.0
        for i in range(n):
            on = max(0.0, min(1.0, lit - i))
            a0 = start + i * step
            path = QPainterPath()
            path.arcMoveTo(QRectF(cx - ro, cy - ro, 2 * ro, 2 * ro), -(a0))
            path.arcTo(QRectF(cx - ro, cy - ro, 2 * ro, 2 * ro), -(a0), -(step - gap))
            path.arcTo(QRectF(cx - ri, cy - ri, 2 * ri, 2 * ri), -(a0 + step - gap), step - gap)
            path.closeSubpath()
            c = col or pal.load(100.0 * i / n)
            if on > 0:
                p.setBrush(qc(mixc(c, "#ffffff", 0.18 * on), 0.30 + 0.70 * on))
                p.setPen(Qt.NoPen)
            else:
                p.setBrush(qc(pal.c1, 0.09))
                p.setPen(Qt.NoPen)
            p.drawPath(path)

    def donut(self, p, cx, cy, r, th, slices, hover=None, total=None):
        """slices: (label, value, colour). Returns [(a0,a1,i)] in degrees
        clockwise from 12 o'clock for hit-testing."""
        pal = self.pal
        tot = total if total else sum(max(0.0, s[1]) for s in slices)
        base = QPainterPath()
        base.addEllipse(QPointF(cx, cy), r, r)
        p.setPen(self.pen(qc(pal.c1, 0.10), th))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(QPointF(cx, cy), r, r)
        spans, cum = [], 0.0
        for i, (label, val, col) in enumerate(slices):
            sweep = 360.0 * max(0.0, val) / tot if tot > 0 else 0.0
            spans.append((cum, cum + sweep, i))
            if sweep > 0.3:
                gap = 2.4 if (len(slices) > 1 and sweep > 5) else 0.0
                hot = (hover == i)
                path = QPainterPath()
                rr = r + (3 if hot else 0)
                rect = QRectF(cx - rr, cy - rr, 2 * rr, 2 * rr)
                path.arcMoveTo(rect, 90 - cum - gap / 2)
                path.arcTo(rect, 90 - cum - gap / 2, -(sweep - gap))
                p.setPen(self.pen(qc(col, 1.0 if hot else 0.85), th + (5 if hot else 0), Qt.FlatCap))
                p.setBrush(Qt.NoBrush)
                p.drawPath(path)
            cum += sweep
        return spans

    def spark(self, p, x, y, w, h, series, ymax=100.0, fill=True, grid=True, n=None):
        """series: [(values, colour)]."""
        pal = self.pal
        if grid:
            for i in range(1, 4):
                yy = y + h * i / 4.0
                pen = self.pen(qc(pal.c1, 0.10), 1.0)
                pen.setStyle(Qt.DotLine)
                p.setPen(pen)
                p.drawLine(QPointF(x, yy), QPointF(x + w, yy))
            p.setPen(self.pen(qc(pal.c1, 0.3), 1.0))
            p.drawLine(QPointF(x, y + h), QPointF(x + w, y + h))
        for vals, col in series:
            vals = [fnum(v) for v in vals]
            if n:
                vals = vals[-n:]
            m = len(vals)
            if m < 2:
                continue
            step = w / float(max(1, (n or m) - 1))
            pts = [QPointF(x + w - (m - 1 - i) * step,
                           y + h - max(0.0, min(1.0, v / ymax)) * h)
                   for i, v in enumerate(vals)]
            path = QPainterPath()
            path.moveTo(pts[0])
            for q in pts[1:]:
                path.lineTo(q)
            if fill:
                fp = QPainterPath(path)
                fp.lineTo(pts[-1].x(), y + h)
                fp.lineTo(pts[0].x(), y + h)
                fp.closeSubpath()
                g = QLinearGradient(0, y, 0, y + h)
                g.setColorAt(0, qc(col, 0.30))
                g.setColorAt(1, qc(col, 0.02))
                p.setPen(Qt.NoPen)
                p.setBrush(QBrush(g))
                p.drawPath(fp)
            self.stroke(p, path, qc(col, 0.95), 1.6, glow=False)
            p.setPen(Qt.NoPen)
            p.setBrush(col)
            p.drawEllipse(pts[-1], 2.6, 2.6)

    def arrow_bar(self, p, x, y, w, label, frac, text, left=False):
        pal = self.pal
        tri = QPolygonF([QPointF(x, y + 7), QPointF(x + 11, y), QPointF(x + 11, y + 14)]
                        if left else
                        [QPointF(x + 11, y + 7), QPointF(x, y), QPointF(x, y + 14)])
        p.setPen(Qt.NoPen)
        p.setBrush(qc(pal.text, 0.9))
        p.drawPolygon(tri)
        self.seg_hbar(p, x + 20, y, w - 20, 14, frac, 16)
        self.text(p, x + 20, y + 28, label, 10, pal.dim, "l", "ui", True, 1.6)
        self.text(p, x + w, y + 28, text, 12, pal.text, "r", "mono")

    def warn_tri(self, p, x, y, s, on):
        pal = self.pal
        col = pal.warn if on else qc(pal.c1, 0.35)
        path = QPainterPath()
        path.moveTo(x, y - s * 0.55)
        path.lineTo(x + s * 0.6, y + s * 0.45)
        path.lineTo(x - s * 0.6, y + s * 0.45)
        path.closeSubpath()
        self.stroke(p, path, col if isinstance(col, QColor) else QColor(col), 1.3, glow=on)
        self.line(p, x, y - s * 0.12, x, y + s * 0.18, col if isinstance(col, QColor) else QColor(col), 1.5)
        p.setPen(Qt.NoPen)
        p.setBrush(col if isinstance(col, QColor) else QColor(col))
        p.drawEllipse(QPointF(x, y + s * 0.32), 1.1, 1.1)

    def radar_base(self, p, cx, cy, r, blips):
        pal = self.pal
        g = QRadialGradient(cx, cy, r)
        g.setColorAt(0, qc(pal.c2, 0.28))
        g.setColorAt(1, qc(pal.c2, 0.05))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(g))
        p.drawEllipse(QPointF(cx, cy), r, r)
        for k in (0.33, 0.66, 1.0):
            self.circle(p, cx, cy, r * k, qc(pal.c1, 0.45 if k == 1.0 else 0.22), 1.0)
        for a in range(0, 180, 45):
            ar = math.radians(a)
            self.line(p, cx - r * math.cos(ar), cy - r * math.sin(ar),
                      cx + r * math.cos(ar), cy + r * math.sin(ar), qc(pal.c1, 0.2), 1.0)
        for ang, rad, col in blips:
            a = math.radians(ang - 90)
            bx, by = cx + r * rad * math.cos(a), cy + r * rad * math.sin(a)
            p.setPen(Qt.NoPen)
            p.setBrush(qc(col, 0.95))
            p.drawEllipse(QPointF(bx, by), 3.0, 3.0)
            p.setBrush(qc(col, 0.22))
            p.drawEllipse(QPointF(bx, by), 7.0, 7.0)
        p.setPen(Qt.NoPen)
        p.setBrush(qc(pal.text, 0.9))
        p.drawEllipse(QPointF(cx, cy), 3.5, 3.5)

    def radar_sweep(self, p, cx, cy, r, ang):
        pal = self.pal
        g = QConicalGradient(cx, cy, -(ang))
        g.setColorAt(0.0, qc(pal.c1, 0.55))
        g.setColorAt(0.12, qc(pal.c1, 0.0))
        g.setColorAt(1.0, qc(pal.c1, 0.0))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(g))
        p.drawEllipse(QPointF(cx, cy), r, r)
        a = math.radians(ang)
        self.line(p, cx, cy, cx + r * math.cos(a), cy + r * math.sin(a), qc(pal.c1, 0.9), 1.4)

    def ruler(self, p, x, y, w, frac):
        """The tick scale with a marker, like the top of a HUD."""
        pal = self.pal
        n = int(w / 8)
        for i in range(n + 1):
            xx = x + i * w / n
            ln = 14 if i % 5 == 0 else 7
            self.line(p, xx, y, xx, y + ln, qc(pal.c1, 0.55), 1.0)
        mx = x + max(0.0, min(1.0, frac)) * w
        tri = QPolygonF([QPointF(mx, y + 20), QPointF(mx - 6, y + 31), QPointF(mx + 6, y + 31)])
        p.setPen(Qt.NoPen)
        p.setBrush(qc(pal.text, 0.95))
        p.drawPolygon(tri)


# ================================================================ data model
SECTORS = [("CPU", "cpu"), ("GPU", "gpu"), ("RAM", "mem"), ("TEMP", "temp"),
           ("DISK", "disk"), ("NET", "net"), ("POWER", "power"),
           ("SCREEN", "screen"), ("APPS", "apps"), ("BRAIN", "brain")]
TITLES = {"cpu": "PROCESSOR", "gpu": "GRAPHICS", "mem": "MEMORY",
          "temp": "TEMPERATURES", "disk": "STORAGE", "net": "NETWORK",
          "power": "POWER & SYSTEM", "screen": "SCREEN TIME",
          "apps": "APP USAGE", "brain": "OPTIMUS BRAIN",
          "procs": "SYSTEM RADAR  /  PROCESSES"}
PANELS = {
    "cpu": (36, 20, 500, 236, False), "gpu": (36, 270, 500, 236, False),
    "mem": (36, 520, 500, 236, False), "radar": (36, 770, 500, 236, False),
    "temp": (1384, 20, 500, 236, True), "net": (1384, 270, 500, 236, True),
    "screen": (1384, 520, 500, 236, True), "apps": (1384, 770, 500, 236, True),
    "disk": (570, 908, 250, 98, False), "power": (835, 908, 250, 98, False),
    "brain": (1100, 908, 250, 98, False),
}
SIDE = {"left": ("cpu", "gpu", "mem", "radar"), "right": ("temp", "net", "screen", "apps"),
        "bottom": ("disk", "power", "brain")}
CX, CY = 960.0, 548.0
R1, R2 = 238.0, 320.0
DET = (240.0, 24.0, 1440.0, 992.0)


class Model:
    """Latest readings from the assistant, with smoothed copies for animation."""

    def __init__(self):
        self.vit, self.use, self.mem, self.st = {}, {}, {}, {}
        self.cur, self.tgt = {}, {}
        self.stamp = 0.0
        self.log = []

    def now(self):
        return self.vit.get("now") or {}

    def gpu(self):
        return self.vit.get("gpu") or {}

    def hist(self, key):
        return (self.vit.get("h") or {}).get(key) or []

    def static(self):
        return self.vit.get("static") or {}

    def set_snap(self, snap):
        self.vit = snap.get("vit") or {}
        self.use = snap.get("use") or {}
        self.mem = snap.get("mem") or {}
        self.st = snap.get("st") or {}
        self.stamp = time.time()
        n, g = self.now(), self.gpu()
        ct, gt = fnum(n.get("ctemp"), -1), fnum(g.get("temp"), -1)
        drives = self.vit.get("drives") or []
        net = fnum(n.get("down")) + fnum(n.get("up"))
        sm = self.use.get("sum") or {}
        apps = self.use.get("apps1") or []
        tot_app = sum(a[1] for a in apps) or 1.0
        t = self.tgt
        t["cpu"] = fnum(n.get("cpu"))
        t["gpu"] = fnum(g.get("util"))
        t["mem"] = fnum(n.get("ram"))
        t["temp"] = max(0.0, (max(ct, gt) - 30.0) / 70.0 * 100.0) if max(ct, gt) > 0 else 0.0
        t["disk"] = fnum(drives[0].get("pct")) if drives else 0.0
        t["net"] = min(100.0, net / 12.5e6 * 100.0)
        t["power"] = fnum(n.get("battery"), 100.0) if n.get("battery") is not None else 100.0
        t["screen"] = min(100.0, (fnum(sm.get("unlocked")) / (12 * 3600.0)) * 100.0)
        t["apps"] = (apps[0][1] / tot_app * 100.0) if apps else 0.0
        t["brain"] = min(100.0, fnum(self.mem.get("facts")) * 5.0)
        for k, v in t.items():
            self.cur.setdefault(k, v)

    def tick(self, dt):
        k = 1.0 - math.exp(-dt * 5.5)
        for key, v in self.tgt.items():
            c = self.cur.get(key, v)
            self.cur[key] = c + (v - c) * k

    def v(self, key):
        return self.cur.get(key, self.tgt.get(key, 0.0))

    def sector(self, key):
        """(value text, sub text) for a ring sector."""
        n, g = self.now(), self.gpu()
        st = self.static()
        if key == "cpu":
            return "%d%%" % round(self.v("cpu")), "Processor load"
        if key == "gpu":
            return "%d%%" % round(self.v("gpu")), g.get("name") or "Graphics load"
        if key == "mem":
            return "%d%%" % round(self.v("mem")), "Memory in use"
        if key == "temp":
            ct, gt = fnum(n.get("ctemp"), -1), fnum(g.get("temp"), -1)
            hot = max(ct, gt)
            return ("%d°" % round(hot) if hot > 0 else "--"), "Hottest part"
        if key == "disk":
            d = (self.vit.get("drives") or [{}])[0]
            return ("%d%%" % round(fnum(d.get("pct")))) if d else "--", "Storage used"
        if key == "net":
            sp = fnum(n.get("down")) + fnum(n.get("up"))
            return fmt_bytes(sp).replace(" ", "").replace("B", "") + "B" if sp else "0B", "Network speed"
        if key == "power":
            b = n.get("battery")
            return ("%d%%" % round(fnum(b))) if b is not None else "AC", "Battery"
        if key == "screen":
            sm = self.use.get("sum") or {}
            return fmt_dur(fnum(sm.get("unlocked"))).replace(" ", ""), "Screen on today"
        if key == "apps":
            apps = self.use.get("apps1") or []
            return (apps[0][0][:9].upper() if apps else "--"), "Most used app"
        if key == "brain":
            return str(int(fnum(self.mem.get("facts")))), "Facts remembered"
        return "", ""


# ================================================================ backgrounds
def paint_background(p, W, H, art, image=None):
    """Paint the chosen background across W x H device-independent pixels."""
    st, pal = art.st, art.pal
    style = st["bgstyle"]
    rnd = random.Random(11)
    if style == "Deep black":
        p.fillRect(0, 0, int(W) + 1, int(H) + 1, QColor("#000000"))
        g = QRadialGradient(W / 2, H / 2, max(W, H) * 0.7)
        g.setColorAt(0, qc(pal.g1, 0.35))
        g.setColorAt(1, qc("#000000", 0.0))
        p.fillRect(QRectF(0, 0, W, H), QBrush(g))
    elif style == "Image file" and image is not None and not image.isNull():
        iw, ih = image.width(), image.height()
        sc = max(W / iw, H / ih)
        p.drawPixmap(QRectF((W - iw * sc) / 2, (H - ih * sc) / 2, iw * sc, ih * sc),
                     image, QRectF(0, 0, iw, ih))
        p.fillRect(QRectF(0, 0, W, H), qc(pal.g2, 0.62))
    else:
        if style in ("Blueprint grid", "Circuit", "Hex lattice", "Scanlines"):
            g = QLinearGradient(0, 0, W, H * 0.6)
            g.setColorAt(0.0, pal.g1)
            g.setColorAt(0.55, mixc(pal.g1, pal.g2, 0.7))
            g.setColorAt(1.0, pal.g2)
        elif style == "Starfield":
            g = QLinearGradient(0, 0, 0, H)
            g.setColorAt(0, mixc(pal.g2, pal.g1, 0.25))
            g.setColorAt(1, pal.g2)
        elif style == "Aurora blobs":
            g = QLinearGradient(0, 0, 0, H)
            g.setColorAt(0, mixc(pal.g2, "#000000", 0.3))
            g.setColorAt(1, pal.g2)
        elif style == "Radial glow":
            g = QRadialGradient(W / 2, H / 2, max(W, H) * 0.75)
            g.setColorAt(0, pal.g1)
            g.setColorAt(1, pal.g2)
        else:      # Theme gradient
            g = QLinearGradient(0, 0, 0, H)
            g.setColorAt(0, pal.g1)
            g.setColorAt(1, pal.g2)
        p.fillRect(QRectF(0, 0, W, H), QBrush(g))
        sc = W / DW
        if style == "Blueprint grid":
            gl = QRadialGradient(W * 0.04, H * 0.5, W * 0.55)
            gl.setColorAt(0, qc(pal.c2, 0.22))
            gl.setColorAt(1, qc(pal.c2, 0.0))
            p.fillRect(QRectF(0, 0, W, H), QBrush(gl))
            step = 24 * sc
            n = 0
            x = 0.0
            while x < W:
                p.setPen(QPen(qc(pal.c1, 0.11 if n % 5 == 0 else 0.045), 1))
                p.drawLine(QPointF(x, 0), QPointF(x, H))
                x += step
                n += 1
            y = 0.0
            n = 0
            while y < H:
                p.setPen(QPen(qc(pal.c1, 0.11 if n % 5 == 0 else 0.045), 1))
                p.drawLine(QPointF(0, y), QPointF(W, y))
                y += step
                n += 1
        elif style == "Circuit":
            p.setBrush(Qt.NoBrush)
            for _ in range(70):
                x, y = rnd.uniform(0, W), rnd.uniform(0, H)
                path = QPainterPath(QPointF(x, y))
                for _s in range(rnd.randint(2, 4)):
                    d = rnd.choice(((1, 0), (0, 1), (-1, 0), (0, -1)))
                    ln = rnd.uniform(30, 140) * sc
                    x, y = x + d[0] * ln, y + d[1] * ln
                    path.lineTo(x, y)
                    if rnd.random() < 0.5:
                        x, y = x + d[1] * 22 * sc + d[0] * 22 * sc, y + d[0] * 22 * sc + d[1] * 22 * sc
                        path.lineTo(x, y)
                p.setPen(QPen(qc(pal.c1, 0.12), 1.2))
                p.drawPath(path)
                p.setPen(Qt.NoPen)
                p.setBrush(qc(pal.c1, 0.3))
                p.drawEllipse(QPointF(x, y), 3 * sc, 3 * sc)
                p.setBrush(Qt.NoBrush)
        elif style == "Hex lattice":
            hr = 40 * sc
            dx, dy = 1.5 * hr, math.sqrt(3) * hr
            p.setPen(QPen(qc(pal.c1, 0.10), 1))
            p.setBrush(Qt.NoBrush)
            for i in range(-1, int(W / dx) + 2):
                for j in range(-1, int(H / dy) + 2):
                    hx = i * dx
                    hy = j * dy + (dy / 2 if i % 2 else 0)
                    poly = QPolygonF([QPointF(hx + hr * math.cos(math.radians(60 * k)),
                                              hy + hr * math.sin(math.radians(60 * k)))
                                      for k in range(6)])
                    p.drawPolygon(poly)
        elif style == "Starfield":
            for _ in range(260):
                x, y = rnd.uniform(0, W), rnd.uniform(0, H)
                r = rnd.choice((0.6, 0.8, 1.0, 1.4)) * sc
                p.setPen(Qt.NoPen)
                p.setBrush(qc(mixc("#ffffff", pal.c1, rnd.random() * 0.5), rnd.uniform(0.25, 0.9)))
                p.drawEllipse(QPointF(x, y), r, r)
        elif style == "Aurora blobs":
            for i in range(5):
                cx, cy = rnd.uniform(0, W), rnd.uniform(0, H)
                r = rnd.uniform(0.3, 0.55) * W
                gg = QRadialGradient(cx, cy, r)
                col = pal.c1 if i % 2 == 0 else pal.c2
                gg.setColorAt(0, qc(col, 0.20))
                gg.setColorAt(1, qc(col, 0.0))
                p.fillRect(QRectF(0, 0, W, H), QBrush(gg))
        elif style == "Scanlines":
            p.setPen(QPen(qc("#000000", 0.22), 1))
            y = 0.0
            while y < H:
                p.drawLine(QPointF(0, y), QPointF(W, y))
                y += 3
    # optional overlay grid for the styles that do not draw their own
    if style not in ("Blueprint grid",) and st["grid"] != "None":
        sc = W / DW
        step = 40 * sc
        if st["grid"] == "Grid":
            p.setPen(QPen(qc(pal.c1, 0.05), 1))
            x = 0.0
            while x < W:
                p.drawLine(QPointF(x, 0), QPointF(x, H))
                x += step
            y = 0.0
            while y < H:
                p.drawLine(QPointF(0, y), QPointF(W, y))
                y += step
        else:
            p.setPen(Qt.NoPen)
            p.setBrush(qc(pal.c1, 0.22))
            x = 0.0
            while x < W:
                y = 0.0
                while y < H:
                    p.drawEllipse(QPointF(x, y), 1.1, 1.1)
                    y += step
                x += step
    vg = QRadialGradient(W / 2, H / 2, max(W, H) * 0.75)
    vg.setColorAt(0.6, qc("#000000", 0.0))
    vg.setColorAt(1.0, qc("#000000", 0.45))
    p.fillRect(QRectF(0, 0, W, H), QBrush(vg))


# ================================================================ dashboard
def slice_cols(pal, n):
    base = pal.c1
    h, s, l, _ = base.getHslF()
    out = []
    for i in range(max(1, n)):
        c = QColor.fromHslF((max(h, 0) + 0.11 * i) % 1.0, min(1.0, max(0.45, s)),
                            min(0.7, max(0.5, l)))
        out.append(mixc(c, pal.c1, 0.25))
    return out


def _blip_pos(name):
    h = 0
    for ch in name:
        h = (h * 31 + ord(ch)) & 0xffff
    return (h % 360)


class DashView(QWidget):
    """The live dashboard. Drawn with cached layers so a frame is cheap."""

    def __init__(self, style, model, on_action=None):
        super().__init__()
        self.st = style
        self.M = model
        self.art = Art(style)
        self.on_action = on_action or (lambda *a: None)
        self.setMouseTracking(True)
        self.setAttribute(Qt.WA_OpaquePaintEvent, True)
        self.setMinimumSize(640, 360)
        self.clock = QElapsedTimer()
        self.clock.start()
        self.t_last = 0.0
        self.t = 0.0
        self.bg_pix = None
        self.bg_key = None
        self.bg_image = None
        self.pcache = {}
        self.pstamp = {}
        self.hover = None          # ("panel", key) / ("sector", key)
        self.hot = {}
        self.detail = None
        self.dprog = 0.0
        self.ripples = []
        self.fps_t = []
        self.fps = 0.0
        self.paint_ms = 0.0
        self.sel = None
        self.sweep = 0.0
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.timeout.connect(self.step)
        self.apply_style(first=True)
        self.core_cache = None
        self.core_key = None
        self.layout_s = (1.0, 0.0, 0.0)

    # ---------------------------------------------------------- control
    def apply_style(self, first=False):
        self.art.refresh()
        self.bg_key = None
        self.core_key = None
        self.pcache.clear()
        self.pstamp.clear()
        img = self.st["bgimage"]
        self.bg_image = None
        if self.st["bgstyle"] == "Image file" and img and os.path.isfile(img):
            pm = QPixmap(img)
            if not pm.isNull():
                self.bg_image = pm
        self.timer.setInterval(int(1000 / max(20, int(self.st["fps"]))))
        self.update()

    def start(self):
        if not self.timer.isActive():
            self.t_last = self.clock.elapsed() / 1000.0
            self.timer.start()

    def stop(self):
        self.timer.stop()

    def showEvent(self, e):
        self.start()
        super().showEvent(e)

    def hideEvent(self, e):
        self.stop()
        super().hideEvent(e)

    def open_detail(self, key):
        self.detail = key
        self.pcache.pop("det", None)

    def close_detail(self):
        self.detail = None

    # ------------------------------------------------------------ frame
    def step(self):
        now = self.clock.elapsed() / 1000.0
        dt = max(0.001, min(0.1, now - self.t_last))
        self.t_last = now
        self.t += dt * float(self.st["speed"])
        self.sweep = (self.sweep + dt * 110.0 * float(self.st["speed"])) % 360.0
        self.M.tick(dt)
        for k in list(self.hot):
            tgt = 1.0 if (self.hover and self.hover[1] == k) else 0.0
            self.hot[k] += (tgt - self.hot[k]) * (1 - math.exp(-dt * 12))
        for k in ("cpu", "gpu", "mem", "temp", "disk", "net", "power", "screen",
                  "apps", "brain", "radar"):
            self.hot.setdefault(k, 0.0)
        want = 1.0 if self.detail else 0.0
        self.dprog += (want - self.dprog) * (1 - math.exp(-dt * 14))
        if abs(self.dprog - want) < 0.004:
            self.dprog = want
        self.ripples = [r for r in self.ripples if now - r[2] < 1.1]
        self.fps_t.append(now)
        while self.fps_t and now - self.fps_t[0] > 1.0:
            self.fps_t.pop(0)
        self.fps = len(self.fps_t)
        self.update()

    # ------------------------------------------------------------ layout
    def to_design(self, pt):
        s, ox, oy = self.layout_s
        return QPointF((pt.x() - ox) / s, (pt.y() - oy) / s)

    def panel_at(self, d):
        for key, (x, y, w, h, m) in PANELS.items():
            if not self.visible_panel(key):
                continue
            if x <= d.x() <= x + w and y <= d.y() <= y + h:
                return key
        return None

    def visible_panel(self, key):
        for side, keys in SIDE.items():
            if key in keys:
                return bool(self.st[side])
        return True

    def sector_at(self, d):
        dx, dy = d.x() - CX, d.y() - CY
        r = math.hypot(dx, dy)
        if r < R1 - 6 or r > R2 + 40:
            return None
        ang = (math.degrees(math.atan2(dx, -dy)) + 360.0) % 360.0
        idx = int(ang // 36.0)
        return SECTORS[idx][1]

    def mouseMoveEvent(self, e):
        d = self.to_design(e.position())
        if self.detail:
            self.setCursor(Qt.ArrowCursor)
            return
        k = self.panel_at(d)
        if k:
            self.hover = ("panel", k)
        else:
            s = self.sector_at(d)
            self.hover = ("sector", s) if s else None
        self.setCursor(Qt.PointingHandCursor if self.hover else Qt.ArrowCursor)

    def leaveEvent(self, e):
        self.hover = None

    def mousePressEvent(self, e):
        d = self.to_design(e.position())
        self.ripples.append((d.x(), d.y(), self.clock.elapsed() / 1000.0))
        if self.detail:
            x, y, w, h = DET
            if not (x <= d.x() <= x + w and y <= d.y() <= y + h) or \
                    (x + w - 70 <= d.x() <= x + w and y <= d.y() <= y + 60):
                self.close_detail()
            return
        k = self.panel_at(d)
        if k:
            self.open_detail(k)
            return
        s = self.sector_at(d)
        if s:
            self.open_detail(s)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape and self.detail:
            self.close_detail()
        else:
            super().keyPressEvent(e)

    # -------------------------------------------------------- paint
    def paintEvent(self, ev):
        t0 = time.perf_counter()
        W, H = self.width(), self.height()
        dpr = self.devicePixelRatioF()
        s = min(W / DW, H / DH)
        ox, oy = (W - DW * s) / 2.0, (H - DH * s) / 2.0
        self.layout_s = (s, ox, oy)
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing |
                         QPainter.SmoothPixmapTransform)
        key = (W, H, dpr, self.st["theme"], self.st["c1"], self.st["c2"],
               self.st["bgstyle"], self.st["grid"], self.st["bgimage"])
        if self.bg_pix is None or self.bg_key != key:
            pm = QPixmap(int(W * dpr) + 1, int(H * dpr) + 1)
            pm.setDevicePixelRatio(dpr)
            bp = QPainter(pm)
            bp.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
            paint_background(bp, W, H, self.art, self.bg_image)
            bp.end()
            self.bg_pix, self.bg_key = pm, key
        p.drawPixmap(0, 0, self.bg_pix)
        p.translate(ox, oy)
        p.scale(s, s)
        art = self.art
        if self.dprog < 0.995:
            self.refresh_panels(s * dpr)
            for k in PANELS:
                if self.visible_panel(k):
                    self.blit_panel(p, k)
            if self.st["rulers"]:
                self.draw_top_bottom(p)
            self.draw_core(p)
            self.draw_overlays(p)
        if self.dprog > 0.004:
            self.draw_detail(p, s * dpr)
        now = self.clock.elapsed() / 1000.0
        for rx, ry, t0_ in self.ripples:
            a = (now - t0_) / 1.1
            p.setPen(art.pen(qc(art.pal.c1, 0.5 * (1 - a)), 1.6))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(rx, ry), 6 + 70 * a, 6 + 70 * a)
        if self.st["showfps"]:
            self.paint_ms += (((time.perf_counter() - t0) * 1000.0) - self.paint_ms) * 0.1
            art.text(p, DW - 20, DH - 14, "%d FPS   paint %.1f ms" % (self.fps, self.paint_ms),
                     12, art.pal.warn, "r", "mono")
        p.end()

    # ---------------------------------------------------------- panels
    def refresh_panels(self, scale):
        t0 = time.perf_counter()
        now = self.clock.elapsed() / 1000.0
        order = sorted((k for k in PANELS if self.visible_panel(k)),
                       key=lambda k: self.pstamp.get(k, -1.0))
        for k in order:
            age = now - self.pstamp.get(k, -1.0)
            if age < 0.05:
                continue
            if self.pstamp.get(k, -1.0) >= 0 and (time.perf_counter() - t0) > 0.004:
                break
            self.render_panel(k, scale)
            self.pstamp[k] = now

    def render_panel(self, key, scale):
        x, y, w, h, mirror = PANELS[key]
        pm = self.pcache.get(key)
        sz = (int(w * scale) + 2, int(h * scale) + 2)
        if pm is None or (pm.width(), pm.height()) != sz:
            pm = QPixmap(*sz)
        pm.fill(Qt.transparent)
        q = QPainter(pm)
        q.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing |
                         QPainter.SmoothPixmapTransform)
        q.scale(scale, scale)
        self.draw_panel(q, key, w, h, mirror, self.hot.get(key, 0.0))
        q.end()
        self.pcache[key] = pm

    def blit_panel(self, p, key):
        pm = self.pcache.get(key)
        if pm is None:
            return
        x, y, w, h, m = PANELS[key]
        p.drawPixmap(QRectF(x, y, w + 2 / max(self.layout_s[0], 0.1) * 0, h),
                     pm, QRectF(0, 0, pm.width() - 2, pm.height() - 2))

    def draw_panel(self, p, key, w, h, mirror, hot):
        art, pal = self.art, self.art.pal
        art.frame(p, 1, 1, w - 2, h - 2, mirror, hot)
        if self.st["panel"] in ("Minimal",):
            art.text(p, 14, 24, TITLES.get(key, key.upper()), 14, pal.c1, "l", "ui", True, 2.4)
        else:
            art.text(p, 30 if not mirror else 22, 26, TITLES.get(key, key.upper()), 14,
                     pal.c1, "l", "ui", True, 2.4)
        fn = getattr(self, "p_" + key, None)
        if fn:
            try:
                fn(p, w, h)
            except Exception:
                log_error("panel " + key)

    # --- panel contents (local coordinates, 0..w x 0..h)
    def p_cpu(self, p, w, h):
        a, pal, M = self.art, self.art.pal, self.M
        n, stc = M.now(), M.static()
        v = M.v("cpu")
        a.text(p, 30, 76, "%d" % round(v), 50, pal.load(v), "l", "num")
        a.text(p, 30 + a.tw("%d" % round(v), 50, "num") + 4, 88, "%", 16, pal.dim, "l", "num")
        a.seg_hbar(p, 30, 108, 190, 9, v / 100.0, 18)
        a.text(p, 30, 134, (stc.get("cpu") or "Processor")[:34], 11, pal.dim, "l", "ui")
        a.text(p, 30, 150, "%s cores / %s threads   %s MHz" % (
            stc.get("cores", "-"), stc.get("threads", "-"), int(fnum(n.get("mhz")))), 11,
            pal.dim, "l", "mono")
        loads = n.get("cores") if isinstance(n.get("cores"), list) else []
        a.core_bars(p, 270, 50, 200, 100, loads[:16], 2)
        a.warn_tri(p, w - 30, 26, 14, v > 85)
        a.spark(p, 30, 166, w - 60, 52, [(M.hist("cpu"), pal.c1)], 100.0)

    def p_gpu(self, p, w, h):
        a, pal, M = self.art, self.art.pal, self.M
        g = M.gpu()
        v = M.v("gpu")
        cx, cy = 96, 128
        a.seg_ring(p, cx, cy, 66, 50, v / 100.0, 24)
        a.circle(p, cx, cy, 42, qc(pal.c1, 0.35), 1.2)
        a.text(p, cx, cy - 2, "%03d" % round(v), 24, pal.text, "c", "num")
        a.text(p, cx, cy + 22, "LOAD", 10, pal.dim, "c", "ui", True, 2)
        a.text(p, 190, 62, (g.get("name") or "No GPU data")[:28], 12, pal.text, "l", "ui", True)
        mu, mt = fnum(g.get("mem_used")), fnum(g.get("mem_total"), 1.0)
        a.text(p, 190, 90, "VRAM", 10, pal.dim, "l", "ui", True, 1.6)
        a.text(p, w - 26, 90, "%.1f / %.1f GB" % (mu / 1024.0, mt / 1024.0), 11, pal.text, "r", "mono")
        a.seg_hbar(p, 190, 98, w - 216, 8, mu / max(1.0, mt), 20)
        a.text(p, 190, 130, "TEMP  %s" % ("%d°C" % fnum(g.get("temp")) if g.get("temp") is not None else "--"),
               12, pal.text, "l", "mono")
        a.text(p, 190, 150, "POWER %s" % ("%.0f W" % fnum(g.get("power")) if g.get("power") is not None else "--"),
               12, pal.text, "l", "mono")
        a.text(p, 340, 130, "CLOCK %s" % ("%d MHz" % fnum(g.get("clock")) if g.get("clock") is not None else "--"),
               12, pal.text, "l", "mono")
        a.spark(p, 190, 168, w - 216, 50, [(M.hist("gpu"), pal.c1), (M.hist("vram"), pal.c2)], 100.0)

    def p_mem(self, p, w, h):
        a, pal, M = self.art, self.art.pal, self.M
        n = M.now()
        v = M.v("mem")
        used, tot = fnum(n.get("ram_used")), fnum(n.get("ram_total"), 1.0)
        cols = slice_cols(pal, 3)
        a.donut(p, 100, 128, 54, 15, [("Used", v, pal.load(v)), ("Free", 100 - v, qc(pal.c1, 0.22))])
        a.text(p, 100, 126, "%d%%" % round(v), 24, pal.text, "c", "num")
        a.text(p, 100, 150, "IN USE", 10, pal.dim, "c", "ui", True, 2)
        a.text(p, 196, 70, "USED", 10, pal.dim, "l", "ui", True, 1.6)
        a.text(p, 196, 92, "%s" % fmt_bytes(used), 18, pal.text, "l", "num")
        a.text(p, 196, 124, "TOTAL", 10, pal.dim, "l", "ui", True, 1.6)
        a.text(p, 196, 146, "%s" % fmt_bytes(tot), 18, pal.text, "l", "num")
        a.spark(p, 316, 56, w - 340, 70, [(M.hist("ram"), pal.c1)], 100.0)
        sw = fnum(n.get("swap"))
        a.text(p, 316, 150, "SWAP %d%%" % round(sw), 11, pal.dim, "l", "mono")
        a.seg_hbar(p, 316, 164, w - 340, 8, sw / 100.0, 14)
        a.text(p, 30, 214, "Click for details", 10, pal.dim, "l", "ui")

    def p_radar(self, p, w, h):
        a, pal, M = self.art, self.art.pal, self.M
        procs = M.vit.get("procs") or []
        blips = []
        for nm, c, rss in procs[:10]:
            blips.append((_blip_pos(nm), 0.25 + 0.7 * min(1.0, fnum(c) / 60.0 + 0.05),
                          pal.load(fnum(c) * 1.5)))
        a.radar_base(p, 110, 132, 78, blips)
        for i, (nm, c, rss) in enumerate(procs[:6]):
            yy = 58 + i * 27
            a.text(p, 222, yy, str(nm)[:20], 12, pal.text, "l", "ui", True)
            a.text(p, w - 26, yy, "%d%%" % round(fnum(c)), 12, pal.dim, "r", "mono")
            a.stripe_bar(p, 222, yy + 8, w - 248, 5, min(1.0, fnum(c) / 100.0))

    def p_temp(self, p, w, h):
        a, pal, M = self.art, self.art.pal, self.M
        n, g = M.now(), M.gpu()
        ct, gt = fnum(n.get("ctemp"), -1), fnum(g.get("temp"), -1)
        items = []
        for lab, t in (("CPU", ct), ("GPU", gt)):
            if t > 0:
                items.append((lab, (t - 30) / 70.0, "%d°" % round(t), pal.load((t - 30) / 70.0 * 100.0)))
        if not items:
            items = [("N/A", 0.0, "--", pal.c1)]
        a.vbars(p, 40, 74, 170, 110, items)
        a.text(p, w - 26, 66, datetime.now().strftime("%I:%M %p").lstrip("0"), 26, pal.text, "r", "num")
        hot = max(ct, gt)
        a.text(p, w - 26, 100, ("%d °C" % round(hot)) if hot > 0 else "-- °C", 20, pal.dim, "r", "num")
        a.seg_hbar(p, 250, 124, w - 276, 14, max(0.0, hot - 30) / 70.0 if hot > 0 else 0.0, 12)
        a.text(p, 250, 156, "ENERGY", 10, pal.dim, "l", "ui", True, 2)
        a.warn_tri(p, w - 40, 186, 16, hot > 85)
        a.spark(p, 250, 170, w - 330, 44, [(M.hist("ctemp"), pal.c1), (M.hist("gtemp"), pal.c2)], 100.0, grid=False)

    def p_net(self, p, w, h):
        a, pal, M = self.art, self.art.pal, self.M
        n, net = M.now(), (M.vit.get("net") or {})
        dn, up = fnum(n.get("down")), fnum(n.get("up"))
        a.arrow_bar(p, 28, 44, w - 56, "DOWNLOAD", min(1.0, dn / 12.5e6), fmt_bytes(dn) + "/s", left=True)
        a.arrow_bar(p, 28, 96, w - 56, "UPLOAD", min(1.0, up / 6.0e6), fmt_bytes(up) + "/s")
        a.text(p, 28, 146, ("%s  %s%%" % (net.get("ssid") or "Network", net.get("signal", ""))), 11, pal.dim, "l", "mono")
        a.text(p, w - 28, 146, str(net.get("ip") or ""), 11, pal.dim, "r", "mono")
        dh, uh = M.hist("down"), M.hist("up")
        ym = max([1.0] + [fnum(v) for v in dh[-60:]] + [fnum(v) for v in uh[-60:]])
        a.spark(p, 28, 160, w - 56, 58, [(dh, pal.c1), (uh, pal.c2)], ym)

    def p_screen(self, p, w, h):
        a, pal, M = self.art, self.art.pal, self.M
        sm = (M.use.get("sum") or {})
        a.text(p, 30, 68, fmt_dur(fnum(sm.get("unlocked"))), 30, pal.text, "l", "num")
        a.text(p, 30, 94, "SCREEN ON TODAY", 10, pal.dim, "l", "ui", True, 2)
        a.text(p, 30, 122, "%d unlocks   active %s" % (int(fnum(sm.get("unlocks"))),
                                                      fmt_dur(fnum(sm.get("active")))), 11, pal.dim, "l", "mono")
        wk = M.use.get("week") or []
        items = []
        for lab, act, idle, lock in wk[-7:]:
            hrs = (fnum(act) + fnum(idle)) / 3600.0
            items.append((str(lab)[:2].upper(), min(1.0, hrs / 12.0), "", pal.c1))
        a.vbars(p, 250, 64, w - 280, 110, items)
        tl = M.use.get("timeline") or []
        # today strip
        x0, wd, y0 = 30, w - 60, 202
        a.rect(p, x0, y0, wd, 8, qc(pal.c1, 0.09))
        day0 = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
        for s0, s1, state in tl:
            xa, xb = x0 + (s0 - day0) / 86400.0 * wd, x0 + (s1 - day0) / 86400.0 * wd
            c = pal.c1 if state == "on" else (qc(pal.c2, 0.4) if state == "locked" else qc(pal.c1, 0.0))
            if xb > xa:
                a.rect(p, xa, y0, max(1.0, xb - xa), 8, c)

    def p_apps(self, p, w, h):
        a, pal, M = self.art, self.art.pal, self.M
        apps = (M.use.get("apps1") or [])[:6]
        if not apps:
            a.text(p, w / 2, h / 2, "No app data yet", 13, pal.dim, "c")
            return
        cols = slice_cols(pal, len(apps))
        sl = [(nm, secs, cols[i]) for i, (nm, secs) in enumerate(apps)]
        a.donut(p, 100, 130, 56, 16, sl)
        tot = sum(s[1] for s in sl) or 1.0
        a.text(p, 100, 126, fmt_dur(tot).replace(" ", ""), 17, pal.text, "c", "num")
        a.text(p, 100, 148, "TODAY", 10, pal.dim, "c", "ui", True, 2)
        for i, (nm, secs, c) in enumerate(sl):
            yy = 60 + i * 26
            p.setPen(Qt.NoPen)
            p.setBrush(c)
            p.drawRect(QRectF(196, yy - 5, 10, 10))
            a.text(p, 214, yy, str(nm)[:18], 12, pal.text, "l", "ui", True)
            a.text(p, w - 26, yy, "%d%%" % round(100 * secs / tot), 12, pal.dim, "r", "mono")

    def p_disk(self, p, w, h):
        a, pal, M = self.art, self.art.pal, self.M
        for i, d in enumerate((M.vit.get("drives") or [])[:2]):
            yy = 46 + i * 24
            pc = fnum(d.get("pct"))
            a.text(p, 22, yy, str(d.get("name", ""))[:4], 11, pal.text, "l", "mono")
            a.stripe_bar(p, 54, yy - 6, w - 110, 11, pc / 100.0, pal.load(pc))
            a.text(p, w - 20, yy, "%d%%" % round(pc), 11, pal.dim, "r", "mono")

    def p_power(self, p, w, h):
        a, pal, M = self.art, self.art.pal, self.M
        n = M.now()
        b = n.get("battery")
        if b is None:
            a.text(p, w / 2, 56, "AC POWER", 18, pal.text, "c", "num")
            return
        a.seg_hbar(p, 22, 40, w - 44, 14, fnum(b) / 100.0, 14)
        a.text(p, 22, 74, "%d%%  %s" % (round(fnum(b)), "CHARGING" if n.get("plugged") else "ON BATTERY"),
               12, pal.text, "l", "mono")
        a.text(p, w - 22, 74, "", 11, pal.dim, "r", "mono")

    def p_brain(self, p, w, h):
        a, pal, M = self.art, self.art.pal, self.M
        mem, st = M.mem, M.st
        a.text(p, 22, 56, "%d FACTS" % int(fnum(mem.get("facts"))), 17, pal.text, "l", "num")
        a.text(p, 22, 80, ("%s  %s" % ("MUTED" if st.get("muted") else "LISTENING",
                                       "LOCKED" if st.get("lock") else "")).strip(), 11, pal.dim, "l", "mono")

    # ------------------------------------------------- ruler & chrome
    def draw_top_bottom(self, p):
        a, pal, M = self.art, self.art.pal, self.M
        if self.st["bottom"] is False and False:
            return
        # top-centre tick ruler with the cpu marker
        a.ruler(p, 640, 26, 640, M.v("cpu") / 100.0)
        a.text(p, 960, 76, datetime.now().strftime("%A  %d %B  %I:%M:%S %p"), 13, pal.dim, "c", "ui", True, 2)
        # side arrow bars like the reference
        a.arrow_bar(p, 570, 526, 270, "", M.v("cpu") / 100.0, "", left=True) if False else None

    # ------------------------------------------------------------ core
    def sector_info(self):
        return [(lab, k, self.M.v(k)) for lab, k in SECTORS]

    def draw_core(self, p):
        a, pal, M, st = self.art, self.art.pal, self.M, self.st
        style = st["core"]
        fn = getattr(self, "core_" + style.lower(), self.core_segmented)
        p.save()
        try:
            fn(p)
        except Exception:
            log_error("core " + style)
        p.restore()
        self.core_centre(p)

    def core_centre(self, p):
        a, pal, M = self.art, self.art.pal, self.M
        hv = self.hover[1] if (self.hover and self.hover[0] == "sector") else None
        if hv is None and self.hover and self.hover[0] == "panel" and self.hover[1] in dict((k, 1) for _, k in SECTORS):
            hv = self.hover[1]
        if hv:
            val, sub = M.sector(hv)
            lab = [l for l, k in SECTORS if k == hv][0]
            a.text(p, CX, CY - 34, lab, 14, pal.c1, "c", "ui", True, 4)
            a.text(p, CX, CY + 2, val, 44, pal.text, "c", "num")
            a.text(p, CX, CY + 42, sub[:26], 12, pal.dim, "c", "ui")
        else:
            muted = M.st.get("muted")
            a.text(p, CX, CY - 22, "OPTIMUS", 30, pal.text, "c", "num", False, 4)
            a.text(p, CX, CY + 14, datetime.now().strftime("%I:%M %p").lstrip("0"), 20, pal.c1, "c", "num")
            a.text(p, CX, CY + 44, "MUTED" if muted else "ONLINE", 11, pal.warn if muted else pal.dim, "c", "ui", True, 4)

    def _sector_path(self, i, r1, r2, a_gap=2.2):
        a0 = i * 36.0 + a_gap
        sp = 36.0 - 2 * a_gap
        path = QPainterPath()
        o = QRectF(CX - r2, CY - r2, 2 * r2, 2 * r2)
        n_ = QRectF(CX - r1, CY - r1, 2 * r1, 2 * r1)
        path.arcMoveTo(o, 90 - a0)
        path.arcTo(o, 90 - a0, -sp)
        path.arcTo(n_, 90 - a0 - sp, sp)
        path.closeSubpath()
        return path

    def _blocks(self, p, r, n, size, lit, rot=0.0, col=None):
        a, pal = self.art, self.art.pal
        p.setPen(Qt.NoPen)
        for i in range(n):
            ang = rot + i * 360.0 / n
            on = max(0.0, min(1.0, lit - i))
            c = col or pal.c1
            p.setBrush(qc(c, 0.12 + 0.75 * on))
            p.save()
            p.translate(CX, CY)
            p.rotate(ang)
            p.drawRect(QRectF(-size[0] / 2, -r, size[0], size[1]))
            p.restore()

    def core_segmented(self, p):
        a, pal, M, st = self.art, self.art.pal, self.M, self.st
        hv = self.hover[1] if (self.hover and self.hover[0] == "sector") else None
        # outer sectors, like the reference: outlined band + filled level + thin inner arc
        for i, (lab, key) in enumerate(SECTORS):
            v = M.v(key) / 100.0
            hot = 1.0 if hv == key else 0.0
            path = self._sector_path(i, R1, R2)
            p.setPen(a.pen(qc(pal.c1, 0.35 + 0.4 * hot), 1.4))
            p.setBrush(qc(pal.c1, 0.04 + 0.08 * hot))
            p.drawPath(path)
            a0 = i * 36.0 + 3.6
            sp = (36.0 - 7.2) * max(0.02, min(1.0, v))
            lv = QPainterPath()
            r1, r2 = R1 + 16, R2 - 16
            o = QRectF(CX - r2, CY - r2, 2 * r2, 2 * r2)
            n_ = QRectF(CX - r1, CY - r1, 2 * r1, 2 * r1)
            lv.arcMoveTo(o, 90 - a0)
            lv.arcTo(o, 90 - a0, -sp)
            lv.arcTo(n_, 90 - a0 - sp, sp)
            lv.closeSubpath()
            p.setPen(Qt.NoPen)
            p.setBrush(qc(pal.load(v * 100), 0.38 + 0.25 * hot))
            p.drawPath(lv)
            mid = (R1 + R2) / 2
            a.arc(p, CX, CY, mid, 90 - (i * 36 + 4), -28, qc(pal.c1, 0.55), 1.0, False)
            ang = math.radians(i * 36 + 18)
            tx, ty = CX + (R2 + 30) * math.sin(ang), CY - (R2 + 30) * math.cos(ang)
            a.text(p, tx, ty - 7, lab, 11, qc(pal.c1, 0.9 if hot else 0.6), "c", "ui", True, 2)
            a.text(p, tx, ty + 8, M.sector(key)[0], 12, pal.text, "c", "num")
        # inner dotted ring: progress of the overall load, with a travelling spark
        n = int(st["segments"])
        avg = sum(M.v(k) for _, k in SECTORS[:4]) / 4.0 / 100.0
        lit = (0.15 + 0.85 * avg) * n
        head = (self.t * 8.0) % n
        p.setPen(Qt.NoPen)
        for i in range(n):
            ang = i * 360.0 / n
            on = 1.0 if i < lit else 0.0
            d = (head - i) % n
            glow = max(0.0, 1.0 - d / 6.0)
            p.setBrush(qc(pal.c1, 0.10 + 0.55 * on * (0.5 + 0.5 * (i / n)) + 0.35 * glow))
            p.save()
            p.translate(CX, CY)
            p.rotate(ang)
            p.drawRect(QRectF(-6, -206, 12, 16 + 6 * (i / n)))
            p.restore()
        a.circle(p, CX, CY, 176, qc(pal.c1, 0.5), 1.6)
        a.circle(p, CX, CY, 166, qc(pal.c1, 0.16), 1.0)
        # crosshair
        for dx, dy in ((-52, 0), (52, 0), (0, -52), (0, 52)):
            a.line(p, CX + dx * 0.55, CY + dy * 0.55, CX + dx, CY + dy, qc(pal.c1, 0.6), 1.2)
        a.arc(p, CX, CY, 150, 90 - self.sweep, -60, qc(pal.c1, 0.55), 2.0, True)

    def core_optimus(self, p):
        a, pal, M = self.art, self.art.pal, self.M
        avg = sum(M.v(k) for _, k in SECTORS[:4]) / 400.0
        for i, (r, sp, w_) in enumerate(((300, 14, 3.0), (262, -22, 2.0), (224, 30, 2.0), (188, -40, 1.6))):
            base = self.t * sp
            for k in range(3):
                a.arc(p, CX, CY, r, base + k * 120, 70 + 20 * avg, qc(pal.c1 if i % 2 == 0 else pal.c2, 0.85), w_)
            a.circle(p, CX, CY, r, qc(pal.c1, 0.10), 1.0)
        for i, (lab, key) in enumerate(SECTORS):
            ang = math.radians(i * 36 + 18)
            r0, r1 = 318, 318 + 22 * M.v(key) / 100.0 + 4
            a.line(p, CX + r0 * math.sin(ang), CY - r0 * math.cos(ang),
                   CX + r1 * math.sin(ang), CY - r1 * math.cos(ang), pal.load(M.v(key)), 4)
        hexp = QPolygonF([QPointF(CX + 140 * math.cos(math.radians(60 * k + 30 + self.t * 6)),
                                  CY + 140 * math.sin(math.radians(60 * k + 30 + self.t * 6))) for k in range(6)])
        p.setPen(a.pen(qc(pal.c1, 0.5), 1.4))
        p.setBrush(Qt.NoBrush)
        p.drawPolygon(hexp)

    def core_reactor(self, p):
        a, pal, M = self.art, self.art.pal, self.M
        pulse = 0.5 + 0.5 * math.sin(self.t * 2.2)
        g = QRadialGradient(CX, CY, 150)
        g.setColorAt(0, qc(pal.c1, 0.35 + 0.2 * pulse))
        g.setColorAt(1, qc(pal.c1, 0.0))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(g))
        p.drawEllipse(QPointF(CX, CY), 150, 150)
        for r in (300, 250, 200, 150):
            a.circle(p, CX, CY, r, qc(pal.c1, 0.22), 1.2)
        for i in range(10):
            key = SECTORS[i][1]
            v = M.v(key) / 100.0
            ang = i * 36.0 + self.t * 10
            a.arc(p, CX, CY, 275, 90 - ang, -(26 * (0.2 + 0.8 * v)), pal.load(v * 100), 8)
        for i in range(3):
            ang = math.radians(self.t * 40 + i * 120)
            tri = QPolygonF([QPointF(CX + 200 * math.cos(ang), CY + 200 * math.sin(ang)),
                             QPointF(CX + 224 * math.cos(ang + 0.1), CY + 224 * math.sin(ang + 0.1)),
                             QPointF(CX + 224 * math.cos(ang - 0.1), CY + 224 * math.sin(ang - 0.1))])
            p.setBrush(qc(pal.c1, 0.8))
            p.drawPolygon(tri)

    def core_radar(self, p):
        a, pal, M = self.art, self.art.pal, self.M
        blips = []
        for nm, c, rss in (M.vit.get("procs") or [])[:12]:
            blips.append((_blip_pos(nm), 0.3 + 0.6 * min(1.0, fnum(c) / 50.0 + 0.05), pal.load(fnum(c) * 1.4)))
        a.radar_base(p, CX, CY, 310, blips)
        a.radar_sweep(p, CX, CY, 310, self.sweep - 90)

    def core_orbit(self, p):
        a, pal, M = self.art, self.art.pal, self.M
        for i, (lab, key) in enumerate(SECTORS):
            r = 120 + i * 20
            a.circle(p, CX, CY, r, qc(pal.c1, 0.14), 1.0)
            ang = math.radians(self.t * (22 - i * 1.4) + i * 47)
            x, y = CX + r * math.cos(ang), CY + r * math.sin(ang)
            col = pal.load(M.v(key))
            p.setPen(Qt.NoPen)
            p.setBrush(qc(col, 0.2))
            p.drawEllipse(QPointF(x, y), 11, 11)
            p.setBrush(col)
            p.drawEllipse(QPointF(x, y), 4.5, 4.5)
            a.arc(p, CX, CY, r, 90 - math.degrees(ang) + 90, 40 * M.v(key) / 100.0 + 6, qc(col, 0.7), 2.0)

    def core_pulse(self, p):
        a, pal, M = self.art, self.art.pal, self.M
        avg = sum(M.v(k) for _, k in SECTORS[:4]) / 400.0
        for i in range(5):
            ph = (self.t * 0.35 + i / 5.0) % 1.0
            a.circle(p, CX, CY, 90 + ph * 230, qc(pal.c1, 0.5 * (1 - ph)), 2.0)
        path = QPainterPath()
        n = 240
        for i in range(n + 1):
            ang = i / n * 2 * math.pi
            k = SECTORS[int(i / n * 10) % 10][1]
            amp = 5 + 26 * M.v(k) / 100.0
            r = 200 + amp * math.sin(ang * 12 + self.t * 3.0)
            pt = QPointF(CX + r * math.sin(ang), CY - r * math.cos(ang))
            if i == 0:
                path.moveTo(pt)
            else:
                path.lineTo(pt)
        a.stroke(p, path, qc(pal.c1, 0.95), 2.0)

    def core_readout(self, p):
        a, pal, M = self.art, self.art.pal, self.M
        for i, (lab, key) in enumerate(SECTORS):
            v = M.v(key) / 100.0
            ang = math.radians(i * 36 + 18)
            for k in range(14):
                on = k / 14.0 < v
                r0 = 190 + k * 9
                x0, y0 = CX + r0 * math.sin(ang), CY - r0 * math.cos(ang)
                p.save()
                p.translate(x0, y0)
                p.rotate(i * 36 + 18)
                p.setPen(Qt.NoPen)
                p.setBrush(qc(pal.load(k / 14.0 * 100) if on else pal.c1, 0.85 if on else 0.10))
                p.drawRect(QRectF(-11, -3, 22, 6))
                p.restore()
            tx, ty = CX + 340 * math.sin(ang), CY - 340 * math.cos(ang)
            a.text(p, tx, ty, lab, 11, pal.dim, "c", "ui", True, 2)

    def core_minimal(self, p):
        a, pal, M = self.art, self.art.pal, self.M
        avg = sum(M.v(k) for _, k in SECTORS[:4]) / 4.0
        a.circle(p, CX, CY, 230, qc(pal.c1, 0.16), 6)
        a.arc(p, CX, CY, 230, 90, -360 * avg / 100.0, pal.load(avg), 6)
        a.circle(p, CX, CY, 180, qc(pal.c1, 0.08), 1.0)

    def draw_overlays(self, p):
        a, pal = self.art, self.art.pal
        # live radar sweep on the radar panel
        if self.visible_panel("radar") and self.dprog < 0.5:
            x, y, w, h, m = PANELS["radar"]
            p.save()
            p.translate(x + 110, y + 132)
            p.setClipRect(QRectF(-80, -80, 160, 160))
            a.radar_sweep(p, 0, 0, 78, self.sweep - 90)
            p.restore()

    # ---------------------------------------------------------- detail
    def draw_detail(self, p, scale):
        a, pal, M = self.art, self.art.pal, self.M
        k = self.detail or getattr(self, "_last_detail", None)
        if self.detail:
            self._last_detail = self.detail
        if not k:
            return
        e = self.dprog
        p.save()
        p.setOpacity(min(1.0, e * 1.2))
        p.fillRect(QRectF(0, 0, DW, DH), qc(pal.g2, 0.78))
        x, y, w, h = DET
        yo = (1 - e) * 26
        p.translate(0, yo)
        a.frame(p, x, y, w, h, False, 0.2, False)
        a.text(p, x + 40, y + 36, TITLES.get(k, k.upper()), 22, pal.c1, "l", "ui", True, 3)
        a.text(p, x + w - 40, y + 36, "CLOSE  X", 13, pal.dim, "r", "ui", True, 2)
        # scaled panel content on top
        src = PANELS.get(k)
        if src:
            pw, ph = src[2], src[3]
            kk = 1.9
            p.save()
            p.translate(x + 60, y + 80)
            p.scale(kk, kk)
            fn = getattr(self, "p_" + k, None)
            if fn:
                fn(p, pw, ph)
            p.restore()
        else:
            pw = 500
        # facts column on the right of the scaled panel
        fx = x + 60 + 500 * 1.9 + 40
        rows = self.facts(k)
        for i, (lab, val) in enumerate(rows[:12]):
            yy = y + 100 + i * 36
            a.text(p, fx, yy, lab.upper(), 11, pal.dim, "l", "ui", True, 1.8)
            a.text(p, x + w - 50, yy, val, 15, pal.text, "r", "mono")
            a.line(p, fx, yy + 14, x + w - 50, yy + 14, qc(pal.c1, 0.12), 1.0)
        # history graph along the bottom
        ser = self.series(k)
        gx, gy, gw, gh = x + 60, y + 80 + 236 * 1.9 + 50, w - 120, h - (80 + 236 * 1.9 + 50) - 60
        a.text(p, gx, gy - 16, "HISTORY", 11, pal.dim, "l", "ui", True, 2)
        if ser:
            ym = max(1.0, max(max([fnum(v) for v in s[0]] or [0.0]) for s in ser))
            ym = 100.0 if ym <= 100.0 and k in ("cpu", "gpu", "mem") else ym * 1.1
            a.spark(p, gx, gy, gw, gh, ser, ym)
        else:
            a.text(p, gx + gw / 2, gy + gh / 2, "No history for this section", 13, pal.dim, "c")
        p.restore()

    def series(self, k):
        pal, M = self.art.pal, self.M
        m = {"cpu": [("cpu", pal.c1)], "gpu": [("gpu", pal.c1), ("vram", pal.c2)],
             "mem": [("ram", pal.c1)], "temp": [("ctemp", pal.c1), ("gtemp", pal.c2)],
             "disk": [("dread", pal.c1), ("dwrite", pal.c2)], "net": [("down", pal.c1), ("up", pal.c2)]}
        return [(M.hist(h), c) for h, c in m.get(k, [])]

    def _t(self, v):
        return "--" if v is None else "%d °C" % round(fnum(v))

    def facts(self, k):
        M = self.M
        n, g, st = M.now(), M.gpu(), M.static()
        rows = []
        if k == "cpu":
            rows = [("Processor", st.get("cpu", "-")), ("Cores", st.get("cores", "-")),
                    ("Threads", st.get("threads", "-")), ("Speed", "%d MHz" % fnum(n.get("mhz"))),
                    ("Load", "%d%%" % M.v("cpu")), ("Temp", self._t(n.get("ctemp")))]
        elif k == "gpu":
            rows = [("Name", g.get("name", "-")), ("Load", "%d%%" % M.v("gpu")), ("Temp", self._t(g.get("temp"))),
                    ("VRAM used", "%d MB" % fnum(g.get("mem_used"))), ("VRAM total", "%d MB" % fnum(g.get("mem_total"))),
                    ("Power", "%s W" % round(fnum(g.get("power")))), ("Clock", "%s MHz" % round(fnum(g.get("clock"))))]
        elif k == "mem":
            rows = [("Used", fmt_bytes(fnum(n.get("ram_used")))), ("Total", fmt_bytes(fnum(n.get("ram_total")))),
                    ("In use", "%d%%" % M.v("mem")), ("Swap", "%d%%" % round(fnum(n.get("swap"))))]
        elif k == "net":
            net = M.vit.get("net") or {}
            rows = [("Download", fmt_bytes(fnum(n.get("down"))) + "/s"), ("Upload", fmt_bytes(fnum(n.get("up"))) + "/s"),
                    ("Network", net.get("ssid", "-")), ("Signal", "%s%%" % net.get("signal", "-")),
                    ("Address", net.get("ip", "-"))]
        elif k in ("disk",):
            for d in (M.vit.get("drives") or [])[:6]:
                rows.append((str(d.get("name")), "%d%%  of %s" % (fnum(d.get("pct")), fmt_bytes(fnum(d.get("total"))))))
        elif k in ("radar", "procs"):
            for nm, c, rss in (M.vit.get("procs") or [])[:10]:
                rows.append((str(nm)[:22], "%d%%  %s" % (fnum(c), fmt_bytes(fnum(rss)))))
        elif k == "apps":
            for nm, s in (M.use.get("apps1") or [])[:10]:
                rows.append((str(nm)[:22], fmt_dur(s)))
        elif k == "screen":
            sm = M.use.get("sum") or {}
            rows = [("Unlocked", fmt_dur(fnum(sm.get("unlocked")))), ("Active", fmt_dur(fnum(sm.get("active")))),
                    ("Idle", fmt_dur(fnum(sm.get("idle")))), ("Locked", fmt_dur(fnum(sm.get("locked")))),
                    ("Unlocks", int(fnum(sm.get("unlocks"))))]
        elif k == "brain":
            rows = [("Facts", int(fnum(M.mem.get("facts")))), ("Turns", int(fnum(M.mem.get("turns")))),
                    ("Days", int(fnum(M.mem.get("days"))))] + [("Recent", str(f)[:28]) for f in (M.mem.get("latest") or [])[:5]]
        elif k == "temp":
            rows = [("CPU", self._t(n.get("ctemp"))), ("GPU", self._t(g.get("temp")))]
        elif k == "power":
            rows = [("Battery", ("%d%%" % round(fnum(n.get("battery")))) if n.get("battery") is not None else "AC"), ("Plugged in", "yes" if n.get("plugged") else "no"),
                    ("Host", st.get("host", "-")), ("OS", st.get("os", "-"))]
        return [(a, str(b)) for a, b in rows]


# ================================================================ pages & app
def build_qss(pal, st):
    c1, c2 = pal.c1.name(), pal.c2.name()

    def A(col, a):
        return "rgba(%d,%d,%d,%d)" % (col.red(), col.green(), col.blue(), int(a * 255))
    bg = mixc(pal.g2, "#000000", 0.25).name()
    panel = mixc(pal.g2, pal.c1, 0.07).name()
    txt = pal.text.name()
    dim = pal.dim.name()
    ui = st["font_ui"] if have_font(st["font_ui"]) else "Segoe UI"
    return """
    QWidget { color: %(txt)s; font-family: "%(ui)s"; font-size: 15px; }
    QMainWindow, #page, #nav, #drawer, QScrollArea, #scrollbody { background: %(bg)s; }
    #nav { border-right: 1px solid %(c155)s; }
    #drawer { border-left: 1px solid %(c155)s; }
    QLabel#brand { font-size: 22px; font-weight: 700; letter-spacing: 4px; color: %(c1)s; }
    QLabel#sub { color: %(dim)s; font-size: 12px; letter-spacing: 2px; }
    QLabel#head { color: %(c1)s; font-size: 13px; font-weight: 700; letter-spacing: 3px; padding-top: 10px; }
    QPushButton { background: %(panel)s; border: 1px solid %(c166)s; padding: 7px 14px; color: %(txt)s; }
    QPushButton:hover { background: %(c133)s; border-color: %(c1)s; }
    QPushButton:pressed { background: %(c155)s; }
    QPushButton:checked { background: %(c144)s; border-color: %(c1)s; color: #ffffff; }
    QPushButton#navbtn { text-align: left; padding: 11px 16px; border: none; border-left: 3px solid transparent;
                         background: transparent; letter-spacing: 2px; font-weight: 700; }
    QPushButton#navbtn:checked { border-left: 3px solid %(c1)s; background: %(c122)s; }
    QLineEdit, QComboBox, QFontComboBox, QTextBrowser { background: %(panel)s; border: 1px solid %(c155)s;
                         padding: 6px; selection-background-color: %(c2)s; }
    QComboBox QAbstractItemView { background: %(bg)s; selection-background-color: %(c2)s; border: 1px solid %(c1)s; }
    QCheckBox { spacing: 8px; }
    QCheckBox::indicator { width: 16px; height: 16px; border: 1px solid %(c1)s; background: %(panel)s; }
    QCheckBox::indicator:checked { background: %(c1)s; }
    QSlider::groove:horizontal { height: 4px; background: %(c133)s; }
    QSlider::sub-page:horizontal { background: %(c1)s; }
    QSlider::handle:horizontal { background: %(txt)s; width: 14px; margin: -6px 0; border: 1px solid %(c1)s; }
    QScrollBar:vertical { background: transparent; width: 10px; }
    QScrollBar::handle:vertical { background: %(c166)s; min-height: 30px; }
    QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
    """ % dict(txt=txt, ui=ui, bg=bg, panel=panel, c1=c1, c2=c2, dim=dim, c155=A(pal.c1, .33), c166=A(pal.c1, .4), c133=A(pal.c1, .2), c122=A(pal.c1, .13), c144=A(pal.c1, .27))


class Conn:
    """Newline-delimited JSON over a local socket to the assistant."""

    def __init__(self, port, on_msg, on_lost):
        self.sock = QTcpSocket()
        self.buf = b""
        self.on_msg, self.on_lost = on_msg, on_lost
        self.sock.readyRead.connect(self._read)
        self.sock.disconnected.connect(self.on_lost)
        self.sock.connectToHost("127.0.0.1", int(port))

    def _read(self):
        self.buf += bytes(self.sock.readAll())
        while b"\n" in self.buf:
            line, self.buf = self.buf.split(b"\n", 1)
            if line.strip():
                try:
                    self.on_msg(json.loads(line.decode("utf-8", "replace")))
                except Exception:
                    log_error("message")

    def send(self, obj):
        try:
            if self.sock.state() == QTcpSocket.ConnectedState:
                self.sock.write((json.dumps(obj) + "\n").encode("utf-8"))
        except Exception:
            log_error("send")


def demo_snapshot(t):
    rnd = random.Random(int(t))
    cores = [max(2, min(98, 30 + 40 * math.sin(t * 0.7 + i) + rnd.uniform(-8, 8))) for i in range(12)]
    cpu = sum(cores) / len(cores)
    hist = lambda f: [max(0, min(100, f(i))) for i in range(120)]
    now = time.time()
    return {
        "vit": {
            "now": {"cpu": cpu, "mhz": 3400, "ram": 62 + 6 * math.sin(t * 0.3), "ram_used": 9.9e9,
                    "ram_total": 16e9, "swap": 14, "down": 2.4e6 + 1.6e6 * math.sin(t), "up": 3.2e5,
                    "battery": 78, "plugged": False, "ctemp": 58 + 6 * math.sin(t * 0.5), "cores": cores},
            "gpu": {"name": "NVIDIA GeForce RTX 3050", "util": 35 + 30 * math.sin(t * 0.4), "temp": 55,
                    "mem_used": 1800, "mem_total": 4096, "power": 38, "clock": 1520},
            "drives": [{"name": "C:", "total": 5e11, "used": 3e11, "pct": 62},
                       {"name": "D:", "total": 1e12, "used": 4e11, "pct": 41}],
            "procs": [["chrome.exe", 18, 9e8], ["python.exe", 9, 4e8], ["Code.exe", 7, 5e8],
                      ["explorer.exe", 3, 1e8], ["Spotify.exe", 2, 2e8], ["dwm.exe", 2, 1e8]],
            "net": {"ssid": "Home-WiFi", "signal": 82, "ip": "192.168.1.24"},
            "static": {"cpu": "Intel Core i5 (demo)", "cores": 6, "threads": 12, "ram": "16 GB",
                       "host": "DEMO-PC", "os": "Windows 11"},
            "h": {"cpu": hist(lambda i: 40 + 30 * math.sin(i / 9.0 + t * .2)),
                  "ram": hist(lambda i: 60 + 8 * math.sin(i / 20.0)),
                  "gpu": hist(lambda i: 35 + 25 * math.sin(i / 7.0 + t * .3)),
                  "vram": hist(lambda i: 44 + 5 * math.sin(i / 15.0)),
                  "gtemp": hist(lambda i: 55 + 5 * math.sin(i / 12.0)),
                  "ctemp": hist(lambda i: 58 + 6 * math.sin(i / 10.0)),
                  "down": [2e6 + 1.5e6 * math.sin(i / 8.0) for i in range(120)],
                  "up": [3e5 + 1e5 * math.sin(i / 5.0) for i in range(120)],
                  "dread": [1e6] * 120, "dwrite": [5e5] * 120}},
        "use": {"sum": {"unlocked": 19800, "active": 15000, "idle": 4800, "locked": 3000, "unlocks": 14},
                "week": [["Mon", 21000, 3000, 1], ["Tue", 25000, 4000, 1], ["Wed", 18000, 3000, 1],
                         ["Thu", 30000, 5000, 1], ["Fri", 22000, 3000, 1], ["Sat", 14000, 2000, 1],
                         ["Sun", 19800, 3000, 1]],
                "apps1": [["Chrome", 7200], ["VS Code", 4800], ["Spotify", 2400], ["Explorer", 1500],
                          ["Discord", 900], ["Other", 600]],
                "timeline": [[now - 20000, now - 9000, "on"], [now - 9000, now - 7000, "locked"],
                             [now - 7000, now, "on"]]},
        "mem": {"facts": 14, "turns": 220, "days": 9, "latest": ["Likes chess", "Studies ECE"]},
        "st": {"muted": False, "lock": True, "mode": "Normal", "headphones": False}, "now": now}


class ConsolePage(QWidget):
    def __init__(self, send):
        super().__init__()
        self.setObjectName("page")
        self.send = send
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 20, 24, 20)
        t = QLabel("CONSOLE")
        t.setObjectName("head")
        lay.addWidget(t)
        self.view = QTextBrowser()
        self.view.setOpenLinks(False)
        lay.addWidget(self.view, 1)
        row = QHBoxLayout()
        self.edit = QLineEdit()
        self.edit.setPlaceholderText("Type a command for Optimus and press Enter...")
        self.edit.returnPressed.connect(self.go)
        self.speak = QCheckBox("Speak the reply")
        self.speak.setChecked(True)
        b = QPushButton("SEND")
        b.clicked.connect(self.go)
        row.addWidget(self.edit, 1)
        row.addWidget(self.speak)
        row.addWidget(b)
        lay.addLayout(row)
        chips = QHBoxLayout()
        for label, cmd in (("Time", "what time is it"), ("Weather", "weather"), ("System", "system status"),
                           ("Take screenshot", "take a screenshot"), ("Open notes", "read my notes"),
                           ("Joke", "tell me a joke")):
            c = QPushButton(label)
            c.clicked.connect(lambda _=False, c_=cmd: self.fire(c_))
            chips.addWidget(c)
        chips.addStretch(1)
        lay.addLayout(chips)

    def go(self):
        t = self.edit.text().strip()
        if t:
            self.edit.clear()
            self.fire(t)

    def fire(self, text):
        self.send({"t": "typed", "text": text, "speak": self.speak.isChecked()})

    def add(self, kind, text, pal):
        col = {"typed": pal.c2.name(), "heard": pal.c2.name(), "Optimus": pal.c1.name()}.get(kind, pal.dim.name())
        who = {"typed": "YOU", "heard": "YOU (voice)", "Optimus": "OPTIMUS"}.get(kind, kind.upper())
        stamp = datetime.now().strftime("%H:%M")
        text = (text or "").replace("&", "&amp;").replace("<", "&lt;").replace("\n", "<br>")
        self.view.append('<p><span style="color:%s;font-weight:bold">%s</span> '
                         '<span style="color:%s;font-size:11px">%s</span><br>%s</p>'
                         % (col, who, pal.dim.name(), stamp, text))


class VoicePage(QWidget):
    def __init__(self, send):
        super().__init__()
        self.setObjectName("page")
        self.send = send
        self.loading = True
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 20, 24, 20)

        def head(t):
            l = QLabel(t)
            l.setObjectName("head")
            lay.addWidget(l)
        head("VOICE")
        r = QHBoxLayout()
        self.mute = QPushButton("MUTE / UNMUTE")
        self.mute.clicked.connect(lambda: self.send({"t": "act", "a": "mute"}))
        self.wake = QPushButton("WAKE OPTIMUS")
        self.wake.clicked.connect(lambda: self.send({"t": "act", "a": "wake"}))
        self.stop = QPushButton("STOP SPEAKING")
        self.stop.clicked.connect(lambda: self.send({"t": "act", "a": "stop"}))
        for b in (self.mute, self.wake, self.stop):
            r.addWidget(b)
        r.addStretch(1)
        lay.addLayout(r)
        self.headphones = QCheckBox("Headphones mode (Optimus can listen while speaking)")
        self.headphones.toggled.connect(lambda v: self.setv("headphones", bool(v)))
        self.lock = QCheckBox("Voice lock (only respond to my voice)")
        self.lock.toggled.connect(lambda v: self.setv("voice_lock", bool(v)))
        lay.addWidget(self.headphones)
        lay.addWidget(self.lock)
        g = QGridLayout()
        self.speed = QSlider(Qt.Horizontal)
        self.speed.setRange(70, 130)
        self.speed.setValue(100)
        self.speed.valueChanged.connect(lambda v: self.setv("voice_speed", v / 100.0))
        self.speed_l = QLabel("Speaking speed")
        self.mode = QComboBox()
        self.mode.currentTextChanged.connect(lambda v: self.setv("mode", v))
        self.vstyle = QComboBox()
        self.vstyle.currentTextChanged.connect(lambda v: self.setv("voice_style", v))
        for i, (lab, w) in enumerate((("Speaking speed", self.speed), ("Mode", self.mode), ("Voice", self.vstyle))):
            g.addWidget(QLabel(lab), i, 0)
            g.addWidget(w, i, 1)
        g.setColumnStretch(1, 1)
        lay.addLayout(g)
        head("ORB (the floating overlay)")
        r = QHBoxLayout()
        self.orb_show = QPushButton("SHOW ORB")
        self.orb_show.clicked.connect(lambda: self.send({"t": "orb", "cmd": ["visible", True]}))
        self.orb_hide = QPushButton("HIDE ORB")
        self.orb_hide.clicked.connect(lambda: self.send({"t": "orb", "cmd": ["visible", False]}))
        r.addWidget(self.orb_show)
        r.addWidget(self.orb_hide)
        r.addStretch(1)
        lay.addLayout(r)
        g2 = QGridLayout()
        self.orb_style = QComboBox()
        self.orb_style.currentTextChanged.connect(lambda v: self.setv("orb_style", v, orb=True))
        self.orb_size = QSlider(Qt.Horizontal)
        self.orb_size.setRange(60, 220)
        self.orb_size.setValue(110)
        self.orb_size.valueChanged.connect(lambda v: self.setv("orb_size", int(v), orb=True))
        g2.addWidget(QLabel("Orb style"), 0, 0)
        g2.addWidget(self.orb_style, 0, 1)
        g2.addWidget(QLabel("Orb size"), 1, 0)
        g2.addWidget(self.orb_size, 1, 1)
        g2.setColumnStretch(1, 1)
        lay.addLayout(g2)
        head("QUICK ACTIONS")
        r = QHBoxLayout()
        for lab, a in (("SCREENSHOT", "screenshot"), ("TASK MANAGER", "taskmgr"),
                       ("LOCK PC", "lockpc"), ("CLASSIC PANEL", "panel")):
            b = QPushButton(lab)
            b.clicked.connect(lambda _=False, a_=a: self.send({"t": "act", "a": a_}))
            r.addWidget(b)
        r.addStretch(1)
        lay.addLayout(r)
        lay.addStretch(1)
        self.loading = False

    def setv(self, k, v, orb=False):
        if not self.loading:
            self.send({"t": "set", "k": k, "v": v})

    def hello(self, h):
        self.loading = True
        s = h.get("settings") or {}
        self.headphones.setChecked(bool(s.get("headphones")))
        self.lock.setChecked(bool(s.get("voice_lock")))
        self.speed.setValue(int(round(fnum(s.get("voice_speed"), 1.0) * 100)))
        for combo, items, key in ((self.mode, h.get("modes") or [], "mode"),
                                  (self.vstyle, h.get("voices") or [], "voice_style"),
                                  (self.orb_style, h.get("orb_styles") or [], "orb_style")):
            combo.clear()
            combo.addItems([str(i) for i in items])
            if s.get(key) is not None:
                combo.setCurrentText(str(s.get(key)))
        self.orb_size.setValue(int(fnum(s.get("orb_size"), 110)))
        self.loading = False


class SettingsPage(QWidget):
    def __init__(self, send, style, apply_cb):
        super().__init__()
        self.setObjectName("page")
        self.send, self.style, self.apply_cb = send, style, apply_cb
        self.loading = True
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 20, 24, 20)
        t = QLabel("SETTINGS")
        t.setObjectName("head")
        lay.addWidget(t)
        self.on_start = QCheckBox("Open this dashboard when Optimus starts")
        self.on_start.toggled.connect(lambda v: self.setv("hud_on_start", bool(v)))
        self.on_unlock = QCheckBox("Open this dashboard when I unlock the PC")
        self.on_unlock.toggled.connect(lambda v: self.setv("hud_on_unlock", bool(v)))
        lay.addWidget(self.on_start)
        lay.addWidget(self.on_unlock)
        g = QGridLayout()
        self.win = QComboBox()
        self.win.addItems(["Fullscreen", "Maximized", "Windowed"])
        self.win.setCurrentText(style["window"])
        self.win.currentTextChanged.connect(lambda v: self.local("window", v))
        self.fps = QComboBox()
        self.fps.addItems(["30", "60"])
        self.fps.setCurrentText(str(style["fps"]))
        self.fps.currentTextChanged.connect(lambda v: self.local("fps", int(v)))
        self.showfps = QCheckBox("Show frame rate on the dashboard (for checking smoothness)")
        self.showfps.setChecked(bool(style["showfps"]))
        self.showfps.toggled.connect(lambda v: self.local("showfps", bool(v)))
        g.addWidget(QLabel("Open the dashboard as"), 0, 0)
        g.addWidget(self.win, 0, 1)
        g.addWidget(QLabel("Frame rate limit"), 1, 0)
        g.addWidget(self.fps, 1, 1)
        g.setColumnStretch(1, 1)
        lay.addLayout(g)
        lay.addWidget(self.showfps)
        tip = QLabel("Tip: for the smoothest graphics keep the laptop plugged in and set Windows power mode to "
                     "'Best performance'. If a hybrid-graphics laptop is on battery saver, animations can stutter.")
        tip.setWordWrap(True)
        tip.setObjectName("sub")
        lay.addWidget(tip)
        self.info = QLabel("")
        self.info.setObjectName("sub")
        lay.addWidget(self.info)
        lay.addStretch(1)
        self.loading = False

    def setv(self, k, v):
        if not self.loading:
            self.send({"t": "set", "k": k, "v": v})

    def local(self, k, v):
        if self.loading:
            return
        self.style.d[k] = v
        self.style.save()
        self.apply_cb()

    def hello(self, h):
        self.loading = True
        s = h.get("settings") or {}
        self.on_start.setChecked(bool(s.get("hud_on_start", True)))
        self.on_unlock.setChecked(bool(s.get("hud_on_unlock", True)))
        self.info.setText("Optimus v%s   user: %s" % (h.get("version", "?"), h.get("user", "")))
        self.loading = False


class StyleDrawer(QWidget):
    """The style studio: every look-and-feel choice, applied live."""

    def __init__(self, style, apply_cb):
        super().__init__()
        self.setObjectName("drawer")
        self.style, self.apply_cb = style, apply_cb
        self.setFixedWidth(330)
        self.loading = True
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.NoFrame)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        body = QWidget()
        body.setObjectName("scrollbody")
        lay = QVBoxLayout(body)
        lay.setContentsMargins(16, 12, 16, 16)
        outer.addWidget(sc)
        sc.setWidget(body)
        self.lay = lay

        def head(t):
            l = QLabel(t)
            l.setObjectName("head")
            lay.addWidget(l)

        def combo(key, items, label):
            lay.addWidget(QLabel(label))
            c = QComboBox()
            c.addItems(items)
            c.setCurrentText(str(style[key]))
            c.currentTextChanged.connect(lambda v, k=key: self.set(k, v))
            lay.addWidget(c)
            return c

        def slider(key, lo, hi, scale, label):
            lay.addWidget(QLabel(label))
            s = QSlider(Qt.Horizontal)
            s.setRange(int(lo * scale), int(hi * scale))
            s.setValue(int(float(style[key]) * scale))
            s.valueChanged.connect(lambda v, k=key, sc_=scale: self.set(k, v / float(sc_)))
            lay.addWidget(s)
            return s

        def check(key, label):
            c = QCheckBox(label)
            c.setChecked(bool(style[key]))
            c.toggled.connect(lambda v, k=key: self.set(k, bool(v)))
            lay.addWidget(c)
            return c

        head("THEME")
        self.theme = combo("theme", list(THEMES.keys()) + ["Custom"], "Colour theme  (%d themes + custom)" % len(THEMES))
        r = QHBoxLayout()
        self.b1 = QPushButton("Main colour")
        self.b2 = QPushButton("Second colour")
        self.b1.clicked.connect(lambda: self.pick("c1"))
        self.b2.clicked.connect(lambda: self.pick("c2"))
        r.addWidget(self.b1)
        r.addWidget(self.b2)
        lay.addLayout(r)
        head("BACKGROUND")
        self.bgs = combo("bgstyle", BG_STYLES, "Background style")
        r = QHBoxLayout()
        bb = QPushButton("Choose image...")
        bb.clicked.connect(self.pick_image)
        bc = QPushButton("Clear")
        bc.clicked.connect(lambda: self.set("bgimage", "") or self.set("bgstyle", "Blueprint grid"))
        r.addWidget(bb)
        r.addWidget(bc)
        lay.addLayout(r)
        combo("grid", GRIDS, "Overlay grid")
        head("DASHBOARD")
        combo("core", CORES, "Centre piece (the spinning core)")
        combo("panel", PANEL_STYLES, "Panel frames")
        slider("segments", 24, 72, 1, "Core ring segments")
        slider("speed", 0.2, 2.5, 100, "Animation speed")
        head("FONTS")
        lay.addWidget(QLabel("Text font"))
        self.f_ui = QFontComboBox()
        self.f_ui.setCurrentFont(QFont(style["font_ui"]))
        self.f_ui.currentFontChanged.connect(lambda f: self.set("font_ui", f.family()))
        lay.addWidget(self.f_ui)
        lay.addWidget(QLabel("Number font"))
        self.f_num = QFontComboBox()
        self.f_num.setCurrentFont(QFont(style["font_num"]))
        self.f_num.currentFontChanged.connect(lambda f: self.set("font_num", f.family()))
        lay.addWidget(self.f_num)
        lay.addWidget(QLabel("Code / small font"))
        self.f_mono = QFontComboBox()
        self.f_mono.setCurrentFont(QFont(style["font_mono"]))
        self.f_mono.currentFontChanged.connect(lambda f: self.set("font_mono", f.family()))
        lay.addWidget(self.f_mono)
        self.fcount = QLabel("")
        self.fcount.setObjectName("sub")
        lay.addWidget(self.fcount)
        slider("scale", 0.8, 1.4, 100, "Text size")
        head("EFFECTS")
        slider("lines", 0.5, 2.0, 100, "Line weight")
        slider("glow", 0.0, 1.5, 100, "Glow")
        slider("fill", 0.0, 0.9, 100, "Panel fill")
        head("LAYOUT")
        check("left", "Left column")
        check("right", "Right column")
        check("bottom", "Top ruler")
        check("rulers", "Edge rulers on panels")
        head("WINDOW")
        combo("window", ["Fullscreen", "Maximized", "Windowed"], "Open as")
        rb = QPushButton("RESET ALL STYLE")
        rb.clicked.connect(self.reset)
        lay.addWidget(rb)
        lay.addStretch(1)
        self.loading = False
        self.sync()

    def sync(self):
        self.loading = True
        self.fcount.setText("%d fonts available (%d bundled with Optimus)" % (
            len(QFontDatabase.families()), len(BUNDLED)))
        self.loading = False

    def set(self, key, val):
        if self.loading:
            return
        self.style.d[key] = val
        if key in ("c1", "c2"):
            self.style.d["theme"] = "Custom"
            self.loading = True
            self.theme.setCurrentText("Custom")
            self.loading = False
        self.style.save()
        self.apply_cb()

    def pick(self, key):
        c = QColorDialog.getColor(QColor(self.style[key]), self, "Pick a colour")
        if c.isValid():
            self.set(key, c.name())

    def pick_image(self):
        f, _ = QFileDialog.getOpenFileName(self, "Background image", "", "Images (*.png *.jpg *.jpeg *.bmp *.webp)")
        if f:
            self.style.d["bgimage"] = f
            self.set("bgstyle", "Image file")
            self.loading = True
            self.bgs.setCurrentText("Image file")
            self.loading = False

    def reset(self):
        self.style.reset()
        self.style.save()
        self.apply_cb()
        for w in self.findChildren(QWidget):
            pass
        # rebuild the drawer values
        self.loading = True
        self.loading = False
        self.apply_cb(rebuild=True)


class MainWindow(QMainWindow):
    PAGES = ("DASHBOARD", "CONSOLE", "VOICE && ORB", "SETTINGS")

    def __init__(self, style, demo=False, port=None):
        super().__init__()
        self.style, self.demo = style, demo
        self.setWindowTitle("Optimus")
        self.resize(1360, 800)
        self.model = Model()
        self.conn = None
        self.hello_data = {}
        self.lost = False
        self.dash = DashView(style, self.model)
        self.console = ConsolePage(self.send)
        self.voice = VoicePage(self.send)
        self.settings = SettingsPage(self.send, style, self.restyle)
        self.drawer = StyleDrawer(style, self.restyle)
        self.drawer.hide()
        self.stack = QStackedWidget()
        for w in (self.dash, self.console, self.voice, self.settings):
            self.stack.addWidget(w)
        self.nav = QWidget()
        self.nav.setObjectName("nav")
        self.nav.setFixedWidth(176)
        nl = QVBoxLayout(self.nav)
        nl.setContentsMargins(0, 18, 0, 14)
        br = QLabel("OPTIMUS")
        br.setObjectName("brand")
        br.setContentsMargins(16, 0, 0, 0)
        sub = QLabel("COMMAND DECK")
        sub.setObjectName("sub")
        sub.setContentsMargins(18, 0, 0, 14)
        nl.addWidget(br)
        nl.addWidget(sub)
        self.btns = []
        for i, name in enumerate(self.PAGES):
            b = QPushButton(name)
            b.setObjectName("navbtn")
            b.setCheckable(True)
            b.clicked.connect(lambda _=False, i_=i: self.goto(i_))
            nl.addWidget(b)
            self.btns.append(b)
        nl.addStretch(1)
        self.sbtn = QPushButton("STYLE STUDIO")
        self.sbtn.setCheckable(True)
        self.sbtn.clicked.connect(self.toggle_drawer)
        self.fbtn = QPushButton("FULLSCREEN")
        self.fbtn.clicked.connect(self.toggle_full)
        for b in (self.sbtn, self.fbtn):
            nl.addWidget(b)
        self.status = QLabel("")
        self.status.setObjectName("sub")
        self.status.setContentsMargins(16, 6, 0, 0)
        nl.addWidget(self.status)
        c = QWidget()
        hl = QHBoxLayout(c)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.setSpacing(0)
        hl.addWidget(self.nav)
        hl.addWidget(self.stack, 1)
        hl.addWidget(self.drawer)
        self.setCentralWidget(c)
        for seq, fn in (("F11", self.toggle_full), ("Ctrl+1", lambda: self.goto(0)), ("Ctrl+2", lambda: self.goto(1)),
                        ("Ctrl+3", lambda: self.goto(2)), ("Ctrl+4", lambda: self.goto(3)),
                        ("Ctrl+S", self.toggle_drawer)):
            QShortcut(QKeySequence(seq), self, activated=fn)
        QShortcut(QKeySequence("Esc"), self, activated=self.esc)
        self.goto(0)
        self.restyle()
        self.vis_timer = QTimer(self)
        if demo:
            self.demo_timer = QTimer(self)
            self.demo_timer.timeout.connect(self.demo_tick)
            self.demo_timer.start(500)
            self.demo_tick()
            self.status.setText("DEMO DATA")
        elif port:
            self.conn = Conn(port, self.on_msg, self.on_lost)
            self.status.setText("CONNECTING...")

    # ------------------------------------------------------------ plumbing
    def send(self, obj):
        if self.conn:
            self.conn.send(obj)
        elif self.demo and obj.get("t") == "typed":
            self.console.add("typed", obj.get("text", ""), self.dash.art.pal)
            self.console.add("Optimus", "(demo mode - no assistant connected)", self.dash.art.pal)

    def demo_tick(self):
        self.model.set_snap(demo_snapshot(time.time()))

    def on_msg(self, m):
        t = m.get("t")
        if t == "snap":
            self.model.set_snap(m)
            self.status.setText("LIVE")
        elif t == "hello":
            self.hello_data = m
            self.voice.hello(m)
            self.settings.hello(m)
            self.status.setText("LIVE")
        elif t == "event":
            self.console.add(m.get("kind", ""), m.get("text", ""), self.dash.art.pal)
        elif t == "raise":
            self.bring_up()
        elif t == "hide":
            self.hide()
            self.send({"t": "vis", "v": False})
        elif t == "popup":
            self.goto(0)
            self.dash.open_detail(str(m.get("key", "cpu")))
            self.bring_up()
        elif t == "goto":
            self.goto(int(m.get("page", 0)))
            self.bring_up()

    def on_lost(self):
        if not self.demo:
            QApplication.quit()

    # -------------------------------------------------------------- window
    def bring_up(self):
        mode = self.style["window"]
        if self.isHidden() or self.isMinimized():
            if mode == "Fullscreen":
                self.showFullScreen()
            elif mode == "Maximized":
                self.showMaximized()
            else:
                self.showNormal()
        self.raise_()
        self.activateWindow()
        self.send({"t": "vis", "v": True})

    def toggle_full(self):
        if self.isFullScreen():
            self.nav.show()
            self.showMaximized() if self.style["window"] != "Windowed" else self.showNormal()
        else:
            self.showFullScreen()

    def esc(self):
        if self.dash.detail:
            self.dash.close_detail()
        elif self.isFullScreen():
            self.toggle_full()

    def goto(self, i):
        self.stack.setCurrentIndex(i)
        for j, b in enumerate(self.btns):
            b.setChecked(j == i)
        if i == 0:
            self.dash.setFocus()

    def toggle_drawer(self):
        v = not self.drawer.isVisible()
        self.drawer.setVisible(v)
        self.sbtn.setChecked(v)

    def restyle(self, rebuild=False):
        if rebuild:
            was = self.drawer.isVisible()
            self.drawer.deleteLater()
            self.drawer = StyleDrawer(self.style, self.restyle)
            self.centralWidget().layout().addWidget(self.drawer)
            self.drawer.setVisible(was)
        self.dash.apply_style()
        self.setStyleSheet(build_qss(self.dash.art.pal, self.style))
        pal = self.dash.art.pal
        self.drawer.sync()

    def closeEvent(self, e):
        if self.conn and not self.demo:
            e.ignore()
            self.hide()
            self.send({"t": "vis", "v": False})
        else:
            e.accept()


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--shot", default="")
    args = ap.parse_args()

    def hook(et, ev, tb):
        log_error("uncaught")
    sys.excepthook = hook
    app = QApplication(sys.argv)
    app.setApplicationName("Optimus")
    load_bundled_fonts()
    style = Style()
    win = MainWindow(style, demo=args.demo or not args.port, port=args.port or None)
    mode = style["window"]
    if args.port:
        win.hide()          # the assistant sends "raise" when it wants us shown
    elif mode == "Fullscreen":
        win.showFullScreen()
    elif mode == "Maximized":
        win.showMaximized()
    else:
        win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
