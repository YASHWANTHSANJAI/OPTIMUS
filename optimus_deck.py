#!/usr/bin/env python
"""
OPTIMUS DECK  -  the Qt interface of Optimus (v29)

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
                           QKeySequence, QGuiApplication, QIcon)
from PySide6.QtWidgets import (QApplication, QWidget, QMainWindow, QStackedWidget,
                               QVBoxLayout, QHBoxLayout, QGridLayout, QPushButton,
                               QLabel, QLineEdit, QTextBrowser, QScrollArea,
                               QComboBox, QFontComboBox, QSlider, QCheckBox,
                               QColorDialog, QFileDialog, QFrame, QSizePolicy, QToolButton, QMenu)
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
    # effects you can switch off
    "enter_anim": True, "page_fade": True, "smooth_graphs": True, "smooth_nums": True,
    # subtitles
    "sub_on": True, "sub_font": "Rajdhani", "sub_size": 32, "sub_bold": True,
    "sub_color": "#ffffff", "sub_effect": "Outline", "sub_edge": "#06121f",
    "sub_bg": "#000000", "sub_bgalpha": 0.55, "sub_pos": "Bottom",
    "sub_offset": 70, "sub_width": 70, "sub_anim": "Typewriter", "sub_hold": 1500,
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
        keep = {k: v for k, v in self.d.items() if k.startswith("sub_")}
        self.d = dict(DEFAULT_STYLE)
        self.d.update(keep)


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
        self.defer = None        # list while a panel is cached: graph lines are drawn live
        self.scroll = 1.0        # 0..1 progress of the graph glide between samples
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
        """series: [(values, colour)]. The grid is static; the lines glide."""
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
        if self.defer is not None and series and all(
                getattr(v, "key", None) for v, _ in series):
            self.defer.append((x, y, w, h, [(v.key, c) for v, c in series], ymax, fill, n))
            return
        self.spark_lines(p, x, y, w, h, series, ymax, fill, n)

    def spark_lines(self, p, x, y, w, h, series, ymax=100.0, fill=True, n=None):
        """The graph lines, shifted so new samples slide in instead of jumping."""
        sc = max(0.0, min(1.0, self.scroll))
        p.save()
        p.setClipRect(QRectF(x - 1, y - 4, w + 4, h + 8))
        dots = []
        for vals, col in series:
            vals = [fnum(v) for v in vals]
            if n:
                vals = vals[-n:]
            m = len(vals)
            if m < 2:
                continue
            step = w / float(max(1, (n or m) - 1))
            off = (1.0 - sc) * step if m >= 3 else 0.0
            pts = [QPointF(x + off + w - (m - 1 - i) * step,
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
            end = pts[-1]
            edge = x + w
            if end.x() > edge and len(pts) > 1:
                a0 = pts[-2]
                span = end.x() - a0.x()
                f = (edge - a0.x()) / span if span > 0.001 else 1.0
                end = QPointF(edge, a0.y() + (end.y() - a0.y()) * max(0.0, min(1.0, f)))
            dots.append((end, col))
        p.restore()
        p.setPen(Qt.NoPen)
        for end, col in dots:
            p.setBrush(col)
            p.drawEllipse(end, 2.6, 2.6)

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


class HList(list):
    """A history list that remembers which series it came from."""
    key = None


class Model:
    """Latest readings from the assistant, with smoothed copies for animation."""
    SMOOTH_NOW = ("cpu", "ram", "down", "up", "ctemp", "mhz")
    SMOOTH_GPU = ("util", "power", "clock")

    def __init__(self):
        self.vit, self.use, self.mem, self.st = {}, {}, {}, {}
        self.cur, self.tgt = {}, {}
        self.stamp = 0.0
        self.log = []
        self.s_now, self.s_gpu = {}, {}
        self.v_now, self.v_gpu = {}, {}
        self.hist_sig, self.hist_t, self.hist_dt = None, 0.0, 1.0
        self.instant = False

    def now(self):
        return self.v_now or self.vit.get("now") or {}

    def gpu(self):
        return self.v_gpu or self.vit.get("gpu") or {}

    def raw_now(self):
        return self.vit.get("now") or {}

    def raw_gpu(self):
        return self.vit.get("gpu") or {}

    def hist(self, key):
        h = HList((self.vit.get("h") or {}).get(key) or [])
        h.key = key
        return h

    def scroll(self):
        """0..1: how far the graphs have glided since the last sample."""
        if self.hist_t <= 0.0:
            return 1.0
        return max(0.0, min(1.0, (time.time() - self.hist_t) / max(0.3, self.hist_dt)))

    def _smooth(self, raw, store, keys, k):
        out = dict(raw)
        for key in keys:
            v = raw.get(key)
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                c = store.get(key, v)
                c += (v - c) * k
                if abs(c - v) < 0.001 * max(1.0, abs(v)):
                    c = v
                store[key] = c
                out[key] = c
            else:
                store.pop(key, None)
        cores = raw.get("cores")
        if isinstance(cores, list) and cores and all(
                isinstance(c, (int, float)) and not isinstance(c, bool) for c in cores):
            old = store.get("cores")
            if not isinstance(old, list) or len(old) != len(cores):
                old = list(cores)
            old = [o + (c - o) * k for o, c in zip(old, cores)]
            store["cores"] = old
            out["cores"] = old
        return out

    def static(self):
        return self.vit.get("static") or {}

    def set_snap(self, snap):
        self.vit = snap.get("vit") or {}
        self.use = snap.get("use") or {}
        self.mem = snap.get("mem") or {}
        self.st = snap.get("st") or {}
        self.stamp = time.time()
        h = self.vit.get("h") or {}
        hs = h.get("cpu") or h.get("ram") or []
        sig = (len(hs), hs[-1] if hs else None, hs[-2] if len(hs) > 1 else None)
        if sig != self.hist_sig:
            tn = time.time()
            if self.hist_sig is not None and self.hist_t > 0:
                dt = tn - self.hist_t
                if 0.3 <= dt <= 4.0:
                    self.hist_dt += (dt - self.hist_dt) * 0.4
            self.hist_t, self.hist_sig = tn, sig
        self.v_now = self._smooth(self.raw_now(), self.s_now, self.SMOOTH_NOW, 0.0)
        self.v_gpu = self._smooth(self.raw_gpu(), self.s_gpu, self.SMOOTH_GPU, 0.0)
        n, g = self.raw_now(), self.raw_gpu()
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
        k = 1.0 if self.instant else 1.0 - math.exp(-dt * 5.5)
        for key, v in self.tgt.items():
            c = self.cur.get(key, v)
            self.cur[key] = c + (v - c) * k
        k2 = 1.0 if self.instant else 1.0 - math.exp(-dt * 7.0)
        self.v_now = self._smooth(self.raw_now(), self.s_now, self.SMOOTH_NOW, k2)
        self.v_gpu = self._smooth(self.raw_gpu(), self.s_gpu, self.SMOOTH_GPU, k2)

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
        self.live = {}                 # per panel: graph lines drawn live each frame
        self.enter_t0 = -10.0          # when the entrance animation started
        self.enter_idx = {k: i for i, k in enumerate(PANELS)}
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
        self.live.clear()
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
        self.enter_t0 = self.clock.elapsed() / 1000.0 if self.st["enter_anim"] else -10.0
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
        self.art.scroll = self.M.scroll() if self.st["smooth_graphs"] else 1.0
        self.M.instant = not self.st["smooth_nums"]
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
            ce = _ease((self.clock.elapsed() / 1000.0 - self.enter_t0 - 0.05) / 0.75)
            if ce > 0.0:
                p.save()
                if ce < 1.0:
                    p.setOpacity(ce)
                    z = 0.94 + 0.06 * ce
                    p.translate(CX, CY)
                    p.scale(z, z)
                    p.translate(-CX, -CY)
                if self.st["rulers"]:
                    self.draw_top_bottom(p)
                self.draw_core(p)
                self.draw_overlays(p)
                p.restore()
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

        def moving(k):
            h = self.hot.get(k, 0.0)
            return 0.004 < h < 0.996

        order = sorted((k for k in PANELS if self.visible_panel(k)),
                       key=lambda k: (0 if moving(k) else 1, self.pstamp.get(k, -1.0)))
        for k in order:
            busy = moving(k)
            age = now - self.pstamp.get(k, -1.0)
            if age < (0.0 if busy else 0.05):
                continue
            if (not busy and self.pstamp.get(k, -1.0) >= 0
                    and (time.perf_counter() - t0) > 0.004):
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
        self.art.defer = []
        try:
            self.draw_panel(q, key, w, h, mirror, self.hot.get(key, 0.0))
            self.live[key] = self.art.defer
        finally:
            self.art.defer = None
        q.end()
        self.pcache[key] = pm

    def blit_panel(self, p, key):
        pm = self.pcache.get(key)
        if pm is None:
            return
        x, y, w, h, m = PANELS[key]
        e = _ease((self.clock.elapsed() / 1000.0 - self.enter_t0
                   - 0.045 * self.enter_idx.get(key, 0)) / 0.55)
        if e <= 0.0:
            return
        p.save()
        if e < 1.0:
            p.setOpacity(e)
            side = -1.0 if x + w / 2.0 < DW / 2.0 else 1.0
            p.translate(side * (1.0 - e) * 26.0, (1.0 - e) * 14.0)
        p.drawPixmap(QRectF(x, y, w, h), pm, QRectF(0, 0, pm.width() - 2, pm.height() - 2))
        recs = self.live.get(key)
        if recs:
            p.translate(x, y)
            for sx, sy, sw, sh, sk, ym, fl, n in recs:
                ser = [(self.M.hist(hk), c) for hk, c in sk]
                self.art.spark_lines(p, sx, sy, sw, sh, ser, ym, fl, n)
        p.restore()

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


# ================================================================ subtitles
SUB_EFFECTS = ["Outline", "Shadow", "Glow", "Box", "Plain"]
SUB_POS = ["Bottom", "Top", "Centre"]
SUB_ANIM = ["Typewriter", "Word by word", "Fade", "Instant"]
SUB_COLORS = {"White": "#ffffff", "Cyan": "#8fefff", "Ice blue": "#9db8dd",
              "Gold": "#ffd36a", "Amber": "#ffb347", "Green": "#7dffb0",
              "Pink": "#ff8fc8", "Red": "#ff6b6b", "Violet": "#c6b0ff"}


class SubtitleOverlay(QWidget):
    """Subtitles drawn by Qt: anti-aliased, faded, timed to the speech, and
    always on top without ever taking the mouse or keyboard focus."""

    def __init__(self, style):
        flags = (Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint |
                 Qt.WindowTransparentForInput | Qt.NoDropShadowWindowHint)
        super().__init__(None, flags)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.st = style
        self.text = ""
        self.lines = []
        self.line_w = []
        self.font_ = QFont()
        self.lh = 40.0
        self.pad = 22.0
        self.clock = QElapsedTimer()
        self.clock.start()
        self.t0 = 0.0
        self.seconds = 0.0
        self.opacity = 0.0
        self.target = 0.0
        self.hide_at = None
        self.last = 0.0
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.setInterval(16)
        self.timer.timeout.connect(self.tick)

    def now(self):
        return self.clock.elapsed() / 1000.0

    # ---------------------------------------------------------- control
    def show_text(self, text, seconds=0.0):
        text = " ".join(str(text or "").split())
        if not self.st["sub_on"] or not text:
            return
        self.text = text
        self.t0 = self.now()
        self.seconds = max(0.0, float(seconds or 0.0))
        self.hide_at = None
        self.target = 1.0
        self.layout_text()
        self.place()
        if not self.isVisible():
            self.opacity = 0.0
            self.show()
        self.last = self.now()
        self.timer.start()
        self.update()

    def hide_text(self, delay_ms=1500):
        if self.isVisible():
            when = self.now() + max(0, delay_ms) / 1000.0
            if self.hide_at is None or when < self.hide_at:
                self.hide_at = when          # never push a pending hide later
            self.timer.start()

    def reconfigure(self):
        if self.text:
            self.layout_text()
            self.place()
            self.update()

    # ----------------------------------------------------------- layout
    def screen_geo(self):
        sc = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        return sc.availableGeometry()

    def layout_text(self):
        st = self.st
        f = QFont(st["sub_font"])
        f.setPixelSize(int(st["sub_size"]))
        f.setBold(bool(st["sub_bold"]))
        f.setStyleStrategy(QFont.PreferAntialias)
        self.font_ = f
        fm = QFontMetricsF(f)
        geo = self.screen_geo()
        maxw = max(300.0, geo.width() * int(st["sub_width"]) / 100.0 - 2 * self.pad)
        lines, cur = [], ""
        for word in self.text.split(" "):
            trial = (cur + " " + word).strip()
            if cur and fm.horizontalAdvance(trial) > maxw:
                lines.append(cur)
                cur = word
            else:
                cur = trial
        if cur:
            lines.append(cur)
        self.lines = lines[:4] if len(lines) > 4 else lines
        if len(lines) > 4:
            self.lines[-1] = self.lines[-1] + " ..."
        self.line_w = [fm.horizontalAdvance(l) for l in self.lines]
        self.lh = fm.height() * 1.12
        self.maxw = maxw

    def place(self):
        geo = self.screen_geo()
        w = int(self.maxw + 2 * self.pad)
        h = int(self.lh * len(self.lines) + 2 * self.pad)
        x = geo.x() + (geo.width() - w) // 2
        pos = self.st["sub_pos"]
        off = int(self.st["sub_offset"])
        if pos == "Top":
            y = geo.y() + off
        elif pos == "Centre":
            y = geo.y() + (geo.height() - h) // 2
        else:
            y = geo.y() + geo.height() - h - off
        self.setGeometry(x, y, w, h)

    # ------------------------------------------------------------- tick
    def progress(self):
        mode = self.st["sub_anim"]
        if mode in ("Instant", "Fade") or self.seconds <= 0.25:
            return 1.0
        return min(1.0, (self.now() - self.t0) / max(0.3, self.seconds))

    def tick(self):
        t = self.now()
        dt = min(0.05, t - self.last)
        self.last = t
        if self.hide_at is not None and t >= self.hide_at:
            self.target = 0.0
        speed = 7.0 if self.st["sub_anim"] != "Fade" else 3.5
        if self.target > self.opacity:
            self.opacity = min(1.0, self.opacity + dt * speed)
        else:
            self.opacity = max(0.0, self.opacity - dt * 5.0)
        if self.target == 0.0 and self.opacity <= 0.01:
            self.opacity = 0.0
            self.hide()
            self.text = ""
            self.timer.stop()
            return
        if (self.target == 1.0 and self.opacity >= 1.0
                and self.progress() >= 1.0 and self.hide_at is None):
            self.timer.stop()          # fully shown: nothing left to animate
        self.update()

    # ------------------------------------------------------------ paint
    def paintEvent(self, ev):
        if not self.lines:
            return
        st = self.st
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing |
                         QPainter.SmoothPixmapTransform)
        p.setOpacity(self.opacity)
        frac = self.progress()
        total = sum(len(l) for l in self.lines)
        if st["sub_anim"] == "Word by word":
            words = self.text.split(" ")
            keep = max(1, int(math.ceil(len(words) * frac)))
            shown = len(" ".join(words[:keep]))
        else:
            shown = int(math.ceil(total * frac))
        fm = QFontMetricsF(self.font_)
        main = QColor(st["sub_color"])
        edge = QColor(st["sub_edge"])
        effect = st["sub_effect"]
        W = float(self.width())
        if effect == "Box" and self.line_w:
            bw = max(self.line_w) + 2 * self.pad * 0.8
            bh = self.lh * len(self.lines) + self.pad * 0.8
            bg = QColor(st["sub_bg"])
            bg.setAlphaF(float(st["sub_bgalpha"]))
            p.setPen(Qt.NoPen)
            p.setBrush(bg)
            p.drawRoundedRect(QRectF((W - bw) / 2, self.pad * 0.6, bw, bh), 12, 12)
        left = shown
        y = self.pad + fm.ascent()
        for text, tw in zip(self.lines, self.line_w):
            part = text[:max(0, left)]
            left -= len(text) + 1
            if part:
                x = (W - tw) / 2.0
                path = QPainterPath()
                path.addText(QPointF(x, y), self.font_, part)
                self.draw_path(p, path, main, edge, effect)
            y += self.lh
        p.end()

    def draw_path(self, p, path, main, edge, effect):
        size = float(self.st["sub_size"])
        p.setBrush(Qt.NoBrush)
        if effect == "Outline":
            pen = QPen(edge, max(2.0, size / 7.0))
            pen.setJoinStyle(Qt.RoundJoin)
            p.setPen(pen)
            p.drawPath(path)
        elif effect == "Shadow":
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(0, 0, 0, 160))
            p.drawPath(path.translated(max(1.5, size / 14.0), max(1.5, size / 14.0)))
        elif effect == "Glow":
            for w_, a_ in ((size / 2.2, 0.07), (size / 3.2, 0.11), (size / 5.0, 0.18),
                           (size / 8.0, 0.30)):
                c = QColor(edge if edge.lightness() > 40 else main)
                c.setAlphaF(a_)
                pen = QPen(c, w_)
                pen.setJoinStyle(Qt.RoundJoin)
                p.setPen(pen)
                p.drawPath(path)
        elif effect == "Box":
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(0, 0, 0, 90))
            p.drawPath(path.translated(1.2, 1.2))
        p.setPen(Qt.NoPen)
        p.setBrush(main)
        p.drawPath(path)


class SubtitleCard(QWidget):
    """The subtitle controls shown on the Settings page."""

    def __init__(self, style, overlay):
        super().__init__()
        self.style, self.overlay = style, overlay
        self.loading = True
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 8, 0, 0)
        h = QLabel("SUBTITLES")
        h.setObjectName("head")
        lay.addWidget(h)
        on = QCheckBox("Show subtitles while Optimus speaks")
        on.setChecked(bool(style["sub_on"]))
        on.toggled.connect(lambda v: self.set("sub_on", bool(v)))
        lay.addWidget(on)
        g = QGridLayout()
        g.setColumnStretch(1, 1)
        r = [0]

        def row(label, widget):
            g.addWidget(QLabel(label), r[0], 0)
            g.addWidget(widget, r[0], 1)
            r[0] += 1

        font = QFontComboBox()
        font.setCurrentFont(QFont(style["sub_font"]))
        font.currentFontChanged.connect(lambda f: self.set("sub_font", f.family()))
        row("Font", font)

        def slider(key, lo, hi, label, cast=int, scale=1):
            s = QSlider(Qt.Horizontal)
            s.setRange(int(lo * scale), int(hi * scale))
            s.setValue(int(float(style[key]) * scale))
            s.valueChanged.connect(lambda v: self.set(key, cast(v / float(scale))))
            row(label, s)

        slider("sub_size", 14, 72, "Size")
        bold = QCheckBox("Bold")
        bold.setChecked(bool(style["sub_bold"]))
        bold.toggled.connect(lambda v: self.set("sub_bold", bool(v)))
        row("", bold)

        def combo(key, items, label):
            c = QComboBox()
            c.addItems(items)
            c.setCurrentText(str(style[key]))
            c.currentTextChanged.connect(lambda v: self.set(key, v))
            row(label, c)
            return c

        names = list(SUB_COLORS) + ["Custom..."]
        cc = QComboBox()
        cc.addItems(names)
        cur = [n for n, v in SUB_COLORS.items() if v.lower() == str(style["sub_color"]).lower()]
        cc.setCurrentText(cur[0] if cur else "Custom...")
        cc.activated.connect(lambda i: self.pick_color(names[i], "sub_color", cc))
        row("Text colour", cc)
        combo("sub_effect", SUB_EFFECTS, "Effect")
        ec = QPushButton("Outline / glow colour...")
        ec.clicked.connect(lambda: self.pick_custom("sub_edge"))
        row("", ec)
        bc = QPushButton("Box colour...")
        bc.clicked.connect(lambda: self.pick_custom("sub_bg"))
        row("", bc)
        slider("sub_bgalpha", 0.0, 1.0, "Box opacity", float, 100)
        combo("sub_pos", SUB_POS, "Position")
        slider("sub_offset", 0, 400, "Distance from edge")
        slider("sub_width", 30, 100, "Width (% of screen)")
        combo("sub_anim", SUB_ANIM, "Animation")
        slider("sub_hold", 300, 5000, "Stay after speech (ms)")
        lay.addLayout(g)
        r2 = QHBoxLayout()
        pv = QPushButton("PREVIEW")
        pv.clicked.connect(self.preview)
        rs = QPushButton("RESET SUBTITLES")
        rs.clicked.connect(self.reset)
        r2.addWidget(pv)
        r2.addWidget(rs)
        r2.addStretch(1)
        lay.addLayout(r2)
        self.loading = False

    def set(self, key, val):
        if self.loading:
            return
        self.style.d[key] = val
        self.style.save()
        self.overlay.reconfigure()

    def pick_color(self, name, key, combo):
        if name == "Custom...":
            self.pick_custom(key)
        else:
            self.set(key, SUB_COLORS[name])

    def pick_custom(self, key):
        c = QColorDialog.getColor(QColor(self.style[key]), self, "Pick a colour")
        if c.isValid():
            self.set(key, c.name())

    def preview(self):
        self.overlay.show_text("This is how your subtitles will look, sir. "
                               "Change anything and press preview again.", 3.5)
        self.overlay.hide_text(4800)

    def reset(self):
        for k in list(DEFAULT_STYLE):
            if k.startswith("sub_"):
                self.style.d[k] = DEFAULT_STYLE[k]
        self.style.save()
        self.overlay.reconfigure()


# ================================================================ emblems
class EmblemPage(QWidget):
    """All the logos Optimus can wear on its orb and tray icon."""

    def __init__(self, send):
        super().__init__()
        self.setObjectName("page")
        self.send = send
        self.buttons = {}
        self.current = ""
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 20, 24, 20)
        t = QLabel("EMBLEMS")
        t.setObjectName("head")
        lay.addWidget(t)
        self.note = QLabel("Click an emblem to put it on the orb and the tray icon.")
        self.note.setObjectName("sub")
        lay.addWidget(self.note)
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.NoFrame)
        self.body = QWidget()
        self.body.setObjectName("scrollbody")
        self.grid = QGridLayout(self.body)
        self.grid.setSpacing(12)
        sc.setWidget(self.body)
        lay.addWidget(sc, 1)

    def set_logos(self, items, current):
        for b in self.buttons.values():
            b.deleteLater()
        self.buttons = {}
        self.current = current or ""
        cols = 5
        for i, (label, rel) in enumerate(items):
            path = os.path.join(APP_DIR, rel)
            pm = QPixmap(path)
            b = QToolButton()
            b.setText(label)
            b.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
            b.setCheckable(True)
            b.setMinimumSize(150, 150)
            if not pm.isNull():
                b.setIcon(QIcon(pm.scaled(96, 96, Qt.KeepAspectRatio,
                                          Qt.SmoothTransformation)))
                b.setIconSize(QSize(96, 96))
            b.setStyleSheet("QToolButton { padding: 8px; background: rgba(120,140,170,25);"
                            " border: 1px solid rgba(160,180,210,70); }"
                            " QToolButton:hover { border-color: #ffffff; }"
                            " QToolButton:checked { border: 2px solid #9db8dd;"
                            " background: rgba(157,184,221,60); }")
            b.clicked.connect(lambda _=False, r=rel: self.pick(r))
            self.grid.addWidget(b, i // cols, i % cols)
            self.buttons[rel] = b
        self.grid.setRowStretch(len(items) // cols + 1, 1)
        self.mark()
        self.note.setText("%d emblems. Click one to put it on the orb and the "
                          "tray icon." % len(items) if items else
                          "No emblems found in the logos folder next to Optimus.")

    def mark(self):
        for rel, b in self.buttons.items():
            b.setChecked(rel == self.current)

    def pick(self, rel):
        self.current = rel
        self.mark()
        self.send({"t": "act", "a": "logo", "rel": rel})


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


def pid_alive(pid):
    """True while the assistant process is still running."""
    try:
        pid = int(pid)
        if os.name == "nt":
            import ctypes
            k = ctypes.windll.kernel32
            k.OpenProcess.restype = ctypes.c_void_p
            k.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
            k.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
            k.CloseHandle.argtypes = [ctypes.c_void_p]
            h = k.OpenProcess(0x100000 | 0x1000, 0, pid)
            if not h:
                return k.GetLastError() != 87      # 87 = no such process
            try:
                return k.WaitForSingleObject(h, 0) == 0x102   # still running
            finally:
                k.CloseHandle(h)
        stat = "/proc/%d/stat" % pid
        if os.path.exists("/proc/self/stat"):
            try:
                with open(stat) as f:
                    state = f.read().rsplit(")", 1)[1].split()[0]
            except (FileNotFoundError, ProcessLookupError):
                return False
            return state != "Z"
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except Exception:
        return True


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
        self.profile = QComboBox()
        self.profile.currentTextChanged.connect(lambda v: self.setv("profile", v.lower()))
        self.mode = QComboBox()
        self.mode.currentTextChanged.connect(lambda v: self.setv("mode", v))
        self.vstyle = QComboBox()
        self.vstyle.currentTextChanged.connect(lambda v: self.setv("voice_style", v))
        for i, (lab, w) in enumerate((("Speaking speed", self.speed), ("Work mode", self.profile),
                                      ("Answer style", self.mode), ("Voice", self.vstyle))):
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
        for combo, items, key in ((self.profile, [p.capitalize() for p in (h.get("profiles") or [])], "profile"),
                                  (self.mode, h.get("modes") or [], "mode"),
                                  (self.vstyle, h.get("voices") or [], "voice_style"),
                                  (self.orb_style, h.get("orb_styles") or [], "orb_style")):
            combo.clear()
            combo.addItems([str(i) for i in items])
            if s.get(key) is not None:
                combo.setCurrentText(str(s.get(key)).capitalize() if key == "profile" else str(s.get(key)))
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


class EffectsPage(QWidget):
    """Every orb, effect and start-up toggle, in one place."""

    def __init__(self, send, style, apply_cb):
        super().__init__()
        self.setObjectName("page")
        self.send, self.style, self.apply_cb = send, style, apply_cb
        self.loading = True
        self.ctl = {}                    # key -> (widget, kind, scale)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 20, 24, 20)

        def head(t):
            l = QLabel(t)
            l.setObjectName("head")
            lay.addWidget(l)

        def sub(t):
            l = QLabel(t)
            l.setObjectName("sub")
            l.setWordWrap(True)
            lay.addWidget(l)

        def check(key, text, local=False):
            cb = QCheckBox(text)
            cb.toggled.connect(lambda v, k=key, lo=local: self.change(k, bool(v), lo))
            lay.addWidget(cb)
            self.ctl[key] = (cb, "check", local)

        grid_holder = {}

        def grid():
            g = QGridLayout()
            g.setColumnStretch(1, 1)
            lay.addLayout(g)
            grid_holder["g"], grid_holder["r"] = g, 0
            return g

        def slider(g, key, text, lo, hi, scale=100.0, integer=False):
            s = QSlider(Qt.Horizontal)
            s.setRange(lo, hi)
            val = QLabel("")
            val.setMinimumWidth(52)
            val.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

            def moved(v, k=key, sc=scale, it=integer, lab=val):
                lab.setText(str(int(v)) if it else "%d%%" % int(v))
                self.change(k, int(v) if it else v / sc, False)
            s.valueChanged.connect(moved)
            r = grid_holder["r"]
            g.addWidget(QLabel(text), r, 0)
            g.addWidget(s, r, 1)
            g.addWidget(val, r, 2)
            grid_holder["r"] += 1
            self.ctl[key] = (s, "slider", (scale, integer, val))

        def combo(g, key, text, items, local=False):
            cbx = QComboBox()
            for lab, val in items:
                cbx.addItem(lab, val)
            cbx.currentIndexChanged.connect(
                lambda _i, k=key, w=cbx: self.change(k, w.currentData(), False))
            r = grid_holder["r"]
            g.addWidget(QLabel(text), r, 0)
            g.addWidget(cbx, r, 1, 1, 2)
            grid_holder["r"] += 1
            self.ctl[key] = (cbx, "combo", None)

        t = QLabel("EFFECTS")
        t.setObjectName("head")
        lay.addWidget(t)
        sub("Switch any animation on or off. These apply to this window and are saved.")
        check("enter_anim", "Panels slide and fade in when the dashboard opens", True)
        check("page_fade", "Smooth cross-fade between pages", True)
        check("smooth_graphs", "Graphs glide instead of jumping", True)
        check("smooth_nums", "Numbers and gauges ease to their new value", True)

        head("START-UP")
        check("startup_fx", "Play an animation when Optimus starts")
        g = grid()
        combo(g, "startup_scene", "Start-up animation",
              [("System scan  (checks every part, then ALL SYSTEMS NOMINAL)", "Diagnostics"),
               ("Marvel scenes  (the one chosen below)", "Random")])
        self.scene_combo_g = g
        self.screen_combo = QComboBox()
        self.screen_combo.currentIndexChanged.connect(
            lambda _i: self.change("screen_fx", self.screen_combo.currentData(), False))
        r = grid_holder["r"]
        g.addWidget(QLabel("Marvel scene"), r, 0)
        g.addWidget(self.screen_combo, r, 1, 1, 2)
        grid_holder["r"] += 1
        self.ctl["screen_fx"] = (self.screen_combo, "combo", None)
        row = QHBoxLayout()
        b1 = QPushButton("PREVIEW SYSTEM SCAN")
        b1.clicked.connect(lambda: self.send({"t": "act", "a": "intro", "name": "Diagnostics"}))
        b2 = QPushButton("PREVIEW MARVEL SCENE")
        b2.clicked.connect(lambda: self.send({"t": "act", "a": "intro",
                                              "name": self.screen_combo.currentData() or "Random"}))
        row.addWidget(b1)
        row.addWidget(b2)
        row.addStretch(1)
        lay.addLayout(row)

        head("COLOURS")
        check("sync_theme", "Orb and start-up scan use the Command Deck colours (Style Studio)")

        head("ORB")
        g = grid()
        slider(g, "orb_opacity", "Orb opacity", 30, 100)
        slider(g, "logo_scale", "Logo size inside", 60, 130)
        slider(g, "logo_spin", "Logo spin", 0, 100)
        slider(g, "orb_bob", "Bounce and float", 0, 200)
        head("ORBIT SPARKS")
        g = grid()
        slider(g, "orbit_count", "Orbiting sparks", 0, 8, 1.0, True)
        slider(g, "orbit_speed", "Orbit speed", 40, 300)
        slider(g, "spark_size", "Spark size", 50, 250)
        slider(g, "orbit_trail", "Comet tail length", 0, 20, 1.0, True)
        combo(g, "spark_shape", "Spark shape", [("Dot", "dot"), ("Diamond", "diamond"), ("Star", "star")])
        check("orbit_paths", "Show the orbit paths")
        head("VOICE WAVES AND RINGS")
        g = grid()
        combo(g, "wave_style", "Wave style", [("Ring and bars", "both"), ("Ring", "ring"),
                                              ("Bars", "bars"), ("Off", "off")])
        slider(g, "wave_gain", "Wave strength", 40, 250)
        combo(g, "ring_style", "Ring style", [("Rings", "rings"), ("Segments", "segments"), ("None", "none")])
        check("particles", "Floating dust and sparkles")
        g = grid()
        combo(g, "particle_style", "Particle style", [("Dust", "dust"), ("Stars", "stars"), ("Embers", "embers")])
        slider(g, "particle_density", "Dust amount", 20, 300)

        head("MORE")
        sub("Cursor effects, hotkeys, presets and mood colours live in the classic Control Panel.")
        row = QHBoxLayout()
        b3 = QPushButton("OPEN CLASSIC CONTROL PANEL")
        b3.clicked.connect(lambda: self.send({"t": "act", "a": "panel"}))
        row.addWidget(b3)
        row.addStretch(1)
        lay.addLayout(row)
        lay.addStretch(1)
        self.loading = False

    def change(self, key, value, local):
        if self.loading:
            return
        if local:
            self.style.d[key] = bool(value)
            self.style.save()
            self.apply_cb()
        else:
            self.send({"t": "set", "k": key, "v": value})

    def hello(self, h):
        self.loading = True
        s = dict(h.get("settings") or {})
        for k in ("enter_anim", "page_fade", "smooth_graphs", "smooth_nums"):
            s[k] = bool(self.style[k])
        if h.get("screen_fx_list"):
            self.screen_combo.blockSignals(True)
            self.screen_combo.clear()
            for n in h["screen_fx_list"]:
                self.screen_combo.addItem(str(n), str(n))
            self.screen_combo.blockSignals(False)
        for key, (w, kind, extra) in self.ctl.items():
            if key not in s:
                continue
            v = s[key]
            if kind == "check":
                w.setChecked(bool(v))
            elif kind == "slider":
                scale, integer, lab = extra
                iv = int(round(fnum(v) if integer else fnum(v) * scale))
                w.setValue(iv)
                lab.setText(str(iv) if integer else "%d%%" % iv)
            elif kind == "combo":
                i = w.findData(v)
                if i >= 0:
                    w.setCurrentIndex(i)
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


# ====================================================== intro + orb (Qt, 60 fps)
def _ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def _spaced(text):
    return "   ".join(" ".join(w) for w in text.split(" "))


def _col(c, a=1.0):
    q = QColor(c)
    q.setAlphaF(max(0.0, min(1.0, a)))
    return q


class IntroOverlay(QWidget):
    """The start-up scene, drawn full screen with anti-aliasing at 60 fps."""
    DUR = {"Converge": 4.8, "Vibranium Pulse": 4.6, "Orbit Lock": 4.8, "Hex Grid": 4.6,
           "Diagnostics": 12.0}
    WARN = "#ffb84d"

    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.setInterval(16)
        self.timer.timeout.connect(self.update)
        self.name, self.t0, self.dots = "Converge", 0.0, []
        self.ca, self.cb = QColor("#8fefff"), QColor("#cfeaff")
        self.logo = None
        self.rows = []
        self.font_fn = None
        self.grid = QPolygonF()

    def stop(self):
        self.timer.stop()
        self.hide()

    def play(self, name, ca, cb, logo_path="", rows=None):
        scr = QApplication.primaryScreen().geometry()
        self.setGeometry(scr)
        self.name = name if name in self.DUR else "Converge"
        self.ca, self.cb = QColor(ca), QColor(cb)
        self.rows = []
        if self.name == "Diagnostics":
            for i, r in enumerate(rows or []):
                st = str(r.get("status") or "loading")
                self.rows.append({"key": str(r.get("key", i)), "name": str(r.get("name", "")),
                                  "detail": str(r.get("detail", "")),
                                  "status": st if st in ("ok", "warn", "loading") else "loading",
                                  "t0": 1.3 + i * 0.5, "arr": 0.0,
                                  "wait": float(r.get("wait") or 5.5)})
            gap = max(30.0, scr.height() / 24.0)
            self.grid = QPolygonF()
            gx = gap / 2.0
            while gx < scr.width():
                gy = gap / 2.0
                while gy < scr.height():
                    self.grid.append(QPointF(gx, gy))
                    gy += gap
                gx += gap
        self.logo = QPixmap(logo_path) if logo_path and os.path.exists(logo_path) else None
        rnd = random.Random()
        w, h = scr.width(), scr.height()
        self.dots = []
        for _ in range(240):
            a = rnd.uniform(0, math.tau)
            far = max(w, h) * rnd.uniform(0.7, 1.0)
            self.dots.append((w / 2 + math.cos(a) * far, h / 2 + math.sin(a) * far, a,
                              rnd.uniform(0, 0.7), rnd.random() < 0.5, rnd.uniform(1.2, 2.4)))
        self.t0 = time.perf_counter()
        self.show()
        self.timer.start()

    def update_rows(self, changes):
        """Status updates from the assistant while the diagnostic is on screen."""
        if self.name != "Diagnostics":
            return
        now = time.perf_counter() - self.t0
        for r in self.rows:
            c = changes.get(r["key"]) if isinstance(changes, dict) else None
            if not isinstance(c, dict):
                continue
            st = str(c.get("status") or r["status"])
            if st in ("ok", "warn", "loading"):
                if st != r["status"]:
                    r["arr"] = now
                r["status"] = st
            if c.get("detail") is not None:
                r["detail"] = str(c.get("detail"))

    def paintEvent(self, ev):
        t = time.perf_counter() - self.t0
        total = self.diag_total(t) if self.name == "Diagnostics" else self.DUR[self.name]
        if t >= total:
            self.timer.stop()
            self.hide()
            return
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing | QPainter.SmoothPixmapTransform)
        w, h = self.width(), self.height()
        env = min(1.0, t / 0.6, (total - t) / 0.8)
        p.fillRect(self.rect(), QColor(0, 3, 8, int(205 * max(0.0, env))))
        getattr(self, "scene_" + self.name.split()[-1].lower())(p, t, w, h)
        p.end()

    def label(self, p, text, cx, y, k, size, color=None, spaced=True):
        f = QFont(p.font())
        f.setPixelSize(size)
        f.setBold(True)
        f.setLetterSpacing(QFont.AbsoluteSpacing, size * 0.35)
        p.setFont(f)
        p.setPen(_col(color or self.cb, k))
        p.drawText(QRectF(0, y - size, self.width(), size * 2), Qt.AlignHCenter | Qt.AlignVCenter, text)

    def scene_converge(self, p, t, w, h):
        cx, cy, ring = w / 2, h / 2, 150
        for sx, sy, ang, delay, first, size in self.dots:
            k = _ease((t - delay) / 2.0)
            tx, ty = cx + math.cos(ang) * ring, cy + math.sin(ang) * ring
            x, y = sx + (tx - sx) * k, sy + (ty - sy) * k
            if t > 3.0:
                sp = (t - 3.0) * 38
                x += math.cos(ang) * sp
                y += math.sin(ang) * sp
            fade = min(1.0, (4.8 - t) / 0.8)
            p.setPen(Qt.NoPen)
            col = self.ca if first else self.cb
            p.setBrush(_col(col, (0.25 + 0.75 * k) * fade * 0.35))
            p.drawEllipse(QPointF(x, y), size * 2.6, size * 2.6)
            p.setBrush(_col(col, (0.45 + 0.55 * k) * fade))
            p.drawEllipse(QPointF(x, y), size, size)
        if t > 2.0:
            kk = _ease((t - 2.0)) * max(0.0, 1 - (t - 3.8) / 0.8)
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(_col(self.ca, kk * 0.85), 1.4))
            p.drawEllipse(QPointF(cx, cy), ring, ring)
            p.setPen(QPen(_col(self.cb, kk * 0.4), 1.0))
            p.drawEllipse(QPointF(cx, cy), ring + 10, ring + 10)
        k = _ease((t - 2.2) / 0.8) * min(1.0, (4.8 - t) / 0.6)
        self.label(p, "ALL SYSTEMS NOMINAL", cx, cy, k, 24)

    def scene_pulse(self, p, t, w, h):
        cx, cy, reach = w / 2, h / 2, min(w, h) * 0.55
        p.setBrush(Qt.NoBrush)
        for i in range(5):
            age = (t - 0.25 - i * 0.42) / 2.4
            if 0 < age < 1:
                r = _ease(age) * reach
                p.setPen(QPen(_col(self.ca if i % 2 == 0 else self.cb, 1 - age), 2.2 if i == 0 else 1.2))
                p.drawEllipse(QPointF(cx, cy), r, r)
        self.logo_at(p, cx, cy, 150, _ease((t - 0.3) / 0.6))
        k = _ease((t - 1.0) / 0.8) * min(1.0, (4.6 - t) / 0.6)
        self.label(p, "OPTIMUS ONLINE", cx, cy + 150, k, 22)

    def scene_lock(self, p, t, w, h):
        cx, cy = w / 2, h / 2
        grow = _ease(t / 1.0)
        p.setBrush(Qt.NoBrush)
        for i, (rad, speed, cnt) in enumerate(((120, 70, 3), (160, -50, 4), (200, 30, 5))):
            r = rad * grow
            span = 360.0 / cnt
            p.setPen(QPen(_col(self.ca if i != 1 else self.cb, 0.9), 2.2 if i != 1 else 1.2))
            for s in range(cnt):
                st = ((t * speed + s * span) % 360)
                p.drawArc(QRectF(cx - r, cy - r, 2 * r, 2 * r), int(-st * 16), int(-span * 0.62 * 16))
        r = 215 * grow
        for deg in range(0, 360, 6):
            a = math.radians(deg + t * 6)
            ln = 12 if deg % 30 == 0 else 5
            p.setPen(QPen(_col(self.ca, 0.55), 1.0))
            p.drawLine(QPointF(cx + math.cos(a) * r, cy + math.sin(a) * r),
                       QPointF(cx + math.cos(a) * (r + ln), cy + math.sin(a) * (r + ln)))
        self.logo_at(p, cx, cy, 150, _ease((t - 0.4) / 0.6))
        k = _ease((t - 1.4) / 0.7) * min(1.0, (4.8 - t) / 0.6)
        self.label(p, "IDENTITY CONFIRMED", cx, cy + 260, k, 20)
        self.label(p, "Optimus is ready.", cx, cy + 296, k, 14, self.ca)

    def scene_grid(self, p, t, w, h):
        cx, cy, r = w / 2, h / 2, 40.0
        dx, dy = r * 1.5, r * math.sqrt(3) / 2.0
        front, band = t * 0.30 * max(w, h), 260.0
        p.setBrush(Qt.NoBrush)
        for i in range(-1, int(w / dx) + 3):
            for j in range(-1, int(h / (2 * dy)) + 3):
                x, y = i * dx, j * 2 * dy + (dy if i % 2 else 0)
                k = 1 - abs(math.hypot(x - cx, y - cy) - front) / band
                if k <= 0.04:
                    continue
                k *= 0.9 * max(0.0, 1 - max(0, t - 3.4) / 1.2)
                p.setPen(QPen(_col(self.ca if (i + j) % 3 else self.cb, k), 1.0))
                p.drawPolygon([QPointF(x + (r - 3) * math.cos(math.radians(60 * a)),
                                       y + (r - 3) * math.sin(math.radians(60 * a))) for a in range(6)])
        k = _ease((t - 1.3) / 0.7) * min(1.0, (4.6 - t) / 0.6)
        self.label(p, "SYSTEMS ONLINE", cx, cy, k, 26)

    # ------------------------------------------------------------ diagnostics
    def row_state(self, r, t):
        """(time the row finished or None, final status, detail)."""
        s = r["t0"]
        d = s + 0.55
        if r["status"] == "loading":
            tout = d + r.get("wait", 5.5)
            if t >= tout:
                return tout, "warn", "Still starting"
            return None, "loading", r["detail"]
        return max(d, r["arr"] + 0.12), r["status"], r["detail"]

    def diag_total(self, t):
        done = []
        for r in self.rows:
            d = self.row_state(r, t)[0]
            if d is None:
                return float("inf")
            done.append(d)
        return (max(done) if done else 1.0) + 0.5 + 3.4

    def fnt(self, kind, px, bold=False, sp=0.0):
        if self.font_fn is not None:
            try:
                return QFont(self.font_fn(kind, px, bold, sp))
            except Exception:
                pass
        f = QFont("Segoe UI" if kind == "ui" else "Consolas")
        f.setPixelSize(max(6, int(px)))
        f.setBold(bold)
        if sp:
            f.setLetterSpacing(QFont.AbsoluteSpacing, sp)
        return f

    def tx(self, p, s, x, y, px, col, a=1.0, align="l", kind="ui", bold=False, sp=0.0, maxw=0.0):
        if a <= 0.003 or not s:
            return 0.0
        f = self.fnt(kind, px, bold, sp)
        fm = QFontMetricsF(f)
        if maxw > 0:
            s = fm.elidedText(s, Qt.ElideRight, maxw)
        w = fm.horizontalAdvance(s)
        p.setFont(f)
        p.setPen(_col(col, a))
        r = QRectF(0, y - px, 4000, px * 2)
        if align == "l":
            r.moveLeft(x)
            p.drawText(r, Qt.AlignLeft | Qt.AlignVCenter, s)
        elif align == "r":
            r.moveRight(x)
            p.drawText(r, Qt.AlignRight | Qt.AlignVCenter, s)
        else:
            r.moveLeft(x - 2000)
            p.drawText(r, Qt.AlignHCenter | Qt.AlignVCenter, s)
        return w

    def scene_diagnostics(self, p, t, w, h):
        rows = self.rows
        n = len(rows)
        sc = max(0.6, min(1.25, h / 1080.0))
        cx, cy = w / 2.0, h / 2.0
        ca, cb = self.ca, self.cb
        warn = QColor(self.WARN)
        total = self.diag_total(t)
        env = max(0.0, min(1.0, t / 0.7, (total - t) / 0.9))
        p.setOpacity(env)
        states = [self.row_state(r, t) for r in rows]

        # --- progress of the whole scan
        prog = 0.0
        for r, (d, _st, _dt) in zip(rows, states):
            s = r["t0"]
            if d is not None and t >= d:
                prog += 1.0
            elif d is not None:
                prog += max(0.0, min(1.0, (t - s) / max(0.1, d - s)))
            else:
                prog += max(0.0, min(0.9, (t - s) / 0.55))
        prog = prog / n if n else min(1.0, t / 1.2)
        all_done = total != float("inf") and n > 0 and all(
            s[0] is not None and t >= s[0] for s in states)
        if not n:
            all_done = t > 1.5
        done_t = max([s[0] for s in states if s[0] is not None] or [1.0])
        tf = done_t + 0.5
        q = t - tf

        # --- backdrop: dotted grid, scan line, corner brackets
        p.setPen(QPen(_col(ca, 0.10), 1.6 * sc, Qt.SolidLine, Qt.RoundCap))
        p.drawPoints(self.grid)
        yy = ((t * 0.16) % 1.3 - 0.15) * h
        g = QLinearGradient(0, yy - 90 * sc, 0, yy + 90 * sc)
        g.setColorAt(0.0, _col(ca, 0.0))
        g.setColorAt(0.5, _col(ca, 0.07))
        g.setColorAt(1.0, _col(ca, 0.0))
        p.fillRect(QRectF(0, yy - 90 * sc, w, 180 * sc), QBrush(g))
        inset, ln = 56 * sc, 74 * sc * _ease(t / 0.9)
        p.setPen(QPen(_col(ca, 0.75), 2.0 * sc, Qt.SolidLine, Qt.SquareCap))
        for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            ox = inset if sx > 0 else w - inset
            oy = inset if sy > 0 else h - inset
            p.drawLine(QPointF(ox, oy), QPointF(ox + sx * ln, oy))
            p.drawLine(QPointF(ox, oy), QPointF(ox, oy + sy * ln))
        k = _ease((t - 0.5) / 0.6)
        self.tx(p, "OPTIMUS  //  BOOT SEQUENCE", inset + 6 * sc, inset + 34 * sc, 11 * sc, ca, 0.7 * k,
                "l", "ui", True, 2.2 * sc)
        self.tx(p, datetime.now().strftime("%d %b %Y   %H:%M").upper(), w - inset - 6 * sc,
                inset + 34 * sc, 11 * sc, ca, 0.7 * k, "r", "mono", False, 1.5 * sc)

        # --- emblem with progress ring
        ey, R = cy - 270 * sc, 58 * sc
        ke = _ease((t - 0.15) / 0.8)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(_col(ca, 0.16 * ke), 3.0 * sc))
        p.drawEllipse(QPointF(cx, ey), R + 16 * sc, R + 16 * sc)
        if prog > 0.002:
            pen = QPen(_col(ca, 0.95 * ke), 3.0 * sc)
            pen.setCapStyle(Qt.RoundCap)
            p.setPen(pen)
            rr = R + 16 * sc
            p.drawArc(QRectF(cx - rr, ey - rr, 2 * rr, 2 * rr), 90 * 16, int(-360 * 16 * min(1.0, prog)))
        rt = R + 30 * sc
        rot = t * 9.0
        for i in range(72):
            a = math.radians(i * 5 + rot)
            ln2 = (11 if i % 6 == 0 else 5) * sc
            p.setPen(QPen(_col(cb if i % 6 == 0 else ca, (0.55 if i % 6 == 0 else 0.28) * ke), 1.2 * sc))
            p.drawLine(QPointF(cx + math.cos(a) * rt, ey + math.sin(a) * rt),
                       QPointF(cx + math.cos(a) * (rt + ln2), ey + math.sin(a) * (rt + ln2)))
        pulse = 1.0 + 0.025 * math.sin(t * 2.4)
        if self.logo is not None and not self.logo.isNull():
            self.logo_at(p, cx, ey, 2 * (R - 4 * sc) * pulse, ke)
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(_col(ca, 0.8 * ke), 1.6 * sc))
            p.drawEllipse(QPointF(cx, ey), R - 2 * sc, R - 2 * sc)
        else:
            p.setPen(QPen(_col(ca, 0.75 * ke), 1.6 * sc))
            p.drawEllipse(QPointF(cx, ey), R * 0.78, R * 0.78)
            p.setPen(QPen(_col(cb, 0.35 * ke), 1.0 * sc))
            p.drawEllipse(QPointF(cx, ey), R * 0.52, R * 0.52)
            rg = QRadialGradient(QPointF(cx, ey), R * 0.42 * pulse)
            rg.setColorAt(0.0, _col(cb, 0.95 * ke))
            rg.setColorAt(1.0, _col(ca, 0.0))
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(rg))
            p.drawEllipse(QPointF(cx, ey), R * 0.42 * pulse, R * 0.42 * pulse)
            p.setBrush(Qt.NoBrush)
            pen = QPen(_col(ca, 0.9 * ke), 2.2 * sc)
            pen.setCapStyle(Qt.RoundCap)
            p.setPen(pen)
            r3 = R * 0.78
            p.drawArc(QRectF(cx - r3, ey - r3, 2 * r3, 2 * r3), int(-t * 140 * 16), int(70 * 16))
            p.drawArc(QRectF(cx - r3, ey - r3, 2 * r3, 2 * r3), int((-t * 140 + 180) * 16), int(70 * 16))

        # --- title
        self.tx(p, "OPTIMUS", cx, cy - 168 * sc, 36 * sc, cb, _ease((t - 0.5) / 0.7), "c", "ui", True, 14 * sc)
        self.tx(p, "SYSTEM DIAGNOSTIC", cx, cy - 128 * sc, 12 * sc, ca, _ease((t - 0.8) / 0.6), "c", "ui", True,
                5 * sc)

        # --- component list
        x0, x1 = cx - 290 * sc, cx + 290 * sc
        y0, rowh = cy - 86 * sc, 36 * sc
        kh = _ease((t - 1.0) / 0.5)
        self.tx(p, "SCANNING PRIMARY COMPONENTS" if not all_done else "SCAN COMPLETE", x0, y0, 11 * sc, ca,
                0.85 * kh, "l", "ui", True, 2.4 * sc)
        self.tx(p, "%d%%" % int(round(prog * 100)), x1, y0, 12 * sc, cb, kh, "r", "mono", True, 1.0)
        p.setPen(QPen(_col(ca, 0.28 * kh), 1.0))
        p.drawLine(QPointF(x0, y0 + 14 * sc), QPointF(x1, y0 + 14 * sc))
        ry = y0 + 22 * sc
        bx0, bx1 = x0 + 190 * sc, x0 + 330 * sc
        for i, (r, (d, st, detail)) in enumerate(zip(rows, states)):
            s = r["t0"]
            a_in = _ease((t - (s - 0.25)) / 0.35)
            if a_in <= 0:
                continue
            yc = ry + i * rowh + rowh / 2.0
            slide = (1.0 - a_in) * 12 * sc
            resolved = d is not None and t >= d
            scanning = (not resolved) and t >= s
            col = warn if (resolved and st == "warn") else ca
            if scanning:
                hl = QLinearGradient(x0, 0, x1, 0)
                hl.setColorAt(0.0, _col(ca, 0.0))
                hl.setColorAt(0.5, _col(ca, 0.08))
                hl.setColorAt(1.0, _col(ca, 0.0))
                p.fillRect(QRectF(x0, yc - rowh / 2 + 3 * sc, x1 - x0, rowh - 6 * sc), QBrush(hl))
            self.tx(p, "%02d" % (i + 1), x0 + slide, yc, 11 * sc, ca, 0.55 * a_in, "l", "mono")
            self.tx(p, r["name"].upper(), x0 + 36 * sc + slide, yc, 13 * sc, cb, a_in, "l", "ui", True, 1.8 * sc)
            # bar
            bw = bx1 - bx0
            p.setPen(Qt.NoPen)
            p.setBrush(_col(ca, 0.14 * a_in))
            p.drawRoundedRect(QRectF(bx0, yc - 1.5 * sc, bw, 3 * sc), 1.5 * sc, 1.5 * sc)
            if resolved:
                frac = 1.0
            elif scanning:
                dd = (d - s) if d is not None else 0.55
                frac = _ease((t - s) / max(0.2, min(0.55, dd)))
                if d is None:
                    frac = min(frac, 0.92)
            else:
                frac = 0.0
            if frac > 0:
                p.setBrush(_col(col, (0.55 if resolved else 0.95) * a_in))
                p.drawRoundedRect(QRectF(bx0, yc - 1.5 * sc, bw * frac, 3 * sc), 1.5 * sc, 1.5 * sc)
                if scanning:
                    gl = QRadialGradient(QPointF(bx0 + bw * frac, yc), 9 * sc)
                    gl.setColorAt(0.0, _col(cb, 0.9))
                    gl.setColorAt(1.0, _col(ca, 0.0))
                    p.setBrush(QBrush(gl))
                    p.drawEllipse(QPointF(bx0 + bw * frac, yc), 9 * sc, 9 * sc)
            # detail text
            if resolved:
                kd = _ease((t - d) / 0.4)
                self.tx(p, detail, bx1 + 22 * sc + (1 - kd) * 8 * sc, yc, 12 * sc, col if st == "warn" else cb,
                        0.85 * kd, "l", "ui", False, 0.4 * sc, maxw=(x1 - 34 * sc) - (bx1 + 22 * sc))
            elif scanning and r["detail"]:
                self.tx(p, "scanning", bx1 + 22 * sc, yc, 11 * sc, ca, 0.45 * a_in, "l", "mono")
            # status mark
            mx = x1 - 10 * sc
            if resolved:
                km = _ease((t - d) / 0.3)
                if st == "warn":
                    p.setPen(QPen(_col(warn, km), 1.8 * sc, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                    p.setBrush(Qt.NoBrush)
                    p.drawPolygon(QPolygonF([QPointF(mx, yc - 8 * sc), QPointF(mx + 8 * sc, yc + 6 * sc),
                                             QPointF(mx - 8 * sc, yc + 6 * sc)]))
                    p.drawLine(QPointF(mx, yc - 3 * sc), QPointF(mx, yc + 1.5 * sc))
                else:
                    p.setPen(QPen(_col(ca, km), 2.0 * sc, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                    p.setBrush(Qt.NoBrush)
                    a1, a2, a3 = QPointF(mx - 7 * sc, yc), QPointF(mx - 2 * sc, yc + 5 * sc), QPointF(mx + 7 * sc, yc - 6 * sc)
                    f1 = min(1.0, km * 2.0)
                    p.drawLine(a1, QPointF(a1.x() + (a2.x() - a1.x()) * f1, a1.y() + (a2.y() - a1.y()) * f1))
                    if km > 0.5:
                        f2 = (km - 0.5) * 2.0
                        p.drawLine(a2, QPointF(a2.x() + (a3.x() - a2.x()) * f2, a2.y() + (a3.y() - a2.y()) * f2))
            elif scanning:
                rr = 7 * sc
                pen = QPen(_col(ca, 0.95 * a_in), 2.0 * sc)
                pen.setCapStyle(Qt.RoundCap)
                p.setPen(pen)
                p.setBrush(Qt.NoBrush)
                p.drawArc(QRectF(mx - rr, yc - rr, 2 * rr, 2 * rr), int(-t * 420 * 16), int(100 * 16))
                p.setPen(QPen(_col(ca, 0.18 * a_in), 1.4 * sc))
                p.drawEllipse(QPointF(mx, yc), rr, rr)
            p.setPen(QPen(_col(ca, 0.07 * a_in), 1.0))
            p.drawLine(QPointF(x0, yc + rowh / 2), QPointF(x1, yc + rowh / 2))

        # --- the verdict
        if all_done and q > 0:
            nwarn = sum(1 for s in states if s[1] == "warn")
            ok = nwarn == 0
            col = ca if ok else warn
            ty = ry + n * rowh + 62 * sc
            msg = "ALL SYSTEMS NOMINAL" if ok else "SYSTEMS ONLINE"
            px = 34 * sc
            f = self.fnt("ui", px, True, 9 * sc)
            tw = QFontMetricsF(f).horizontalAdvance(msg)
            rv = _ease(q / 0.9)
            # rings leaving the emblem
            p.setBrush(Qt.NoBrush)
            for j in range(3):
                age = (q - 0.12 * j) / 1.7
                if 0 < age < 1:
                    rr = R + 30 * sc + _ease(age) * 340 * sc
                    p.setPen(QPen(_col(ca if ok else warn, (1 - age) * 0.55), 1.8 * sc))
                    p.drawEllipse(QPointF(cx, ey), rr, rr)
            p.save()
            half = tw / 2.0 * rv + 4
            p.setClipRect(QRectF(cx - half, ty - px, 2 * half, px * 2))
            gx0, gx1 = cx - tw / 2.0, cx + tw / 2.0
            pos = max(0.0, min(1.0, (q - 0.25) / 1.1))
            gr = QLinearGradient(gx0, 0, gx1, 0)
            lo, hi = max(0.0, pos - 0.14), min(1.0, pos + 0.14)
            gr.setColorAt(0.0, _col(cb, 1.0))
            gr.setColorAt(lo, _col(cb, 1.0))
            gr.setColorAt(pos, QColor(255, 255, 255))
            gr.setColorAt(hi, _col(cb, 1.0))
            gr.setColorAt(1.0, _col(cb, 1.0))
            p.setFont(f)
            p.setPen(QPen(QBrush(gr), 1))
            p.drawText(QRectF(cx - 1500, ty - px, 3000, px * 2), Qt.AlignHCenter | Qt.AlignVCenter, msg)
            p.restore()
            lw = tw * rv
            lg = QLinearGradient(cx - lw / 2, 0, cx + lw / 2, 0)
            lg.setColorAt(0.0, _col(col, 0.0))
            lg.setColorAt(0.5, _col(col, 0.95))
            lg.setColorAt(1.0, _col(col, 0.0))
            p.setPen(QPen(QBrush(lg), 2.0 * sc))
            p.drawLine(QPointF(cx - lw / 2, ty + 28 * sc), QPointF(cx + lw / 2, ty + 28 * sc))
            if ok:
                sub = "ALL %d COMPONENTS VERIFIED   \u00b7   OPTIMUS IS ONLINE" % n if n else "OPTIMUS IS ONLINE"
            else:
                sub = "%d COMPONENT%s NEED%s ATTENTION   \u00b7   OPTIMUS IS ONLINE" % (
                    nwarn, "" if nwarn == 1 else "S", "S" if nwarn == 1 else "")
            self.tx(p, sub, cx, ty + 52 * sc, 12 * sc, col, _ease((q - 0.7) / 0.6) * 0.9, "c", "ui", True,
                    3.0 * sc)

    def logo_at(self, p, cx, cy, size, k):
        if self.logo is None or self.logo.isNull() or k <= 0:
            return
        p.save()
        p.setOpacity(k)
        path = QPainterPath()
        path.addEllipse(QPointF(cx, cy), size / 2, size / 2)
        p.setClipPath(path)
        p.drawPixmap(QRectF(cx - size / 2, cy - size / 2, size, size), self.logo, QRectF(self.logo.rect()))
        p.restore()


class FadeOverlay(QWidget):
    """Cross-fades from the old page to the new one, so page changes glide."""
    DUR = 0.24

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.pm = None
        self.t0 = 0.0
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.setInterval(16)
        self.timer.timeout.connect(self.tick)
        self.hide()

    def start(self, pm):
        self.pm = pm
        self.setGeometry(self.parentWidget().rect())
        self.t0 = time.perf_counter()
        self.show()
        self.raise_()
        self.timer.start()

    def tick(self):
        if time.perf_counter() - self.t0 >= self.DUR:
            self.timer.stop()
            self.pm = None
            self.hide()
        else:
            self.update()

    def paintEvent(self, ev):
        if self.pm is None:
            return
        k = max(0.0, min(1.0, (time.perf_counter() - self.t0) / self.DUR))
        e = 1.0 - (1.0 - k) ** 3
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setOpacity(1.0 - e)
        p.drawPixmap(QPointF(-14.0 * e, 0.0), self.pm)
        p.end()


class OrbWindow(QWidget):
    """Optimus's floating orb: anti-aliased, 60 fps, draggable."""

    def __init__(self, send, open_deck):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setMouseTracking(True)
        self.send, self.open_deck = send, open_deck
        self.size_px, self.mode, self.level, self.lvl_s = 140, "idle", 0.0, 0.0
        self.color = QColor("#8fefff")
        self.style_name, self.logo_rel, self.logo = "logo", "", None
        self.angle, self.hover, self.want_hover = 0.0, 0.0, 0.0
        self.drag, self.moved, self.want_visible = None, False, True
        self.ripples = []
        self.cfg = {"logo_scale": 1.0, "logo_spin": 0.0, "orb_bob": 1.0, "orbit_count": 3,
                    "orbit_speed": 1.0, "spark_size": 1.0, "orbit_trail": 8, "spark_shape": "dot",
                    "orbit_paths": True, "wave_style": "both", "wave_gain": 1.0,
                    "ring_style": "rings", "particles": True, "particle_style": "dust",
                    "particle_density": 1.0}
        self.parts, self.spin, self.orbit_t, self.spawn = [], 0.0, 0.0, 0.0
        self.rnd = random.Random()
        self.last = time.perf_counter()
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.setInterval(16)
        self.timer.timeout.connect(self.tick)
        self.resize(140, 140)

    def apply_cfg(self, m):
        for k, d in list(self.cfg.items()):
            if k in m:
                try:
                    v = m[k]
                    if isinstance(d, bool):
                        v = bool(v)
                    elif isinstance(d, int):
                        v = int(v)
                    elif isinstance(d, float):
                        v = float(v)
                    else:
                        v = str(v)
                    self.cfg[k] = v
                except Exception:
                    pass

    def ratio(self):
        try:
            return max(1.0, float(QApplication.primaryScreen().devicePixelRatio()))
        except Exception:
            return 1.0

    def keep_on_screen(self, pos):
        for scr in QApplication.screens():
            g = scr.availableGeometry()
            if g.contains(QPoint(pos.x() + self.size_px // 2, pos.y() + self.size_px // 2)):
                return pos
        g = QApplication.primaryScreen().availableGeometry()
        return QPoint(g.right() - self.size_px - 8, g.bottom() - self.size_px - 8)

    def apply(self, m):
        k = self.ratio()          # Optimus counts real pixels, Qt counts scaled ones
        size = max(60, int(int(m.get("s", 170)) / k))
        if size != self.size_px:
            self.size_px = size
            self.resize(size, size)
        self.mode = m.get("m", "idle")
        self.level = float(m.get("l", 0.0))
        self.color = QColor(m.get("c", "#8fefff"))
        self.style_name = m.get("st", "logo")
        rel = m.get("lg", "")
        if rel != self.logo_rel:
            self.logo_rel = rel
            path = os.path.join(APP_DIR, rel) if rel else ""
            self.logo = QPixmap(path) if path and os.path.exists(path) else None
        self.setWindowOpacity(float(m.get("a", 1.0)))
        if self.drag is None:
            pos = self.keep_on_screen(QPoint(int(int(m.get("x", 0)) / k), int(int(m.get("y", 0)) / k)))
            if pos != self.pos():
                self.move(pos)
        vis = bool(m.get("v", True))
        if vis != self.want_visible or (vis and not self.isVisible()):
            self.want_visible = vis
            if vis:
                self.show()
                self.timer.start()
                self.last = time.perf_counter()
            else:
                self.timer.stop()
                self.hide()

    def tick(self):
        now = time.perf_counter()
        dt = min(0.05, now - self.last)
        self.last = now
        speed = {"idle": 24, "listening": 70, "thinking": 210, "speaking": 110, "muted": 0}.get(self.mode, 24)
        self.angle = (self.angle + (speed + self.hover * 120) * dt) % 360
        target = min(1.0, self.level * (6.0 if self.mode == "listening" else 3.0)) \
            if self.mode in ("listening", "speaking") else 0.0
        self.lvl_s += (target - self.lvl_s) * min(1.0, dt * 14)
        self.hover += (self.want_hover - self.hover) * min(1.0, dt * 9)
        self.ripples = [r for r in self.ripples if now - r < 0.9]
        cfg = self.cfg
        self.spin = (self.spin + cfg["logo_spin"] * 90.0 * dt) % 360.0
        self.orbit_t += dt * cfg["orbit_speed"]
        if cfg["particles"] and self.mode != "muted":
            self.spawn += dt * 16.0 * cfg["particle_density"]
            while self.spawn >= 1.0 and len(self.parts) < 90:
                self.spawn -= 1.0
                a = self.rnd.uniform(0, math.tau)
                life = self.rnd.uniform(1.2, 2.4)
                sp = self.rnd.uniform(0.03, 0.10)
                self.parts.append([a, 0.30 + self.rnd.uniform(0, 0.08), sp, 0.0, life,
                                   self.rnd.uniform(0.7, 1.6)])
        else:
            self.spawn = 0.0
        alive = []
        for pt in self.parts:
            pt[3] += dt
            if pt[3] < pt[4]:
                pt[1] += pt[2] * dt
                alive.append(pt)
        self.parts = alive
        self.update()

    def star_poly(self, cx, cy, r, rot=0.0):
        pts = []
        for i in range(8):
            a = rot + i * math.pi / 4.0
            rr = r if i % 2 == 0 else r * 0.38
            pts.append(QPointF(cx + math.cos(a) * rr, cy + math.sin(a) * rr))
        return QPolygonF(pts)

    def paintEvent(self, ev):
        now = time.perf_counter()
        S = float(self.size_px)
        cfg = self.cfg
        st = self.style_name
        c = QPointF(S / 2, S / 2)
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        bob = cfg["orb_bob"]
        if bob > 0 and self.mode != "muted":
            p.translate(0, math.sin(now * 1.3) * S * 0.014 * bob)
            z = 1.0 + 0.012 * bob * math.sin(now * 1.9)
            p.translate(c)
            p.scale(z, z)
            p.translate(-c)
        rate = {"speaking": 7.0, "listening": 4.0, "thinking": 5.0}.get(self.mode, 1.3)
        pulse = (math.sin(now * rate) + 1) / 2
        if self.mode in ("listening", "speaking"):
            pulse = max(pulse * 0.4, self.lvl_s)
        if self.mode == "muted":
            pulse = 0.0
        col = self.color
        spark_col = mixc(col, "#ffffff", 0.35)
        g = QRadialGradient(c, S * 0.5)
        g.setColorAt(0.0, _col(col, 0.0))
        g.setColorAt(0.55, _col(col, 0.10 + 0.22 * pulse + 0.10 * self.hover))
        g.setColorAt(1.0, _col(col, 0.0))
        p.setPen(Qt.NoPen)
        p.setBrush(g)
        p.drawEllipse(c, S * 0.5, S * 0.5)
        p.setBrush(Qt.NoBrush)
        # floating dust / stars / embers
        if cfg["particles"] and self.parts:
            kind = cfg["particle_style"]
            pc = mixc(col, "#ffb84a", 0.55) if kind == "embers" else spark_col
            p.setPen(Qt.NoPen)
            for a, r0, sp, age, life, sz in self.parts:
                k = age / life
                al = math.sin(min(1.0, k) * math.pi)
                x, y = c.x() + math.cos(a) * r0 * S, c.y() + math.sin(a) * r0 * S
                if kind == "embers":
                    y -= age * S * 0.05
                p.setBrush(_col(pc, 0.8 * al))
                if kind == "stars":
                    p.drawPolygon(self.star_poly(x, y, S * 0.014 * sz * (0.6 + 0.4 * math.sin(age * 9)), 0.4))
                else:
                    p.drawEllipse(QPointF(x, y), S * 0.006 * sz, S * 0.006 * sz)
            p.setBrush(Qt.NoBrush)
        # tick ring
        if st in ("logo", "hud"):
            rr = S * 0.45
            for i in range(60):
                a = math.radians(i * 6 + self.angle * 0.4)
                ln = S * (0.035 if i % 5 == 0 else 0.016)
                p.setPen(QPen(_col(col, 0.75 if i % 5 == 0 else 0.35), 1.2))
                p.drawLine(QPointF(c.x() + math.cos(a) * rr, c.y() + math.sin(a) * rr),
                           QPointF(c.x() + math.cos(a) * (rr - ln), c.y() + math.sin(a) * (rr - ln)))
        # rings
        ringst = cfg["ring_style"]
        if st == "pulse":
            for i in range(3):
                age = ((now * 0.55 + i / 3.0) % 1.0)
                r = S * (0.27 + age * 0.19)
                p.setPen(QPen(_col(col, (1 - age) * 0.8), 1.6))
                p.drawEllipse(c, r, r)
        elif ringst != "none":
            for r_k, spd, cnt, w_ in ((0.40, 1.0, 3, 2.0), (0.355, -1.6, 2, 1.3)):
                r = S * r_k
                if st == "reactor":
                    w_ *= 1.6
                if ringst == "segments":
                    cnt = 18 if r_k > 0.38 else 14
                    span = 360.0 / cnt
                    p.setPen(QPen(_col(col, 0.85), w_, Qt.SolidLine, Qt.RoundCap))
                    for s in range(cnt):
                        a0 = (self.angle * spd + s * span) % 360
                        p.drawArc(QRectF(c.x() - r, c.y() - r, 2 * r, 2 * r), int(-a0 * 16), int(-span * 0.55 * 16))
                else:
                    span = 360.0 / cnt
                    p.setPen(QPen(_col(col, 0.9), w_, Qt.SolidLine, Qt.RoundCap))
                    for s in range(cnt):
                        a0 = (self.angle * spd + s * span) % 360
                        p.drawArc(QRectF(c.x() - r, c.y() - r, 2 * r, 2 * r), int(-a0 * 16), int(-span * 0.55 * 16))
        # voice waves
        ws, gain = cfg["wave_style"], cfg["wave_gain"]
        if ws != "off":
            lv = min(1.0, self.lvl_s * gain)
            if ws in ("ring", "both"):
                r = S * (0.335 + 0.07 * lv)
                p.setPen(QPen(_col(spark_col, 0.18 + 0.6 * lv), 1.4 + 1.4 * lv))
                p.drawEllipse(c, r, r)
            if ws in ("bars", "both") and lv > 0.02:
                n = 48
                for i in range(n):
                    a = i * math.tau / n
                    h_ = S * (0.01 + 0.075 * lv * (0.45 + 0.55 * abs(math.sin(i * 1.7 + now * 6.0))))
                    r0 = S * 0.315
                    p.setPen(QPen(_col(spark_col, 0.35 + 0.5 * lv), 1.6, Qt.SolidLine, Qt.RoundCap))
                    p.drawLine(QPointF(c.x() + math.cos(a) * r0, c.y() + math.sin(a) * r0),
                               QPointF(c.x() + math.cos(a) * (r0 + h_), c.y() + math.sin(a) * (r0 + h_)))
        # core
        core = S * (0.27 + 0.02 * pulse + 0.035 * self.lvl_s + 0.012 * self.hover)
        p.setPen(QPen(_col(col, 0.95), 1.6))
        p.setBrush(QColor(2, 8, 14, 235))
        p.drawEllipse(c, core, core)
        if self.logo is not None and not self.logo.isNull() and st == "logo":
            path = QPainterPath()
            path.addEllipse(c, core - 2, core - 2)
            p.save()
            p.setClipPath(path)
            p.translate(c)
            p.rotate(self.spin)
            ls = max(0.3, cfg["logo_scale"])
            p.drawPixmap(QRectF(-core * ls, -core * ls, 2 * core * ls, 2 * core * ls), self.logo,
                         QRectF(self.logo.rect()))
            p.restore()
        else:
            g2 = QRadialGradient(c, core)
            g2.setColorAt(0.0, _col(QColor("#ffffff"), 0.85))
            g2.setColorAt(0.35, _col(col, 0.8))
            g2.setColorAt(1.0, _col(col, 0.0))
            p.setPen(Qt.NoPen)
            p.setBrush(g2)
            p.drawEllipse(c, core * (0.8 + 0.2 * pulse), core * (0.8 + 0.2 * pulse))
        # orbiting sparks with comet tails
        n = int(cfg["orbit_count"])
        if n > 0:
            if cfg["orbit_paths"]:
                p.setBrush(Qt.NoBrush)
                for rk in (0.43, 0.41, 0.39)[:min(3, n)]:
                    p.setPen(QPen(_col(col, 0.13), 1.0))
                    p.drawEllipse(c, S * rk, S * rk)
            shape, trail = cfg["spark_shape"], max(0, int(cfg["orbit_trail"]))
            sz = S * 0.017 * cfg["spark_size"]
            p.setPen(Qt.NoPen)
            for i in range(n):
                rk = (0.43, 0.41, 0.39)[i % 3]
                direction = 1.0 if i % 2 == 0 else -1.0
                base = self.orbit_t * 55.0 * direction + i * 360.0 / n
                for j in range(trail, -1, -1):
                    a = math.radians(base - direction * j * 3.4)
                    k = 1.0 - j / float(trail + 1)
                    x, y = c.x() + math.cos(a) * S * rk, c.y() + math.sin(a) * S * rk
                    p.setBrush(_col(spark_col, 0.85 * k * k if j else 1.0))
                    rr = sz * (0.35 + 0.65 * k)
                    if shape == "star":
                        p.drawPolygon(self.star_poly(x, y, rr * 1.9, a))
                    elif shape == "diamond":
                        p.drawPolygon(QPolygonF([QPointF(x, y - rr * 1.5), QPointF(x + rr * 1.1, y),
                                                 QPointF(x, y + rr * 1.5), QPointF(x - rr * 1.1, y)]))
                    else:
                        p.drawEllipse(QPointF(x, y), rr, rr)
        if self.mode == "thinking":
            for i in range(6):
                a = math.radians(self.angle * 2 + i * 60)
                p.setPen(Qt.NoPen)
                p.setBrush(_col(col, 0.9))
                p.drawEllipse(QPointF(c.x() + math.cos(a) * S * 0.31, c.y() + math.sin(a) * S * 0.31), 2.4, 2.4)
        for t0 in self.ripples:
            age = (now - t0) / 0.9
            r = S * (0.30 + age * 0.18)
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(_col(col, (1 - age) * 0.8), 1.5))
            p.drawEllipse(c, r, r)
        p.end()

    # ---- mouse
    def enterEvent(self, ev):
        self.want_hover = 1.0
        self.ripples.append(time.perf_counter())

    def leaveEvent(self, ev):
        self.want_hover = 0.0

    def mousePressEvent(self, ev):
        if ev.button() == Qt.LeftButton:
            self.drag = ev.globalPosition().toPoint() - self.pos()
            self.moved = False

    def mouseMoveEvent(self, ev):
        if self.drag is not None and ev.buttons() & Qt.LeftButton:
            self.moved = True
            self.move(ev.globalPosition().toPoint() - self.drag)

    def mouseReleaseEvent(self, ev):
        if ev.button() == Qt.LeftButton and self.drag is not None:
            self.drag = None
            if self.moved:
                k = self.ratio()
                self.send({"t": "orb", "cmd": ["pos", int(self.x() * k), int(self.y() * k)]})

    def mouseDoubleClickEvent(self, ev):
        self.ripples.append(time.perf_counter())
        self.send({"t": "act", "a": "wake"})

    def wheelEvent(self, ev):
        self.send({"t": "orb", "cmd": ["size", 10 if ev.angleDelta().y() > 0 else -10]})

    def contextMenuEvent(self, ev):
        m = QMenu(self)
        m.setStyleSheet("QMenu{background:#050b12;color:#dff6ff;border:1px solid #1d4a5e;padding:4px}"
                        "QMenu::item{padding:6px 22px}QMenu::item:selected{background:#12394d}")
        acts = [("Wake / listen", lambda: self.send({"t": "act", "a": "wake"})),
                ("Stop speaking", lambda: self.send({"t": "act", "a": "stop"})),
                ("Mute / unmute", lambda: self.send({"t": "act", "a": "mute"})),
                ("Take a screenshot", lambda: self.send({"t": "act", "a": "screenshot"})),
                ("Open Command Deck", self.open_deck),
                ("Hide orb", lambda: self.send({"t": "orb", "cmd": ["visible", False]}))]
        for label, fn in acts:
            m.addAction(label).triggered.connect(fn)
        m.exec(ev.globalPos())


class MainWindow(QMainWindow):
    PAGES = ("DASHBOARD", "CONSOLE", "VOICE && ORB", "EMBLEMS", "SETTINGS", "ORB && EFFECTS")

    def __init__(self, style, demo=False, port=None, parent_pid=0):
        super().__init__()
        self.style, self.demo = style, demo
        self.parent_pid = int(parent_pid or 0)
        self.quitting = False
        self.last_rx = time.time()
        self.hb_seen = False
        self.pending_fade = None
        self.setWindowTitle("Optimus")
        self.resize(1360, 800)
        self.model = Model()
        self.conn = None
        self.hello_data = {}
        self.lost = False
        self.dash = DashView(style, self.model)
        self.console = ConsolePage(self.send)
        self.voice = VoicePage(self.send)
        self.overlay = SubtitleOverlay(style)
        self.intro = IntroOverlay()
        self.intro.font_fn = self.dash.art.font
        self.orbw = OrbWindow(self.send, self.bring_up) if port else None
        self.emblems = EmblemPage(self.send)
        self.settings = SettingsPage(self.send, style, self.restyle)
        self.effects = EffectsPage(self.send, style, self.restyle)
        self.sent_theme = None
        sl = self.settings.layout()
        sl.insertWidget(sl.count() - 1, SubtitleCard(style, self.overlay))
        self.drawer = StyleDrawer(style, self.restyle)
        self.drawer.hide()
        self.stack = QStackedWidget()
        settings_scroll = QScrollArea()
        settings_scroll.setWidgetResizable(True)
        settings_scroll.setFrameShape(QFrame.NoFrame)
        settings_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        settings_scroll.setWidget(self.settings)
        effects_scroll = QScrollArea()
        effects_scroll.setWidgetResizable(True)
        effects_scroll.setFrameShape(QFrame.NoFrame)
        effects_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        effects_scroll.setWidget(self.effects)
        for w in (self.dash, self.console, self.voice, self.emblems, settings_scroll, effects_scroll):
            self.stack.addWidget(w)
        self.fade = FadeOverlay(self.stack)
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
                        ("Ctrl+5", lambda: self.goto(4)), ("Ctrl+6", lambda: self.goto(5)),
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
            import glob
            logos = sorted(glob.glob(os.path.join(APP_DIR, "logos", "*.png")))
            self.emblems.set_logos([(os.path.splitext(os.path.basename(f))[0].title(),
                                     "logos/" + os.path.basename(f)) for f in logos], "")
            self.demo_tick()
            self.status.setText("DEMO DATA")
        elif port:
            self.conn = Conn(port, self.on_msg, self.on_lost)
            self.status.setText("CONNECTING...")
            self.watch = QTimer(self)
            self.watch.setInterval(1000)
            self.watch.timeout.connect(self.watchdog)
            self.watch.start()

    # ------------------------------------------------------------ plumbing
    def send(self, obj):
        if self.conn:
            self.conn.send(obj)
        elif self.demo and obj.get("t") == "typed":
            self.console.add("typed", obj.get("text", ""), self.dash.art.pal)
            self.console.add("Optimus", "(demo mode - no assistant connected)", self.dash.art.pal)

    def demo_tick(self):
        self.model.set_snap(demo_snapshot(time.time()))

    def watchdog(self):
        """Close with the assistant: if it is gone, nothing of Optimus may stay on screen."""
        if self.quitting:
            return
        if self.parent_pid and not pid_alive(self.parent_pid):
            self.quit_now()
        elif self.hb_seen and time.time() - self.last_rx > 25.0:
            self.quit_now()

    def quit_now(self):
        if self.quitting:
            return
        self.quitting = True
        for w in (self.orbw, self.intro, self.overlay, self):
            try:
                if w is not None:
                    w.hide()
            except Exception:
                pass
        try:
            QApplication.quit()
        except Exception:
            pass
        QTimer.singleShot(1500, lambda: os._exit(0))

    def on_msg(self, m):
        self.last_rx = time.time()
        t = m.get("t")
        if t == "ping":
            self.hb_seen = True
        elif t == "snap":
            self.model.set_snap(m)
            self.status.setText("LIVE")
        elif t == "hello":
            self.hello_data = m
            self.voice.hello(m)
            self.settings.hello(m)
            self.effects.hello(m)
            self.sent_theme = None
            self.sync_theme()
            self.emblems.set_logos(m.get("logos") or [], m.get("logo") or "")
            self.status.setText("LIVE")
            if self.orbw is not None:
                self.send({"t": "orbready"})
        elif t == "event":
            self.console.add(m.get("kind", ""), m.get("text", ""), self.dash.art.pal)
        elif t == "raise":
            self.bring_up()
        elif t == "o":
            if self.orbw is not None:
                self.orbw.apply(m)
        elif t == "ocfg":
            if self.orbw is not None:
                self.orbw.apply_cfg(m)
        elif t == "intro":
            a, b = m.get("a", "#8fefff"), m.get("b", "#cfeaff")
            if m.get("name") == "Diagnostics":         # always in the deck's own colours
                pal = self.dash.art.pal
                a, b = pal.c1.name(), mixc(pal.c1, "#ffffff", 0.6).name()
            self.intro.play(m.get("name", "Converge"), a, b, m.get("logo", ""), m.get("rows"))
        elif t == "intro_status":
            self.intro.update_rows(m.get("rows") or {})
        elif t == "quit":
            self.quit_now()
        elif t == "hide":
            self.hide()
            self.send({"t": "vis", "v": False})
        elif t == "sub":
            if m.get("hide") is not None:
                delay = int(m.get("hide"))
                self.overlay.hide_text(delay if delay < 500 else int(self.style["sub_hold"]))
            else:
                self.overlay.show_text(m.get("text", ""), float(m.get("seconds") or 0))
        elif t == "popup":
            self.goto(0)
            self.dash.open_detail(str(m.get("key", "cpu")))
            self.bring_up()
        elif t == "goto":
            self.goto(int(m.get("page", 0)))
            self.bring_up()

    def on_lost(self):
        if not self.demo:
            self.quit_now()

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
        pm = None
        if (i != self.stack.currentIndex() and self.isVisible() and self.stack.width() > 40
                and self.style["page_fade"]):
            try:
                pm = self.stack.grab()
            except Exception:
                pm = None
        self.stack.setCurrentIndex(i)
        if pm is not None:
            self.fade.start(pm)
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
        self.sync_theme()

    def sync_theme(self):
        """Tell Optimus our colours so the orb and the scan match the deck."""
        try:
            pal = self.dash.art.pal
            cur = [pal.c1.name(), pal.c2.name()]
            if cur != self.sent_theme and self.conn:
                self.sent_theme = cur
                self.send({"t": "set", "k": "deck_theme", "v": cur})
        except Exception:
            pass

    def closeEvent(self, e):
        if self.conn and not self.demo and not self.quitting:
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
    ap.add_argument("--parent", type=int, default=0)
    args = ap.parse_args()

    def hook(et, ev, tb):
        log_error("uncaught")
    sys.excepthook = hook
    app = QApplication(sys.argv)
    app.setApplicationName("Optimus")
    load_bundled_fonts()
    style = Style()
    win = MainWindow(style, demo=args.demo or not args.port, port=args.port or None,
                     parent_pid=args.parent)

    def tidy():
        for w in (win.orbw, win.intro, win.overlay, win):
            try:
                if w is not None:
                    w.hide()
            except Exception:
                pass
    app.aboutToQuit.connect(tidy)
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
