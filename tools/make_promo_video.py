"""
Promotional video for AntsMappedAPI (30 fps, about 28.5 s, no audio), in two formats:
  wide   1920x1080  (website, README)
  square 1080x1080  (social media)

Every map in the video is drawn from the project's own database and region geometry,
so the colours and ranges are the same as the API's output.

Usage:
  python tools/make_promo_video.py                          # both formats -> Work/promo/
  python tools/make_promo_video.py --format square
  python tools/make_promo_video.py --preview 0.5,4,9 --format square   # single frames -> Work/promo/preview/
  python tools/make_promo_video.py --gif                    # also a README GIF from the wide video
Requires: matplotlib, numpy, imageio-ffmpeg (pip install imageio-ffmpeg)
"""

import argparse
import io
import json
import math
import re
import subprocess
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.collections import PolyCollection
from matplotlib.colors import to_rgb
from matplotlib.figure import Figure
from matplotlib.font_manager import FontProperties
from matplotlib.image import imread
from matplotlib.patches import Circle, FancyBboxPatch, PathPatch, Polygon, Rectangle
from matplotlib.path import Path as MplPath
from matplotlib.transforms import Affine2D

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from services.antmaps import renderer as R  # noqa: E402
from services.antmaps.database import get_genus_distribution, get_species_distribution  # noqa: E402

FPS = 30
OUT_DIR = ROOT / "Work" / "promo"

BG = "#121316"
CARD = "#21242d"
CARD_EDGE = "#2e323d"
TEXT = "#f2f3f5"
TEXT_DIM = "#9aa0ab"
ACCENT = "#5865f2"
LOGO_RED = "#CD0C3F"
REPO = "github.com/SidloCZ/AntsMappedAPI"

FONT_DIR = Path("C:/Windows/Fonts")


def _font(name: str) -> FontProperties:
    path = FONT_DIR / name
    return FontProperties(fname=str(path)) if path.exists() else FontProperties(family="DejaVu Sans")


F_REG = _font("segoeui.ttf")
F_SEMI = _font("seguisb.ttf")
F_BOLD = _font("segoeuib.ttf")
F_BOLD_IT = _font("segoeuiz.ttf")
F_MONO = _font("consola.ttf")

# ---------------------------------------------------------------- layouts
LAYOUTS = {
    "wide": dict(
        W=1920, H=1080, k=1.0,
        card=(200, 125, 1520, 760), url=(330, 925, 1260, 78), url_font=22,
        caption_y=62, caption_font=25,
        intro_logo=(640, 230), intro_title=(455, 64), intro_sub=(375, 26),
        term=(330, 300, 1260, 400), term_font=21, term_title=(880, 40), term_sub=(822, 23), term_link=(225, 26),
        end_logo=(735, 210), end_title=(560, 60), end_url=(470, 30), end_repo=(420, 22), end_self=(370, 20),
        cite_y=175, cite_font=16,
        cite_lines=["Data: Kass et al. 2022, Science Advances  ·  Wong et al. 2023, Current Biology  ·  GABI, Guénard et al. 2017",
                    "Equal Earth projection: Šavrič, Patterson & Jenny 2018"],
    ),
    "square": dict(
        W=1080, H=1080, k=0.72,
        card=(40, 255, 1000, 500), url=(60, 800, 960, 72), url_font=18.5,
        caption_y=180, caption_font=23,
        intro_logo=(640, 210), intro_title=(470, 54), intro_sub=(400, 21),
        term=(40, 330, 1000, 380), term_font=17, term_title=(880, 38), term_sub=(822, 21), term_link=(255, 24),
        end_logo=(760, 200), end_title=(590, 54), end_url=(505, 27), end_repo=(455, 20), end_self=(405, 19),
        cite_y=215, cite_font=15,
        cite_lines=["Data: Kass et al. 2022, Science Advances", "Wong et al. 2023, Current Biology  ·  GABI, Guénard et al. 2017",
                    "Equal Earth projection: Šavrič, Patterson & Jenny 2018"],
    ),
}
FMT = "wide"
L = LAYOUTS[FMT]
W, H = L["W"], L["H"]


def set_format(fmt: str):
    global FMT, L, W, H
    FMT, L = fmt, LAYOUTS[fmt]
    W, H = L["W"], L["H"]


# ---------------------------------------------------------------- easing and timing
def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def ramp(t: float, t0: float, t1: float) -> float:
    return clamp01((t - t0) / (t1 - t0))


def ease(x: float) -> float:
    """Ease in-out cubic."""
    x = clamp01(x)
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def ease_out(x: float) -> float:
    x = clamp01(x)
    return 1 - (1 - x) ** 3


def window(t: float, t0: float, t1: float, fade: float = 0.35) -> float:
    """1 inside [t0, t1], fading in and out over `fade` seconds."""
    return min(ramp(t, t0, t0 + fade), 1 - ramp(t, t1 - fade, t1))


def mix(a, b, u: float):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return a + (b - a) * u


def rgb(c) -> np.ndarray:
    return np.array(to_rgb(c))


# The scenes below are timed on a "script clock" whose intro lasts 3 s. The video plays the
# intro three times faster (1 s), so script time = 3 * video time for the first second.
INTRO_VIDEO, INTRO_SCRIPT = 1.0, 3.0
SCRIPT_END = 30.5
DURATION = SCRIPT_END - (INTRO_SCRIPT - INTRO_VIDEO)


def script_time(t_video: float) -> float:
    if t_video < INTRO_VIDEO:
        return t_video * INTRO_SCRIPT / INTRO_VIDEO
    return t_video + (INTRO_SCRIPT - INTRO_VIDEO)


# ---------------------------------------------------------------- geometry
def proj_equal_earth(lon, lat):
    lam, phi = np.radians(lon), np.radians(lat)
    theta = np.arcsin(np.clip(np.sqrt(3) / 2 * np.sin(phi), -1, 1))
    t2 = theta * theta
    t6 = t2 * t2 * t2
    denom = 3 * (R.A1 + 3 * R.A2 * t2 + 7 * R.A3 * t6 + 9 * R.A4 * t6 * t2)
    x = 2 * np.sqrt(3) * lam * np.cos(theta) / denom
    y = theta * (R.A1 + R.A2 * t2 + R.A3 * t6 + R.A4 * t6 * t2)
    return np.column_stack([x, y])


def proj_plate_carree(lon, lat):
    return np.column_stack([np.radians(lon), np.radians(lat)])


def proj_mercator(lon, lat):
    lat = np.clip(lat, -84, 84)
    return np.column_stack([np.radians(lon), np.log(np.tan(np.pi / 4 + np.radians(lat) / 2))])


PROJ = {"equal_earth": proj_equal_earth, "plate_carree": proj_plate_carree, "mercator": proj_mercator}
MERC_Y = math.log(math.tan(math.pi / 4 + math.radians(84) / 2))
WORLD = {
    "equal_earth": (-2.78, 2.78, -1.38, 1.38),
    "plate_carree": (-math.pi - 0.05, math.pi + 0.05, -math.pi / 2 - 0.05, math.pi / 2 + 0.05),
    "mercator": (-math.pi - 0.05, math.pi + 0.05, -MERC_Y - 0.05, MERC_Y + 0.05),
}


def outline_lonlat():
    """Map frame traced with the same points for every projection, so it can morph."""
    lat = np.linspace(-90, 90, 91)
    lon = np.linspace(180, -180, 91)
    pts = [(180, a) for a in lat] + [(o, 90) for o in lon] + [(-180, a) for a in lat[::-1]] + [(o, -90) for o in lon[::-1]]
    arr = np.array(pts, float)
    return arr[:, 0], arr[:, 1]


def parse_logo_path() -> MplPath:
    """Parse docs/logo.svg (potrace output: M m l c z) into a matplotlib Path, y up, 2048 units."""
    svg = (ROOT / "docs" / "logo.svg").read_text(encoding="utf-8")
    d = re.search(r' d="([^"]+)"', svg).group(1)
    tokens = re.findall(r"[MmLlCcZz]|-?\d*\.?\d+", d)
    verts, codes = [], []
    cur = np.zeros(2)
    start = np.zeros(2)
    cmd = None
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok.isalpha():
            cmd = tok
            i += 1
            if cmd in "Zz":
                verts.append(start.copy())
                codes.append(MplPath.CLOSEPOLY)
                cur = start.copy()
            continue
        nums = lambda n: np.array([float(v) for v in tokens[i:i + n]])  # noqa: E731
        if cmd in "Mm":
            p = nums(2)
            cur = p if cmd == "M" else cur + p
            start = cur.copy()
            verts.append(cur.copy())
            codes.append(MplPath.MOVETO)
            i += 2
            cmd = "L" if cmd == "M" else "l"
        elif cmd in "Ll":
            p = nums(2)
            cur = p if cmd == "L" else cur + p
            verts.append(cur.copy())
            codes.append(MplPath.LINETO)
            i += 2
        elif cmd in "Cc":
            p = nums(6).reshape(3, 2)
            pts = p if cmd == "C" else p + cur
            verts.extend(pts)
            codes.extend([MplPath.CURVE4] * 3)
            cur = pts[2].copy()
            i += 6
        else:
            raise ValueError(f"Unsupported SVG command {cmd}")
    # transform="translate(0,2048) scale(0.1,-0.1)": scaling by 0.1 gives svg units with y pointing up
    return MplPath(np.array(verts) * 0.1, codes)


# ---------------------------------------------------------------- shared data (loaded once per process)
DATA = {}


def load_data():
    if DATA:
        return
    raw = json.loads((ROOT / "data" / "bentities_geometry.json").read_text(encoding="utf-8"))
    names, lonlat = [], []
    for name, polys in raw.items():
        for poly in polys:
            if len(poly) >= 3:
                names.append(name)
                lonlat.append(np.array(poly, float))
    DATA["names"] = names
    DATA["proj"] = {key: [fn(a[:, 0], a[:, 1]) for a in lonlat] for key, fn in PROJ.items()}
    DATA["sweep"] = np.array([(a[:, 0].mean() + 180) / 360 for a in lonlat])
    olon, olat = outline_lonlat()
    DATA["outline"] = {k: fn(olon, olat) for k, fn in PROJ.items()}

    lasius = get_species_distribution("Lasius niger")
    myrmecia = get_genus_distribution("Myrmecia")
    DATA["lasius"], DATA["myrmecia"] = lasius, myrmecia

    ee_polys = [(n, [tuple(p) for p in c]) for n, c in zip(names, DATA["proj"]["equal_earth"])]
    DATA["crop"] = R._crop_limits(ee_polys, myrmecia, WORLD["equal_earth"])
    DATA["logo"] = parse_logo_path()

    png = R.render_ant_map("Lasius niger", lasius, theme="dark", dpi=80).getvalue()
    DATA["embed_img"] = imread(io.BytesIO(png))
    DATA["lasius_native"] = sum(1 for s in lasius.values() if s.lower() == "native")
    DATA["colors"] = {(k, th): status_colors(DATA[k], th) for k in ("lasius", "myrmecia") for th in ("dark", "light")}


def status_colors(dist: dict, theme: str) -> np.ndarray:
    pal = R.THEMES[theme]["status"]
    unrec = R.THEMES[theme]["unrecorded"]
    return np.array([rgb(pal.get(dist[n].lower().strip(), unrec)) if dist.get(n) else rgb(unrec) for n in DATA["names"]])


def theme_color(key: str, u: float) -> np.ndarray:
    """Theme colour mixed between dark (u=0) and light (u=1)."""
    return mix(rgb(R.THEMES["dark"][key]), rgb(R.THEMES["light"][key]), u)


# ---------------------------------------------------------------- timeline (script clock)
URL_STATES = [  # (start time, target text); typed at 0.035 s/char, deleted at 0.012 s/char
    (3.25, "/map/Lasius_niger.png"),
    (7.7, "/map/Lasius_niger.png?proj=plate_carree"),
    (9.4, "/map/Lasius_niger.png?proj=mercator"),
    (11.0, "/map/Lasius_niger.png"),
    (12.1, "/map/Lasius_niger.png?theme=light"),
    (13.35, "/map/Lasius_niger.png?theme=light&lang=cs"),
    (14.8, "/map/genus/Myrmecia.png?crop=true"),
    (18.0, "/map/genus/Myrmecia.png?crop=true&legend=upper_left"),
]

CAPTIONS = [
    (3.6, 7.5, "15,462 ant species and subspecies, mapped on demand"),
    (7.7, 11.95, "Three projections: Equal Earth, Plate Carrée, Mercator"),
    (12.1, 14.65, "Dark and light themes, English and Czech legends"),
    (14.9, 17.95, "Genus maps, cropped to where the ants occur"),
    (18.05, 19.9, "Move or hide the legend"),
]

TERMINAL_LINES = [  # same commands as the README's "Run with Docker" section
    ("$ ", f"git clone https://{REPO}"),
    ("$ ", "cd AntsMappedAPI"),
    ("$ ", "docker build -t antsmappedapi ."),
    ("$ ", "docker run -p 7860:7860 antsmappedapi"),
    ("", "# maps at http://localhost:7860/map/Lasius_niger.png"),
]
T_TERM0, T_TERM1 = 23.7, 27.3
T_END0 = 27.2


def url_at(t: float) -> str:
    text = ""
    for t0, target in URL_STATES:
        if t < t0:
            break
        common = 0
        while common < min(len(text), len(target)) and text[common] == target[common]:
            common += 1
        n_del, n_add = len(text) - common, len(target) - common
        d_del, d_add = n_del * 0.012, n_add * 0.035
        dt = t - t0
        if dt < d_del:
            return text[: len(text) - int(dt / 0.012)]
        dt -= d_del
        if dt < d_add:
            return target[: common + int(dt / 0.035)]
        text = target
    return text


def projection_state(t: float):
    """(projection A, projection B, morph 0..1) at time t."""
    morphs = [(8.4, 9.2, "equal_earth", "plate_carree"), (9.9, 10.7, "plate_carree", "mercator"), (11.2, 12.0, "mercator", "equal_earth")]
    state = ("equal_earth", "equal_earth", 0.0)
    for t0, t1, a, b in morphs:
        if t >= t0:
            state = (a, b, ease(ramp(t, t0, t1)))
    return state


# ---------------------------------------------------------------- drawing helpers
def rounded(ax, x, y, w, h, color, alpha=1.0, edge=None, radius=18, z=1, lw=1.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={radius}",
                                facecolor=color, edgecolor="none" if edge is None else edge,
                                linewidth=0 if edge is None else lw, alpha=alpha, zorder=z))


def draw_logo(ax, cx, cy, size, alpha):
    tr = Affine2D().translate(-1024, -1024).scale(size / 2048).translate(cx, cy)
    ax.add_patch(PathPatch(tr.transform_path(DATA["logo"]), facecolor=LOGO_RED, edgecolor="none", alpha=alpha, zorder=10))


def text(ax, x, y, s, size, color=TEXT, font=F_REG, alpha=1.0, ha="center", va="center", z=10):
    if alpha <= 0.002 or not s:
        return
    ax.text(x, y, s, fontproperties=font, fontsize=size, color=color, alpha=clamp01(alpha), ha=ha, va=va, zorder=z)


def mono_width(chars: int, size: float) -> float:
    """Pixel width of monospace text (Consolas advance is about 0.55 em; 100 dpi)."""
    return chars * size * 0.55 * 100 / 72


# ---------------------------------------------------------------- scenes
def draw_intro(ui, t):
    a_out = 1 - ramp(t, 2.6, 3.05)
    if a_out <= 0:
        return
    s = ease_out(ramp(t, 0.15, 0.9))
    ly, lsize = L["intro_logo"]
    draw_logo(ui, W / 2, ly + (1 - s) * 30, lsize * (0.7 + 0.3 * s), s * a_out)
    u = ease_out(ramp(t, 0.55, 1.2))
    ty, tsize = L["intro_title"]
    text(ui, W / 2, ty - (1 - u) * 20, "AntsMapped API", tsize, font=F_BOLD, alpha=u * a_out)
    u2 = ease_out(ramp(t, 1.0, 1.6))
    sy, ssize = L["intro_sub"]
    text(ui, W / 2, sy - (1 - u2) * 16, "Ant distribution maps for bots, research and the web", ssize, color=TEXT_DIM, alpha=u2 * a_out)


def draw_map_scene(fig, bg, ui, t):
    a_card = ramp(t, 2.9, 3.5) * (1 - ramp(t, 19.8, 20.25))
    if a_card <= 0:
        return
    k = L["k"]
    cx0, cy0, cw, ch = L["card"]

    # theme: dark -> light (12.55-13.25), back to dark (14.8-15.3)
    u_theme = ease(ramp(t, 12.55, 13.25)) * (1 - ease(ramp(t, 14.8, 15.3)))
    u_lang = ease(ramp(t, 13.7, 14.1)) * (1 - ease(ramp(t, 14.8, 15.3)))
    u_species = ease(ramp(t, 16.3, 16.8))  # Lasius niger -> Myrmecia
    u_zoom = ease(ramp(t, 16.6, 17.8))
    u_legend = ease(ramp(t, 18.7, 19.3))

    rounded(bg, cx0 - 10, cy0 - 10, cw + 20, ch + 20, theme_color("canvas_bg", u_theme), alpha=a_card, edge=CARD_EDGE, radius=20, z=1)

    ax = fig.add_axes([cx0 / W, cy0 / H, cw / W, ch / H], zorder=2)
    ax.set_facecolor("none")
    ax.axis("off")

    pa, pb, m = projection_state(t)
    polys_a, polys_b = DATA["proj"][pa], DATA["proj"][pb]
    verts = polys_a if m <= 0 else polys_b if m >= 1 else [a + (b - a) * m for a, b in zip(polys_a, polys_b)]
    outline = DATA["outline"][pa] + (DATA["outline"][pb] - DATA["outline"][pa]) * m

    lims = mix(mix(WORLD[pa], WORLD[pb], m), DATA["crop"], u_zoom)
    ax.set_xlim(lims[0], lims[1])
    ax.set_ylim(lims[2], lims[3])
    ax.set_aspect("equal", adjustable="datalim")

    # region colours: fill sweep (west -> east) for Lasius niger, then cross-fade to Myrmecia
    unrec = theme_color("unrecorded", u_theme)
    c_las = mix(DATA["colors"]["lasius", "dark"], DATA["colors"]["lasius", "light"], u_theme)
    c_myr = mix(DATA["colors"]["myrmecia", "dark"], DATA["colors"]["myrmecia", "light"], u_theme)
    reveal = np.clip((t - (4.0 + DATA["sweep"] * 1.4)) / 0.3, 0, 1)[:, None]
    colors = unrec + (c_las - unrec) * reveal
    colors = colors + (c_myr - colors) * u_species

    ax.add_patch(Polygon(outline, closed=True, facecolor=theme_color("ocean", u_theme), edgecolor=theme_color("outline", u_theme),
                         linewidth=1.0, alpha=a_card, zorder=1))
    ax.add_collection(PolyCollection(verts, facecolors=np.column_stack([colors, np.full(len(colors), a_card)]),
                                     edgecolors=np.append(theme_color("border", u_theme), a_card), linewidths=0.45 * max(k, 0.8), zorder=2))

    txt = theme_color("text", u_theme)
    # projection label (top right): the old one fades out before the new one fades in
    for proj_key, w in ((pa, clamp01(1 - 2 * m)), (pb, clamp01(2 * m - 1))):
        if w > 0.01:
            for lang, wl in (("en", 1 - u_lang), ("cs", u_lang)):
                text(ui, cx0 + cw - 24 * k, cy0 + ch - 26 * k, R.TRANSLATIONS[lang][proj_key], 15 * k, color=txt,
                     alpha=a_card * 0.7 * w * wl, ha="right", va="top", z=6)

    # taxon name (bottom left, italic)
    for name, w in (("Lasius niger", 1 - u_species), ("Myrmecia spp.", u_species)):
        text(ui, cx0 + 26 * k, cy0 + 28 * k, name, 26 * k, color=txt, font=F_BOLD_IT, alpha=a_card * w, ha="left", va="bottom", z=6)

    # legend, drawn by hand so it can move and change language
    a_leg = a_card * ramp(t, 5.6, 6.1)
    if a_leg > 0:
        lw_, lh = 390 * k, 196 * k
        x_lr, y_lr = cx0 + cw - 22 * k - lw_, cy0 + 22 * k
        x_ul, y_ul = cx0 + 22 * k, cy0 + ch - 22 * k - lh
        lx, ly = mix((x_lr, y_lr), (x_ul, y_ul), u_legend)
        rounded(ui, lx, ly, lw_, lh, theme_color("legend_bg", u_theme), alpha=0.92 * a_leg,
                edge=theme_color("legend_border", u_theme), radius=8 * k, z=5, lw=1.2)
        pal_d, pal_l = R.THEMES["dark"]["status"], R.THEMES["light"]["status"]
        for i, (key, _) in enumerate(R.TRANSLATIONS["en"]["status_labels"]):
            ry = ly + lh - 28 * k - i * 35 * k
            col = mix(rgb(pal_d[key]), rgb(pal_l[key]), u_theme)
            ui.add_patch(Rectangle((lx + 18 * k, ry - 9 * k), 34 * k, 18 * k, facecolor=col, edgecolor="none", alpha=a_leg, zorder=6))
            for lang, wl in (("en", 1 - u_lang), ("cs", u_lang)):
                label = R.TRANSLATIONS[lang]["status_labels"][i][1]
                text(ui, lx + 66 * k, ry, label, 15.5 * k, color=theme_color("legend_text", u_theme), alpha=a_leg * wl, ha="left", z=6)


def draw_url_bar(ui, t):
    a = ramp(t, 2.9, 3.3) * (1 - ramp(t, 19.8, 20.25))
    if a <= 0:
        return
    x0, y0, w, h = L["url"]
    fs = L["url_font"]
    rounded(ui, x0, y0, w, h, CARD, alpha=a, edge=CARD_EDGE, radius=16, z=3)
    pill = h - 34
    rounded(ui, x0 + 16, y0 + 17, pill * 1.9, pill, ACCENT, alpha=a, radius=10, z=4)
    text(ui, x0 + 16 + pill * 0.95, y0 + h / 2, "GET", fs * 0.78, color="#ffffff", font=F_BOLD, alpha=a, z=5)
    url = url_at(t)
    tx = x0 + 32 + pill * 1.9
    text(ui, tx, y0 + h / 2, url, fs, color=TEXT, font=F_MONO, alpha=a, ha="left", z=5)
    if int(t * 2.2) % 2 == 0:
        ui.add_patch(Rectangle((tx + mono_width(len(url), fs) + 2, y0 + 20), 3, h - 40, facecolor=ACCENT, alpha=a, zorder=5))


def draw_caption(ui, t):
    for t0, t1, s in CAPTIONS:
        w = window(t, t0, t1, 0.3)
        if w > 0:
            text(ui, W / 2, L["caption_y"] - (1 - ease_out(ramp(t, t0, t0 + 0.4))) * 12, s, L["caption_font"], color=TEXT, font=F_SEMI, alpha=w)


def draw_embed(fig, bg, ui, x0, y0, w, h, a, k):
    """Chat-bot style card with a real map image and the data citation."""
    rounded(bg, x0, y0, w, h, "#2b2d31", alpha=a, radius=12, z=2)
    bg.add_patch(Rectangle((x0, y0 + 6), 8, h - 12, facecolor="#8bc34a", alpha=a, zorder=3))
    draw_logo(ui, x0 + 60 * k, y0 + h - 52 * k, 52 * k, a)
    text(ui, x0 + 96 * k, y0 + h - 52 * k, "AntsMapped", 19 * k, font=F_BOLD, alpha=a, ha="left")
    text(ui, x0 + 40 * k, y0 + h - 115 * k, "Lasius niger", 30 * k, font=F_BOLD_IT, alpha=a, ha="left")
    text(ui, x0 + 40 * k, y0 + h - 165 * k, f"Regions: {len(DATA['lasius'])}    Native in: {DATA['lasius_native']}", 19 * k,
         color="#dbdee1", alpha=a, ha="left")
    img = DATA["embed_img"]
    iw = w - 80 * k
    ih = iw * img.shape[0] / img.shape[1]
    iax = fig.add_axes([(x0 + 40 * k) / W, (y0 + 95 * k) / H, iw / W, ih / H], zorder=3)
    iax.imshow(img, alpha=a)
    iax.axis("off")
    text(ui, x0 + 40 * k, y0 + 52 * k, "Data: Kass et al. 2022, Wong et al. 2023, GABI (Guénard et al. 2017)", 15 * k,
         color="#a7abb3", alpha=a, ha="left")


def draw_features(fig, bg, ui, t):
    a = ramp(t, 20.1, 20.5) * (1 - ramp(t, 23.4, 23.8))
    if a <= 0:
        return
    s = ease_out(ramp(t, 20.1, 20.8))
    u = ease_out(ramp(t, 20.3, 20.9))
    f = ease_out(ramp(t, 21.6, 22.2))
    stats = [(15462, "species and subspecies"), (338, "genera"), (546, "biogeographic regions")]

    def count(i):
        kk = ease_out(ramp(t, 20.6 + i * 0.25, 21.5 + i * 0.25))
        return f"{int(round(stats[i][0] * kk)):,}", a * min(1, kk * 3)

    if FMT == "wide":
        draw_embed(fig, bg, ui, 150 - (1 - s) * 60, 190, 800, 700, a, 1.0)
        hx = 1040
        text(ui, hx, 820, "Built for Discord bots,", 40, font=F_BOLD, alpha=a * u, ha="left")
        text(ui, hx, 765, "researchers and websites", 40, font=F_BOLD, alpha=a * u, ha="left")
        for i, (_, label) in enumerate(stats):
            num, al = count(i)
            y = 640 - i * 105
            text(ui, hx, y, num, 46, color=ACCENT, font=F_BOLD, alpha=al, ha="left")
            text(ui, hx + 250, y - 4, label, 24, color=TEXT_DIM, alpha=al, ha="left")
        text(ui, hx, 300, "PNG maps  ·  JSON API  ·  static JSON files", 24, font=F_SEMI, alpha=a * f, ha="left")
        text(ui, hx, 248, "Free and open source", 24, font=F_SEMI, alpha=a * f, ha="left")
    else:
        draw_embed(fig, bg, ui, 190, 395 + (1 - s) * 40, 700, 610, a, 0.85)
        text(ui, W / 2, 335, "Built for Discord bots, researchers and websites", 25, font=F_BOLD, alpha=a * u)
        for i, (_, label) in enumerate(stats):
            num, al = count(i)
            x = 200 + i * 340
            text(ui, x, 245, num, 36, color=ACCENT, font=F_BOLD, alpha=al)
            text(ui, x, 192, label, 17, color=TEXT_DIM, alpha=al)
        text(ui, W / 2, 100, "PNG maps  ·  JSON API  ·  static JSON files  ·  free and open source", 18, font=F_SEMI, alpha=a * f)


def draw_terminal(bg, ui, t):
    a = ramp(t, T_TERM0, T_TERM0 + 0.4) * (1 - ramp(t, T_TERM1 - 0.4, T_TERM1))
    if a <= 0:
        return
    ty, tsize = L["term_title"]
    sy, ssize = L["term_sub"]
    u = ease_out(ramp(t, T_TERM0, T_TERM0 + 0.6))
    text(ui, W / 2, ty - (1 - u) * 16, "Run it yourself", tsize, font=F_BOLD, alpha=a * u)
    text(ui, W / 2, sy - (1 - u) * 12, "All the source code is on GitHub, under the MIT licence", ssize, color=TEXT_DIM, alpha=a * u)

    x0, y0, w, h = L["term"]
    fs = L["term_font"]
    rounded(bg, x0, y0, w, h, "#0d0e11", alpha=a, edge=CARD_EDGE, radius=14, z=2)
    bar = 44
    rounded(bg, x0, y0 + h - bar, w, bar, CARD, alpha=a, radius=14, z=3)
    bg.add_patch(Rectangle((x0, y0 + h - bar), w, bar / 2, facecolor=CARD, alpha=a, zorder=3))
    for i in range(3):
        bg.add_patch(Circle((x0 + 26 + i * 22, y0 + h - bar / 2), 6, facecolor="#4a4e57", alpha=a, zorder=4))
    text(ui, x0 + w / 2, y0 + h - bar / 2, "terminal", 13, color=TEXT_DIM, font=F_MONO, alpha=a)

    line_h = fs * 2.3
    start = T_TERM0 + 0.35
    for i, (prompt, cmd) in enumerate(TERMINAL_LINES):
        t0 = start + i * 0.48
        if t < t0:
            break
        n = int(len(cmd) * ramp(t, t0, t0 + 0.38))
        y = y0 + h - bar - 40 - i * line_h
        lx = x0 + 34
        if prompt:
            text(ui, lx, y, prompt, fs, color="#8bc34a", font=F_MONO, alpha=a, ha="left")
        color = TEXT_DIM if cmd.startswith("#") else TEXT
        text(ui, lx + mono_width(len(prompt), fs), y, cmd[:n], fs, color=color, font=F_MONO, alpha=a, ha="left")

    ly, lsize = L["term_link"]
    v = ease_out(ramp(t, start + 2.0, start + 2.5))
    text(ui, W / 2, ly, REPO, lsize, color=ACCENT, font=F_SEMI, alpha=a * v)


def draw_end(ui, t):
    a = ramp(t, T_END0, T_END0 + 0.5)
    if a <= 0:
        return
    s = ease_out(ramp(t, T_END0, T_END0 + 0.7))
    ly, lsize = L["end_logo"]
    draw_logo(ui, W / 2, ly, lsize * (0.85 + 0.15 * s), a)
    y, fs = L["end_title"]
    text(ui, W / 2, y, "AntsMapped API", fs, font=F_BOLD, alpha=a)
    u = ease_out(ramp(t, T_END0 + 0.4, T_END0 + 0.9))
    y, fs = L["end_url"]
    text(ui, W / 2, y, "sidlocz.github.io/AntsMappedAPI", fs, color=ACCENT, font=F_SEMI, alpha=a * u)
    y, fs = L["end_repo"]
    text(ui, W / 2, y, REPO, fs, color=TEXT_DIM, font=F_MONO, alpha=a * u)
    y, fs = L["end_self"]
    text(ui, W / 2, y, "Open source: host your own copy", fs, color=TEXT_DIM, alpha=a * u)
    c = ease_out(ramp(t, T_END0 + 0.8, T_END0 + 1.3))
    for i, line in enumerate(L["cite_lines"]):
        text(ui, W / 2, L["cite_y"] - i * L["cite_font"] * 2.1, line, L["cite_font"], color=TEXT_DIM, alpha=a * c)


def render_frame(t_video: float) -> bytes:
    load_data()
    t = script_time(t_video)
    fig = Figure(figsize=(W / 100, H / 100), dpi=100, facecolor=BG)
    canvas = FigureCanvasAgg(fig)
    layers = []
    for z in (0, 10):  # bg: card backgrounds under the map axes; ui: everything on top
        lay = fig.add_axes([0, 0, 1, 1], zorder=z)
        lay.set_xlim(0, W)
        lay.set_ylim(0, H)
        lay.axis("off")
        lay.patch.set_alpha(0)
        layers.append(lay)
    bg, ui = layers

    draw_intro(ui, t)
    draw_map_scene(fig, bg, ui, t)
    draw_url_bar(ui, t)
    draw_caption(ui, t)
    draw_features(fig, bg, ui, t)
    draw_terminal(bg, ui, t)
    draw_end(ui, t)

    fade = min(ramp(t_video, 0.0, 0.1), 1 - ramp(t_video, DURATION - 0.45, DURATION))
    if fade < 1:
        ui.add_patch(Rectangle((0, 0), W, H, facecolor="#000000", alpha=1 - fade, zorder=50))

    canvas.draw()
    return bytes(np.asarray(canvas.buffer_rgba())[:, :, :3].tobytes())


def _frame_png(args):
    t, path = args
    import matplotlib.image as mpimg
    mpimg.imsave(path, np.frombuffer(render_frame(t), np.uint8).reshape(H, W, 3))
    return path


def render_video(fmt: str, workers: int) -> Path:
    import imageio_ffmpeg

    set_format(fmt)
    out = OUT_DIR / ("antsmappedapi_promo.mp4" if fmt == "wide" else "antsmappedapi_promo_square.mp4")
    out.parent.mkdir(parents=True, exist_ok=True)
    n = int(round(DURATION * FPS))
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "18",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with Pool(workers, initializer=set_format, initargs=(fmt,)) as pool:
        for i, frame in enumerate(pool.imap(render_frame, [i / FPS for i in range(n)], chunksize=4)):
            proc.stdin.write(frame)
            if i % 150 == 0:
                print(f"{fmt}: frame {i}/{n}", flush=True)
    proc.stdin.close()
    proc.wait()
    print("Done:", out, f"{out.stat().st_size / 1e6:.1f} MB", flush=True)
    return out


def make_gif(video: Path, width: int = 800, fps: int = 12) -> Path:
    """README GIF: two-pass palette for clean flat colours."""
    import imageio_ffmpeg

    gif = video.with_suffix(".gif")
    vf = (f"fps={fps},scale={width}:-1:flags=lanczos,split[a][b];"
          "[a]palettegen=max_colors=128:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle")
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(video), "-vf", vf, str(gif)], check=True)
    print("Done:", gif, f"{gif.stat().st_size / 1e6:.1f} MB")
    return gif


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--format", choices=["wide", "square", "both"], default="both")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--preview", help="comma-separated video times in seconds; writes PNG frames instead of a video")
    ap.add_argument("--gif", action="store_true", help="also make a GIF from the wide video")
    args = ap.parse_args()
    formats = ["wide", "square"] if args.format == "both" else [args.format]

    if args.preview:
        prev = OUT_DIR / "preview"
        prev.mkdir(parents=True, exist_ok=True)
        for fmt in formats:
            set_format(fmt)
            jobs = [(float(s), str(prev / f"{fmt}_{float(s):05.2f}s.png")) for s in args.preview.split(",")]
            with Pool(min(args.workers, len(jobs)), initializer=set_format, initargs=(fmt,)) as pool:
                for p in pool.imap(_frame_png, jobs):
                    print("wrote", p)
        return

    for fmt in formats:
        video = render_video(fmt, args.workers)
        if args.gif and fmt == "wide":
            make_gif(video)


if __name__ == "__main__":
    main()
