"""Design kit for the Boston 311 Power BI report: page backgrounds, theme JSON, layout spec, Overview preview.
All positions are in Power BI's 1280 x 720 page units; images are drawn at 1.5x (1920 x 1080) for crisp text.
usage: python src/05_make_powerbi_design_kit.py <outdir>
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
S = 1.5
W, H = 1280, 720
F = "/usr/share/fonts/opentype/inter/"
font = lambda w, size: ImageFont.truetype(F + f"Inter-{w}.otf", int(size * S))

C = {  # palette
    "bg0": "#0A1020", "bg1": "#0F172A", "panel": "#131C2F", "panel_hi": "#18233A", "line": "#24324D",
    "text": "#E2E8F0", "muted": "#8B9AB4", "dim": "#5B6A86",
    "teal": "#2DD4BF", "blue": "#60A5FA", "amber": "#FBBF24", "coral": "#F87171", "violet": "#A78BFA", "green": "#34D399",
}
PAGES = ["Overview", "Backlog & Aging", "Resolution", "Location", "About the Data"]

def hexrgb(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))

def base(page_idx):
    img = Image.new("RGB", (int(W * S), int(H * S)), C["bg0"])
    d = ImageDraw.Draw(img)
    # soft vertical gradient
    a, b = hexrgb(C["bg1"]), hexrgb(C["bg0"])
    for yy in range(img.height):
        t = yy / img.height
        d.line([(0, yy), (img.width, yy)], fill=tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3)))
    # glow accent top-left
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for r, alpha in [(520, 10), (380, 14), (240, 18)]:
        gd.ellipse([(-r * S * 0.6, -r * S * 0.9), (r * S, r * S * 0.5)], fill=hexrgb(C["teal"]) + (alpha,))
    img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
    d = ImageDraw.Draw(img)
    p = lambda x, y: (x * S, y * S)
    # header
    d.rounded_rectangle([p(24, 22), p(30, 64)], radius=3 * S, fill=C["teal"])
    d.text(p(40, 20), "BOSTON 311", font=font("SemiBold", 11), fill=C["teal"], spacing=0)
    d.text(p(40, 34), "Service Request Performance", font=font("Bold", 22), fill="#F8FAFC")
    d.text(p(40, 64), "Cases opened Jul 1 – Nov 30, 2026  ·  Status as of Dec 7, 2026, 1:07 p.m.  ·  City of Boston open data",
           font=font("Regular", 10), fill=C["muted"])
    # page tabs (place transparent page-navigation buttons over these)
    x = 1256
    tabs = []
    for i, name in reversed(list(enumerate(PAGES))):
        tw = d.textlength(name, font=font("Medium", 10.5)) / S + 26
        x -= tw
        tabs.append((i, name, x, tw))
        x -= 8
    for i, name, tx, tw in tabs:
        on = i == page_idx
        d.rounded_rectangle([p(tx, 26), p(tx + tw, 52)], radius=13 * S,
                            fill=C["teal"] if on else C["panel"], outline=None if on else C["line"], width=int(1 * S))
        d.text(p(tx + 13, 31.5), name, font=font("SemiBold" if on else "Medium", 10.5), fill="#04201C" if on else C["text"])
    # filter bar
    panel(d, 24, 86, 1232, 46, radius=12)
    d.text(p(40, 103), "FILTERS", font=font("SemiBold", 9), fill=C["dim"])
    return img, d, tabs

def panel(d, x, y, w, h, title=None, sub=None, radius=14, accent=None):
    p = lambda a, b: (a * S, b * S)
    d.rounded_rectangle([p(x, y), p(x + w, y + h)], radius=radius * S, fill=C["panel"], outline=C["line"], width=int(1 * S))
    if title:
        d.rounded_rectangle([p(x + 16, y + 17), p(x + 19, y + 31)], radius=1.5 * S, fill=accent or C["teal"])
        d.text(p(x + 27, y + 14), title, font=font("SemiBold", 13), fill=C["text"])
        if sub:
            d.text(p(x + 27, y + 33), sub, font=font("Regular", 9.5), fill=C["muted"])

def card(d, x, y, w, h, label, accent, note=None):
    p = lambda a, b: (a * S, b * S)
    d.rounded_rectangle([p(x, y), p(x + w, y + h)], radius=12 * S, fill=C["panel"], outline=C["line"], width=int(1 * S))
    d.rounded_rectangle([p(x, y + 14), p(x + 4, y + h - 14)], radius=2 * S, fill=accent)
    d.ellipse([p(x + w - 22, y + 14), p(x + w - 14, y + 22)], fill=accent)
    d.text(p(x + 16, y + 12), label.upper(), font=font("SemiBold", 8.5), fill=C["muted"])
    if note:
        d.text(p(x + 16, y + h - 22), note, font=font("Regular", 8.5), fill=C["dim"])

layout = {}

def add(page, name, x, y, w, h, visual, fields):
    layout.setdefault(page, []).append({"area": name, "x": x, "y": y, "width": w, "height": h, "visual": visual, "fields": fields})

# shared filter slots
def filters(page):
    xs = 110
    for lab in ["Category", "Department", "Neighborhood", "Channel", "Month opened"]:
        add(page, f"Slicer: {lab}", xs, 92, 214, 34, "Slicer (Dropdown)", lab)
        xs += 228

# ---------- page 1: Overview
img, d, tabs = base(0)
cards = [("Cases opened", C["blue"], "Jul–Nov 2026", "Cases"), ("Closed on time", C["teal"], "Met the city's target", "% Closed On Time"),
         ("Median days to close", C["violet"], "Half closed faster", "Median Days to Close"), ("90th pct days", C["amber"], "Slowest 10% took longer", "P90 Days to Close"),
         ("Still open", C["muted"], "Not closed by Dec 7", "Open Cases"), ("Open past target", C["coral"], "Overdue backlog", "Open Past Target")]
for i, (lab, acc, note, meas) in enumerate(cards):
    x = 24 + i * 206
    card(d, x, 146, 194, 100, lab, acc, note)
    add("Overview", f"KPI card: {lab}", x + 12, 168, 170, 50, "Card (new) or Card, category label off", meas)
panel(d, 24, 262, 760, 434, "Cases and on-time rate by month opened", "Bars: cases opened  ·  Line: % closed on time. Recent months look better because slow cases are still open.")
add("Overview", "Monthly combo chart", 36, 312, 736, 372, "Line and clustered column chart", "X: dim_date[month]; columns: Cases; line: % Closed On Time")
panel(d, 800, 262, 456, 434, "On-time rate by category", "Share of closed cases that met their target")
add("Overview", "Category bars", 812, 312, 432, 372, "Clustered bar chart", "Y: category; X: % Closed On Time; sort descending")
filters("Overview")
img.save(OUT / "bg_1_overview.png"); ov = img.copy()

# ---------- page 2: Backlog & Aging
img, d, _ = base(1)
cards2 = [("Open cases", C["muted"], "Still open on Dec 7", "Open Cases"), ("Open past target", C["coral"], "Overdue backlog", "Open Past Target"),
          ("Share past target", C["amber"], "Of all open cases", "% Open Past Target"), ("Median days past target", C["violet"], "For overdue open cases", "Median Days Past Target")]
for i, (lab, acc, note, meas) in enumerate(cards2):
    x = 24 + i * 310
    card(d, x, 146, 302, 100, lab, acc, note)
    add("Backlog & Aging", f"KPI card: {lab}", x + 12, 168, 278, 50, "Card", meas)
panel(d, 24, 262, 600, 434, "Open cases by age", "Days since the case was opened, as of Dec 7, 2026", accent=C["amber"])
add("Backlog & Aging", "Aging columns", 36, 312, 576, 372, "Clustered column chart", "X: age_bucket; Y: Open Cases; 30+ days in coral")
panel(d, 640, 262, 616, 434, "Top 10 case types past target", "Open cases past their target date, with median days overdue", accent=C["coral"])
add("Backlog & Aging", "Backlog table", 652, 312, 592, 372, "Table (Top N = 10)", "case_type, Open Past Target, Median Days Past Target; data bars on Open Past Target")
filters("Backlog & Aging")
img.save(OUT / "bg_2_backlog.png")

# ---------- page 3: Resolution
img, d, _ = base(2)
panel(d, 24, 146, 616, 550, "On-time rate by category", "Share of closed cases that met their target")
add("Resolution", "Category bars", 36, 196, 592, 488, "Clustered bar chart", "Y: category; X: % Closed On Time; tooltip: Closed Cases, Median Days to Close")
panel(d, 656, 146, 600, 268, "Category scorecard", "Volume, speed and backlog by category", accent=C["blue"])
add("Resolution", "Category table", 668, 196, 576, 206, "Table", "category, Cases, % Closed On Time, Median Days to Close, Open Past Target; conditional color on % on time")
panel(d, 656, 428, 600, 268, "Department scorecard", "Compare rates, not totals: Public Works handles most cases", accent=C["violet"])
add("Resolution", "Department table", 668, 478, 576, 206, "Table", "department_short, Cases, % Closed On Time, Median Days to Close, Open Past Target")
filters("Resolution")
img.save(OUT / "bg_3_resolution.png")

# ---------- page 4: Location
img, d, _ = base(3)
panel(d, 24, 146, 760, 550, "Where the backlog is", "Open cases past target, by location (bubble size)", accent=C["coral"])
add("Location", "Map", 36, 196, 736, 488, "Azure Map or Map (dark style)", "Latitude, Longitude; size: Open Past Target; filter coords_valid = True")
panel(d, 800, 146, 456, 550, "On-time rate by neighborhood", "Neighborhoods with 200+ closed cases")
add("Location", "Neighborhood bars", 812, 196, 432, 488, "Clustered bar chart", "Y: neighborhood; X: % Closed On Time; filter Closed Cases >= 200")
filters("Location")
img.save(OUT / "bg_4_location.png")

# ---------- page 5: About the Data
img, d, _ = base(4)
panel(d, 24, 146, 600, 262, "Overdue rule vs the city's on_time flag", "All 104,493 cases with a target date (window filter off on this page)", accent=C["green"])
add("About the Data", "Validation matrix", 36, 196, 576, 200, "Matrix", "Rows: status; values: Cases, City Flag Match %")
panel(d, 24, 424, 600, 272, "The data at a glance", None, accent=C["blue"])
facts = [("104,583", "cases in the raw export"), ("81,270", "cases in the Jul–Nov window"), ("105", "case types in 9 categories"), ("99.98%", "match with the city flag (closed)")]
for i, (big, small) in enumerate(facts):
    fx, fy = 44 + (i % 2) * 290, 470 + (i // 2) * 104
    d.text((fx * S, fy * S), big, font=font("Bold", 26), fill="#F8FAFC")
    d.text((fx * S, (fy + 36) * S), small, font=font("Regular", 10), fill=C["muted"])
panel(d, 640, 146, 616, 550, "Definitions and choices", "What each number means and what was left out", accent=C["amber"])
add("About the Data", "Definitions text box", 656, 196, 584, 488, "Text box", "Paste the definitions from DATA_DICTIONARY_AND_DECISIONS.md")
img.save(OUT / "bg_5_about.png")

# navigation buttons (same on every page)
for page in layout:
    for i, name, tx, tw in tabs:
        layout[page].append({"area": f"Nav button: {name}", "x": round(tx), "y": 26, "width": round(tw), "height": 26,
                             "visual": "Button (Blank), action: Page navigation, fill off", "fields": f"Destination: {name}"})

json.dump(layout, open(OUT / "layout.json", "w"), indent=1)

# ---------- theme
theme = {
    "name": "Boston 311 Midnight",
    "dataColors": [C["teal"], C["blue"], C["amber"], C["coral"], C["violet"], C["green"], "#F472B6", "#94A3B8"],
    "background": C["bg1"], "foreground": C["text"], "tableAccent": C["teal"],
    "good": C["green"], "neutral": C["amber"], "bad": C["coral"],
    "maximum": C["teal"], "center": C["amber"], "minimum": C["coral"],
    "textClasses": {
        "callout": {"fontSize": 26, "fontFace": "Segoe UI Semibold", "color": "#F8FAFC"},
        "title": {"fontSize": 12, "fontFace": "Segoe UI Semibold", "color": C["text"]},
        "header": {"fontSize": 12, "fontFace": "Segoe UI Semibold", "color": C["text"]},
        "label": {"fontSize": 10, "fontFace": "Segoe UI", "color": C["muted"]},
    },
    "visualStyles": {
        "*": {"*": {
            "background": [{"show": False}],
            "border": [{"show": False}],
            "dropShadow": [{"show": False}],
            "title": [{"show": False}],
            "visualHeader": [{"foreground": {"solid": {"color": C["muted"]}}, "background": {"solid": {"color": C["panel"]}}, "transparency": 0}],
            "categoryAxis": [{"labelColor": {"solid": {"color": C["muted"]}}, "gridlineColor": {"solid": {"color": C["line"]}}, "showAxisTitle": False}],
            "valueAxis": [{"labelColor": {"solid": {"color": C["muted"]}}, "gridlineColor": {"solid": {"color": C["line"]}}, "gridlineStyle": "dotted", "showAxisTitle": False}],
            "legend": [{"labelColor": {"solid": {"color": C["text"]}}}],
            "labels": [{"color": {"solid": {"color": C["text"]}}}],
            "tooltip": [{"titleFontColor": {"solid": {"color": "#F8FAFC"}}, "valueFontColor": {"solid": {"color": C["text"]}}, "background": {"solid": {"color": C["panel_hi"]}}}],
        }},
        "page": {"*": {"outspace": [{"color": {"solid": {"color": C["bg0"]}}}], "background": [{"transparency": 0}]}},
        "tableEx": {"*": {
            "grid": [{"gridHorizontal": True, "gridHorizontalColor": {"solid": {"color": C["line"]}}, "gridVertical": False, "outlineColor": {"solid": {"color": C["line"]}}, "rowPadding": 5}],
            "columnHeaders": [{"fontColor": {"solid": {"color": C["muted"]}}, "backColor": {"solid": {"color": C["panel"]}}, "outline": "Bottom only"}],
            "values": [{"fontColorPrimary": {"solid": {"color": C["text"]}}, "backColorPrimary": {"solid": {"color": C["panel"]}},
                        "fontColorSecondary": {"solid": {"color": C["text"]}}, "backColorSecondary": {"solid": {"color": C["panel_hi"]}}}],
            "total": [{"fontColor": {"solid": {"color": "#F8FAFC"}}, "backColor": {"solid": {"color": C["panel_hi"]}}}],
        }},
        "pivotTable": {"*": {
            "columnHeaders": [{"fontColor": {"solid": {"color": C["muted"]}}, "backColor": {"solid": {"color": C["panel"]}}}],
            "rowHeaders": [{"fontColor": {"solid": {"color": C["text"]}}, "backColor": {"solid": {"color": C["panel"]}}}],
            "values": [{"fontColorPrimary": {"solid": {"color": C["text"]}}, "backColorPrimary": {"solid": {"color": C["panel"]}}}],
        }},
        "slicer": {"*": {
            "header": [{"show": False}],
            "items": [{"fontColor": {"solid": {"color": C["text"]}}, "background": {"solid": {"color": C["panel_hi"]}}, "outlineColor": {"solid": {"color": C["line"]}}}],
        }},
        "card": {"*": {"labels": [{"color": {"solid": {"color": "#F8FAFC"}}, "fontSize": 26}], "categoryLabels": [{"show": False}]}},
    },
}
json.dump(theme, open(OUT / "Boston311_Midnight_theme.json", "w"), indent=2)

# ---------- Overview preview with the real numbers (what the finished page should look like)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
for f in ["Inter-Regular.otf", "Inter-SemiBold.otf", "Inter-Bold.otf"]:
    fm.fontManager.addfont(F + f)
plt.rcParams["font.family"] = "Inter"
fig = plt.figure(figsize=(W * S / 100, H * S / 100), dpi=100)
fig.figimage(ov, 0, 0, zorder=-10)
vals = ["81,270", "85.7%", "0.29", "2.97", "10,290", "9,355"]
for i, v in enumerate(vals):
    x = 24 + i * 206
    fig.text((x + 16) / W, 1 - (196 / H), v, fontsize=26 * S * 0.75, color="#F87171" if i == 5 else "#F8FAFC", weight="bold", va="center")
def ax_at(x, y, w, h):
    a = fig.add_axes([x / W, 1 - (y + h) / H, w / W, h / H], zorder=5); a.set_facecolor("none")
    for s in a.spines.values(): s.set_visible(False)
    a.tick_params(colors=C["muted"], labelsize=9 * S * 0.75, length=0)
    return a
months = ["Jul", "Aug", "Sep", "Oct", "Nov"]; cases = [13285, 15392, 15566, 17509, 19518]; ot = [81.3, 85.4, 87.1, 86.2, 87.8]
a = ax_at(70, 320, 640, 340)
a.bar(months, cases, color=C["blue"], width=0.55, zorder=2); a.grid(axis="y", color=C["line"], linestyle=":", zorder=0)
a.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v/1000:g}K"))
a2 = a.twinx(); a2.set_zorder(6); a2.set_ylim(60, 100); a2.plot(months, ot, color=C["teal"], lw=3, marker="o", ms=7, zorder=3)
for s in a2.spines.values(): s.set_visible(False)
a2.tick_params(colors=C["muted"], labelsize=9 * S * 0.75, length=0)
a2.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
for m, v in zip(months, ot): a2.text(m, v + 1.6, f"{v}%", color="#F8FAFC", ha="center", fontsize=9.5 * S * 0.75, weight="semibold")
cats = ["General / Other", "Animals & Public Health", "Parking, Vehicles & Bikes", "Trash & Sanitation", "Street Lights & Signals",
        "Trees, Parks & Green Space", "Housing & Buildings", "Streets, Sidewalks & Public Space"]
pct = [99.9, 92.9, 92.1, 90.8, 76.8, 68.0, 65.9, 63.7]
b = ax_at(990, 322, 230, 350)
cols = [C["teal"] if v >= 85 else C["amber"] if v >= 70 else C["coral"] for v in pct]
b.barh(cats[::-1], pct[::-1], color=cols[::-1], height=0.62); b.set_xlim(0, 112); b.set_xticks([])
b.tick_params(axis="y", labelsize=8.5 * S * 0.75, colors=C["text"])
for i, v in enumerate(pct[::-1]): b.text(v + 2, i, f"{v}%", va="center", color="#F8FAFC", fontsize=9 * S * 0.75, weight="semibold")
# slicer placeholders
for i, lab in enumerate(["All categories", "All departments", "All neighborhoods", "All channels", "All months"]):
    x = 110 + i * 228
    fig.patches.append(matplotlib.patches.FancyBboxPatch((x / W, 1 - 126 / H), 214 / W, 34 / H, boxstyle="round,pad=0,rounding_size=0.006",
                                                         transform=fig.transFigure, fc=C["panel_hi"], ec=C["line"], lw=1.2))
    fig.text((x + 12) / W, 1 - 109 / H, lab, color=C["text"], fontsize=9.5 * S * 0.75, va="center")
fig.savefig(OUT / "preview_overview.png", dpi=100)
print("done", sorted(p.name for p in OUT.iterdir()))
