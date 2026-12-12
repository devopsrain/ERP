"""
Generate representative UI screens for the EBMS Technical Capabilities PDF.

The screens are rendered with Pillow in the layout and colour scheme of the real
Jinja2 templates (sidebar, top bar, KPI cards, tables, badges).  Everything is
laid out on a 1000 x 640 logical grid and rasterised at SCALE x (default 3 ->
3000 x 1920 px, ~450 dpi across the PDF content width), so the figures stay
sharp when printed.  Amharic text is rendered with the Ebrima font (Ethiopic).

    python generate_screenshots.py            # writes screenshots_temp/*.png
    python generate_screenshots.py --scale 2  # smaller files
"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = os.path.join(os.path.dirname(__file__), "screenshots_temp")
os.makedirs(OUT_DIR, exist_ok=True)

SCALE = 3
if "--scale" in sys.argv:
    SCALE = int(sys.argv[sys.argv.index("--scale") + 1])

# ── Colour palette (mirrors the Bootstrap theme + custom CSS) ─────────────────
BG       = (245, 247, 250)
NAV_BG   = (26,  58,  92)
NAV_DARK = (15,  40,  68)
NAV_ACT  = (13, 115, 119)
TOPBAR   = (255, 255, 255)
CARD     = (255, 255, 255)
TEAL     = (13, 115, 119)
TEAL_DK  = (10,  90,  94)
BORDER   = (208, 216, 228)
GREEN    = (56,  161, 105)
RED      = (229, 62,  62)
GOLD     = (240, 165,  0)
BLUE     = (49, 130, 206)
PURPLE   = (128, 90, 213)
TEXT     = (30,  45,  61)
SUBTEXT  = (74,  85, 104)
MUTED    = (140, 155, 175)
WHITE    = (255, 255, 255)
LIGHT    = (245, 247, 250)
TABLE_H  = (26,  58,  92)
TABLE_A  = (236, 240, 246)
GREEN_BG = (230, 248, 234)
RED_BG   = (255, 245, 245)
GOLD_BG  = (255, 249, 230)
BLUE_BG  = (235, 243, 252)

FONT_DIR = "C:/Windows/Fonts"
FONT_LATIN = {False: ["segoeui.ttf", "arial.ttf", "calibri.ttf"],
              True:  ["segoeuib.ttf", "arialbd.ttf", "calibrib.ttf"]}
FONT_ETHIOPIC = ["ebrima.ttf", "nyala.ttf", "NotoSansEthiopic-Regular.ttf"]


def _is_ethiopic(text):
    return any("\u1200" <= ch <= "\u139f" for ch in str(text))


class F:
    """Logical font spec; resolved to a TrueType font at render time."""
    __slots__ = ("size", "bold")

    def __init__(self, size, bold=False):
        self.size, self.bold = size, bold


def load_font(size, bold=False):
    return F(size, bold)


_font_cache = {}


def _resolve(spec, scale, ethiopic):
    key = (spec.size, spec.bold, scale, ethiopic)
    if key in _font_cache:
        return _font_cache[key]
    px = max(1, round(spec.size * scale))
    names = FONT_ETHIOPIC if ethiopic else FONT_LATIN[spec.bold]
    font = None
    for n in names:
        for p in (n, os.path.join(FONT_DIR, n)):
            try:
                font = ImageFont.truetype(p, px)
                break
            except Exception:
                continue
        if font:
            break
    if font is None:
        font = ImageFont.load_default()
    _font_cache[key] = font
    return font


class ScaledDraw:
    """ImageDraw proxy: logical coordinates in, SCALE x pixels out."""

    def __init__(self, img, s):
        self.d = ImageDraw.Draw(img)
        self.s = s

    def _p(self, pts):
        return [(x * self.s, y * self.s) for x, y in pts]

    def _w(self, w):
        return max(1, round(w * self.s))

    def rectangle(self, box, fill=None, outline=None, width=1):
        self.d.rectangle(self._p(box), fill=fill, outline=outline, width=self._w(width))

    def rounded_rectangle(self, box, radius=4, fill=None, outline=None, width=1):
        self.d.rounded_rectangle(self._p(box), radius=radius * self.s, fill=fill,
                                 outline=outline, width=self._w(width))

    def line(self, pts, fill, width=1):
        self.d.line(self._p(pts), fill=fill, width=self._w(width))

    def ellipse(self, box, fill=None, outline=None, width=1):
        self.d.ellipse(self._p(box), fill=fill, outline=outline, width=self._w(width))

    def polygon(self, pts, fill):
        self.d.polygon(self._p(pts), fill=fill)

    def text(self, xy, text, fill, font, anchor=None):
        f = _resolve(font, self.s, _is_ethiopic(text))
        self.d.text((xy[0] * self.s, xy[1] * self.s), str(text), fill=fill, font=f, anchor=anchor)

    def textlength(self, text, font):
        f = _resolve(font, self.s, _is_ethiopic(text))
        return self.d.textlength(str(text), font=f) / self.s

    def fit(self, text, font, max_w):
        """Trim text with an ellipsis so it fits max_w logical pixels."""
        text = str(text)
        if self.textlength(text, font) <= max_w:
            return text
        while text and self.textlength(text + "…", font) > max_w:
            text = text[:-1]
        return text + "…"


def new_canvas(W, H, bg=BG):
    img = Image.new("RGB", (W * SCALE, H * SCALE), bg)
    return img, ScaledDraw(img, SCALE)


def save(img, name):
    img.save(os.path.join(OUT_DIR, name), dpi=(150 * SCALE, 150 * SCALE), optimize=True)
    print(f"  {name}  ({img.width}x{img.height})")


# ── Layout constants (logical) ────────────────────────────────────────────────
W, H = 1000, 640
SW = 200                    # sidebar width
CX = SW + 14                # content left
CW = W - CX - 14            # content width (772)
TH = 46                     # top bar height
ET_DATE = "ጥቅምት 23, 2019 ዓ.ም"
GC_DATE = "02 Nov 2026"

NAV = [
    ("FINANCE",   ["Dashboard", "VAT Portal", "ERCA Tax", "Journal Entry", "Income/Expense",
                   "Bank Reconciliation", "Mobile Money", "Fixed Assets"]),
    ("PEOPLE",    ["Payroll", "HRM"]),
    ("OPERATIONS", ["Inventory", "Procurement", "Bid Tracker", "Contracts", "Letters"]),
    ("INDUSTRY",  ["Production", "Quality", "Commercial", "Security Ops"]),
    ("PLATFORM",  ["Approvals", "Reports", "Portal", "SIEM"]),
]
NAV_AM = [
    ("ፋይናንስ",   ["ዳሽቦርድ", "የተ.እ.ታ ፖርታል", "የግብር ቅጾች", "የመዝገብ ግቤት", "ገቢ / ወጪ",
                  "የባንክ ማስታረቅ", "ሞባይል ገንዘብ", "ቋሚ ንብረቶች"]),
    ("ሰዎች",     ["የደመወዝ ክፍያ", "የሰው ኃይል"]),
    ("ሥራዎች",    ["ዕቃ ክምችት", "ግዥ", "ጨረታ መከታተያ", "ውሎች", "ደብዳቤዎች"]),
    ("ኢንዱስትሪ",  ["ምርት", "ጥራት", "ሽያጭ", "የጥበቃ ሥራዎች"]),
    ("መድረክ",    ["ፈቃዶች", "ሪፖርቶች", "ፖርታል", "ደህንነት"]),
]


def draw_sidebar(d, active, nav=NAV, user="admin  |  Addis Cable Industries PLC", brand_sub="Business Suite"):
    d.rectangle([(0, 0), (SW, H)], fill=NAV_BG)
    d.rectangle([(0, 0), (SW, 56)], fill=NAV_DARK)
    d.text((14, 10), "EBMS", fill=GOLD, font=F(15, True))
    d.text((14, 31), brand_sub, fill=(160, 195, 220), font=F(8.5))
    y = 66
    for group, items in nav:
        d.text((14, y), group, fill=(120, 160, 190), font=F(6.5, True))
        y += 14
        for label in items:
            is_active = (label == active)
            if is_active:
                d.rectangle([(0, y - 3), (SW, y + 14)], fill=NAV_ACT)
                d.rectangle([(0, y - 3), (3, y + 14)], fill=GOLD)
            d.text((22, y), label, fill=WHITE if is_active else (185, 210, 230), font=F(8.5, is_active))
            y += 17
        y += 6
    d.rectangle([(0, H - 40), (SW, H)], fill=NAV_DARK)
    d.ellipse([(12, H - 30), (30, H - 12)], fill=TEAL)
    d.text((21, H - 21), "A", fill=WHITE, font=F(8, True), anchor="mm")
    d.text((38, H - 27), d.fit(user, F(7.5), SW - 46), fill=(170, 200, 220), font=F(7.5))


def draw_topbar(d, title, crumb=None, lang="EN", et_date=ET_DATE, gc_date=GC_DATE):
    d.rectangle([(SW, 0), (W, TH)], fill=TOPBAR)
    d.line([(SW, TH), (W, TH)], fill=BORDER, width=1)
    d.text((CX, 14), title, fill=TEXT, font=F(13, True))
    crumb = crumb or f"Home  /  {title}"
    # right cluster: dual date, language pill, bell
    pill_w = 54
    px = W - 14 - pill_w
    d.rounded_rectangle([(px, 13), (px + pill_w, 33)], radius=10, fill=LIGHT, outline=BORDER)
    if lang == "EN":
        d.rounded_rectangle([(px + 2, 15), (px + 26, 31)], radius=8, fill=TEAL)
        d.text((px + 14, 23), "EN", fill=WHITE, font=F(7, True), anchor="mm")
        d.text((px + 40, 23), "አማ", fill=SUBTEXT, font=F(7, True), anchor="mm")
    else:
        d.rounded_rectangle([(px + 28, 15), (px + 52, 31)], radius=8, fill=TEAL)
        d.text((px + 14, 23), "EN", fill=SUBTEXT, font=F(7, True), anchor="mm")
        d.text((px + 40, 23), "አማ", fill=WHITE, font=F(7, True), anchor="mm")
    dx = px - 12
    d.text((dx, 11), gc_date, fill=TEXT, font=F(8, True), anchor="ra")
    d.text((dx, 25), et_date, fill=TEAL, font=F(8), anchor="ra")
    d.text((dx - 150, 18), crumb, fill=SUBTEXT, font=F(8), anchor="ra")


def card(d, x, y, w, h, label, value, sub, color=TEAL):
    d.rectangle([(x, y), (x + w, y + h)], fill=CARD, outline=BORDER)
    d.rectangle([(x, y), (x + w, y + 4)], fill=color)
    d.text((x + 10, y + 11), d.fit(label, F(8), w - 20), fill=SUBTEXT, font=F(8))
    d.text((x + 10, y + 26), d.fit(value, F(16, True), w - 20), fill=TEXT, font=F(16, True))
    d.text((x + 10, y + 52), d.fit(sub, F(7.5), w - 20), fill=SUBTEXT, font=F(7.5))


def cards_row(d, y, stats, x=CX, total_w=CW, h=74, gap=10):
    n = len(stats)
    w = (total_w - gap * (n - 1)) / n
    for i, (label, val, sub, col) in enumerate(stats):
        card(d, x + i * (w + gap), y, w, h, label, val, sub, col)
    return y + h


def panel_header(d, x, y, w, title, right=None, color=TEAL):
    d.rectangle([(x, y), (x + w, y + 26)], fill=color)
    d.text((x + 10, y + 7), title, fill=WHITE, font=F(10, True))
    if right:
        d.text((x + w - 10, y + 13), right, fill=(220, 240, 240), font=F(8), anchor="rm")
    return y + 26


def badge(d, x, y, text, color, fg=WHITE):
    tw = d.textlength(text, F(7, True)) + 12
    d.rounded_rectangle([(x, y), (x + tw, y + 14)], radius=7, fill=color)
    d.text((x + tw / 2, y + 7), text, fill=fg, font=F(7, True), anchor="mm")
    return tw


def progress(d, x, y, w, pct, color=TEAL, h=8):
    d.rounded_rectangle([(x, y), (x + w, y + h)], radius=4, fill=(226, 232, 240))
    if pct > 0:
        d.rounded_rectangle([(x, y), (x + max(h, w * pct / 100), y + h)], radius=4, fill=color)


def table(d, x, y, cols, widths, rows, badges=None, row_h=20, aligns=None, zebra=True, bars=None):
    """cols/rows; badges = {col_index: fn(value)->color}; bars = {col_index: True} draws progress bars."""
    badges = badges or {}
    bars = bars or {}
    aligns = aligns or {}
    cx = x
    for col, w in zip(cols, widths):
        d.rectangle([(cx, y), (cx + w, y + 22)], fill=TABLE_H)
        d.text((cx + 6, y + 11), d.fit(col, F(8, True), w - 10), fill=WHITE, font=F(8, True), anchor="lm")
        cx += w
    ry = y + 22
    for i, row in enumerate(rows):
        bg = TABLE_A if (zebra and i % 2 == 0) else CARD
        cx = x
        for j, (cell, w) in enumerate(zip(row, widths)):
            d.rectangle([(cx, ry), (cx + w, ry + row_h)], fill=bg, outline=BORDER)
            if j in badges and str(cell):
                badge(d, cx + 6, ry + (row_h - 14) / 2, str(cell), badges[j](cell))
            elif j in bars:
                pct = float(cell)
                progress(d, cx + 6, ry + row_h / 2 - 4, w - 44, pct, GREEN if pct >= 100 else TEAL)
                d.text((cx + w - 6, ry + row_h / 2), f"{int(pct)}%", fill=SUBTEXT, font=F(7.5), anchor="rm")
            else:
                txt = d.fit(cell, F(8), w - 12)
                if aligns.get(j) == "r":
                    d.text((cx + w - 6, ry + row_h / 2), txt, fill=TEXT, font=F(8), anchor="rm")
                else:
                    d.text((cx + 6, ry + row_h / 2), txt, fill=TEXT, font=F(8), anchor="lm")
            cx += w
        ry += row_h
    return ry


def button(d, x, y, label, color=TEAL, w=None):
    w = w or d.textlength(label, F(8.5, True)) + 22
    d.rounded_rectangle([(x, y), (x + w, y + 24)], radius=4, fill=color)
    d.text((x + w / 2, y + 12), label, fill=WHITE, font=F(8.5, True), anchor="mm")
    return x + w + 8


def status_color(v):
    v = str(v).lower()
    if v in ("posted", "active", "success", "ok", "approved", "won", "matched", "pass", "paid", "published",
             "released", "closed", "signed", "sent", "present", "reconciled", "valid", "delivered", "done"):
        return GREEN
    if v in ("pending", "submitted", "open", "due soon", "in progress", "partial", "awaiting", "on hold",
             "draft", "planned", "late", "proforma"):
        return GOLD
    if v in ("failed", "low", "rejected", "lost", "overdue", "fail", "expired", "absent", "uncovered",
             "unmatched", "critical", "high", "void"):
        return RED
    if v in ("info", "medium", "confirmed", "approved 2/3", "review"):
        return BLUE
    return SUBTEXT


SEV = {"HIGH": RED, "MEDIUM": GOLD, "MED": GOLD, "LOW": BLUE, "INFO": BLUE}


# ═════════════════════════════════════════════════════════════════════════════
# 01 Dashboard
# ═════════════════════════════════════════════════════════════════════════════
def shot_dashboard():
    img, d = new_canvas(W, H)
    draw_sidebar(d, "Dashboard")
    draw_topbar(d, "Dashboard")
    y = cards_row(d, 60, [
        ("Total Employees", "247", "+6 this month", GREEN),
        ("VAT Payable (ETB)", "386,160", "October 2026 return", TEAL),
        ("Open CPOs", "23", "ETB 1.2M outstanding", GOLD),
        ("Inventory Items", "1,312", "18 below reorder point", RED),
    ])
    y = cards_row(d, y + 10, [
        ("Open Bids", "8", "3 deadlines within 7 days", GOLD),
        ("Payroll (ETB)", "9,840,000", "October 2026 · posted", GREEN),
        ("Approvals Waiting", "7", "2 overdue", RED),
        ("Production Output", "12,400 m", "today · 3 lines running", TEAL),
    ])
    ty = y + 14
    panel_header(d, CX, ty, CW, "Recent Transactions", right="Journal · last 8 postings")
    cols = ["Date", "Description", "Account", "Debit (ETB)", "Credit (ETB)", "Source", "Status"]
    widths = [92, 232, 110, 90, 90, 90, 68]
    rows = [
        ("02 Nov 2026", "Staff salary payment — October", "1001 · CBE Main", "9,840,000", "", "Payroll", "Posted"),
        ("02 Nov 2026", "VAT payment to Ministry of Revenues", "2201 · VAT Payable", "386,160", "", "ERCA", "Posted"),
        ("01 Nov 2026", "Raw material issue MO-2026-000318", "1301 · RM Stock", "", "412,500", "Production", "Posted"),
        ("01 Nov 2026", "Invoice INV-2026-000742 · Ethio Telecom", "1201 · Receivables", "2,185,000", "", "Commercial", "Posted"),
        ("31 Oct 2026", "Bank charges · Awash statement", "5401 · Bank Charges", "1,250", "", "Bank Recon", "Posted"),
        ("31 Oct 2026", "Telebirr receipt · customer 0911…", "1101 · Telebirr", "48,300", "", "Mobile Money", "Posted"),
        ("30 Oct 2026", "Depreciation run — October", "5601 · Depreciation", "318,400", "", "Fixed Assets", "Posted"),
        ("30 Oct 2026", "Guard kit issue · Bole site", "1305 · Uniform Stock", "", "6,800", "Security Ops", "Pending"),
    ]
    y2 = table(d, CX, ty + 26, cols, widths, rows, badges={6: status_color}, aligns={3: "r", 4: "r"})
    # bottom strip: theme breadth of modules
    sy = y2 + 14
    panel_header(d, CX, sy, CW, "Today", right="Scheduled jobs ran 06:00 – 07:30", color=NAV_BG)
    items = [("Depreciation", GREEN, "ok"), ("Telegram digest", GREEN, "sent 07:30"), ("Report schedules", GREEN, "3 sent"),
             ("Credit check", GOLD, "2 customers over limit"), ("No-show marking", GREEN, "5 flagged"), ("Backup", GREEN, "02:10 · 1.8 GB")]
    bx = CX + 10
    for label, col, note in items:
        wlab = d.textlength(label, F(8, True)) + d.textlength(note, F(7.5)) + 34
        d.ellipse([(bx, sy + 36), (bx + 8, sy + 44)], fill=col)
        d.text((bx + 13, sy + 40), label, fill=TEXT, font=F(8, True), anchor="lm")
        d.text((bx + 13 + d.textlength(label, F(8, True)) + 5, sy + 40), note, fill=SUBTEXT, font=F(7.5), anchor="lm")
        bx += wlab
    save(img, "01_dashboard.png")


# ═════════════════════════════════════════════════════════════════════════════
# 02 Payroll
# ═════════════════════════════════════════════════════════════════════════════
def shot_payroll():
    img, d = new_canvas(W, H)
    draw_sidebar(d, "Payroll")
    draw_topbar(d, "Payroll — Employee Register", crumb="Home / Payroll / Employees")
    y = cards_row(d, 60, [
        ("Active Employees", "247", "12 guards via Security Ops feed", GREEN),
        ("Gross Payroll", "ETB 9,840,000", "October 2026", TEAL),
        ("Income Tax (PAYE)", "ETB 1,912,300", "Proclamation 1395/2025 bands", RED),
        ("Pension (7% + 11%)", "ETB 1,476,000", "employee + employer", GOLD),
    ])
    bx = CX
    for label, col in [("+ Add Employee", TEAL), ("Import Excel", NAV_BG), ("Calculate Payroll", GREEN),
                       ("Payslips (PDF)", BLUE), ("Bank File", GOLD)]:
        bx = button(d, bx, y + 12, label, col)
    ty = y + 48
    panel_header(d, CX, ty, CW, "Employee Register", right="247 employees · filter: all departments")
    cols = ["Emp ID", "Name", "Department", "Position", "Basic (ETB)", "Allowances", "Pension", "Status"]
    widths = [66, 160, 110, 150, 86, 80, 60, 60]
    rows = [
        ("EMP-001", "Abebe Girma", "Finance", "Finance Manager", "45,000", "5,000", "7%", "Active"),
        ("EMP-002", "Tigist Bekele", "HR", "HR Officer", "32,000", "3,500", "7%", "Active"),
        ("EMP-003", "Yohannes Tadesse", "IT", "Systems Administrator", "38,500", "4,000", "7%", "Active"),
        ("EMP-004", "Hiwot Alemu", "Operations", "Project Manager", "52,000", "5,000", "7%", "Active"),
        ("EMP-005", "Solomon Mengesha", "Finance", "Accountant", "28,000", "2,500", "7%", "Active"),
        ("EMP-006", "Marta Haile", "Production", "Line Supervisor", "30,000", "4,200", "7%", "Active"),
        ("EMP-007", "Dawit Worku", "Quality", "QC Inspector", "26,000", "2,000", "7%", "Active"),
        ("EMP-008", "Selam Tesfaye", "HR", "HR Manager", "48,000", "5,000", "7%", "Active"),
        ("EMP-009", "Bereket Assefa", "Finance", "Senior Accountant", "36,000", "3,000", "7%", "Active"),
        ("EMP-010", "Kebede Lemma", "Security Ops", "Guard · Grade B", "9,500", "1,800", "7%", "Active"),
        ("EMP-011", "Rahel Fikru", "Commercial", "Sales Representative", "24,000", "6,000", "7%", "Active"),
        ("EMP-012", "Mulugeta Desta", "Production", "Machine Operator", "14,500", "2,200", "7%", "Active"),
    ]
    table(d, CX, ty + 26, cols, widths, rows, badges={7: status_color}, aligns={4: "r", 5: "r"})
    save(img, "02_payroll.png")


# ═════════════════════════════════════════════════════════════════════════════
# 03 VAT portal
# ═════════════════════════════════════════════════════════════════════════════
def shot_vat():
    img, d = new_canvas(W, H)
    draw_sidebar(d, "VAT Portal")
    draw_topbar(d, "VAT Portal — Financial Summary", crumb="Home / VAT / Summary")
    y = cards_row(d, 60, [
        ("Total Income (Gross)", "ETB 3,820,000", "October 2026", GREEN),
        ("Total Expenses (Gross)", "ETB 1,245,600", "October 2026", RED),
        ("Output VAT (15 %)", "ETB 573,000", "on taxable sales", TEAL),
        ("Input VAT", "ETB 186,840", "on taxable purchases", NAV_BG),
    ])
    ny = y + 12
    d.rectangle([(CX, ny), (CX + CW, ny + 40)], fill=GREEN_BG, outline=GREEN)
    d.text((CX + 14, ny + 20), "Net VAT payable to the Ministry of Revenues:", fill=TEXT, font=F(10, True), anchor="lm")
    d.text((CX + 330, ny + 20), "ETB 386,160", fill=GREEN, font=F(15, True), anchor="lm")
    d.text((CX + 470, ny + 20), "= output VAT − input VAT − credit carried forward (0)", fill=SUBTEXT, font=F(8), anchor="lm")
    button(d, CX + CW - 150, ny + 8, "Open ERCA return", TEAL, 140)
    ty = ny + 54
    panel_header(d, CX, ty, CW, "Income Records — October 2026", right="42 records · 6 shown")
    cols = ["Date", "Description", "Client", "TIN", "Gross (ETB)", "VAT Type", "VAT (ETB)", "Net (ETB)"]
    widths = [68, 190, 118, 84, 82, 80, 74, 76]
    rows = [
        ("01 Oct", "Consultancy invoice INV-000701", "Ethio Telecom", "0003456789", "380,000", "Standard 15%", "49,565", "330,435"),
        ("03 Oct", "Cable supply 16 mm² · 4,000 m", "CBE Treasury", "0001234567", "1,120,000", "Standard 15%", "146,087", "973,913"),
        ("08 Oct", "Training services", "Awash Bank", "0002345678", "75,000", "Exempt", "0", "75,000"),
        ("12 Oct", "Equipment rental", "Ministry of Finance", "0000123456", "95,000", "Standard 15%", "12,391", "82,609"),
        ("15 Oct", "IT support contract Q4", "MoBiSA", "0004567890", "210,000", "Standard 15%", "27,391", "182,609"),
        ("22 Oct", "Guarding services · Bole site", "Zemen Bank", "0005678901", "450,000", "Standard 15%", "58,696", "391,304"),
        ("28 Oct", "Export · ABC conductor 95 mm²", "Djibouti Power", "—", "1,490,000", "Zero-rated", "0", "1,490,000"),
    ]
    table(d, CX, ty + 26, cols, widths, rows, aligns={4: "r", 6: "r", 7: "r"})
    save(img, "03_vat.png")


# ═════════════════════════════════════════════════════════════════════════════
# 04 Letters
# ═════════════════════════════════════════════════════════════════════════════
def shot_letters():
    img, d = new_canvas(W, H)
    draw_sidebar(d, "Letters")
    draw_topbar(d, "Letters & E-Signatures")
    y = cards_row(d, 60, [
        ("Total Letters", "124", "all time", TEAL),
        ("Fully Signed", "109", "PM + FM + MD", GREEN),
        ("Pending Signature", "4", "2 awaiting MD", GOLD),
        ("Dispatched", "111", "mail tracker", TEAL),
    ])
    bx = CX
    for label, col in [("+ Compose Letter", TEAL), ("Mail Tracker", NAV_BG), ("Signature Pads", GOLD), ("Templates", BLUE)]:
        bx = button(d, bx, y + 12, label, col)
    ty = y + 48
    panel_header(d, CX, ty, CW, "Letter Register")
    cols = ["Ref", "Date", "Subject", "Recipient", "PM", "FM", "MD", "Status"]
    widths = [72, 76, 250, 170, 40, 40, 40, 84]
    rows = [
        ("REF-0124", "02 Nov 2026", "Equipment procurement approval", "Ministry of Finance", "✓", "✓", "✓", "Sent"),
        ("REF-0123", "01 Nov 2026", "Q3 audit report submission", "Ministry of Revenues", "✓", "✓", "✓", "Sent"),
        ("REF-0122", "31 Oct 2026", "Staff training schedule FY2019 E.C.", "HR Department", "✓", "✓", "–", "Pending"),
        ("REF-0121", "30 Oct 2026", "Vendor contract renewal notice", "Ethio Telecom", "✓", "–", "–", "Pending"),
        ("REF-0120", "28 Oct 2026", "Board meeting agenda · November", "Board Members", "✓", "✓", "✓", "Sent"),
        ("REF-0119", "27 Oct 2026", "Budget reallocation request", "CFO Office", "✓", "✓", "✓", "Sent"),
        ("REF-0118", "25 Oct 2026", "Compliance certificate request", "Ministry of Revenues", "✓", "✓", "✓", "Sent"),
        ("REF-0117", "24 Oct 2026", "Guard deployment confirmation · Zemen Bank", "Zemen Bank", "✓", "✓", "✓", "Sent"),
    ]
    ry = ty + 26
    # header + rows manually to draw signature dots
    cx = CX
    for col, w in zip(cols, widths):
        d.rectangle([(cx, ry), (cx + w, ry + 22)], fill=TABLE_H)
        d.text((cx + 6, ry + 11), col, fill=WHITE, font=F(8, True), anchor="lm")
        cx += w
    ry += 22
    for i, row in enumerate(rows):
        bg = TABLE_A if i % 2 == 0 else CARD
        cx = CX
        for j, (cell, w) in enumerate(zip(row, widths)):
            d.rectangle([(cx, ry), (cx + w, ry + 20)], fill=bg, outline=BORDER)
            if j in (4, 5, 6):
                c = GREEN if cell == "✓" else MUTED
                d.ellipse([(cx + w / 2 - 7, ry + 3), (cx + w / 2 + 7, ry + 17)], fill=c)
                d.text((cx + w / 2, ry + 10), cell, fill=WHITE, font=F(8, True), anchor="mm")
            elif j == 7:
                badge(d, cx + 6, ry + 3, cell, status_color(cell))
            else:
                d.text((cx + 6, ry + 10), d.fit(cell, F(8), w - 12), fill=TEXT, font=F(8), anchor="lm")
            cx += w
        ry += 20
    save(img, "04_letters.png")


# ═════════════════════════════════════════════════════════════════════════════
# 05 Inventory
# ═════════════════════════════════════════════════════════════════════════════
def shot_inventory():
    img, d = new_canvas(W, H)
    draw_sidebar(d, "Inventory")
    draw_topbar(d, "Inventory Management")
    y = cards_row(d, 60, [
        ("Total Items", "1,312", "raw material · finished goods · consumables", TEAL),
        ("Stock Value", "ETB 48.4M", "at weighted average cost", GREEN),
        ("Below Reorder Point", "18", "purchase requisitions suggested", RED),
        ("Open Requisitions", "7", "4 awaiting approval", GOLD),
    ])
    ty = y + 14
    panel_header(d, CX, ty, CW, "Inventory Items", right="Reserved quantities come from Commercial sales orders")
    cols = ["SKU", "Item", "Category", "On hand", "Reserved", "Min", "Unit (ETB)", "Value (ETB)", "Status"]
    widths = [70, 196, 110, 66, 66, 50, 74, 84, 56]
    rows = [
        ("RM-CU-8", "Copper rod 8 mm", "Raw material", "42,000 kg", "18,500 kg", "20,000", "1,180", "49,560,000", "OK"),
        ("RM-PVC-70", "PVC compound 70 °C", "Raw material", "9,800 kg", "4,200 kg", "6,000", "215", "2,107,000", "OK"),
        ("RM-XLPE", "XLPE compound", "Raw material", "1,900 kg", "2,400 kg", "3,000", "310", "589,000", "Low"),
        ("FG-NYY-16", "NYY 4×16 mm² · drum", "Finished goods", "3,200 m", "2,000 m", "1,000", "645", "2,064,000", "OK"),
        ("FG-ABC-95", "ABC 3×95+70 mm²", "Finished goods", "11,400 m", "8,000 m", "2,000", "412", "4,696,800", "OK"),
        ("SP-DIE-2.5", "Drawing die 2.5 mm", "Spare parts", "2", "0", "4", "18,500", "37,000", "Low"),
        ("UN-GRD-B", "Guard uniform set · grade B", "Uniforms", "64", "0", "40", "3,400", "217,600", "OK"),
        ("UN-RADIO", "Handheld radio Motorola", "Equipment", "6", "0", "10", "12,800", "76,800", "Low"),
        ("IT-LPT-15", "Laptop 15\" i7", "IT equipment", "12", "0", "5", "85,000", "1,020,000", "OK"),
        ("PW-UPS-3", "UPS 3 kVA", "Power", "0", "0", "2", "32,000", "0", "Low"),
    ]
    table(d, CX, ty + 26, cols, widths, rows, badges={8: status_color}, aligns={3: "r", 4: "r", 5: "r", 6: "r", 7: "r"})
    save(img, "05_inventory.png")


# ═════════════════════════════════════════════════════════════════════════════
# 06 SIEM
# ═════════════════════════════════════════════════════════════════════════════
def shot_siem():
    img, d = new_canvas(W, H)
    draw_sidebar(d, "SIEM")
    draw_topbar(d, "SIEM — Security Event Log")
    y = cards_row(d, 60, [
        ("Events Today", "1,247", "all modules · every mutation logged", TEAL),
        ("Active Alerts", "3", "1 high · 2 medium", RED),
        ("Failed Logins", "8", "last 24 hours · 1 lockout", GOLD),
        ("API Key Calls", "412", "2 keys · 0 rejected", GREEN),
    ])
    ay = y + 12
    d.rectangle([(CX, ay), (CX + CW, ay + 66)], fill=RED_BG, outline=RED)
    d.text((CX + 10, ay + 8), "ACTIVE SECURITY ALERTS", fill=RED, font=F(9, True))
    alerts = [
        ("HIGH", "Brute-force detected — 8 failed logins for 'finance' from 41.94.22.180 in 5 minutes · account locked 30 min"),
        ("MED", "Large import: bank statement awash_oct.xlsx (42 MB, 18,450 rows) by 'accountant'"),
        ("MED", "API key 'erp-sync' called /api/v1/export/employees outside business hours"),
    ]
    for j, (sev, text) in enumerate(alerts):
        badge(d, CX + 10, ay + 24 + j * 14, sev, SEV[sev])
        d.text((CX + 56, ay + 31 + j * 14), text, fill=TEXT, font=F(8), anchor="lm")
    ty = ay + 80
    panel_header(d, CX, ty, CW, "Security Event Log", color=NAV_BG, right="audit_trail middleware · SIEM events")
    cols = ["Timestamp", "IP Address", "User", "Module", "Endpoint", "Severity", "Status"]
    widths = [118, 100, 90, 92, 232, 70, 70]
    rows = [
        ("2026-11-02 08:31:04", "192.168.68.42", "admin", "payroll", "POST /payroll/calculate", "INFO", "success"),
        ("2026-11-02 08:28:17", "192.168.68.42", "admin", "approvals", "POST /approvals/req-8812/approve", "INFO", "success"),
        ("2026-11-02 07:55:42", "100.103.251.59", "erp-sync (key)", "api", "GET /api/v1/export/employees", "MEDIUM", "success"),
        ("2026-11-02 07:42:11", "41.94.22.180", "finance", "auth", "POST /auth/login", "HIGH", "failed"),
        ("2026-11-02 07:41:55", "41.94.22.180", "finance", "auth", "POST /auth/login", "HIGH", "failed"),
        ("2026-11-02 07:14:33", "192.168.68.57", "accountant", "bank", "POST /bank/statements/import", "MEDIUM", "success"),
        ("2026-11-02 06:30:00", "scheduler", "system", "secops", "job secops_daily · 5 no-shows", "INFO", "success"),
        ("2026-11-01 23:12:09", "192.168.68.88", "qc_inspector", "quality", "POST /quality/inspections/final", "INFO", "success"),
    ]
    table(d, CX, ty + 26, cols, widths, rows, badges={5: lambda v: SEV.get(str(v), BLUE), 6: status_color})
    save(img, "06_siem.png")


# ═════════════════════════════════════════════════════════════════════════════
# 07 Bid tracker (+ results)
# ═════════════════════════════════════════════════════════════════════════════
def shot_bids():
    img, d = new_canvas(W, H)
    draw_sidebar(d, "Bid Tracker")
    draw_topbar(d, "Bid Tracker")
    y = cards_row(d, 60, [
        ("Open Bids", "8", "active tenders", TEAL),
        ("Submitted", "5", "awaiting result", GOLD),
        ("Won", "12", "FY 2019 E.C.", GREEN),
        ("Value Won", "ETB 184.6M", "won contracts", GREEN),
    ])
    ty = y + 12
    panel_header(d, CX, ty, CW, "Active Bids")
    cols = ["Ref", "Title", "Organisation", "Deadline", "Amount (ETB)", "Handler", "Status"]
    widths = [66, 230, 150, 90, 96, 76, 64]
    rows = [
        ("BID-124", "Medium-voltage cable supply · 11 kV", "Ethiopian Electric Utility", "22 Nov 2026", "48,500,000", "Hiwot A.", "Open"),
        ("BID-123", "Guarding services · 14 branches", "Awash Insurance", "28 Nov 2026", "8,500,000", "Abebe G.", "Open"),
        ("BID-122", "ABC conductor · rural electrification", "EEU Region 4", "05 Dec 2026", "21,200,000", "Solomon M.", "Open"),
        ("BID-121", "Security audit services FY26", "Commercial Bank of Ethiopia", "12 Nov 2026", "3,200,000", "Tigist B.", "Submitted"),
        ("BID-120", "ERP consultancy 2027", "Ethio Telecom", "20 Nov 2026", "6,800,000", "Dawit W.", "Submitted"),
    ]
    y2 = table(d, CX, ty + 26, cols, widths, rows, badges={6: status_color}, aligns={4: "r"})
    # results panel
    ry = y2 + 14
    half = (CW - 10) / 2
    panel_header(d, CX, ry, half, "Bid Results — BID-118 · Street lighting cable", right="opened 20 Oct 2026", color=NAV_BG)
    cols2 = ["Rank", "Bidder", "Price (ETB)", "Winner"]
    w2 = [40, 170, 96, half - 306]
    rows2 = [("1", "Addis Cable Industries PLC (ours)", "17,840,000", "Won"),
             ("2", "East Africa Cables", "18,210,000", ""),
             ("3", "Metal & Engineering Corp", "18,975,000", ""),
             ("4", "Imported lot · Dubai trader", "19,400,000", "")]
    table(d, CX, ry + 26, cols2, w2, rows2, badges={3: status_color}, aligns={2: "r"})
    dx = CX + half + 10
    panel_header(d, dx, ry, half, "Documents — BID-118", right="admin only: confidential", color=NAV_BG)
    docs = [("Tender document.pdf", "public", "2.4 MB"), ("Technical offer.pdf", "public", "6.1 MB"),
            ("Supplier price breakdown.xlsx", "supplier_confidential", "210 KB"), ("Bid bond CPO.pdf", "public", "480 KB")]
    dy = ry + 26
    for i, (name, typ, size) in enumerate(docs):
        bg = TABLE_A if i % 2 == 0 else CARD
        d.rectangle([(dx, dy), (dx + half, dy + 22)], fill=bg, outline=BORDER)
        d.text((dx + 8, dy + 11), name, fill=TEXT, font=F(8), anchor="lm")
        if typ == "supplier_confidential":
            badge(d, dx + 200, dy + 4, "CONFIDENTIAL · admin", RED)
        else:
            badge(d, dx + 200, dy + 4, "shared", TEAL)
        d.text((dx + half - 8, dy + 11), size, fill=SUBTEXT, font=F(7.5), anchor="rm")
        dy += 22
    save(img, "07_bids.png")


# ═════════════════════════════════════════════════════════════════════════════
# 08 Amharic dashboard
# ═════════════════════════════════════════════════════════════════════════════
def shot_amharic():
    img, d = new_canvas(W, H)
    draw_sidebar(d, "ዳሽቦርድ", nav=NAV_AM, user="admin  |  አዲስ ኬብል ኢንዱስትሪስ", brand_sub="የንግድ ሥራ አስተዳደር")
    draw_topbar(d, "ዳሽቦርድ", crumb="መነሻ  /  ዳሽቦርድ", lang="AM")
    y = cards_row(d, 60, [
        ("ጠቅላላ ሠራተኞች", "247", "በዚህ ወር +6", GREEN),
        ("የሚከፈል ተ.እ.ታ (ብር)", "386,160", "ጥቅምት 2019 ዓ.ም", TEAL),
        ("ክፍት ሲፒኦ", "23", "1.2 ሚሊዮን ብር ያልተመለሰ", GOLD),
        ("የዕቃ ክምችት", "1,312", "18 ከመጠን በታች", RED),
    ])
    y = cards_row(d, y + 10, [
        ("ክፍት ጨረታዎች", "8", "3 በ7 ቀናት ውስጥ", GOLD),
        ("የደመወዝ ክፍያ (ብር)", "9,840,000", "ጥቅምት 2019 ዓ.ም · ተመዝግቧል", GREEN),
        ("የሚጠብቁ ፈቃዶች", "7", "2 ጊዜ ያለፈባቸው", RED),
        ("የምርት ውጤት", "12,400 ሜ", "ዛሬ · 3 መስመሮች", TEAL),
    ])
    ty = y + 14
    panel_header(d, CX, ty, CW, "የቅርብ ጊዜ ግብይቶች", right="ቀኖች በኢትዮጲያ እና በግሪጎሪያን አቆጣጠር")
    cols = ["ቀን (ዓ.ም)", "ቀን (እ.ኤ.አ)", "መግለጫ", "ሂሳብ", "ዴቢት (ብር)", "ክሬዲት (ብር)", "ሁኔታ"]
    widths = [112, 92, 240, 120, 80, 80, 48]
    rows = [
        ("ጥቅምት 23, 2019", "02 Nov 2026", "የሠራተኞች ደመወዝ ክፍያ — ጥቅምት", "1001 · ንግድ ባንክ", "9,840,000", "", "ተመዝግቧል"),
        ("ጥቅምት 23, 2019", "02 Nov 2026", "የተ.እ.ታ ክፍያ ለገቢዎች ሚኒስቴር", "2201 · ተ.እ.ታ", "386,160", "", "ተመዝግቧል"),
        ("ጥቅምት 22, 2019", "01 Nov 2026", "ጥሬ ዕቃ ወጪ MO-2026-000318", "1301 · ጥሬ ዕቃ", "", "412,500", "ተመዝግቧል"),
        ("ጥቅምት 22, 2019", "01 Nov 2026", "ደረሰኝ INV-2026-000742 · ኢትዮ ቴሌኮም", "1201 · ተሰብሳቢ", "2,185,000", "", "ተመዝግቧል"),
        ("ጥቅምት 21, 2019", "31 Oct 2026", "የባንክ ክፍያ · አዋሽ ባንክ", "5401 · የባንክ ክፍያ", "1,250", "", "ተመዝግቧል"),
        ("ጥቅምት 21, 2019", "31 Oct 2026", "ቴሌብር ገቢ · ደንበኛ 0911…", "1101 · ቴሌብር", "48,300", "", "ተመዝግቧል"),
        ("ጥቅምት 20, 2019", "30 Oct 2026", "የዋጋ ቅናሽ — ጥቅምት", "5601 · እርጅና", "318,400", "", "ተመዝግቧል"),
        ("ጥቅምት 20, 2019", "30 Oct 2026", "የጥበቃ ዕቃ አቅርቦት · ቦሌ", "1305 · ዩኒፎርም", "", "6,800", "በመጠባበቅ"),
    ]
    table(d, CX, ty + 26, cols, widths, rows, badges={6: lambda v: GREEN if v == "ተመዝግቧል" else GOLD},
          aligns={4: "r", 5: "r"})
    # date picker hint
    hy = ty + 26 + 22 + 8 * 20 + 14
    d.rectangle([(CX, hy), (CX + CW, hy + 44)], fill=BLUE_BG, outline=BLUE)
    d.text((CX + 12, hy + 12), "የቀን መምረጫ", fill=BLUE, font=F(8.5, True))
    d.rectangle([(CX + 12, hy + 26), (CX + 130, hy + 40)], fill=WHITE, outline=BORDER)
    d.text((CX + 18, hy + 33), "2026-11-02", fill=TEXT, font=F(8), anchor="lm")
    badge(d, CX + 140, hy + 26, "ዓ.ም  ጥቅምት 23, 2019", TEAL)
    d.text((CX + 300, hy + 33), "በእያንዳንዱ የቀን መስክ ስር የኢትዮጲያ ቀን ባጅ እና መምረጫ ይታያል፤ ስርዓቱ ISO ቀን ያስቀምጣል።",
           fill=SUBTEXT, font=F(8), anchor="lm")
    save(img, "08_amharic.png")


# ═════════════════════════════════════════════════════════════════════════════
# 09 ERCA monthly VAT return
# ═════════════════════════════════════════════════════════════════════════════
def shot_erca():
    img, d = new_canvas(W, H)
    draw_sidebar(d, "ERCA Tax")
    draw_topbar(d, "ERCA — Monthly VAT Return", crumb="Home / ERCA / VAT Return / October 2026")
    left_w = 470
    y = 60
    panel_header(d, CX, y, left_w, "VAT Declaration — Tikimt 2019 E.C. (October 2026)", right="form computed from VAT portal")
    d.rectangle([(CX, y + 26), (CX + left_w, y + 26 + 440)], fill=CARD, outline=BORDER)
    fy = y + 36
    meta = [("Taxpayer", "Addis Cable Industries PLC"), ("TIN", "0012345678"), ("VAT reg. no.", "VAT-AA-004412"),
            ("Tax centre", "Addis Ababa · Large Taxpayers Office"), ("Period", "01 – 31 Oct 2026 · ጥቅምት 2019 ዓ.ም")]
    for i, (k, v) in enumerate(meta):
        d.text((CX + 12, fy + i * 16), k, fill=SUBTEXT, font=F(8))
        d.text((CX + 120, fy + i * 16), v, fill=TEXT, font=F(8, True))
    ly = fy + 90
    d.line([(CX + 10, ly), (CX + left_w - 10, ly)], fill=BORDER)
    lines = [
        ("5", "Taxable sales at 15 %", "3,820,000.00", False),
        ("10", "Output VAT (15 %)", "573,000.00", True),
        ("15", "Zero-rated sales (exports)", "1,490,000.00", False),
        ("20", "Exempt sales", "75,000.00", False),
        ("25", "Taxable purchases", "1,245,600.00", False),
        ("30", "Input VAT on purchases", "186,840.00", True),
        ("35", "Input VAT on capital goods", "0.00", False),
        ("40", "Credit carried forward from previous period", "0.00", False),
        ("45", "Net VAT payable (10 − 30 − 35 − 40)", "386,160.00", True),
    ]
    for i, (no, label, val, strong) in enumerate(lines):
        ry = ly + 8 + i * 24
        bg = GREEN_BG if no == "45" else (TABLE_A if i % 2 == 0 else CARD)
        d.rectangle([(CX + 10, ry), (CX + left_w - 10, ry + 22)], fill=bg, outline=BORDER)
        d.text((CX + 18, ry + 11), no, fill=SUBTEXT, font=F(7.5, True), anchor="lm")
        d.text((CX + 44, ry + 11), label, fill=TEXT, font=F(8.5, strong), anchor="lm")
        d.text((CX + left_w - 18, ry + 11), val, fill=GREEN if no == "45" else TEXT, font=F(9 if strong else 8.5, strong), anchor="rm")
    by = ly + 8 + len(lines) * 24 + 10
    bx = CX + 10
    for label, col in [("Export PDF", TEAL), ("Export Excel", GREEN), ("Audit export (JSON)", NAV_BG)]:
        bx = button(d, bx, by, label, col)
    # right column: invoice series + withholding
    rx = CX + left_w + 12
    rw = CW - left_w - 12
    panel_header(d, rx, y, rw, "Invoice Series & Hash Chain", color=NAV_BG)
    d.rectangle([(rx, y + 26), (rx + rw, y + 26 + 196)], fill=CARD, outline=BORDER)
    info = [("Series", "INV-2026"), ("Last number issued", "INV-2026-000742"), ("Numbers voided", "2 (audited)"),
            ("Gaps detected", "0"), ("Hash chain", "verified · 742 links"), ("Last verification", "02 Nov 2026 06:00")]
    for i, (k, v) in enumerate(info):
        d.text((rx + 12, y + 40 + i * 20), k, fill=SUBTEXT, font=F(8))
        d.text((rx + rw - 12, y + 40 + i * 20), v, fill=GREEN if "verified" in v else TEXT, font=F(8, True), anchor="ra")
    badge(d, rx + 12, y + 170, "TAMPER-EVIDENT · SHA-256", GREEN)
    wy = y + 26 + 196 + 12
    panel_header(d, rx, wy, rw, "Withholding — October 2026", color=NAV_BG)
    cols = ["Supplier", "Rate", "Base", "Withheld"]
    widths = [rw * 0.40, rw * 0.14, rw * 0.24, rw * 0.22]
    rows = [("Metal & Eng. Corp", "2 %", "1,120,000", "22,400"), ("Selam Transport", "2 %", "84,000", "1,680"),
            ("Freelance consultant", "30 %", "40,000", "12,000"), ("Total", "", "1,244,000", "36,080")]
    table(d, rx, wy + 26, cols, widths, rows, aligns={2: "r", 3: "r"})
    save(img, "09_erca_vat_return.png")


# ═════════════════════════════════════════════════════════════════════════════
# 10 Mobile money reconciliation
# ═════════════════════════════════════════════════════════════════════════════
def shot_payments():
    img, d = new_canvas(W, H)
    draw_sidebar(d, "Mobile Money")
    draw_topbar(d, "Mobile Money — Reconciliation Workbench", crumb="Home / Payments / Reconcile")
    y = cards_row(d, 60, [
        ("Telebirr", "ETB 1,284,300", "in 412,300 · out 96,000 · October", TEAL),
        ("CBE Birr", "ETB 318,450", "in 118,450 · out 12,000 · October", PURPLE),
        ("M-Pesa", "ETB 96,200", "in 96,200 · out 0 · October", GREEN),
        ("Unmatched Receipts", "9", "suggestions ready for 7", GOLD),
    ])
    ty = y + 14
    panel_header(d, CX, ty, CW, "Suggested Matches", right="scored by amount · date · reference · payer")
    cols = ["Received", "Provider", "Payer (MSISDN)", "Amount (ETB)", "Reference", "Suggested income record", "Score", "Action"]
    widths = [92, 72, 118, 84, 96, 170, 60, 80]
    rows = [
        ("02 Nov 08:12", "Telebirr", "+251 911 234 567", "48,300", "TB7F3K9Q", "INV-2026-000738 · Hiwot Trading", "96", "Match"),
        ("01 Nov 17:40", "CBE Birr", "+251 912 345 678", "12,650", "CB22A91X", "INV-2026-000731 · Kaleb PLC", "91", "Match"),
        ("01 Nov 11:05", "M-Pesa", "+251 700 123 456", "9,800", "RKT4L2M", "INV-2026-000729 · Selam Shop", "88", "Match"),
        ("31 Oct 16:22", "Telebirr", "+251 913 456 789", "150,000", "TB9Z1P0D", "INV-2026-000720 · Awash Bank (partial)", "74", "Review"),
        ("31 Oct 09:48", "Telebirr", "+251 914 567 890", "2,300", "TB1Q8R2E", "— no candidate —", "—", "Create"),
    ]
    blank = [r[:6] + ("" if r[6] != "—" else "—",) + r[7:] for r in rows]
    y2 = table(d, CX, ty + 26, cols, widths, blank, badges={7: lambda v: GREEN if v == "Match" else (BLUE if v == "Review" else GOLD)},
               aligns={3: "r"})
    for i in range(len(rows)):
        sc = rows[i][6]
        if sc != "—":
            x0 = CX + sum(widths[:6]) + 6
            yy = ty + 26 + 22 + i * 20
            progress(d, x0, yy + 7, 28, int(sc), GREEN if int(sc) >= 85 else GOLD, h=6)
            d.text((x0 + 34, yy + 10), sc, fill=TEXT, font=F(8, True), anchor="lm")
    ry = y2 + 14
    half = (CW - 10) / 2
    panel_header(d, CX, ry, half, "Payment Accounts", color=NAV_BG)
    table(d, CX, ry + 26, ["Account", "Provider", "Balance (ETB)", "Mode"], [150, 80, 90, half - 320],
          [("Telebirr merchant 2211", "Telebirr", "1,284,300", "notifications"), ("CBE Birr 0912…", "CBE Birr", "318,450", "statement import"),
           ("M-Pesa till 558", "M-Pesa", "96,200", "record-only"), ("Cash · head office", "Cash", "42,000", "manual")],
          aligns={2: "r"})
    dx = CX + half + 10
    panel_header(d, dx, ry, half, "Inbound Notifications (last 24 h)", color=NAV_BG)
    table(d, dx, ry + 26, ["Time", "Provider", "Signature", "Result"], [90, 80, 100, half - 270],
          [("08:12:04", "Telebirr", "verified", "payment created"), ("07:58:31", "Telebirr", "verified", "duplicate ignored"),
           ("17:40:12", "CBE Birr", "verified", "payment created"), ("16:05:55", "unknown", "rejected", "401 · logged")],
          badges={2: lambda v: GREEN if v == "verified" else RED})
    save(img, "10_mobile_money.png")


# ═════════════════════════════════════════════════════════════════════════════
# 11 Approvals inbox
# ═════════════════════════════════════════════════════════════════════════════
def shot_approvals():
    img, d = new_canvas(W, H)
    draw_sidebar(d, "Approvals")
    draw_topbar(d, "Approvals — My Inbox", crumb="Home / Approvals / Inbox")
    y = cards_row(d, 60, [
        ("Waiting for me", "7", "2 overdue · escalation sent", RED),
        ("Approved today", "12", "by all approvers", GREEN),
        ("Delegated to me", "1", "from Finance Manager · until 10 Nov", BLUE),
        ("Average decision time", "6.4 h", "last 30 days", TEAL),
    ])
    ty = y + 14
    panel_header(d, CX, ty, CW, "Requests Awaiting Decision", right="workflows: amount bands · sequential or require-all")
    cols = ["Request", "Type", "Entity", "Amount (ETB)", "Requester", "Step", "Due", "Status", ""]
    widths = [82, 112, 160, 86, 92, 70, 70, 60, 40]
    rows = [
        ("REQ-8812", "Purchase requisition", "PR-2026-0410 · copper rod 20 t", "23,600,000", "Marta H.", "2 of 3", "02 Nov", "Pending", ""),
        ("REQ-8809", "Sales order", "SO-2026-0142 · EEU 11 kV cable", "48,500,000", "Rahel F.", "3 of 3", "02 Nov", "Pending", ""),
        ("REQ-8805", "Leave request", "Kebede L. · 5 days annual", "—", "Kebede L.", "1 of 1", "01 Nov", "Overdue", ""),
        ("REQ-8801", "CAPA", "CAPA-0031 · insulation thickness", "—", "Dawit W.", "1 of 2", "01 Nov", "Overdue", ""),
        ("REQ-8798", "Production order", "MO-2026-000319 · ABC 95 mm²", "4,120,000", "Marta H.", "1 of 1", "03 Nov", "Pending", ""),
        ("REQ-8796", "Raw-material plan", "RMP-2019 · annual plan", "212,400,000", "Planning", "2 of 2", "05 Nov", "Pending", ""),
        ("REQ-8790", "Payment", "Supplier payment · Metal & Eng.", "1,097,600", "Solomon M.", "1 of 2", "04 Nov", "Pending", ""),
    ]
    y2 = table(d, CX, ty + 26, cols, widths, rows, badges={7: status_color}, aligns={3: "r"})
    for i in range(len(rows)):
        ry = ty + 26 + 22 + i * 20 + 3
        x0 = CX + sum(widths[:8]) + 4
        d.rounded_rectangle([(x0, ry), (x0 + 14, ry + 14)], radius=3, fill=GREEN)
        d.text((x0 + 7, ry + 7), "✓", fill=WHITE, font=F(8, True), anchor="mm")
        d.rounded_rectangle([(x0 + 18, ry), (x0 + 32, ry + 14)], radius=3, fill=RED)
        d.text((x0 + 25, ry + 7), "✕", fill=WHITE, font=F(8, True), anchor="mm")
    # timeline for selected request
    ry = y2 + 14
    panel_header(d, CX, ry, CW, "REQ-8809 · Sales order SO-2026-0142 — approval timeline", color=NAV_BG,
                 right="workflow: Sales orders > ETB 5M · 3 designated approvers · sequential")
    steps = [("Submitted", "Rahel F. · 31 Oct 14:02", GREEN), ("Sales Manager", "approved · 31 Oct 16:40", GREEN),
             ("Finance Manager", "approved · 01 Nov 09:15", GREEN), ("General Manager", "waiting · due 02 Nov 17:00", GOLD),
             ("Manufacturing order request", "created on approval", MUTED)]
    sx = CX + 20
    sy = ry + 60
    step_w = (CW - 40) / (len(steps) - 1)
    d.line([(sx, sy), (sx + step_w * (len(steps) - 1), sy)], fill=BORDER, width=2)
    for i, (title, note, col) in enumerate(steps):
        x = sx + i * step_w
        d.ellipse([(x - 9, sy - 9), (x + 9, sy + 9)], fill=col)
        d.text((x, sy), str(i + 1), fill=WHITE, font=F(8, True), anchor="mm")
        d.text((x, sy + 16), title, fill=TEXT, font=F(8, True), anchor="ma")
        d.text((x, sy + 29), note, fill=SUBTEXT, font=F(7.5), anchor="ma")
    save(img, "11_approvals.png")


# ═════════════════════════════════════════════════════════════════════════════
# 12 Fixed assets
# ═════════════════════════════════════════════════════════════════════════════
def shot_fixed_assets():
    img, d = new_canvas(W, H)
    draw_sidebar(d, "Fixed Assets")
    draw_topbar(d, "Fixed Assets — Register", crumb="Home / Assets / Register")
    y = cards_row(d, 60, [
        ("Assets", "128", "6 categories · Ethiopian tax classes", TEAL),
        ("Net Book Value", "ETB 142.6M", "cost 198.2M − accumulated 55.6M", GREEN),
        ("Depreciation · October", "ETB 318,400", "posted 01 Nov 02:00 · idempotent", BLUE),
        ("Disposals YTD", "3", "gain ETB 42,000 · loss ETB 8,500", GOLD),
    ])
    ty = y + 14
    panel_header(d, CX, ty, CW, "Asset Register", right="methods: SL · DB · SYD · UoP")
    cols = ["Code", "Asset", "Category", "Acquired", "Cost (ETB)", "Method", "Rate", "Accum. (ETB)", "NBV (ETB)", "Status"]
    widths = [60, 180, 104, 72, 86, 46, 40, 78, 78, 28]
    rows = [
        ("FA-0001", "Factory building · Dukem", "Buildings", "2019-07-01", "68,000,000", "SL", "5 %", "24,933,333", "43,066,667", ""),
        ("FA-0014", "Extruder line 90 mm · Maillefer", "Machinery", "2022-03-15", "41,500,000", "DB", "20 %", "22,187,000", "19,313,000", ""),
        ("FA-0015", "Rod breakdown machine", "Machinery", "2021-11-02", "18,200,000", "DB", "20 %", "12,034,000", "6,166,000", ""),
        ("FA-0022", "Stranding machine 61-wire", "Machinery", "2023-06-20", "22,800,000", "SYD", "—", "9,120,000", "13,680,000", ""),
        ("FA-0031", "Toyota Hilux · patrol vehicle", "Vehicles", "2024-01-10", "4,200,000", "SL", "20 %", "2,380,000", "1,820,000", ""),
        ("FA-0038", "Diesel generator 500 kVA", "Machinery", "2020-05-05", "6,900,000", "UoP", "hrs", "4,968,000", "1,932,000", ""),
        ("FA-0044", "Server · Dell PowerEdge R430", "Computers", "2025-02-01", "480,000", "SL", "25 %", "210,000", "270,000", ""),
        ("FA-0051", "ERP software licence", "Intangibles", "2026-02-18", "1,200,000", "SL", "10 %", "85,000", "1,115,000", ""),
        ("FA-0019", "Forklift 3 t · disposed", "Vehicles", "2018-09-01", "1,650,000", "SL", "20 %", "1,650,000", "0", "Void"),
    ]
    y2 = table(d, CX, ty + 26, cols, widths, rows, aligns={4: "r", 7: "r", 8: "r"}, badges={9: status_color})
    ry = y2 + 14
    half = (CW - 10) / 2
    panel_header(d, CX, ry, half, "Depreciation Run — October 2026", color=NAV_BG, right="preview → confirm → GL posting")
    table(d, CX, ry + 26, ["Category", "Assets", "Depreciation (ETB)", "GL account"], [110, 50, 110, half - 270],
          [("Buildings", "3", "283,333", "5601 / 1501"), ("Machinery", "41", "—", "5602 / 1502"),
           ("Vehicles", "12", "70,000", "5603 / 1503"), ("Computers & intangibles", "72", "—", "5604 / 1504")],
          aligns={1: "r", 2: "r"})
    dx = CX + half + 10
    panel_header(d, dx, ry, half, "Ethiopian Tax Classes (seeded)", color=NAV_BG)
    table(d, dx, ry + 26, ["Class", "Method", "Rate", "Examples"], [100, 60, 50, half - 210],
          [("Buildings", "SL", "5 %", "factories, offices"), ("Intangibles", "SL", "10 %", "software, licences"),
           ("Computers", "pool", "25 %", "servers, laptops"), ("Other business assets", "pool", "20 %", "machinery, vehicles")])
    save(img, "12_fixed_assets.png")


# ═════════════════════════════════════════════════════════════════════════════
# 13 Report builder
# ═════════════════════════════════════════════════════════════════════════════
def shot_reports():
    img, d = new_canvas(W, H)
    draw_sidebar(d, "Reports")
    draw_topbar(d, "Report Builder — Income by Month", crumb="Home / Reports / Builder")
    lw = 230
    y = 60
    panel_header(d, CX, y, lw, "1 · Data source", color=NAV_BG)
    d.rectangle([(CX, y + 26), (CX + lw, H - 20)], fill=CARD, outline=BORDER)
    sources = ["VAT income", "VAT expenses", "Journal lines", "Payroll runs", "Inventory movements", "Sales orders",
               "Production orders", "Quality inspections", "Guard attendance", "Bank statement lines", "Fixed assets",
               "Approvals", "Payments (mobile money)", "Bids", "Contracts", "Projects"]
    for i, s in enumerate(sources):
        sy = y + 34 + i * 17
        if s == "VAT income":
            d.rectangle([(CX + 4, sy - 3), (CX + lw - 4, sy + 13)], fill=BLUE_BG)
            d.text((CX + 12, sy), "● " + s, fill=BLUE, font=F(8.5, True))
        else:
            d.text((CX + 12, sy), "○ " + s, fill=TEXT, font=F(8.5))
    d.text((CX + 12, H - 60), "28 whitelisted sources", fill=SUBTEXT, font=F(7.5))
    d.text((CX + 12, H - 46), "company scope always enforced", fill=SUBTEXT, font=F(7.5))
    rx = CX + lw + 10
    rw = CW - lw - 10
    panel_header(d, rx, y, rw, "2 · Columns · filters · grouping", color=NAV_BG)
    PH = 98
    d.rectangle([(rx, y + 26), (rx + rw, y + 26 + PH)], fill=CARD, outline=BORDER)
    chips = [("Group by: month", TEAL), ("Sum: gross, vat, net", TEAL), ("Filter: fiscal year 2019 E.C.", BLUE),
             ("Filter: VAT type ≠ exempt", BLUE), ("Sort: month ↑", MUTED), ("Chart: bar", GOLD)]
    cx = rx + 10
    cy = y + 36
    for label, col in chips:
        w = d.textlength(label, F(7.5, True)) + 16
        if cx + w > rx + rw - 10:
            cx = rx + 10
            cy += 22
        d.rounded_rectangle([(cx, cy), (cx + w, cy + 16)], radius=8, fill=col)
        d.text((cx + w / 2, cy + 8), label, fill=WHITE, font=F(7.5, True), anchor="mm")
        cx += w + 6
    bx = rx + 10
    for label, col in [("Preview", TEAL), ("Save", NAV_BG), ("Excel", GREEN), ("PDF", RED), ("Schedule weekly", GOLD)]:
        bx = button(d, bx, y + 26 + PH - 32, label, col)
    py = y + 26 + PH + 10
    panel_header(d, rx, py, rw, "3 · Preview — Income by month · FY 2019 E.C.", right="12 rows")
    months = ["Hamle", "Nehase", "Meskerem", "Tikimt"]
    vals = [2840, 3120, 3650, 3820]
    cols = ["Month (E.C.)", "Gregorian", "Gross (ETB)", "VAT (ETB)", "Net (ETB)"]
    cw = [rw * 0.2, rw * 0.22, rw * 0.2, rw * 0.18, rw * 0.2]
    rows = [("Hamle 2018", "Jul 2026", "2,840,000", "370,435", "2,469,565"), ("Nehase 2018", "Aug 2026", "3,120,000", "406,957", "2,713,043"),
            ("Meskerem 2019", "Sep 2026", "3,650,000", "476,087", "3,173,913"), ("Tikimt 2019", "Oct 2026", "3,820,000", "573,000", "3,247,000")]
    y2 = table(d, rx, py + 26, cols, cw, rows, aligns={2: "r", 3: "r", 4: "r"})
    # bar chart
    chart_y0 = y2 + 12
    chart_h = H - 20 - chart_y0
    d.rectangle([(rx, chart_y0), (rx + rw, H - 20)], fill=CARD, outline=BORDER)
    base = H - 40
    bw = 60
    gap = (rw - 40 - bw * 4) / 3
    for i, (m, v) in enumerate(zip(months, vals)):
        x = rx + 20 + i * (bw + gap)
        h = (v / 4000) * (chart_h - 50)
        d.rectangle([(x, base - h), (x + bw, base)], fill=TEAL)
        d.text((x + bw / 2, base - h - 4), f"{v/1000:.2f}M", fill=TEXT, font=F(7.5, True), anchor="mb")
        d.text((x + bw / 2, base + 4), m, fill=SUBTEXT, font=F(7.5), anchor="ma")
    d.line([(rx + 10, base), (rx + rw - 10, base)], fill=BORDER)
    save(img, "13_report_builder.png")


# ═════════════════════════════════════════════════════════════════════════════
# 14 Production orders
# ═════════════════════════════════════════════════════════════════════════════
def shot_production():
    img, d = new_canvas(W, H)
    draw_sidebar(d, "Production")
    draw_topbar(d, "Production — Manufacturing Orders", crumb="Home / Manufacturing / Orders")
    y = cards_row(d, 60, [
        ("Open MOs", "14", "6 released · 5 planned · 3 confirming", TEAL),
        ("Output Today", "12,400 m", "3 lines · 2 shifts", GREEN),
        ("Scrap Rate", "1.8 %", "target ≤ 2.0 % · copper scrap 212 kg", GOLD),
        ("Line Efficiency", "78 %", "Line 2 downtime 1 h 40 m · die change", BLUE),
    ])
    ty = y + 14
    panel_header(d, CX, ty, CW, "Manufacturing Orders", right="MO numbers are gapless · Planning → Release → Confirmation → Closing")
    cols = ["MO", "Product", "Qty", "Plant / Line", "Sales order", "Start", "Status", "Progress"]
    widths = [100, 190, 70, 110, 96, 70, 66, 70]
    rows = [
        ("MO-2026-000318", "NYY 4×16 mm² · 0.6/1 kV", "4,000 m", "Dukem · Line 1", "SO-2026-0138", "28 Oct", "Released", "72"),
        ("MO-2026-000319", "ABC 3×95+70 mm²", "8,000 m", "Dukem · Line 3", "SO-2026-0140", "30 Oct", "Released", "35"),
        ("MO-2026-000320", "THW 2.5 mm² · red", "25,000 m", "Dukem · Line 2", "stock", "01 Nov", "Released", "58"),
        ("MO-2026-000321", "XLPE 11 kV 3×185 mm²", "2,400 m", "Dukem · MV line", "SO-2026-0142", "05 Nov", "Planned", "0"),
        ("MO-2026-000317", "AAC 50 mm² conductor", "12,000 m", "Dukem · Stranding", "SO-2026-0136", "24 Oct", "Confirmed", "100"),
        ("MO-2026-000316", "NYY 2×6 mm²", "6,000 m", "Dukem · Line 1", "stock", "22 Oct", "Closed", "100"),
    ]
    y2 = table(d, CX, ty + 26, cols, widths, rows, badges={6: status_color}, bars={7: True})
    ry = y2 + 14
    half = (CW - 10) / 2
    panel_header(d, CX, ry, half, "Shop-floor Log — MO-2026-000318 · Line 1 · shift A", color=NAV_BG)
    table(d, CX, ry + 26, ["Hour", "Output (m)", "Scrap (kg)", "Downtime", "Reason"], [50, 70, 70, 60, half - 250],
          [("06–07", "480", "2.1", "—", ""), ("07–08", "510", "1.8", "—", ""), ("08–09", "320", "4.6", "25 min", "die change · planned"),
           ("09–10", "495", "1.9", "—", ""), ("10–11", "502", "2.0", "—", "")], aligns={1: "r", 2: "r"})
    dx = CX + half + 10
    panel_header(d, dx, ry, half, "Materials — MO-2026-000318 (BOM v3)", color=NAV_BG)
    table(d, dx, ry + 26, ["Material", "Planned", "Issued", "Consumed", "Lot"], [120, 60, 60, 66, half - 306],
          [("Copper rod 8 mm", "2,310 kg", "2,310 kg", "1,660 kg", "CU-0922"), ("PVC insulation 70 °C", "640 kg", "640 kg", "455 kg", "PVC-114"),
           ("PVC sheath black", "910 kg", "910 kg", "640 kg", "PVC-109"), ("Drum 1.6 m", "4", "4", "3", "—")],
          aligns={1: "r", 2: "r", 3: "r"})
    save(img, "14_production_orders.png")


# ═════════════════════════════════════════════════════════════════════════════
# 15 Process map
# ═════════════════════════════════════════════════════════════════════════════
def shot_process_map():
    img, d = new_canvas(W, H)
    draw_sidebar(d, "Production")
    draw_topbar(d, "Process Map — SO-2026-0142 · EEU 11 kV cable", crumb="Home / Manufacturing / Process map")
    d.text((CX, 62), "Customer purchase order to delivery — 16 steps, live status per sales order (tender §7.2)",
           fill=SUBTEXT, font=F(9))
    steps = [
        ("1", "Customer PO received", "Commercial", "done"), ("2", "Sales order · 3 approvers", "Commercial", "progress"),
        ("3", "Manufacturing order request", "Commercial", "pending"), ("4", "Technical data sheet", "Engineering", "done"),
        ("5", "Annual raw-material plan", "Planning", "done"), ("6", "Store / purchase requisition", "Property Admin", "progress"),
        ("7", "Procurement & approval", "Procurement", "pending"), ("8", "Quotations & samples", "Procurement", "pending"),
        ("9", "Incoming inspection", "Quality", "pending"), ("10", "Receipt & storage", "Store", "pending"),
        ("11", "Release TDS & MO", "Planning", "pending"), ("12", "Production", "Production", "pending"),
        ("13", "In-process & final inspection", "Quality", "pending"), ("14", "Finished-goods inventory", "Store", "pending"),
        ("15", "Dispatch", "Commercial", "pending"), ("16", "Customer acceptance", "Commercial", "pending"),
    ]
    colors = {"done": GREEN, "progress": GOLD, "pending": MUTED}
    cols_n = 4
    bw = (CW - 30) / cols_n
    bh = 88
    for i, (no, title, owner, st) in enumerate(steps):
        r, c = divmod(i, cols_n)
        x = CX + c * (bw + 10)
        y = 84 + r * (bh + 14)
        d.rectangle([(x, y), (x + bw, y + bh)], fill=CARD, outline=colors[st], width=1.5 if st != "pending" else 1)
        d.rectangle([(x, y), (x + bw, y + 5)], fill=colors[st])
        d.ellipse([(x + 10, y + 16), (x + 32, y + 38)], fill=colors[st])
        d.text((x + 21, y + 27), no, fill=WHITE, font=F(9, True), anchor="mm")
        d.text((x + 40, y + 16), d.fit(title, F(9, True), bw - 50), fill=TEXT, font=F(9, True))
        d.text((x + 40, y + 31), owner, fill=SUBTEXT, font=F(7.5))
        lab = {"done": "completed", "progress": "in progress", "pending": "waiting"}[st]
        badge(d, x + 10, y + bh - 24, lab, colors[st])
        if st == "progress":
            d.text((x + bw - 10, y + bh - 17), "2 of 3 approvals", fill=SUBTEXT, font=F(7.5), anchor="rm")
        # arrow to next
        if c < cols_n - 1:
            ax = x + bw
            d.polygon([(ax + 2, y + bh / 2 - 5), (ax + 9, y + bh / 2), (ax + 2, y + bh / 2 + 5)], fill=BORDER)
    ly = 84 + 4 * (bh + 14) + 2
    d.rectangle([(CX, ly), (CX + CW, ly + 36)], fill=CARD, outline=BORDER)
    lx = CX + 12
    for lab, col in [("completed", GREEN), ("in progress", GOLD), ("waiting", MUTED)]:
        d.ellipse([(lx, ly + 14), (lx + 9, ly + 23)], fill=col)
        d.text((lx + 14, ly + 18), lab, fill=TEXT, font=F(8), anchor="lm")
        lx += 90
    d.text((CX + CW - 12, ly + 18), "Each step links to its owning module · status recomputed from live records", fill=SUBTEXT, font=F(8), anchor="rm")
    save(img, "15_process_map.png")


# ═════════════════════════════════════════════════════════════════════════════
# 16 Quality — inspections + SPC
# ═════════════════════════════════════════════════════════════════════════════
def shot_quality():
    img, d = new_canvas(W, H)
    draw_sidebar(d, "Quality")
    draw_topbar(d, "Quality — Inspections & SPC", crumb="Home / Quality / Final inspection")
    y = cards_row(d, 60, [
        ("Inspections · 30 days", "212", "RM 64 · in-process 98 · final 50", TEAL),
        ("First-pass Yield", "97.2 %", "6 NCRs raised automatically", GREEN),
        ("Calibration", "2 due soon", "1 expired · 38 valid", GOLD),
        ("Open CAPA", "4", "1 overdue · 2 awaiting approval", RED),
    ])
    ty = y + 14
    half = (CW - 10) / 2 + 60
    panel_header(d, CX, ty, half, "Final Product Inspection — MO-2026-000317 · AAC 50 mm²")
    cols = ["Parameter", "Spec (IEC 61089)", "Measured", "Result"]
    widths = [150, 130, 90, half - 370]
    rows = [("Conductor diameter", "9.00 ± 0.09 mm", "9.03 mm", "Pass"), ("DC resistance 20 °C", "≤ 0.5419 Ω/km", "0.5380 Ω/km", "Pass"),
            ("Tensile strength", "≥ 8.10 kN", "8.42 kN", "Pass"), ("Lay ratio · outer layer", "10 – 14", "12.1", "Pass"),
            ("Surface finish", "no scratches", "minor marks", "Fail"), ("Drum length", "1,000 m ± 1 %", "1,004 m", "Pass")]
    y2 = table(d, CX, ty + 26, cols, widths, rows, badges={3: status_color})
    badge(d, CX, y2 + 8, "NCR-2026-0042 raised · disposition: rework", RED)
    badge(d, CX + 250, y2 + 8, "Certificate of Analysis COA-0317", GREEN)
    # SPC chart on right
    rx = CX + half + 10
    rw = CW - half - 10
    panel_header(d, rx, ty, rw, "SPC — Insulation thickness (mm)", color=NAV_BG)
    cy0 = ty + 26
    ch = y2 + 30 - cy0
    d.rectangle([(rx, cy0), (rx + rw, cy0 + ch)], fill=CARD, outline=BORDER)
    pts = [0.72, 0.74, 0.71, 0.73, 0.75, 0.72, 0.70, 0.73, 0.74, 0.72, 0.77, 0.73, 0.71, 0.72, 0.74]
    lo, hi = 0.64, 0.82
    px0, px1 = rx + 36, rx + rw - 10
    py0, py1 = cy0 + 14, cy0 + ch - 22

    def Y(v):
        return py1 - (v - lo) / (hi - lo) * (py1 - py0)

    for v, lab, col in [(0.78, "UCL 0.78", RED), (0.73, "CL 0.73", GREEN), (0.68, "LCL 0.68", RED)]:
        d.line([(px0, Y(v)), (px1, Y(v))], fill=col, width=1)
        d.text((rx + 4, Y(v)), lab, fill=col, font=F(6.5, True), anchor="lm")
    n = len(pts)
    poly = [(px0 + i * (px1 - px0) / (n - 1), Y(v)) for i, v in enumerate(pts)]
    d.line(poly, fill=TEAL, width=2)
    for (x, yv), v in zip(poly, pts):
        d.ellipse([(x - 3, yv - 3), (x + 3, yv + 3)], fill=RED if v > 0.76 else TEAL)
    d.text((px0, py1 + 6), "lot 1 … 15 · Cp 1.41 · Cpk 1.33 · one point above UCL (lot 11)", fill=SUBTEXT, font=F(7.5))
    # bottom: calibration + CAPA
    by = y2 + 30
    panel_header(d, CX, by, (CW - 10) / 2, "Calibration Register", color=NAV_BG)
    table(d, CX, by + 26, ["Equipment", "Last", "Due", "Status"], [150, 70, 70, (CW - 10) / 2 - 290],
          [("Micrometer 0–25 mm · QC-07", "2026-05-10", "2026-11-10", "Due soon"), ("Resistance bridge · QC-12", "2025-10-01", "2026-10-01", "Expired"),
           ("Tensile tester 50 kN · QC-03", "2026-08-14", "2027-08-14", "Valid")], badges={3: status_color})
    dx = CX + (CW - 10) / 2 + 10
    panel_header(d, dx, by, (CW - 10) / 2, "CAPA & NCR", color=NAV_BG)
    table(d, dx, by + 26, ["Ref", "Source", "Owner", "Due", "Status"], [78, 116, 62, 50, (CW - 10) / 2 - 306],
          [("CAPA-0031", "NCR-0042 · surface marks", "Dawit W.", "01 Nov", "Overdue"), ("CAPA-0030", "Complaint · EEU drum", "Marta H.", "15 Nov", "In progress"),
           ("NCR-0043", "RM inspection · PVC lot", "QC", "—", "Open")], badges={4: status_color})
    save(img, "16_quality_spc.png")


# ═════════════════════════════════════════════════════════════════════════════
# 17 Commercial pipeline
# ═════════════════════════════════════════════════════════════════════════════
def shot_commercial():
    img, d = new_canvas(W, H)
    draw_sidebar(d, "Commercial")
    draw_topbar(d, "Commercial — Sales Orders", crumb="Home / Commercial / Sales orders")
    y = cards_row(d, 60, [
        ("Proformas · 30 days", "23", "ETB 96.4M quoted", TEAL),
        ("Sales Orders", "11", "3 awaiting approval · 6 in production", GOLD),
        ("Dispatched", "8", "delivery instructions closed", GREEN),
        ("Receivables", "ETB 9.8M", "2 customers over credit limit", RED),
    ])
    ty = y + 14
    panel_header(d, CX, ty, CW, "Order-to-Cash Pipeline", right="proforma → SO (3 approvers) → MO request → DI → dispatch → invoice → receipt")
    cols = ["SO", "Customer", "Products", "Amount (ETB)", "Approvals", "Credit", "Stage", "MO", "Invoice"]
    widths = [96, 150, 150, 90, 70, 56, 76, 48, 36]
    rows = [
        ("SO-2026-0142", "Ethiopian Electric Utility", "XLPE 11 kV 3×185 · 2,400 m", "48,500,000", "2 / 3", "OK", "Awaiting", "—", ""),
        ("SO-2026-0140", "EEU Region 4", "ABC 3×95+70 · 8,000 m", "21,200,000", "3 / 3", "OK", "In progress", "319", ""),
        ("SO-2026-0138", "Hiwot Trading PLC", "NYY 4×16 · 4,000 m", "2,580,000", "3 / 3", "Over", "In progress", "318", ""),
        ("SO-2026-0136", "Selam Electric", "AAC 50 · 12,000 m", "4,944,000", "3 / 3", "OK", "Delivered", "317", "742"),
        ("SO-2026-0133", "Djibouti Power", "ABC 3×70 · 15,000 m", "6,180,000", "3 / 3", "OK", "Paid", "312", "735"),
        ("SO-2026-0131", "Kaleb PLC", "THW 2.5 · 25,000 m", "612,500", "3 / 3", "OK", "Paid", "stock", "731"),
    ]
    table(d, CX, ty + 26, cols, widths, rows,
          badges={5: lambda v: GREEN if v == "OK" else RED, 6: lambda v: {"Awaiting": GOLD, "In progress": BLUE, "Delivered": TEAL, "Paid": GREEN}.get(v, SUBTEXT)},
          aligns={3: "r"})
    ry = ty + 26 + 22 + 6 * 20 + 14
    third = (CW - 20) / 3
    panel_header(d, CX, ry, third, "Credit Control", color=NAV_BG)
    table(d, CX, ry + 26, ["Customer", "Limit", "Exposure"], [third * 0.46, third * 0.27, third * 0.27],
          [("Hiwot Trading", "2.0M", "2.58M"), ("Kaleb PLC", "1.0M", "0.61M"), ("Selam Electric", "6.0M", "4.94M")], aligns={1: "r", 2: "r"})
    x2 = CX + third + 10
    panel_header(d, x2, ry, third, "Forecast vs Actual · Tikimt", color=NAV_BG)
    table(d, x2, ry + 26, ["Territory", "Forecast", "Actual"], [third * 0.4, third * 0.3, third * 0.3],
          [("Addis Ababa", "38.0M", "41.2M"), ("Oromia", "22.0M", "19.8M"), ("Export", "8.0M", "6.2M")], aligns={1: "r", 2: "r"})
    x3 = x2 + third + 10
    panel_header(d, x3, ry, third, "Marketing — campaigns & leads", color=NAV_BG)
    table(d, x3, ry + 26, ["Campaign", "Leads", "Won"], [third * 0.5, third * 0.25, third * 0.25],
          [("Power Africa expo", "34", "6"), ("EEU framework", "12", "4"), ("Telegram promo", "58", "9")], aligns={1: "r", 2: "r"})
    save(img, "17_commercial_pipeline.png")


# ═════════════════════════════════════════════════════════════════════════════
# 18 Security operations — deployment + roster
# ═════════════════════════════════════════════════════════════════════════════
def shot_secops():
    img, d = new_canvas(W, H)
    draw_sidebar(d, "Security Ops", user="ops_manager  |  Lion Guard Services PLC")
    draw_topbar(d, "Security Operations — Deployment Dashboard", crumb="Home / Security Ops / Deployment")
    y = cards_row(d, 60, [
        ("Posts Uncovered Today", "2", "Bole branch · night · Kality depot · day", RED),
        ("Guards on Duty", "184", "of 191 rostered · 96 %", GREEN),
        ("Absences / Late", "5 / 3", "no-shows marked 06:00 · supervisors notified", GOLD),
        ("Expiring Documents", "7", "4 licences · 3 firearm permits · within 30 days", BLUE),
    ])
    ty = y + 14
    panel_header(d, CX, ty, CW, "Weekly Roster — Zemen Bank HQ · week 44", right="posts × days × shifts · published 31 Oct")
    days = ["Post / Shift", "Mon 02", "Tue 03", "Wed 04", "Thu 05", "Fri 06", "Sat 07", "Sun 08"]
    widths = [140] + [(CW - 140) / 7] * 7
    roster = [
        ("Main gate · Day", "KL", "KL", "KL", "KL", "KL", "AB", "AB"),
        ("Main gate · Night", "TM", "TM", "TM", "—", "TM", "TM", "TM"),
        ("Lobby · Day", "SG", "SG", "SG", "SG", "SG", "RF", "RF"),
        ("Lobby · Night", "YD", "YD", "YD", "YD", "YD", "YD", "YD"),
        ("Car park · Day", "MD", "MD", "HA", "HA", "HA", "MD", "MD"),
        ("ATM · Night (armed)", "BG", "BG", "BG", "BG", "BG", "BG", "BG"),
    ]
    cx = CX
    for col, w in zip(days, widths):
        d.rectangle([(cx, ty + 26), (cx + w, ty + 48)], fill=TABLE_H)
        d.text((cx + w / 2 if col != days[0] else cx + 6, ty + 37), col, fill=WHITE, font=F(8, True), anchor="mm" if col != days[0] else "lm")
        cx += w
    ry = ty + 48
    for i, row in enumerate(roster):
        cx = CX
        for j, (cell, w) in enumerate(zip(row, widths)):
            bg = TABLE_A if i % 2 == 0 else CARD
            if cell == "—":
                bg = RED_BG
            d.rectangle([(cx, ry), (cx + w, ry + 24)], fill=bg, outline=BORDER)
            if j == 0:
                d.text((cx + 6, ry + 12), cell, fill=TEXT, font=F(8, True), anchor="lm")
            elif cell == "—":
                badge(d, cx + w / 2 - 36, ry + 5, "UNCOVERED", RED)
            else:
                col = GREEN if (i + j) % 7 else GOLD
                d.ellipse([(cx + w / 2 - 11, ry + 2), (cx + w / 2 + 11, ry + 22)], fill=col)
                d.text((cx + w / 2, ry + 12), cell, fill=WHITE, font=F(7.5, True), anchor="mm")
            cx += w
        ry += 24
    by = ry + 14
    half = (CW - 10) / 2
    panel_header(d, CX, by, half, "Attendance Today — Zemen Bank HQ", color=NAV_BG, right="GPS check-in · Telegram")
    table(d, CX, by + 26, ["Guard", "Post", "In", "Out", "Hours", "Status"], [110, 90, 44, 44, 44, half - 332],
          [("Kebede Lemma", "Main gate · Day", "05:52", "—", "—", "Present"), ("Tesfaye M.", "Main gate · Night", "—", "—", "—", "Absent"),
           ("Sara Girma", "Lobby · Day", "06:18", "—", "—", "Late"), ("Biruk G. (armed)", "ATM · Night", "17:55", "06:02", "12.1", "Present")],
          badges={5: status_color})
    dx = CX + half + 10
    panel_header(d, dx, by, half, "Payroll Feed — October 2026 (excerpt)", color=NAV_BG, right="→ Payroll import layout")
    table(d, dx, by + 26, ["Guard", "Days", "Night h", "OT h", "Night allow.", "OT pay"], [110, 40, 54, 44, 80, half - 328],
          [("Kebede Lemma", "26", "0", "14", "0", "1,128"), ("Yonas D.", "27", "324", "18", "3,240", "2,268"),
           ("Biruk G.", "26", "312", "22", "3,120", "3,056"), ("Total · 191 guards", "4,842", "28,140", "2,310", "281,400", "312,660")],
          aligns={1: "r", 2: "r", 3: "r", 4: "r", 5: "r"})
    save(img, "18_security_ops.png")


# ═════════════════════════════════════════════════════════════════════════════
# 19 Bank reconciliation workbench
# ═════════════════════════════════════════════════════════════════════════════
def shot_bank():
    img, d = new_canvas(W, H)
    draw_sidebar(d, "Bank Reconciliation")
    draw_topbar(d, "Bank Reconciliation — Awash Bank · 013201…", crumb="Home / Bank / Workbench")
    y = cards_row(d, 60, [
        ("Statement Balance", "ETB 4,812,350.00", "31 Oct 2026 · 184 lines imported", TEAL),
        ("Ledger Balance", "ETB 4,698,100.00", "1002 · Awash Bank", NAV_BG),
        ("Outstanding Items", "ETB 114,250.00", "2 deposits in transit · 3 unpresented cheques", GOLD),
        ("Difference", "ETB 0.00", "reconciled · ready to close", GREEN),
    ])
    ty = y + 14
    half = (CW - 10) / 2
    panel_header(d, CX, ty, half, "Statement Lines (unmatched first)", right="auto-match: amount · date ± 3 d · reference")
    cols = ["Date", "Description", "Debit", "Credit", "Match"]
    widths = [60, half - 60 - 70 - 70 - 70, 70, 70, 70]
    rows = [("31 Oct", "CHQ 004512 · Metal & Eng.", "1,097,600", "", "Matched"), ("31 Oct", "Bank charges · October", "1,250", "", "Adjust"),
            ("30 Oct", "TT in · Djibouti Power", "", "6,180,000", "Matched"), ("30 Oct", "Interest credit", "", "4,820", "Adjust"),
            ("29 Oct", "Deposit · cash sales Bole", "", "48,300", "Matched"), ("28 Oct", "CHQ 004509 · Selam Transport", "84,000", "", "Matched"),
            ("27 Oct", "RTGS in · EEU advance", "", "9,700,000", "Matched"), ("24 Oct", "POS settlement 2219", "", "12,650", "Unmatched")]
    table(d, CX, ty + 26, cols, widths, rows, aligns={2: "r", 3: "r"},
          badges={4: lambda v: {"Matched": GREEN, "Adjust": BLUE, "Unmatched": RED}.get(v, SUBTEXT)})
    dx = CX + half + 10
    panel_header(d, dx, ty, half, "Ledger Lines · 1002 Awash Bank", right="journal lines never altered")
    cols2 = ["Date", "Journal", "Debit", "Credit", "Status"]
    widths2 = [60, half - 60 - 70 - 70 - 80, 70, 70, 80]
    rows2 = [("31 Oct", "JE-11842 · supplier payment", "", "1,097,600", "Reconciled"), ("30 Oct", "JE-11839 · receipt Djibouti Power", "6,180,000", "", "Reconciled"),
             ("29 Oct", "JE-11835 · cash deposit", "48,300", "", "Reconciled"), ("28 Oct", "JE-11830 · transport", "", "84,000", "Reconciled"),
             ("27 Oct", "JE-11822 · EEU advance", "9,700,000", "", "Reconciled"), ("31 Oct", "JE-11851 · CHQ 004515 · fuel", "", "36,000", "Outstanding"),
             ("31 Oct", "JE-11852 · deposit in transit", "78,250", "", "Outstanding"), ("31 Oct", "ADJ-0041 · bank charges + interest", "4,820", "1,250", "Posted")]
    y2 = table(d, dx, ty + 26, cols2, widths2, rows2, aligns={2: "r", 3: "r"},
               badges={4: lambda v: {"Reconciled": GREEN, "Outstanding": GOLD, "Posted": BLUE}.get(v, SUBTEXT)})
    sy = y2 + 14
    panel_header(d, CX, sy, CW, "Reconciliation Statement — 31 October 2026", color=NAV_BG)
    d.rectangle([(CX, sy + 26), (CX + CW, sy + 26 + 60)], fill=CARD, outline=BORDER)
    items = [("Balance per bank statement", "4,812,350.00"), ("+ deposits in transit", "78,250.00"), ("− unpresented cheques", "(192,500.00)"),
             ("= adjusted bank balance", "4,698,100.00"), ("Balance per ledger (after adjustments)", "4,698,100.00"), ("Difference", "0.00")]
    colw = CW / 3
    for i, (k, v) in enumerate(items):
        r, c = divmod(i, 3)
        x = CX + c * colw + 12
        yy = sy + 36 + r * 26
        d.text((x, yy), k, fill=SUBTEXT, font=F(8))
        d.text((x + colw - 24, yy), v, fill=GREEN if k == "Difference" else TEXT, font=F(9, True), anchor="ra")
    save(img, "19_bank_reconciliation.png")


# ═════════════════════════════════════════════════════════════════════════════
# 20 Customer portal (public layout, mobile-first)
# ═════════════════════════════════════════════════════════════════════════════
def shot_portal():
    img, d = new_canvas(W, H, bg=(232, 237, 243))
    # phone frame left, desktop card right
    d.rectangle([(0, 0), (W, 52)], fill=NAV_BG)
    d.text((24, 16), "Addis Cable Industries PLC — Customer Portal", fill=WHITE, font=F(13, True))
    d.text((W - 24, 26), "Hiwot Trading PLC  ·  portal user  ·  Sign out", fill=(190, 215, 235), font=F(8.5), anchor="rm")
    # phone
    px, py, pw, ph = 40, 80, 250, 520
    d.rounded_rectangle([(px, py), (px + pw, py + ph)], radius=22, fill=(20, 24, 32))
    d.rounded_rectangle([(px + 10, py + 14), (px + pw - 10, py + ph - 14)], radius=14, fill=WHITE)
    d.rectangle([(px + 10, py + 14), (px + pw - 10, py + 52)], fill=TEAL)
    d.text((px + 24, py + 27), "My invoices", fill=WHITE, font=F(11, True))
    d.text((px + pw - 24, py + 33), "EN | አማ", fill=WHITE, font=F(7.5), anchor="rm")
    inv = [("INV-2026-000738", "48,300", "Paid · Telebirr"), ("INV-2026-000724", "2,580,000", "Due 15 Nov"),
           ("INV-2026-000701", "380,000", "Paid"), ("INV-2026-000690", "1,120,000", "Paid")]
    iy = py + 64
    for no, amt, st in inv:
        d.rounded_rectangle([(px + 20, iy), (px + pw - 20, iy + 56)], radius=8, fill=LIGHT, outline=BORDER)
        d.text((px + 30, iy + 10), no, fill=TEXT, font=F(8.5, True))
        d.text((px + 30, iy + 28), "ETB " + amt, fill=TEAL, font=F(10, True))
        badge(d, px + pw - 30 - d.textlength(st, F(7, True)) - 12, iy + 10, st, GREEN if "Paid" in st else GOLD)
        iy += 64
    d.rounded_rectangle([(px + 20, iy + 6), (px + pw - 20, iy + 34)], radius=8, fill=TEAL)
    d.text((px + pw / 2, iy + 20), "Open a support ticket", fill=WHITE, font=F(9, True), anchor="mm")
    tabs = ["Invoices", "CPOs", "Projects", "Tickets"]
    tx = px + 20
    for i, t in enumerate(tabs):
        d.text((tx + i * 56 + 20, py + ph - 34), t, fill=TEAL if i == 0 else SUBTEXT, font=F(7.5, i == 0), anchor="mm")
    # desktop: supplier side
    dx = 330
    dw = W - dx - 40
    d.rectangle([(dx, 80), (dx + dw, 600)], fill=WHITE, outline=BORDER)
    d.rectangle([(dx, 80), (dx + dw, 112)], fill=LIGHT)
    d.text((dx + 16, 90), "Supplier view — Metal & Engineering Corporation", fill=TEXT, font=F(11, True))
    badge(d, dx + dw - 150, 89, "scoped to own TIN · 0009876543", BLUE)
    y = 124
    y = cards_row(d, y, [("Open purchase orders", "3", "ETB 24.7M", TEAL), ("Payments received · 30 d", "ETB 1,097,600", "1 payment", GREEN),
                         ("RFQ invitations", "2", "1 response due 05 Nov", GOLD)], x=dx + 16, total_w=dw - 32, h=64)
    panel_header(d, dx + 16, y + 14, dw - 32, "Purchase Orders", color=NAV_BG)
    table(d, dx + 16, y + 40, ["PO", "Items", "Amount (ETB)", "Delivery", "Status"], [100, 200, 100, 90, dw - 32 - 490],
          [("PO-2026-0410", "Copper rod 8 mm · 20 t", "23,600,000", "20 Nov 2026", "Approved"), ("PO-2026-0398", "Steel drums 1.6 m · 40", "680,000", "08 Nov 2026", "Partial"),
           ("PO-2026-0391", "Aluminium rod 9.5 mm · 2 t", "420,000", "delivered", "Paid")], badges={4: status_color}, aligns={2: "r"})
    yy = y + 40 + 22 + 3 * 20 + 14
    panel_header(d, dx + 16, yy, dw - 32, "RFQ-2026-017 · XLPE compound 20 t — your response", color=NAV_BG)
    d.rectangle([(dx + 16, yy + 26), (dx + dw - 16, yy + 26 + 92)], fill=LIGHT, outline=BORDER)
    fields = [("Unit price (ETB/kg)", "305.00"), ("Lead time", "21 days"), ("Validity", "30 days"), ("Attachment", "quotation_xlpe.pdf · 420 KB")]
    for i, (k, v) in enumerate(fields):
        r, c = divmod(i, 2)
        x = dx + 28 + c * ((dw - 56) / 2)
        d.text((x, yy + 36 + r * 36), k, fill=SUBTEXT, font=F(7.5))
        d.rectangle([(x, yy + 48 + r * 36), (x + (dw - 56) / 2 - 20, yy + 66 + r * 36)], fill=WHITE, outline=BORDER)
        d.text((x + 6, yy + 57 + r * 36), v, fill=TEXT, font=F(8), anchor="lm")
    button(d, dx + dw - 16 - 130, yy + 26 + 92 + 10, "Submit response", TEAL, 130)
    d.text((dx + 16, yy + 26 + 92 + 22), "Separate portal identity · own session, CSRF token and rate limiter · invite-only",
           fill=SUBTEXT, font=F(7.5), anchor="lm")
    save(img, "20_customer_portal.png")


# ═════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    print(f"Generating UI screens at {SCALE}x ({W*SCALE}x{H*SCALE}) …")
    for fn in (shot_dashboard, shot_payroll, shot_vat, shot_letters, shot_inventory, shot_siem, shot_bids,
               shot_amharic, shot_erca, shot_payments, shot_approvals, shot_fixed_assets, shot_reports,
               shot_production, shot_process_map, shot_quality, shot_commercial, shot_secops, shot_bank, shot_portal):
        fn()
    print(f"Done — saved to {OUT_DIR}/")
