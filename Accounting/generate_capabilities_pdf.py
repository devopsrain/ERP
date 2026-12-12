"""
Generate a professional Technical Capabilities PDF for the
Ethiopian Business Management System.
"""
import os
from datetime import date
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, PageBreak, KeepTogether, Image as RLImage
)
from reportlab.platypus.flowables import HRFlowable

SCREENSHOTS_DIR = os.path.join(os.path.dirname(__file__), "screenshots_temp")

# ── Colour palette ────────────────────────────────────────────────────────────
C_NAVY    = colors.HexColor("#1a3a5c")
C_TEAL    = colors.HexColor("#0d7377")
C_GOLD    = colors.HexColor("#f0a500")
C_LIGHT   = colors.HexColor("#f5f7fa")
C_BORDER  = colors.HexColor("#d0d8e4")
C_TEXT    = colors.HexColor("#1e2d3d")
C_SUBTEXT = colors.HexColor("#4a5568")
C_GREEN   = colors.HexColor("#38a169")
C_RED     = colors.HexColor("#e53e3e")
C_WHITE   = colors.white

W, H = A4
MARGIN = 20 * mm

# ── Page numbering callback ───────────────────────────────────────────────────
def _footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(C_SUBTEXT)
    canvas.drawString(MARGIN, 10 * mm,
        "Ethiopian Business Management System — Technical Capabilities")
    canvas.drawRightString(W - MARGIN, 10 * mm,
        f"Page {doc.page}  |  Prepared for prospective clients  |  {date.today().strftime('%B %d, %Y')}")
    canvas.setStrokeColor(C_BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(MARGIN, 12 * mm, W - MARGIN, 12 * mm)
    canvas.restoreState()

def _cover_page(canvas, doc):
    """Full-bleed cover page drawn before the first flowable."""
    # Already called on page 1 by onFirstPage; skip if past page 1
    pass

# ── Style factory ─────────────────────────────────────────────────────────────
base = getSampleStyleSheet()

def S(name, **kw):
    return ParagraphStyle(name, **kw)

sTitleCover = S("TitleCover",
    fontName="Helvetica-Bold", fontSize=28, textColor=C_WHITE,
    alignment=TA_CENTER, spaceAfter=6)
sSubCover = S("SubCover",
    fontName="Helvetica", fontSize=13, textColor=colors.HexColor("#c8d8e8"),
    alignment=TA_CENTER, spaceAfter=4)
sH1 = S("H1",
    fontName="Helvetica-Bold", fontSize=15, textColor=C_NAVY,
    spaceBefore=10, spaceAfter=4, leading=20)
sH2 = S("H2",
    fontName="Helvetica-Bold", fontSize=11, textColor=C_TEAL,
    spaceBefore=8, spaceAfter=3, leading=15)
sH3 = S("H3",
    fontName="Helvetica-Bold", fontSize=9.5, textColor=C_TEXT,
    spaceBefore=4, spaceAfter=2, leading=13)
sBody = S("Body",
    fontName="Helvetica", fontSize=9, textColor=C_TEXT,
    spaceBefore=2, spaceAfter=2, leading=13, alignment=TA_JUSTIFY)
sBullet = S("Bullet",
    fontName="Helvetica", fontSize=9, textColor=C_TEXT,
    leftIndent=10, bulletIndent=0, spaceBefore=1, spaceAfter=1,
    leading=13, bulletFontName="Helvetica", bulletFontSize=9)
sCell = S("Cell",
    fontName="Helvetica", fontSize=8.5, textColor=C_TEXT, leading=11)
sCellBold = S("CellBold",
    fontName="Helvetica-Bold", fontSize=8.5, textColor=C_NAVY, leading=11)
sCellHead = S("CellHead",
    fontName="Helvetica-Bold", fontSize=8.5, textColor=C_WHITE, leading=11)
sTag = S("Tag",
    fontName="Helvetica-Bold", fontSize=7.5, textColor=C_TEAL,
    alignment=TA_CENTER)
sNote = S("Note",
    fontName="Helvetica-Oblique", fontSize=8, textColor=C_SUBTEXT,
    leading=11, spaceBefore=2)

CW = W - 2 * MARGIN  # content width

# ── Helper builders ───────────────────────────────────────────────────────────
def hr(color=C_BORDER, thickness=0.5):
    return HRFlowable(width="100%", thickness=thickness, color=color,
                      spaceAfter=4, spaceBefore=2)

def section_header(text, icon="■"):
    return [
        Spacer(1, 4 * mm),
        Table(
            [[Paragraph(f"{icon}  {text}", S("SH",
                fontName="Helvetica-Bold", fontSize=13,
                textColor=C_WHITE, leading=16))]],
            colWidths=[CW],
            style=TableStyle([
                ("BACKGROUND", (0,0), (-1,-1), C_NAVY),
                ("TOPPADDING",    (0,0), (-1,-1), 7),
                ("BOTTOMPADDING", (0,0), (-1,-1), 7),
                ("LEFTPADDING",   (0,0), (-1,-1), 10),
                ("ROUNDEDCORNERS", [3]),
            ])
        ),
        Spacer(1, 3 * mm),
    ]

def module_card(title, prefix, description, features, tech_notes=None):
    """Build a styled module card as a Table."""
    rows = []

    # Header row
    header_text = f"<b>{title}</b>   <font color='#{C_TEAL.hexval()[2:]}' size=8>{prefix}</font>"
    rows.append([Paragraph(header_text, S("MH",
        fontName="Helvetica-Bold", fontSize=10.5,
        textColor=C_WHITE, leading=14))])

    # Description
    rows.append([Paragraph(description, S("MD",
        fontName="Helvetica", fontSize=9,
        textColor=colors.HexColor("#e8f4f8"), leading=12))])

    # Features
    feat_items = []
    for f in features:
        feat_items.append(Paragraph(f"• &nbsp;{f}", S("MF",
            fontName="Helvetica", fontSize=8.5,
            textColor=C_TEXT, leading=12)))

    feat_table = Table(
        [[fi] for fi in feat_items],
        colWidths=[CW - 20],
        style=TableStyle([
            ("BACKGROUND", (0,0), (-1,-1), C_LIGHT),
            ("TOPPADDING",    (0,0), (-1,-1), 2),
            ("BOTTOMPADDING", (0,0), (-1,-1), 2),
            ("LEFTPADDING",   (0,0), (-1,-1), 8),
        ])
    )
    rows.append([feat_table])

    if tech_notes:
        rows.append([Paragraph(f"<i>Technical notes: {tech_notes}</i>", sNote)])

    outer = Table(rows, colWidths=[CW],
        style=TableStyle([
            ("BACKGROUND",    (0,0), (0,0), C_TEAL),
            ("BACKGROUND",    (0,1), (0,1), colors.HexColor("#1a6e72")),
            ("BACKGROUND",    (0,2), (-1,-1), C_LIGHT),
            ("TOPPADDING",    (0,0), (-1,-1), 6),
            ("BOTTOMPADDING", (0,0), (-1,-1), 4),
            ("LEFTPADDING",   (0,0), (-1,-1), 10),
            ("RIGHTPADDING",  (0,0), (-1,-1), 10),
            ("BOX",           (0,0), (-1,-1), 1, C_BORDER),
            ("ROWBACKGROUNDS",(0,2), (-1,-1), [C_LIGHT]),
        ])
    )
    return KeepTogether([outer, Spacer(1, 4 * mm)])

def feature_table(headers, rows_data, col_widths=None):
    """Generic two-or-three column table."""
    if col_widths is None:
        col_widths = [CW / len(headers)] * len(headers)
    data = [[Paragraph(h, sCellHead) for h in headers]]
    for row in rows_data:
        data.append([Paragraph(str(c), sCell) for c in row])
    ts = TableStyle([
        ("BACKGROUND",    (0,0), (-1,0), C_NAVY),
        ("TEXTCOLOR",     (0,0), (-1,0), C_WHITE),
        ("FONTNAME",      (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,0), 8.5),
        ("ALIGN",         (0,0), (-1,-1), "LEFT"),
        ("ROWBACKGROUNDS",(0,1), (-1,-1), [C_WHITE, C_LIGHT]),
        ("GRID",          (0,0), (-1,-1), 0.4, C_BORDER),
        ("TOPPADDING",    (0,0), (-1,-1), 4),
        ("BOTTOMPADDING", (0,0), (-1,-1), 4),
        ("LEFTPADDING",   (0,0), (-1,-1), 6),
    ])
    return Table(data, colWidths=col_widths, style=ts, repeatRows=1)

# ── Document build ─────────────────────────────────────────────────────────────
OUT = os.path.join(os.path.dirname(__file__), "EBMS_Technical_Capabilities.pdf")
doc = SimpleDocTemplate(
    OUT, pagesize=A4,
    leftMargin=MARGIN, rightMargin=MARGIN,
    topMargin=MARGIN, bottomMargin=18 * mm,
    title="Ethiopian Business Management System — Technical Capabilities",
    author="EBMS Platform Team",
)

story = []

# ═══════════════════════════════════════════════════════════════════════════════
# COVER PAGE
# ═══════════════════════════════════════════════════════════════════════════════
def cover_page(canvas, doc):
    if doc.page != 1:
        _footer(canvas, doc)
        return
    canvas.saveState()
    # Background gradient rectangle (navy → teal)
    canvas.setFillColor(C_NAVY)
    canvas.rect(0, 0, W, H, fill=1, stroke=0)
    # Accent bar
    canvas.setFillColor(C_GOLD)
    canvas.rect(0, H * 0.38, W, 3, fill=1, stroke=0)
    canvas.setFillColor(C_TEAL)
    canvas.rect(0, H * 0.38 - 6, W, 6, fill=1, stroke=0)

    # Logo text placeholder
    canvas.setFont("Helvetica-Bold", 42)
    canvas.setFillColor(C_GOLD)
    canvas.drawCentredString(W / 2, H * 0.72, "EBMS")

    canvas.setFont("Helvetica", 14)
    canvas.setFillColor(colors.HexColor("#aac8d8"))
    canvas.drawCentredString(W / 2, H * 0.67, "Ethiopian Business Management System")

    canvas.setFont("Helvetica-Bold", 22)
    canvas.setFillColor(C_WHITE)
    canvas.drawCentredString(W / 2, H * 0.54, "Technical Capabilities")
    canvas.setFont("Helvetica-Bold", 16)
    canvas.setFillColor(C_GOLD)
    canvas.drawCentredString(W / 2, H * 0.49, "& Module Reference Guide")

    canvas.setFont("Helvetica", 11)
    canvas.setFillColor(colors.HexColor("#88a8c0"))
    canvas.drawCentredString(W / 2, H * 0.43, f"Version 2.4  ·  {date.today().strftime('%B %Y')}")

    # Left column bottom metadata
    canvas.setFont("Helvetica", 9)
    canvas.setFillColor(colors.HexColor("#c0d8e8"))
    items = [
        ("Platform",    "FastAPI + PostgreSQL 16 + Docker Compose"),
        ("Modules",     "38 fully integrated business modules incl. Manufacturing & Security Operations"),
        ("Deployment",  "On-premises Docker · Nginx TLS · Tailscale VPN"),
        ("Compliance",  "ERCA VAT / withholding forms · Amharic UI · Ethiopian calendar"),
        ("Security",    "OWASP Top-10 hardened · SIEM built-in"),
    ]
    y = H * 0.30
    for label, val in items:
        canvas.setFont("Helvetica-Bold", 9)
        canvas.setFillColor(C_GOLD)
        canvas.drawString(MARGIN + 5, y, f"{label}:")
        canvas.setFont("Helvetica", 9)
        canvas.setFillColor(colors.HexColor("#d0e8f0"))
        canvas.drawString(MARGIN + 65, y, val)
        y -= 14

    canvas.setFont("Helvetica-Oblique", 8)
    canvas.setFillColor(colors.HexColor("#607080"))
    canvas.drawCentredString(W / 2, 18 * mm,
        "Prepared for prospective clients  ·  DevOpsRain Technologies")
    canvas.restoreState()

# Cover page drawn by onFirstPage callback; just push to page 2
story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════════════════════
# TABLE OF CONTENTS (page 2)
# ═══════════════════════════════════════════════════════════════════════════════
story.append(Paragraph("Table of Contents", S("TOC",
    fontName="Helvetica-Bold", fontSize=18, textColor=C_NAVY,
    spaceAfter=6, spaceBefore=4)))
story.append(hr(C_TEAL, 1.5))

toc_entries = [
    ("1", "System Overview",                                    "3"),
    ("2", "Architecture & Technology Stack",                   "4"),
    ("3", "Authentication & User Management",                  "5"),
    ("4", "VAT Portal Module",                                 "6"),
    ("5", "Journal Entry & Chart of Accounts",                 "7"),
    ("6", "Income & Expense Module",                           "8"),
    ("7", "Transaction Management",                            "9"),
    ("8", "Ethiopian Payroll Module",                          "10"),
    ("9", "Inventory Management",                              "11"),
    ("10", "CPO (Cash Payment Order) Module",                  "12"),
    ("11", "Bid Tracker Module",                               "13"),
    ("12", "Letter & E-Signature Module",                      "14"),
    ("13", "SIEM Security Module",                             "15"),
    ("14", "Backup & Archive System",                          "16"),
    ("15", "Version Control Module",                           "16"),
    ("16", "Multi-Company Portal",                             "17"),
    ("17", "Learning Management System (LMS)",                 "18"),
    ("18", "Machinery & Equipment Management",                 "19"),
    ("19", "REST API v1 & v2",                                 "20"),
    ("20", "Subscription Tiers & Licensing",                   "21"),
    ("21", "Security & Compliance",                            "22"),
    ("22", "Deployment & Infrastructure",                      "23"),
    ("23", "Database Schema Reference",                        "24"),
    ("24", "Operations Suite Modules",                         "26"),
    ("25", "Ethiopian-Native, Open Platform & Workflow (v2.2)", "27"),
    ("26", "Manufacturing ERP: Production, Quality, Commercial (v2.3)", "30"),
    ("27", "Security Services: Operations & Bank Reconciliation (v2.4)", "33"),
    ("28", "Integration Map, Background Jobs & Localisation", "35"),
    ("A", "Appendix A — Application Screens (20 figures)", "37"),
    ("B", "Appendix B — Sample Data Sheet", "57"),
]

toc_data = []
for num, title, pg in toc_entries:
    toc_data.append([
        Paragraph(f"<b>{num}.</b>", sCell),
        Paragraph(title, sCell),
    ])
toc_table = Table(toc_data, colWidths=[15 * mm, CW - 15 * mm],
    style=TableStyle([
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [C_WHITE, C_LIGHT]),
        ("GRID",           (0, 0), (-1, -1), 0.3, C_BORDER),
        ("TOPPADDING",     (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING",  (0, 0), (-1, -1), 4),
        ("LEFTPADDING",    (0, 0), (-1, -1), 6),
    ])
)
story.append(toc_table)
story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════════════════════
# 1. SYSTEM OVERVIEW
# ═══════════════════════════════════════════════════════════════════════════════
story += section_header("1. System Overview", "◆")
story.append(Paragraph(
    "The <b>Ethiopian Business Management System (EBMS)</b> is a full-stack "
    "enterprise resource planning platform purpose-built for Ethiopian businesses. "
    "It integrates thirty-eight business modules — financial accounting and Ethiopian tax "
    "compliance, HR and payroll, inventory, procurement, bids and contracts, projects and events, "
    "fixed assets, mobile-money payments, a full manufacturing suite (production, quality, "
    "sales and marketing), customer and supplier portals, integrations and security monitoring — "
    "into one web application in English and Amharic, with the Ethiopian calendar shown beside "
    "every date.",
    sBody))
story.append(Spacer(1, 3 * mm))

overview_data = [
    ["Category",           "Details"],
    ["Platform",           "FastAPI (Python 3.12) · Jinja2 templates · PostgreSQL 16 · Redis sessions"],
    ["Hosting",            "Self-hosted Docker Compose · Nginx TLS reverse proxy · runs on a single server or in the cloud"],
    ["Remote access",      "Tailscale VPN (WireGuard) or HTTPS — the server need not be exposed to the internet"],
    ["Multi-tenancy",      "Per-company isolation: PostgreSQL Row-Level Security on the core tables, company scoping in every module data store (228 tables)"],
    ["Authentication",     "Session cookies · password policy, expiry and history · Bearer tokens and scoped API keys"],
    ["Tax compliance",     "VAT 15 %, withholding rules, monthly VAT return and withholding forms, gapless e-invoice numbering (Ministry of Revenues / ERCA)"],
    ["Languages",          "English and Amharic, switchable per user · Ethiopian calendar with Ethiopian-date entry on every date field"],
    ["Modules",            "38 integrated modules — see the capability matrix below and sections 3–28"],
    ["Industry suites",    "Manufacturing (production, quality, commercial) for cable / process plants · Security Operations for manned-guarding companies"],
    ["Background jobs",    "20 scheduled jobs (depreciation, approvals escalation, webhooks retry, payments matching, report schedules, Telegram digest, production KPIs, quality reminders, credit checks, guard no-shows, payroll feed)"],
    ["Monitoring",         "Uptime Kuma side stack: HTTP, TLS-expiry and backup-heartbeat monitors with alerting"],
    ["Payments",           "Telebirr, CBE Birr, M-Pesa, bank and cash recording with automatic reconciliation"],
    ["Integrations",       "REST API v1/v2 · per-tenant API keys · signed webhooks · Nextcloud documents · Telegram bot"],
    ["Portals",            "Customer and supplier self-service portal with separate secure login"],
    ["Workflow",           "Configurable approval engine (amount bands, sequential approvers, delegation) used across modules"],
    ["Reporting",          "Report builder over 28 data sources, PDF / Excel / CSV, scheduled e-mail delivery"],
    ["Security",           "OWASP Top-10 hardened · CSRF protection · built-in SIEM · nightly backups with optional off-site copy"],
    ["Subscription model", "Starter / Professional / Enterprise tiers, licensed per company"],
]
story.append(feature_table(
    ["Category", "Details"],
    [r[0:2] for r in overview_data[1:]],
    col_widths=[40 * mm, CW - 40 * mm]
))
story.append(PageBreak())

# ── 1.1 Capability matrix: every module on one page ──────────────────────────
story.append(Paragraph("1.1 Capability Matrix — all 38 modules at a glance", sH2))
story.append(Paragraph(
    "Each module is an independent, licensable unit sharing one login, one company context, "
    "one approval engine, one document store and one audit trail.", sBody))
capability_matrix = [
    ["Finance & Tax", "Chart of Accounts · Journal Entries · Income & Expense · Transactions & Flagging · "
                      "VAT Portal · ERCA Tax Forms & E-Invoices · Fixed Assets & Depreciation · "
                      "Financial Statements (balance sheet, cash flow, P&amp;L, cost centres, AR/AP) · "
                      "Mobile Money Payments & Reconciliation · Bank Reconciliation · Forecasting"],
    ["People",       "Ethiopian Payroll (PAYE, pension) · Human Resources (leave, self-service, KPIs, analytics) · "
                     "Learning Management (courses, quizzes, certificates)"],
    ["Operations",   "Inventory Management · Procurement (requisitions, orders, vendors, plans) · "
                     "Cash Payment Orders (CPO) · Bid & Tender Tracker (results, confidential supplier files) · "
                     "Contracts (signed documents, renewals) · Letters & E-Signatures · "
                     "Machinery & Equipment · Project Management · Event Management"],
    ["Manufacturing", "Production (plants, work centres, machines, TDS, BOM, routings, capacity and raw-material "
                      "planning, production orders, shop-floor logs, costing, process map) · "
                      "Quality Management (specifications, inspections, certificates of analysis, calibration, "
                      "complaints, CAPA, NCR, audits, SPC) · Sales & Marketing (proforma, 3-approver sales "
                      "orders, delivery, invoicing, credit limits, returns, commissions, campaigns)"],
    ["Security services", "Security Operations: clients and sites, posts, guard profiles with licence tracking, "
                          "shift rosters, attendance and self check-in, deployment dashboard, kit issue per guard "
                          "and client site, incidents, attendance-to-payroll feed, client billing hours"],
    ["Collaboration", "Communication channels · Management Overview feed · Stakeholders & dividends · "
                      "Approval Engine · Documents on Nextcloud · Report Builder & Scheduled Reports"],
    ["Open platform", "Customer & Supplier Portal · REST API v1/v2 with API keys · Webhooks · Telegram Bot"],
    ["Administration", "Multi-Company Portal & licensing · User Management · SIEM / Security · "
                       "Backup & Archive · Version Control · Amharic / Ethiopian calendar localisation"],
]
story.append(feature_table(
    ["Area", "Modules"],
    capability_matrix,
    col_widths=[32 * mm, CW - 32 * mm]
))
story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════════════════════
# 2. ARCHITECTURE
# ═══════════════════════════════════════════════════════════════════════════════
story += section_header("2. Architecture & Technology Stack", "◆")

story.append(Paragraph("<b>Backend Framework</b>", sH2))
story.append(Paragraph(
    "Built on <b>FastAPI</b> (ASGI) served by <b>Uvicorn</b> behind Nginx. "
    "Each business module is an independent <i>APIRouter</i> registered on startup "
    "via the <code>_reg()</code> factory, ensuring clean separation and safe fallback "
    "if a module fails to load. Starlette middleware layers handle authentication, "
    "CSRF, session management, structured logging, GZip compression, rate-limiting "
    "and audit-trail in a defined stack order.", sBody))

story.append(Paragraph("<b>Data Layer</b>", sH2))
story.append(Paragraph(
    "Primary storage is <b>PostgreSQL 16</b> (containerised, data on a named Docker volume). "
    "The full schema is created idempotently at startup from aws-deployment/init_db.sql, "
    "with incremental changes applied by Alembic migrations. "
    "Row-level security policies enforce per-tenant data isolation at the "
    "database level — even if an application WHERE clause is accidentally omitted. "
    "An async connection pool (<i>asyncpg</i>) handles high-concurrency reads. "
    "Letter / E-Signature module uses JSON file storage for lightweight, "
    "portable document management.", sBody))

arch_data = [
    ["Layer",          "Technology",               "Purpose"],
    ["Web server",     "Nginx 1.27",               "TLS termination (Let's Encrypt), reverse proxy"],
    ["App server",     "Uvicorn (ASGI)",            "Async HTTP server, 2 workers per service"],
    ["Framework",      "FastAPI + Starlette",       "Routing, middleware, dependency injection"],
    ["Templates",      "Jinja2",                   "Server-side HTML rendering"],
    ["Database",       "PostgreSQL 16 (Docker)",    "Primary persistent storage with RLS"],
    ["Cache",          "Redis 7 (Docker)",          "Session store, event bus, rate-limit counters"],
    ["File storage",   "Docker volume (+S3 opt.)",  "Backup archives, DOCX exports, bid documents"],
    ["Background",     "APScheduler + host cron",   "In-app scheduler; nightly DB + data backup via cron"],
    ["Monitoring",     "SIEM + structured JSON logs","Security events, audit trail, Prometheus /metrics"],
    ["Infra",          "Docker Compose",            "6 services: web, api, event-worker, nginx, redis, postgres"],
]
story.append(feature_table(
    ["Layer", "Technology", "Purpose"],
    [r for r in arch_data[1:]],
    col_widths=[35 * mm, 55 * mm, CW - 90 * mm]
))

story.append(Paragraph("<b>Middleware Stack (innermost → outermost)</b>", sH2))
mw_items = [
    "GZip compression — compresses all responses ≥ 1 KB",
    "Session middleware — Redis-backed (cookie fallback)",
    "Rate limiter — SlowAPI enforces per-endpoint limits",
    "Audit trail — logs every successful POST/PUT/PATCH/DELETE to SIEM",
    "CSRF auto-inject — hidden token injected into every HTML form",
    "CSRF validation — validates X-CSRFToken on AJAX/HTMX mutations",
    "Module license check — blocks unlicensed module access per tenant",
    "Company context — sets request.state.company_id for multi-tenancy",
    "Auth gate — validates session or Bearer token on every request",
    "Structured logger — emits one JSON log line per HTTP request",
    "Request-ID tagger — X-Request-ID header on every response",
]
for item in mw_items:
    story.append(Paragraph(f"• {item}", sBullet))
story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════════════════════
# 3. AUTHENTICATION
# ═══════════════════════════════════════════════════════════════════════════════
story += section_header("3. Authentication & User Management", "◆")
story.append(module_card(
    "Authentication System", "/auth/  ·  /company/",
    "Secure multi-tenant login system with role-based access control, "
    "API token generation, and company-context switching.",
    [
        "Username/password login with bcrypt hashing (cost factor 12)",
        "Role-based access: super_admin → admin → manager → user",
        "Per-company multi-tenancy — users belong to one or more companies",
        "Bearer token generation for API / programmatic access",
        "Server-side idle session expiry — 30 minutes by default (SESSION_IDLE_MAX_MINUTES)",
        "Access-denied page with role requirement display",
        "Company registration and company selection portal",
        "CSRF-protected login form with rate-limiting",
        "Session stored in Redis (fallback to signed cookie)",
        "Audit log of every login / logout event in SIEM",
        "No built-in demo or default accounts: the first super-administrator is created from "
        "DEFAULT_ADMIN_USERNAME / DEFAULT_ADMIN_PASSWORD at first start (or a random password logged once), "
        "after which the variables are removed",
        "Account lockout after repeated failures, password history, session rotation on login",
    ],
    tech_notes="Passwords hashed with bcrypt. Sessions use server-side Redis store "
               "with SameSite=Lax cookies. Bearer tokens and API keys are SHA-256 hashed in DB. "
               "Portal users (customers / suppliers) are a separate principal type with their own session."
))

auth_routes = [
    ["Route",                   "Method", "Description"],
    ["/auth/login",             "GET/POST","Login form and authentication"],
    ["/auth/logout",            "GET",     "Invalidate session and redirect to login"],
    ["/auth/register",          "GET/POST","New user self-registration"],
    ["/auth/portal",            "GET",     "User dashboard / module selector"],
    ["/auth/access-denied",     "GET",     "Permission-denied landing page"],
    ["/auth/users",             "GET",     "Admin: list all users (admin+)"],
    ["/auth/api-tokens",        "GET",     "Manage personal API tokens"],
    ["/company/login",          "GET/POST","Company-specific login"],
    ["/company/register",       "GET/POST","Register new company"],
    ["/company/select",         "GET/POST","Switch between companies"],
]
story.append(Spacer(1, 2 * mm))
story.append(feature_table(
    ["Route", "Method", "Description"],
    [r for r in auth_routes[1:]],
    col_widths=[55 * mm, 25 * mm, CW - 80 * mm]
))
story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════════════════════
# 4. VAT PORTAL
# ═══════════════════════════════════════════════════════════════════════════════
story += section_header("4. VAT Portal Module", "◆")
story.append(module_card(
    "VAT Portal", "/vat/",
    "Comprehensive VAT management module aligned with Ethiopian Revenue & Customs "
    "Authority (ERCA) requirements. Handles income, expenses, and capital transactions "
    "with automatic VAT calculation.",
    [
        "Income recording with VAT types: standard (15%), exempt, zero-rated",
        "Expense recording with supplier TIN, receipt number, and VAT breakdown",
        "Capital investment tracking with investor details",
        "Automatic VAT calculation and running VAT liability balance",
        "Financial summary report: total income, expenses, capital, net position",
        "VAT compliance report exportable to Excel",
        "Dashboard with period-based filtering (monthly, quarterly, annual)",
        "Withholding Tax (WHT) support",
        "Gross / Net / VAT split on every record",
        "Created-by tracking for audit trail",
    ],
    tech_notes="VATType enum supports: standard_15, exempt, zero_rated, reverse_charge, "
               "withholding_2, withholding_15, withholding_30. IncomeCategory and ExpenseCategory "
               "enums map to ERCA schedule categories."
))
vat_routes_data = [
    ["/vat/",                  "GET",     "VAT dashboard with totals"],
    ["/vat/income",            "GET",     "Income list with filters"],
    ["/vat/income/add",        "GET/POST","Add new income record"],
    ["/vat/income/<id>",       "GET",     "Income detail view"],
    ["/vat/expenses",          "GET",     "Expense list"],
    ["/vat/expenses/add",      "GET/POST","Add new expense"],
    ["/vat/capital",           "GET",     "Capital transactions list"],
    ["/vat/capital/add",       "GET/POST","Add capital investment"],
    ["/vat/financial-summary", "GET",     "Full financial summary report"],
]
story.append(feature_table(
    ["Route", "Method", "Description"],
    vat_routes_data,
    col_widths=[55 * mm, 25 * mm, CW - 80 * mm]
))
story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════════════════════
# 5. JOURNAL ENTRY & CHART OF ACCOUNTS
# ═══════════════════════════════════════════════════════════════════════════════
story += section_header("5. Journal Entry & Chart of Accounts", "◆")
story.append(module_card(
    "Journal Entry System", "/journal/",
    "Double-entry bookkeeping engine with a structured chart of accounts "
    "supporting multi-level parent/child account hierarchies.",
    [
        "Double-entry journal entries — every debit must equal credit",
        "Multi-line journal entries with any number of debit/credit lines",
        "Account code auto-completion and validation",
        "Journal entry status: draft / posted / reversed",
        "Reference number tracking for external document linkage",
        "Trial balance generation — aggregates all posted entries",
        "General ledger view filterable by account, date, and period",
        "Reversal entries — automatically create offsetting entries",
        "Excel/CSV export of journal entries and trial balance",
        "Created-by audit trail on every entry",
    ],
    tech_notes="Uses the GeneralLedger core class. JournalEntryBuilder pattern "
               "constructs validated entry objects before persistence."
))
story.append(module_card(
    "Chart of Accounts", "/accounts/",
    "Structured account hierarchy following Ethiopian accounting standards, "
    "supporting assets, liabilities, equity, income, and expense account types.",
    [
        "Asset / Liability / Equity / Income / Expense account types",
        "Parent-child account hierarchy (sub-accounts)",
        "Normal balance tracking (debit vs credit)",
        "Current balance maintained in real-time",
        "Import accounts from Excel template",
        "25+ pre-seeded standard Ethiopian chart of accounts",
        "Account activation / deactivation",
        "Account code uniqueness enforced per company",
    ],
    tech_notes="AccountType and AccountSubType enums defined in models/account.py. "
               "Per-company isolation via company_id on every account record."
))
story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════════════════════
# 6. INCOME & EXPENSE
# ═══════════════════════════════════════════════════════════════════════════════
story += section_header("6. Income & Expense Module", "◆")
story.append(module_card(
    "Income & Expense", "/income-expense/",
    "Simplified income and expense tracking separate from the full VAT portal, "
    "designed for day-to-day business operations with automatic tax calculations.",
    [
        "Income recording: client name, TIN, category, gross/net/tax split",
        "Expense recording: supplier, category, deductibility flag, tax breakdown",
        "Real-time profit/loss calculation on dashboard",
        "15% VAT standard rate auto-applied with override option",
        "Monthly salary data automatically pulled from payroll module",
        "One-click creation of standard monthly IT expenses (Internet, Software, Support)",
        "Excel import/export (openpyxl) for bulk data entry",
        "Session-persistent data — restored across browser sessions",
        "Category breakdown charts on dashboard",
        "Filterable by date range, category, and payment method",
    ],
    tech_notes="income_expense_data_store feeds data to both the HTML dashboard "
               "and the /api/v1/export/vat_income endpoint."
))
story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════════════════════
# 7. TRANSACTION MANAGEMENT
# ═══════════════════════════════════════════════════════════════════════════════
story += section_header("7. Transaction Management", "◆")
story.append(module_card(
    "Transaction System", "/transactions/",
    "Bank statement and ledger transaction import, review, and flagging system "
    "for identifying suspicious or out-of-policy transactions.",
    [
        "Bulk Excel/CSV import of bank transactions",
        "Import history log with row count, error count, and batch ID",
        "Transaction flagging: manual flag or auto-flag by rules",
        "Flagged accounts registry — automatically marks transactions from known accounts",
        "Individual-name detection: flags transactions with personal names in description",
        "Review workflow: pending → reviewed with reviewer notes",
        "Counterparty, account code, reference number fields",
        "Debit/credit/balance columns with currency support",
        "Filter by flag status, review status, date range, and account",
        "Export filtered transactions to CSV/XLSX",
        "Per-batch undo: delete all records from an import batch",
    ],
    tech_notes="Bulk import uses pandas for parsing. FlaggedAccounts table persisted "
               "in PostgreSQL. Auto-flag runs on import, not retroactively."
))
story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════════════════════
# 8. PAYROLL
# ═══════════════════════════════════════════════════════════════════════════════
story += section_header("8. Ethiopian Payroll Module", "◆")
story.append(module_card(
    "Ethiopian Payroll", "/payroll/",
    "Full Ethiopian payroll calculation engine compliant with the Ethiopian Income "
    "Tax Proclamation, supporting all statutory deductions and employer contributions.",
    [
        "Ethiopian progressive income tax (PAYE) — 7 tax brackets per proclamation",
        "Pension fund: employee 7% + employer 11% contributions",
        "Overtime calculation: regular overtime, holiday, and weekend rates",
        "Allowances: transport, housing, and other taxable/non-taxable allowances",
        "Net pay and gross pay calculation with full deduction breakdown",
        "Employee master data: name, ID, department, position, bank account, TIN",
        "Date of birth and age tracking",
        "Manager field for org-chart hierarchy",
        "Phone number contact field",
        "Pension number tracking",
        "Work days per month and hours per day configuration",
        "CPO (Cash Payment Order) integration — deducts returned amounts from payroll",
        "Org chart — visual hierarchy tree built from manager field",
        "Payslip generation — formatted PDF payslip per employee",
        "Payroll reports: summary by department, cost centre analysis",
        "Bulk employee import from Excel",
        "Tax calculator tool — ad-hoc tax estimation without creating payroll",
        "Ethiopian calendar support",
    ],
    tech_notes="EthiopianPayrollCalculator in models/ethiopian_payroll.py implements "
               "the full PAYE algorithm. Employee model includes date_of_birth, "
               "phone_number, manager fields added 2026-03-15."
))
story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════════════════════
# 9. INVENTORY
# ═══════════════════════════════════════════════════════════════════════════════
story += section_header("9. Inventory Management", "◆")
story.append(module_card(
    "Inventory Management", "/inventory/",
    "Full lifecycle inventory management supporting physical goods, "
    "rentable assets, and consumable items with movement tracking.",
    [
        "Item master: SKU, barcode, serial number, batch number",
        "Item categories with parent-child hierarchy",
        "Unit of measure, unit price, and cost price",
        "Current stock level with minimum stock and reorder point alerts",
        "FIFO / LIFO / Weighted Average valuation methods",
        "Inventory movements: purchase, sale, transfer, adjustment, return",
        "Location-based tracking (from / to location)",
        "Allocation management — assign items to events/projects",
        "Return tracking — expected vs actual return dates",
        "Maintenance scheduling and cost tracking per item",
        "Requisition management — request items with priority and approval workflow",
        "Excel/CSV bulk import with import history",
        "Low-stock dashboard alerts",
        "Rentable asset flag for event equipment",
    ],
    tech_notes="ValuationMethod enum: FIFO, LIFO, WEIGHTED_AVG. "
               "Movements and allocations stored in separate PostgreSQL tables "
               "for full history without overwriting balances."
))
story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════════════════════
# 10. CPO
# ═══════════════════════════════════════════════════════════════════════════════
story += section_header("10. CPO (Cash Payment Order) Module", "◆")
story.append(module_card(
    "CPO Module", "/cpo/",
    "Tracks Cash Payment Orders issued to vendors and employees, "
    "including return deductions that reduce net outstanding balances.",
    [
        "CPO record: name, date, amount, bid reference, return status",
        "Bulk Excel import with import history and batch tracking",
        "Return (deduction) tracking: mark CPOs as returned with date",
        "Summary dashboard: total issued, returned (deducted), net outstanding",
        "Record count by status: returned vs outstanding",
        "Per-company isolation — CPOs belong to specific company context",
        "SIEM audit logging on every import action",
        "Export all CPO records to CSV/XLSX via API export endpoint",
        "List view with filtering and sorting",
    ],
    tech_notes="CPODataStore stores records in PostgreSQL cpo_records table. "
               "get_summary() computes returned_amount (sum of returned CPOs) and "
               "net_amount (total issued minus returned) in a single query pass."
))
story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════════════════════
# 11. BID TRACKER
# ═══════════════════════════════════════════════════════════════════════════════
story += section_header("11. Bid Tracker Module", "◆")
story.append(module_card(
    "Bid Tracker", "/bid/",
    "End-to-end tender and bid management system for tracking open, submitted, "
    "won, and lost bids with automated deadline reminders.",
    [
        "Bid record: title, reference number, organization, category, status",
        "Status workflow: open → submitted → won / lost / cancelled",
        "Deadline tracking with configurable reminder days-before flag",
        "Automated email/notification reminder (reminder_sent flag)",
        "Bid amount and currency tracking",
        "Case handler assignment: name and email",
        "Document attachment: upload multiple files per bid",
        "Document type classification (original bid, technical, financial, supporting)",
        "Supplier confidential documents: a document type visible to administrators only, for supplier price quotations",
        "Bid results: record every bidder and the price read at the opening; ranked table, winner marking, our position among the bids",
        "Cash Payment Orders entered against a bid are linked to it automatically",
        "File size and upload timestamp tracking; per-bid activity notes",
        "Dashboard with status distribution and upcoming deadlines; e-mail reminders before deadlines",
    ],
    tech_notes="bid_documents_meta stores file metadata; files on the server volume or S3. "
               "Confidential files are filtered server-side for non-administrators, "
               "including direct download links."
))
story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════════════════════
# 12. LETTER & E-SIGNATURE
# ═══════════════════════════════════════════════════════════════════════════════
story += section_header("12. Letter & E-Signature Module", "◆")
story.append(module_card(
    "Letters & E-Signatures", "/letters/",
    "Sequential letter management with digital signatures from three designated "
    "organizational signatories (Project Manager, Finance Manager, Managing Director). "
    "Letters are tracked from composition through all signatures to dispatch.",
    [
        "Sequential auto-numbered reference IDs (REF-0001, REF-0002, …)",
        "Letter composition: subject, recipient, full body text, category",
        "Three-tier signature workflow: PM → FM → MD",
        "Canvas-based e-signature capture — draw signatures directly in browser",
        "Saved signature pads per role — sign once, reuse across letters",
        "Signature timestamp: exact date and time of each signature captured",
        "Letter status lifecycle: draft → signed → sent",
        "DOCX generation using company Templates.docx (or clean A4 fallback)",
        "Embedded base64 signature images in generated DOCX",
        "Mail tracker: full event log with timestamp for every action",
        "Signature preview panel on dashboard",
        "Download generated DOCX letter",
        "View all letters with status indicators and signatory completion",
    ],
    tech_notes="letter_docx.py uses python-docx>=1.1.0. Signatures stored as "
               "base64 PNG data-URLs in web/data/letters/. DOCX output at "
               "web/data/letters/docx/. Tracker events logged per letter."
))

sig_cols = ["Step", "Role", "Action", "Recorded Data"]
sig_rows = [
    ["1", "Author",            "Compose letter",     "Subject, body, recipient, category"],
    ["2", "Project Manager",   "Apply PM signature", "Base64 PNG, timestamp"],
    ["3", "Finance Manager",   "Apply FM signature", "Base64 PNG, timestamp"],
    ["4", "Managing Director", "Apply MD signature", "Base64 PNG, timestamp"],
    ["5", "Any authorized",    "Mark as sent",       "Sent timestamp, tracker event"],
]
story.append(Spacer(1, 2 * mm))
story.append(feature_table(sig_cols, sig_rows,
    col_widths=[10 * mm, 45 * mm, 45 * mm, CW - 100 * mm]))
story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════════════════════
# 13. SIEM
# ═══════════════════════════════════════════════════════════════════════════════
story += section_header("13. SIEM — Security Information & Event Management", "◆")
story.append(module_card(
    "SIEM Security Module", "/siem/",
    "Built-in security monitoring and incident detection system that logs "
    "all user activity, file imports, and suspicious events with automated alert rules.",
    [
        "Real-time event log: IP address, username, module, endpoint, HTTP method",
        "File upload event tracking: filename, file size, import row counts",
        "Automated alert rules: brute-force detection, high-volume imports, anomalies",
        "Alert severity levels: low / medium / high / critical",
        "Alert acknowledgement workflow",
        "Event filtering: by IP, module, status, date range",
        "Dashboard: event count by module, alert counts by severity",
        "Event detail view with full request metadata",
        "Audit trail middleware — every POST/PUT/PATCH/DELETE auto-logged",
        "User agent and referer captured on every event",
        "Content-type tracking for file upload classification",
        "Export events to CSV for external SIEM integration",
    ],
    tech_notes="siem_data_store writes to PostgreSQL siem_events and siem_alerts "
               "tables. Audit trail middleware logs at the HTTP layer, independent "
               "of individual route logic."
))
story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════════════════════
# 14. BACKUP
# ═══════════════════════════════════════════════════════════════════════════════
story += section_header("14. Backup & Archive System", "◆")
story.append(module_card(
    "Backup & Archive", "/backup/",
    "Automated and on-demand backup system that compresses and archives "
    "application data files to local storage or AWS S3.",
    [
        "Nightly automated backup scheduled at 01:00 via APScheduler",
        "on-demand manual backup trigger from dashboard",
        "Compressed archive format (gzip) with file count and size tracking",
        "Compression ratio reporting",
        "Backup log table: archive name, path, original/compressed size, timestamp",
        "Triggered-by field: 'scheduler', 'manual', or username",
        "Label support — annotate backups with human-readable notes",
        "Backup list view with restore status indicators",
        "AWS S3 upload capability for off-site archiving",
        "Retention management — configurable days to keep",
    ],
    tech_notes="BackupEngine in backup_data_store.py. BackupScheduler wraps APScheduler. "
               "Archives stored under /opt/ethiopian-business/web/data/backups/ (local) "
               "and optionally pushed to S3 bucket configured via S3_BUCKET env var."
))
story.append(Spacer(1, 2 * mm))

# ═══════════════════════════════════════════════════════════════════════════════
# 15. VERSION CONTROL
# ═══════════════════════════════════════════════════════════════════════════════
story += section_header("15. Version Control Module", "◆")
story.append(module_card(
    "Version Registry", "/version/",
    "Lightweight application version registry that tracks deployed versions "
    "with changelog and activation status directly in the database.",
    [
        "Version registry with unique version strings (semver)",
        "Version label and description",
        "Active / inactive status per version",
        "Changelog text per version entry",
        "Created-at timestamp",
        "Dashboard shows current active version",
        "Version history list",
        "Admin-only version management (promote / deactivate)",
    ],
    tech_notes="version_registry table in PostgreSQL. Managed via version_data_store.py. "
               "Useful for tracking which code version is running in multi-server deployments."
))
story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════════════════════
# 16. MULTI-COMPANY PORTAL
# ═══════════════════════════════════════════════════════════════════════════════
story += section_header("16. Multi-Company Portal", "◆")
story.append(module_card(
    "Multi-Company Portal", "/company/  ·  /multicompany/",
    "Allows a single user account to manage multiple companies from one login, "
    "with a full per-company subscription and module licensing engine.",
    [
        "Company registration with unique company_id",
        "Company selection switcher — switch context mid-session",
        "Per-company subscription: Starter / Professional / Enterprise tier",
        "Module licensing: enable or disable individual modules per company",
        "Subscription expiry date tracking",
        "Max users and max employees limits enforced per tier",
        "Tenant dashboard: see all companies you belong to",
        "Row-Level Security at PostgreSQL level — data never crosses company boundaries",
        "Company name displayed in navigation bar",
        "Audit log per company: who changed what and when",
    ],
    tech_notes="TenantDataStore in tenant_data_store.py manages all tenants. "
               "SUBSCRIPTION_TIERS dict defines module sets. ALWAYS_ALLOWED_MODULES "
               "= {auth, static} bypasses licensing check."
))

tier_data = [
    ["Tier",         "Price",          "Max Users", "Max Employees", "Modules Included"],
    ["Starter",      "To be determined", "3",         "25",            "Chart of Accounts, Journal, VAT, Amharic / Ethiopian calendar"],
    ["Professional", "To be determined", "15",        "200",           "Starter + Income/Expense, Transactions, CPO, Payroll, Letters, Mobile Money, ERCA forms, Report Builder"],
    ["Enterprise",   "To be determined", "Unlimited", "Unlimited",     "Professional + Inventory, Bid, Contracts, SIEM, Backup, Multi-company, Operations Suite, Fixed Assets, Approvals, Portal, Integrations, Manufacturing ERP"],
]
story.append(Spacer(1, 2*mm))
story.append(feature_table(
    tier_data[0],
    tier_data[1:],
    col_widths=[28*mm, 30*mm, 22*mm, 30*mm, CW - 110*mm]
))
story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════════════════════
# 17. LEARNING MANAGEMENT SYSTEM (LMS)
# ═══════════════════════════════════════════════════════════════════════════════
story += section_header("17. Learning Management System (LMS)", "◆")
story.append(module_card(
    "Learning Management System", "/lms/",
    "Enterprise-grade Learning Management System with HR integration, "
    "course management, certifications, quizzes, gamification, and learning paths. "
    "Supports SCORM 1.2/2004, xAPI, and native content types.",
    [
        "Course catalog with category filtering and skill level badges",
        "Multiple content types: text, video, PDF, SCORM 1.2, SCORM 2004, xAPI, HTML5, quiz",
        "Learning paths — multi-course sequences with progress tracking",
        "Certificate generation with validity periods and expiry tracking",
        "Quiz engine — multiple choice, true/false, multi-select questions",
        "Gamification — points, badges, leaderboards per company",
        "Self-enrollment and admin-assigned mandatory courses",
        "Compliance tracking — flag courses as compliance-required",
        "Progress tracking — percentage complete, time spent, last access",
        "HR integration — training requirements linked to employee records",
        "Machinery certification integration — operator qualifications verified",
        "Admin dashboard — course analytics, enrollment stats, completion rates",
        "Certificate download as PDF with QR verification code",
        "Expiring certificates alert — dashboard widget for upcoming renewals",
    ],
    tech_notes="lms_data_store.py manages 7 PostgreSQL tables: lms_courses, lms_learning_paths, "
               "lms_enrollments, lms_certificates, lms_quiz_attempts, lms_gamification, lms_badges. "
               "Content URLs support S3, external URLs, or local storage. SCORM packages tracked via scorm_data field."
))

lms_routes_data = [
    ["/lms/",                        "GET",     "LMS dashboard with stats and in-progress courses"],
    ["/lms/courses",                 "GET",     "Course catalog with filters"],
    ["/lms/courses/{id}",            "GET",     "Course detail and syllabus"],
    ["/lms/courses/{id}/enroll",     "POST",    "Self-enroll in a course"],
    ["/lms/courses/{id}/learn",      "GET",     "Course learning interface"],
    ["/lms/courses/{id}/complete",   "POST",    "Mark course as completed"],
    ["/lms/my-learning",             "GET",     "User's enrolled courses and progress"],
    ["/lms/certificates",            "GET",     "User's earned certificates"],
    ["/lms/certificates/{id}/download", "GET", "Download certificate PDF"],
    ["/lms/quiz/{id}",               "GET",     "Take quiz interface"],
    ["/lms/quiz/{id}/submit",        "POST",    "Submit quiz answers"],
    ["/lms/paths",                   "GET",     "Learning paths catalog"],
    ["/lms/leaderboard",             "GET",     "Gamification leaderboard"],
    ["/lms/badges",                  "GET",     "Available and earned badges"],
    ["/lms/admin",                   "GET",     "Admin dashboard (admin only)"],
    ["/lms/admin/courses",           "GET",     "Manage courses (admin only)"],
    ["/lms/admin/courses/add",       "GET/POST","Create new course"],
]
story.append(Spacer(1, 2 * mm))
story.append(feature_table(
    ["Route", "Method", "Description"],
    lms_routes_data,
    col_widths=[55 * mm, 20 * mm, CW - 75 * mm]
))

story.append(Paragraph("<b>LMS Database Tables</b>", sH2))
lms_tables = [
    ["Table", "Purpose", "Key Fields"],
    ["lms_courses", "Course definitions and metadata", "course_id, title, content_type, duration_minutes, passing_score"],
    ["lms_learning_paths", "Multi-course sequences", "path_id, course_ids (JSONB), grants_certification"],
    ["lms_enrollments", "User course enrollments", "enrollment_id, user_id, course_id, status, progress_percent"],
    ["lms_certificates", "Issued certificates", "certificate_id, user_id, course_id, issued_at, expires_at"],
    ["lms_quiz_attempts", "Quiz submission history", "attempt_id, quiz_id, user_id, score, answers (JSONB)"],
    ["lms_gamification", "User points and levels", "user_id, total_points, current_level, badges (JSONB)"],
    ["lms_badges", "Badge definitions", "badge_id, name, criteria, icon_url, points_value"],
]
story.append(feature_table(
    ["Table", "Purpose", "Key Fields"],
    lms_tables[1:],
    col_widths=[40*mm, 50*mm, CW - 90*mm]
))
story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════════════════════
# 18. MACHINERY & EQUIPMENT MANAGEMENT
# ═══════════════════════════════════════════════════════════════════════════════
story += section_header("18. Machinery & Equipment Management", "◆")
story.append(module_card(
    "Machinery & Equipment", "/machinery/",
    "Full lifecycle construction equipment management for heavy machinery, "
    "vehicles, and tools. Includes asset tracking, site transfers, maintenance "
    "scheduling, operator shift logs, fuel logging, and HR/LMS certification integration.",
    [
        "Asset registry — serial number, VIN, QR code, barcode tracking",
        "Asset categories: excavators, loaders, trucks, cranes, generators, tools",
        "Status tracking: available, in_use, maintenance, repair, decommissioned",
        "Ownership types: owned, leased, rented, subcontracted",
        "Site management — project sites, yards, workshops with geolocation",
        "Transfer orders — scheduled moves with approval workflow (pending → approved → in_transit → completed)",
        "Maintenance scheduling — preventive, corrective, inspection work orders",
        "Service interval tracking — hours-based or date-based triggers",
        "Operator shift logs — start/end times, hour meter readings, work performed",
        "Fuel log tracking — quantity, cost, consumption rate analysis",
        "Operator assignment — with LMS certification verification",
        "HR integration — required licenses and training courses per asset type",
        "Utilization reports — hours worked, idle time, underutilized alerts",
        "Project cost allocation — equipment costs rolled up by project/site",
        "API endpoints for mobile integration and GPS trackers",
    ],
    tech_notes="machinery_data_store.py manages 6 PostgreSQL tables. Assets linked to HR employees "
               "via operator_id. Certification verification calls LMS to confirm valid training. "
               "technical_specs, utilization, and financial stored as JSONB for flexible schema."
))

machinery_routes = [
    ["/machinery/",                   "GET",     "Dashboard with fleet status and alerts"],
    ["/machinery/assets",             "GET",     "Asset registry with filters"],
    ["/machinery/assets/new",         "GET/POST","Add new asset form and handler"],
    ["/machinery/assets/{id}",        "GET",     "Asset detail with history tabs"],
    ["/machinery/assets/{id}/edit",   "GET/POST","Edit asset details"],
    ["/machinery/sites",              "GET",     "Sites and yards list"],
    ["/machinery/sites/new",          "GET/POST","Add new site/yard"],
    ["/machinery/sites/{id}",         "GET",     "Site detail with assigned assets"],
    ["/machinery/transfers",          "GET",     "Transfer orders list"],
    ["/machinery/transfers/new",      "GET/POST","Create transfer order"],
    ["/machinery/transfers/{id}",     "GET",     "Transfer detail and status"],
    ["/machinery/transfers/{id}/approve", "POST","Approve pending transfer"],
    ["/machinery/maintenance",        "GET",     "Maintenance work orders"],
    ["/machinery/maintenance/new",    "GET/POST","Create maintenance order"],
    ["/machinery/maintenance/{id}/complete", "POST","Complete maintenance with actuals"],
    ["/machinery/shift-logs",         "GET",     "Operator shift logs"],
    ["/machinery/shift-logs/start",   "GET/POST","Start operator shift"],
    ["/machinery/shift-logs/{id}/end","POST",    "End shift with readings"],
    ["/machinery/fuel-logs",          "GET",     "Fuel logs by asset"],
    ["/machinery/fuel-logs/new",      "GET/POST","Log fuel purchase"],
    ["/machinery/reports/utilization","GET",     "Fleet utilization report"],
    ["/machinery/reports/project-cost","GET",    "Project equipment cost report"],
]
story.append(Spacer(1, 2 * mm))
story.append(feature_table(
    ["Route", "Method", "Description"],
    machinery_routes,
    col_widths=[55 * mm, 20 * mm, CW - 75 * mm]
))

story.append(Paragraph("<b>Machinery Database Tables</b>", sH2))
machinery_tables = [
    ["Table", "Purpose", "Key Fields"],
    ["machinery_assets", "Equipment/vehicle registry", "asset_id, serial_number, category, status, current_site_id"],
    ["machinery_sites", "Sites, yards, workshops", "site_id, name, site_type, latitude, longitude, geofence_radius_m"],
    ["machinery_transfers", "Site-to-site transfer orders", "transfer_id, asset_id, from_site_id, to_site_id, status"],
    ["machinery_maintenance", "Maintenance work orders", "work_order_id, asset_id, maintenance_type, priority, status"],
    ["machinery_shift_logs", "Operator shift records", "log_id, asset_id, operator_id, start_time, end_time, hours_worked"],
    ["machinery_fuel_logs", "Fuel purchase records", "log_id, asset_id, quantity_liters, cost_per_liter, hour_meter_reading"],
]
story.append(feature_table(
    ["Table", "Purpose", "Key Fields"],
    machinery_tables[1:],
    col_widths=[42*mm, 48*mm, CW - 90*mm]
))

story.append(Paragraph("<b>Asset Category Enums (models/machinery.py)</b>", sH2))
story.append(Paragraph(
    "AssetCategory: excavator, loader, dozer, grader, roller, crane, forklift, truck, "
    "pickup, tanker, generator, compressor, welder, concrete_mixer, pump, scaffolding, "
    "hand_tools, survey_equipment, safety_equipment, office_trailer, other. "
    "AssetType provides further specificity (e.g., excavator_crawler, loader_backhoe). "
    "FuelType: diesel, petrol, electric, hybrid. MaintenanceType: preventive, corrective, "
    "inspection, emergency.", sBody))
story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════════════════════
# 19. REST API
# ═══════════════════════════════════════════════════════════════════════════════
story += section_header("19. REST API v1 & v2", "◆")
story.append(Paragraph(
    "Two API versions available: <b>/api/v1/</b> (web dashboard integration) and "
    "<b>/api/v2/</b> (mobile app optimized). Both accept and return JSON. "
    "Authentication uses Bearer tokens issued from the portal. "
    "Interactive documentation at <b>/api/docs</b> (Swagger UI) "
    "and <b>/api/redoc</b> (ReDoc).",
    sBody))
story.append(Spacer(1, 2 * mm))

api_routes = [
    ["Endpoint",                      "Method", "Auth",  "Description"],
    ["/api/v1/health",                "GET",    "Public","Service health check — returns {status, service}"],
    ["/api/v1/whoami",                "GET",    "User",  "Current user info and company context"],
    ["/api/v1/employees",             "GET",    "User",  "List all employees for current company"],
    ["/api/v1/employees/{id}",        "GET",    "User",  "Single employee detail"],
    ["/api/v1/employees",             "POST",   "Admin", "Create new employee"],
    ["/api/v1/siem/events",           "GET",    "Admin", "List recent SIEM security events"],
    ["/api/v1/dashboard/stats",       "GET",    "User",  "Aggregate counts: accounts, transactions"],
    ["/api/v1/export/{module}",       "GET",    "User",  "Export module data to CSV or XLSX"],
    ["/api/v2/sync/employees",        "GET",    "User",  "Mobile-optimized employee sync"],
    ["/api/v2/sync/inventory",        "GET",    "User",  "Mobile inventory sync with delta support"],
    ["/machinery/api/assets",         "GET",    "User",  "Machinery assets JSON endpoint"],
    ["/machinery/api/check-certification", "GET","User", "Verify operator certification for asset"],
    ["/api/v1/* with X-API-Key",      "any",    "API key","Per-tenant scoped API keys (hashed, expiring, revocable) as an alternative to Bearer tokens"],
    ["/webhooks/inbound/{provider}",  "POST",   "Signed", "Inbound receiver for payment-provider and partner callbacks (HMAC-verified)"],
    ["/webhooks/endpoints",           "GET/POST","Admin", "Subscribe external systems to EBMS events (invoice.*, payment.*, approval.decided …)"],
    ["/secops/api/checkin",           "POST",   "Bearer", "Guard check-in / check-out with optional GPS, used by the Telegram bot"],
    ["/telegram/webhook",             "POST",   "Secret", "Telegram bot update receiver"],
    ["/erca/export/audit",            "GET",    "Admin",  "ERCA audit export (JSON + Excel) of invoices, returns and number-gap audit"],
]
story.append(feature_table(
    ["Endpoint", "Method", "Auth", "Description"],
    [r for r in api_routes[1:]],
    col_widths=[55*mm, 18*mm, 15*mm, CW - 88*mm]
))
story.append(Spacer(1, 3*mm))

story.append(Paragraph("<b>Export Endpoint — Supported Modules</b>", sH2))
export_data = [
    ["Module Key",   "Source",                       "Format"],
    ["employees",    "employee_data_store",           "CSV, XLSX"],
    ["cpo",          "cpo_data_store",                "CSV, XLSX"],
    ["transactions", "transaction_data_store",        "CSV, XLSX"],
    ["vat_income",   "vat_data_store → get_all_income", "CSV, XLSX"],
    ["vat_expenses", "vat_data_store → get_all_expenses","CSV, XLSX"],
    ["inventory",    "inventory_data_store",          "CSV, XLSX"],
    ["lms_courses",  "lms_data_store",                "CSV, XLSX"],
    ["machinery",    "machinery_data_store",          "CSV, XLSX"],
]
story.append(feature_table(
    ["Module Key", "Source", "Format"],
    [r for r in export_data[1:]],
    col_widths=[35*mm, CW - 70*mm, 35*mm]
))
story.append(Paragraph(
    "Sensitive fields (password, password_hash, secret) are automatically stripped "
    "from all export files.",
    sNote))
story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════════════════════
# 20. SUBSCRIPTION TIERS
# ═══════════════════════════════════════════════════════════════════════════════
story += section_header("20. Subscription Tiers & Licensing", "◆")
story.append(Paragraph(
    "EBMS uses a per-company subscription model enforced at both the application "
    "and database layers. Each tier unlocks a defined set of modules. Pricing is "
    "agreed per engagement and is therefore shown as <i>to be determined</i>.",
    sBody))

for tier_name, info in [
    ("Starter", {
        "price": "To be determined",
        "users": "3", "employees": "25",
        "modules": "Chart of Accounts, Journal Entries, VAT Portal, Amharic / Ethiopian calendar",
        "desc": "Core accounting package for small businesses and startups.",
    }),
    ("Professional", {
        "price": "To be determined",
        "users": "15", "employees": "200",
        "modules": "Starter + Income & Expense, Transactions, CPO, Payroll, Letters & E-Signatures, "
                   "Mobile Money Payments, ERCA Tax Forms, Report Builder",
        "desc": "Full financial operations suite for growing businesses.",
    }),
    ("Enterprise", {
        "price": "To be determined",
        "users": "Unlimited", "employees": "Unlimited",
        "modules": "Professional + Inventory, Bid Tracker, Contracts, SIEM, Backup, Version Control, "
                   "Multi-company, LMS, Machinery, Operations Suite (HRM, Projects, Procurement, EMS, "
                   "Finance Management, Communication), Fixed Assets, Approval Engine, Customer & Supplier "
                   "Portal, Webhooks & API Keys, Nextcloud Documents, Telegram Bot, and the Manufacturing "
                   "ERP (Production, Quality, Sales & Marketing)",
        "desc": "Complete business platform for large organisations and manufacturers.",
    }),
]:
    story.append(Paragraph(f"<b>{tier_name} Tier</b>  —  {info['price']}", sH2))
    story.append(Paragraph(info["desc"], sBody))
    story.append(Paragraph(
        f"Max users: <b>{info['users']}</b>  ·  Max employees: <b>{info['employees']}</b>", sBody))
    story.append(Paragraph(f"Included modules: {info['modules']}", sBody))
    story.append(Spacer(1, 2 * mm))

story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════════════════════
# 21. SECURITY & COMPLIANCE
# ═══════════════════════════════════════════════════════════════════════════════
story += section_header("21. Security & Compliance", "◆")
story.append(Paragraph(
    "EBMS is designed to meet OWASP Top-10 requirements and Ethiopian tax "
    "compliance standards. The following controls are implemented at the "
    "framework and database levels:", sBody))

security_items = [
    ("Broken Access Control",
     "Role hierarchy (super_admin > admin > manager > user). Module license gate "
     "enforced per tenant at middleware level. Row-Level Security in PostgreSQL prevents "
     "cross-tenant data access even if application WHERE clause is omitted."),
    ("Cryptographic Failures",
     "Passwords hashed with bcrypt (cost factor 12). API tokens and per-tenant API keys stored "
     "as salted SHA-256 hashes and shown once at creation. Session secret key: 256-bit random "
     "hex from the environment. HTTPS terminated by Nginx with Let's Encrypt certificates; "
     "SESSION_COOKIE_SECURE=true sets the Secure cookie flag."),
    ("Password & Account Policy",
     "Minimum 10 characters with upper, lower and digit; reuse of the last three passwords "
     "blocked; 180-day expiry warning; account lockout after repeated failures; session ID "
     "rotated on login; administrator actions and failed administrator logins raise SIEM alerts."),
    ("Upload & Integration Safety",
     "Every upload passes an extension whitelist and a dangerous-type blocklist with size limits. "
     "Outbound webhooks are HMAC-signed and refuse private-network targets; inbound provider "
     "callbacks are signature-verified. Portal users have their own session, CSRF token and "
     "rate limiter and only ever see rows matching their own name or TIN."),
    ("Injection (SQL)",
     "All database queries use parameterised statements via psycopg2 cursor.execute(). "
     "No string concatenation into SQL. ORM pattern via db.py helper."),
    ("Injection (XSS)",
     "Jinja2 auto-escaping on all templates. User input rendered with {{ var }} (escaped). "
     "Content-Security-Policy header set on static assets."),
    ("CSRF",
     "Dual CSRF strategy: hidden csrf_token field injected into every HTML POST form "
     "by middleware; X-CSRFToken header validated on all AJAX/HTMX mutations."),
    ("Rate Limiting",
     "SlowAPI (slowapi) middleware enforces per-endpoint rate limits. "
     "Login endpoint limited to prevent brute-force attacks."),
    ("Audit Trail",
     "Every POST/PUT/PATCH/DELETE request is logged to the SIEM events table with "
     "username, IP, path, and timestamp via audit_trail_middleware."),
    ("Session Security",
     "Sessions stored server-side in Redis (fallback to signed cookie). "
     "SameSite=Lax prevents CSRF via cross-site navigation. "
     "Server-side idle expiry after 30 minutes of inactivity (configurable via "
     "SESSION_IDLE_MAX_MINUTES) — enforced in middleware, not just client-side."),
    ("Dependency Security",
     "requirements.txt is fully pinned to exact versions (pip freeze); direct dependencies "
     "documented in requirements.in. CI pipeline (Azure Pipelines) runs the test suite "
     "against live PostgreSQL 16 and Redis 7 containers on every push. "
     "Secrets live in an untracked .env file — never in code or git."),
    ("Ethiopian Tax Compliance",
     "VAT calculations aligned with ERCA proclamation. "
     "Payroll PAYE follows the Income Tax (Amendment) Proclamation No. 1395/2025 (six bands, "
     "tax-free up to ETB 2,000 a month, in force from July 2025); rates are configuration constants "
     "reviewed against the Ministry of Revenues schedule each fiscal year. "
     "Pension rates: employee 7%, employer 11% per labour proclamation."),
]

for title, desc in security_items:
    story.append(Paragraph(f"<b>{title}</b>", sH3))
    story.append(Paragraph(desc, sBody))

story.append(PageBreak())

# ═══════════════════════════════════════════════════════════════════════════════
# 22. DEPLOYMENT & INFRASTRUCTURE
# ═══════════════════════════════════════════════════════════════════════════════
story += section_header("22. Deployment & Infrastructure", "◆")
story.append(Paragraph(
    "EBMS runs on-premises on a dedicated server (Dell PowerEdge R430, Ubuntu) as a "
    "six-service <b>Docker Compose</b> stack. The application is reachable at "
    "<b>https://ebms.devopsrain.com</b> with a Let's Encrypt certificate; the server "
    "is <b>not exposed to the public internet</b> — all remote access goes through a "
    "Tailscale (WireGuard) VPN. Deployment is git-driven: push to Azure DevOps, "
    "pull on the server, rebuild containers.", sBody))

infra_rows = [
    ["Component",        "Service",                "Details"],
    ["Host",             "Dell PowerEdge R430",    "Ubuntu, Docker Engine + Compose, user devopsrain"],
    ["Reverse proxy",    "Nginx 1.27 (container)", "TLS termination :443, proxies web :8000 and api :8001"],
    ["TLS certificate",  "Let's Encrypt",          "certbot DNS-01 via AWS Route 53; auto-renew (systemd timer)"],
    ["Application",      "web / api / event-worker","Uvicorn ASGI containers, 2 workers, health-checked"],
    ["Database",         "PostgreSQL 16 (container)","Data on named Docker volume, port bound to 127.0.0.1"],
    ["Cache / events",   "Redis 7 (container)",     "Sessions + pub/sub event bus, appendonly persistence"],
    ["Remote access",    "Tailscale VPN",           "WireGuard mesh / funnel — no port forwarding; nginx bound to the LAN address so it never collides with the VPN listener"],
    ["Backups",          "cron + deploy/backup.sh", "Nightly pg_dump + app-data archive, 30-day retention, optional S3-compatible off-site copy"],
    ["Monitoring",       "Uptime Kuma (side stack)", "HTTP, TLS-expiry and push-heartbeat monitors for app, database backup and disk; alerts by e-mail / Telegram"],
    ["Documents",        "Nextcloud (side stack)",   "WebDAV document store used by contracts, quality and security operations; local-disk fallback"],
    ["Recovery",         "deploy/fix-https.sh",      "One-command repair after power loss: port binding, VPN route, certificate renewal"],
    ["CI",               "Azure Pipelines",         "Tests against live Postgres 16 + Redis 7 on every push"],
    ["Deploy workflow",  "git pull + compose build", "No manual file edits on the server; config via .env/override"],
]
story.append(feature_table(
    ["Component", "Service", "Details"],
    [r for r in infra_rows[1:]],
    col_widths=[35*mm, 45*mm, CW - 80*mm]
))
story.append(Spacer(1, 3 * mm))

story.append(Paragraph("<b>Environment Variables</b>", sH2))
env_rows = [
    ["Variable",              "Required", "Description"],
    ["FLASK_SECRET_KEY",      "Yes",      "256-bit session signing key"],
    ["DATABASE_URL",          "Yes",      "postgresql://user:pass@host:5432/db"],
    ["POSTGRES_PASSWORD",     "Yes",      "Database password (server-only .env, never in git)"],
    ["REDIS_URL",             "Optional", "redis://host:6379/0 — session and cache backend"],
    ["SESSION_COOKIE_SECURE", "Prod",     "'1' enforces HTTPS-only session cookie"],
    ["SESSION_IDLE_MAX_MINUTES","Optional","Server-side idle logout threshold (default: 30)"],
    ["LOG_LEVEL",             "Optional", "DEBUG / INFO / WARNING / ERROR (default: INFO)"],
    ["S3_BUCKET",             "Optional", "S3 bucket name for off-site backup uploads"],
    ["PROVIDER_ADMIN_PASSWORD","Optional","Provider admin portal password — portal disabled (fail-closed) when unset"],
    ["DEFAULT_ADMIN_USERNAME / _PASSWORD", "First start", "Creates the first super-administrator; remove after the first login"],
    ["HTTP_BIND_IP / HTTPS_BIND_IP", "Optional", "Address nginx binds to (default all interfaces); set to the LAN IP when a VPN listener shares port 443"],
    ["TZ",                    "Optional", "Container time zone, e.g. Africa/Addis_Ababa (schedules and Ethiopian dates)"],
    ["TELEGRAM_BOT_TOKEN / TELEGRAM_WEBHOOK_SECRET", "Optional", "Enables the Telegram bot; webhook secret is mandatory when set"],
    ["NEXTCLOUD_URL / _USER / _PASSWORD", "Optional", "Switches document storage from local disk to Nextcloud WebDAV"],
    ["TELEBIRR_* / CBEBIRR_* / MPESA_*", "Optional", "Provider credentials; mobile money runs in record-only mode until set"],
    ["PORTAL_BASE_URL",       "Optional", "Public base URL used in portal invitation e-mails"],
]
story.append(feature_table(
    ["Variable", "Required", "Description"],
    [r for r in env_rows[1:]],
    col_widths=[55*mm, 20*mm, CW - 75*mm]
))

# ═══════════════════════════════════════════════════════════════════════════════
# 23. DATABASE SCHEMA REFERENCE
# ═══════════════════════════════════════════════════════════════════════════════
story.append(PageBreak())
story += section_header("23. Database Schema Reference", "◆")
story.append(Paragraph(
    "EBMS release 2.4 uses <b>228 PostgreSQL tables</b>, documented table by table in web/DB_DIAGRAM.md. "
    "Core tables carry Row-Level Security policies; every module table carries a company_id column "
    "that each data store filters on (line and log tables inherit tenancy through their parent). "
    "The core schema is created idempotently at application startup from aws-deployment/init_db.sql; "
    "each module creates its own tables with CREATE TABLE IF NOT EXISTS from an ensure_schema() "
    "initializer run in the FastAPI lifespan, so upgrades need no manual migration.",
    sBody))
story.append(feature_table(
    ["Origin", "Tables", "Isolation"],
    [
        ["Core: auth, tenants, VAT, journal, chart of accounts, transactions, payroll, HRM, finance, inventory, bids, CPO, machinery, LMS, SIEM, system", "47", "RLS on 15 tables + company_id"],
        ["Release 2.0 operations suite: communication, projects, procurement, events, contracts, stakeholders", "33", "company_id in data store"],
        ["Release 2.2: approvals, fixed assets, webhooks & API keys, mobile money, ERCA, report builder, portal, Telegram, documents", "46", "company_id in data store"],
        ["Release 2.3: manufacturing (32), quality (17 incl. 6 generated inspection tables), commercial (31), bid results (1)", "81", "company_id in data store"],
        ["Release 2.4: security operations (15), bank reconciliation (6)", "21", "company_id in data store"],
    ],
    col_widths=[CW - 70*mm, 20*mm, 50*mm]
))
story.append(Spacer(1, 3*mm))
story.append(Spacer(1, 2 * mm))

story.append(Paragraph("<b>Core Business Tables</b>", sH2))
core_tables = [
    ["Table", "Module", "Primary Key", "Description"],
    ["accounts", "Chart of Accounts", "account_id", "Account codes and hierarchy"],
    ["journal_entries", "Journal Entry", "entry_id", "Double-entry journal headers"],
    ["journal_lines", "Journal Entry", "line_id", "Debit/credit lines per entry"],
    ["employees", "Payroll", "employee_id", "Employee master data"],
    ["payroll_runs", "Payroll", "run_id", "Monthly payroll calculations"],
    ["vat_income", "VAT/Income-Expense", "record_id", "Income transactions with VAT"],
    ["vat_expenses", "VAT/Income-Expense", "record_id", "Expense transactions with VAT"],
    ["vat_capital", "VAT Portal", "capital_id", "Capital investments"],
    ["transactions", "Transactions", "transaction_id", "Bank statement imports"],
    ["flagged_accounts", "Transactions", "account_number", "Auto-flag account registry"],
]
story.append(feature_table(
    ["Table", "Module", "Primary Key", "Description"],
    core_tables[1:],
    col_widths=[40*mm, 38*mm, 30*mm, CW - 108*mm]
))
story.append(Spacer(1, 3*mm))

story.append(Paragraph("<b>Inventory & Equipment Tables</b>", sH2))
inv_tables = [
    ["Table", "Module", "Primary Key", "Description"],
    ["inventory_items", "Inventory", "item_id", "Stock items with valuation"],
    ["inventory_movements", "Inventory", "movement_id", "Stock movements (in/out/transfer)"],
    ["inventory_requisitions", "Inventory", "requisition_id", "Stock requests"],
    ["inventory_allocations", "Inventory", "allocation_id", "Event/project allocations"],
    ["machinery_assets", "Machinery", "asset_id", "Heavy equipment registry"],
    ["machinery_sites", "Machinery", "site_id", "Project sites and yards"],
    ["machinery_transfers", "Machinery", "transfer_id", "Site-to-site transfer orders"],
    ["machinery_maintenance", "Machinery", "work_order_id", "Maintenance work orders"],
    ["machinery_shift_logs", "Machinery", "log_id", "Operator shift records"],
    ["machinery_fuel_logs", "Machinery", "log_id", "Fuel purchase records"],
]
story.append(feature_table(
    ["Table", "Module", "Primary Key", "Description"],
    inv_tables[1:],
    col_widths=[42*mm, 28*mm, 32*mm, CW - 102*mm]
))
story.append(Spacer(1, 3*mm))

story.append(Paragraph("<b>LMS & HR Tables</b>", sH2))
lms_hr_tables = [
    ["Table", "Module", "Primary Key", "Description"],
    ["lms_courses", "LMS", "course_id", "Course definitions and content"],
    ["lms_learning_paths", "LMS", "path_id", "Multi-course learning paths"],
    ["lms_enrollments", "LMS", "enrollment_id", "User course enrollments"],
    ["lms_certificates", "LMS", "certificate_id", "Issued certificates"],
    ["lms_quiz_attempts", "LMS", "attempt_id", "Quiz submission history"],
    ["lms_gamification", "LMS", "user_id", "Points and level tracking"],
    ["lms_badges", "LMS", "badge_id", "Badge definitions"],
]
story.append(feature_table(
    ["Table", "Module", "Primary Key", "Description"],
    lms_hr_tables[1:],
    col_widths=[42*mm, 18*mm, 32*mm, CW - 92*mm]
))
story.append(Spacer(1, 3*mm))

story.append(Paragraph("<b>Security & System Tables</b>", sH2))
sys_tables = [
    ["Table", "Module", "Primary Key", "Description"],
    ["users", "Auth", "user_id", "User accounts and credentials"],
    ["api_tokens", "Auth", "token_id", "Bearer API tokens"],
    ["companies", "Multi-Company", "company_id", "Tenant definitions"],
    ["user_companies", "Multi-Company", "id", "User-to-company associations"],
    ["siem_events", "SIEM", "event_id", "Security event log"],
    ["siem_alerts", "SIEM", "alert_id", "Security alerts"],
    ["backup_log", "Backup", "backup_id", "Backup history"],
    ["version_registry", "Version", "version_id", "Deployed versions"],
    ["letters", "Letters", "letter_id", "Letter metadata (JSON file-backed)"],
    ["cpo_records", "CPO", "cpo_id", "Cash payment orders"],
    ["bid_records", "Bid Tracker", "bid_id", "Tender/bid tracking"],
    ["bid_documents_meta", "Bid Tracker", "document_id", "Bid document attachments"],
]
story.append(feature_table(
    ["Table", "Module", "Primary Key", "Description"],
    sys_tables[1:],
    col_widths=[42*mm, 30*mm, 28*mm, CW - 100*mm]
))

story.append(Paragraph("<b>Data Store Files (Technical Reference)</b>", sH2))
datastore_files = [
    ["File", "Tables Managed", "Key Methods"],
    ["employee_data_store.py", "employees, payroll_runs", "add_employee, calculate_payroll, get_payslip"],
    ["inventory_data_store.py", "inventory_items, _movements, _requisitions, _allocations", "add_item, record_movement, get_valuation"],
    ["lms_data_store.py", "lms_courses, _enrollments, _certificates, _gamification", "enroll_user, complete_course, issue_certificate"],
    ["machinery_data_store.py", "machinery_assets, _sites, _transfers, _maintenance, _shift_logs", "create_asset, start_shift, complete_maintenance"],
    ["transaction_data_store.py", "transactions, flagged_accounts, import_history", "bulk_import, flag_account, get_import_batch"],
    ["vat_data_store.py", "vat_income, vat_expenses, vat_capital", "add_income, add_expense, get_financial_summary"],
    ["auth_data_store.py", "users, api_tokens", "authenticate, create_user, generate_token"],
    ["siem_data_store.py", "siem_events, siem_alerts", "log_upload_event, create_alert, get_dashboard_stats"],
]
story.append(feature_table(
    ["File", "Tables Managed", "Key Methods"],
    datastore_files[1:],
    col_widths=[48*mm, 55*mm, CW - 103*mm]
))

story.append(Paragraph("<b>Tables added in releases 2.2, 2.3 and 2.4 (by family)</b>", sH2))
story.append(Paragraph(
    "Each family is created idempotently by its module on first start, carries a company_id "
    "column, and is never altered by later releases without an explicit migration.", sBody))
new_tables = [
    ["approval_*", "Approval Engine", "workflows, steps, requests, actions, delegations"],
    ["fixed_asset_*", "Fixed Assets", "categories, assets, depreciation, disposals, maintenance"],
    ["payments, payment_*", "Mobile Money", "accounts, payments, statement imports, provider settings"],
    ["erca_*", "ERCA Tax Forms", "company profile, VAT returns, withholding, invoice series, invoices, number-gap audit"],
    ["report_*", "Report Builder", "definitions, schedules, runs"],
    ["api_keys, webhook_*", "Integrations", "API keys, endpoints, deliveries, inbound log and secrets"],
    ["portal_*", "Customer & Supplier Portal", "users, tickets, documents, RFQs, responses, audit"],
    ["telegram_*", "Telegram Bot", "links, link codes, subscriptions, outbox, updates log"],
    ["documents, document_*", "Documents", "metadata, share links, folders, audit"],
    ["bid_results", "Bid Tracker", "bidder names and prices per bid"],
    ["mfg_* (32 tables)", "Production", "plants, work centres, machines, products, TDS, BOM, routings, calendar, shifts, plans, capacity, raw-material plans, production orders, operations, materials, logs, downtime, labour, transfers, KPIs, sequences, settings"],
    ["quality_* (17 tables)", "Quality Management", "specifications, six inspection types (raw material, in-process, insulation, final, packing, conductor delivery) with inspection lines, equipment and calibration, complaints, CAPA, NCR, audits and checklists, sequences"],
    ["commercial_* (31 tables)", "Sales & Marketing", "customers, products, price lists, discounts, territories, reps, proformas, sales orders and approvals, MO requests, deliveries, dispatches, invoices, receipts, returns, reservations, forecasts, commissions, campaigns, events, leads, competitors"],
    ["secops_* (15 tables)", "Security Operations", "clients, sites, posts, shift templates, guards, rosters, assignments, attendance, kit items and issues, incidents, payroll feed, holidays, sequences, settings"],
    ["bank_* (6 tables)", "Bank Reconciliation", "bank accounts, statements, statement lines, reconciliations, reconciled ledger lines, adjustments"],
]
story.append(feature_table(
    ["Family", "Module", "Contents"],
    new_tables,
    col_widths=[40*mm, 38*mm, CW - 78*mm]
))

# ═══════════════════════════════════════════════════════════════════════════════
# 24. OPERATIONS SUITE MODULES
# ═══════════════════════════════════════════════════════════════════════════════
story.append(PageBreak())
story += section_header("24. Operations Suite Modules", "◆")
story.append(Paragraph(
    "Beyond the core financial modules described in sections 3–18, EBMS ships an "
    "Operations Suite of eleven additional modules, each registered as an independent "
    "router and covered by the same authentication, licensing, audit, and multi-tenancy "
    "middleware stack.", sBody))
story.append(Spacer(1, 2 * mm))

ops_modules = [
    ["Module", "Prefix", "Description"],
    ["Human Resources (HRM)",  "/hrm/",
     "Leave management, attendance, performance reviews, recruitment — integrated with payroll and LMS"],
    ["Finance Management",     "/finance/",
     "Budgeting, cash-flow oversight, and consolidated financial KPIs across all accounting modules"],
    ["Project Management",     "/project/",
     "Projects, tasks, milestones, team assignments, budget tracking, and per-project cost roll-ups"],
    ["Procurement",            "/procurement/",
     "Purchase requisitions, supplier management, and approval workflows linked to inventory and CPO"],
    ["Event Management (EMS)", "/ems/",
     "Venue and event planning with equipment allocation from inventory and per-event cost tracking"],
    ["Communication Platform", "/communication/",
     "Internal channels and messaging for team coordination inside EBMS"],
    ["Forecasting & Analytics","/forecast/",
     "Predictive analytics over revenue, expenses, and inventory trends"],
    ["Contract Management",    "/contract/",
     "Vendor, client and employment contracts with value, dates, renewals, status workflow, audit timeline, "
     "and the signed contract and annexes uploaded, previewed and downloaded from the contract page"],
    ["Stakeholders",           "/stakeholder/",
     "Shareholder register, shareholdings and dividend declarations with per-holder statements"],
    ["Management Overview",    "/overview/",
     "Cross-module activity feed for managers: what changed, by whom, across twelve sources"],
    ["Seamless UX",            "/search/ · /notifications/",
     "Global search, in-app notifications, and health endpoints shared across every module"],
]
story.append(feature_table(
    ["Module", "Prefix", "Description"],
    ops_modules[1:],
    col_widths=[45 * mm, 35 * mm, CW - 80 * mm]
))
story.append(Paragraph(
    "Module schemas are created at startup by their ensure_schema() initializers "
    "(project_store, comm_store, ems_store, procurement_store, notifications_store) "
    "invoked from the FastAPI lifespan.", sNote))

# ═══════════════════════════════════════════════════════════════════════════════
# 25. ETHIOPIAN-NATIVE, OPEN PLATFORM & WORKFLOW DEPTH (v2.2)
# ═══════════════════════════════════════════════════════════════════════════════
story.append(PageBreak())
story += section_header("25. Ethiopian-Native, Open Platform & Workflow (v2.2)", "◆")
story.append(Paragraph(
    "Release 2.2 makes EBMS a genuinely Ethiopian product (Amharic interface, Ethiopian "
    "calendar, mobile-money and ERCA outputs), opens it to customers, suppliers and other "
    "systems (portals, webhooks, API keys, Nextcloud, Telegram), and deepens the workflow "
    "layer (configurable approvals, fixed assets, a self-service report builder).", sBody))
story.append(Spacer(1, 3 * mm))

story.append(Paragraph("25.1 Ethiopian-Native", sH2))
story.append(module_card(
    "Amharic Localization & Ethiopian Calendar", "/i18n/  ·  every page",
    "Bilingual interface (English / አማርኛ) with a one-click language switcher and the "
    "Ethiopian calendar (ዓ.ም) shown alongside every Gregorian date.",
    [
        "Per-user language preference (session + cookie); Amharic catalogue of 1,000+ UI strings",
        "Noto Sans Ethiopic loaded automatically when Amharic is active",
        "Today's Ethiopian date in the navigation bar; |et_date and |dual_date template filters",
        "E.C. badge and picker under every date input — users type Ethiopian dates, the system stores ISO",
        "Ethiopian fiscal-year helpers (Hamle 1 – Sene 30), Ge'ez numerals for formal documents",
        "Exact Julian-Day conversion (Pagume 5/6, leap years) with unit tests against known dates",
    ],
    tech_notes="web/i18n.py, web/ethiopian_calendar.py, static/js/ethiopian-calendar.js. "
               "No gettext toolchain: _('text') falls back to English when a key is missing."
))
story.append(Spacer(1, 3 * mm))
story.append(module_card(
    "Mobile Money Payments", "/payments/",
    "Records and reconciles Telebirr, CBE Birr, M-Pesa, bank and cash receipts and payments.",
    [
        "Payment accounts per provider with balances and daily/monthly in/out summaries",
        "Manual entry, Excel/CSV statement import (per-provider templates, duplicate-safe on transaction ID)",
        "Provider notifications received on /webhooks/inbound/<provider> and parsed by provider adapters",
        "Reconciliation workbench: suggested matches against income/expense records scored by amount, date and reference",
        "MSISDN normalisation (+2519…, 09…, 07…), reversals, raw-payload viewer",
        "Provider credentials optional — record-only mode until Telebirr / Safaricom / CBE onboarding is complete",
    ],
    tech_notes="payment_providers.py adapters; payments_data_store.py; PAYMENT_PROVIDERS.md documents the env variables."
))
story.append(Spacer(1, 3 * mm))
story.append(module_card(
    "ERCA Tax Outputs & E-Invoice Numbering", "/erca/",
    "Ministry of Revenues-ready declarations generated from the data already in the VAT portal.",
    [
        "Monthly VAT return computed from VAT income/expenses (output, input, credit carried forward, net)",
        "Withholding register with 2% / 30% rules, monthly withholding return, withholding receipts",
        "Gapless, concurrency-safe invoice/receipt series with voided-number audit — numbers are never reused",
        "Tamper-evident SHA-256 hash chain across issued invoices",
        "Taxpayer profile (TIN, VAT registration, tax centre, Amharic/English names)",
        "PDF and Excel exports; audit export (JSON + Excel) for ERCA inspections",
    ],
    tech_notes="erca_forms.py (pure computations), erca_data_store.py, reportlab PDFs. Rates are constants marked "
               "'verify against current proclamation'."
))
story.append(PageBreak())

story.append(Paragraph("25.2 Open Platform", sH2))
story.append(module_card(
    "Customer & Supplier Portal", "/portal/",
    "Invite-only self-service portal so customers and suppliers stop e-mailing for status updates.",
    [
        "Separate portal identity, CSRF protection, login rate limiting and account lockout",
        "Customers: invoices/income records, CPOs, projects, support tickets with threaded replies",
        "Suppliers: purchase orders, payments, RFQ invitations and responses, document upload (quotes, invoices, delivery notes)",
        "Strict party scoping — a portal user only ever sees rows matching their own name/TIN and company",
        "Staff admin: user management, invitations, ticket inbox, RFQ management, document review",
        "Mobile-first public layout with the tenant's company name",
    ],
    tech_notes="portal_auth.py, portal_data_store.py; invite/reset tokens expire (72 h / 1 h); Cache-Control: no-store."
))
story.append(Spacer(1, 3 * mm))
story.append(module_card(
    "Webhooks & Per-Tenant API Keys", "/webhooks/  ·  X-API-Key",
    "Lets other systems subscribe to EBMS events and call the API with scoped, revocable keys.",
    [
        "Outbound webhooks with HMAC-SHA256 signatures, event wildcards (payment.*), retries with exponential backoff",
        "SSRF guard refuses private/loopback targets; delivery log with request/response and manual retry",
        "API keys hashed at rest, shown once, scoped, expiring, revocable; drop-in FastAPI dependency",
        "Signed inbound receiver for provider callbacks; developer docs page with Python and Node examples",
        "Event catalogue: invoice.*, payment.*, bid.*, purchase_requisition.approved, approval.decided, employee.created, asset.disposed",
    ],
    tech_notes="webhook_data_store.emit(company_id, event, payload); api_keys.require_api_key."
))
story.append(Spacer(1, 3 * mm))
story.append(module_card(
    "Documents on Nextcloud & Telegram Bot", "/documents/  ·  /telegram/",
    "Files live in the company's own Nextcloud; day-to-day figures arrive on Telegram.",
    [
        "WebDAV document backend with local-disk fallback, folder structure per company/module/entity",
        "Browse, search, versioning, expiring share links (OCS), sync of files added directly in Nextcloud",
        "Telegram: link a chat with a one-time code; /today /month /bids /approvals /stock /payments",
        "Approve or reject requests from inline buttons; 07:30 daily digest; topic subscriptions",
        "Bilingual bot replies (ገቢ / Income); webhook secret enforced; outbox with retry",
    ],
    tech_notes="nextcloud_client.py, document_storage.py facade; telegram_bot.py with a pure command dispatcher."
))
story.append(PageBreak())

story.append(Paragraph("25.3 Workflow Depth", sH2))
story.append(module_card(
    "Configurable Approval Engine", "/approvals/",
    "Amount-banded, multi-step approvals that any module can plug into.",
    [
        "Workflows per entity type (purchase requisition, leave, expense, payment, generic) with min/max amount bands",
        "Sequential steps; approver by role, named user or requester's manager; require-all steps",
        "Delegation windows, comments, cancel, escalation reminders for overdue requests",
        "Inbox for approvers, timeline per request, company-wide history",
        "Completion hooks update the source record (PR approved/rejected, leave decided) and emit approval.decided webhooks",
        "Already wired: purchase requisition submission and leave requests",
    ],
    tech_notes="approval_store.submit() returns None when no workflow matches so callers keep their manual path."
))
story.append(Spacer(1, 3 * mm))
story.append(module_card(
    "Fixed Assets & Depreciation", "/assets/",
    "Asset register with Ethiopian tax-class defaults and automatic monthly depreciation.",
    [
        "Categories seeded per company: buildings 5% SL, intangibles 10% SL, computers 25%, other assets 20%",
        "Straight-line, declining balance (switching), sum-of-years-digits, units-of-production schedules",
        "Idempotent monthly run (day 1, 02:00) with preview and confirm; never below salvage value",
        "Posting to the general ledger (depreciation expense / accumulated depreciation)",
        "Disposals with gain/loss, maintenance log, asset register Excel export, dashboard charts",
    ],
    tech_notes="Decimal arithmetic quantised to 2 dp; final period plugs rounding exactly to salvage."
))
story.append(Spacer(1, 3 * mm))
story.append(module_card(
    "Report Builder, PDF Export & Scheduled Reports", "/reports/",
    "Self-service reporting over a whitelisted catalogue of 28 data sources — no SQL, no developer.",
    [
        "Pick source, columns, filters, grouping, aggregates, sort, date presets (incl. Ethiopian fiscal year)",
        "Preview, save, share; bar/line/pie charts; HTML, Excel, CSV and PDF output",
        "Prebuilt templates: income by month, expenses by category, VAT summary, bids by status, payroll cost, stock valuation",
        "Daily / weekly / monthly schedules e-mailed with attachments; run history with downloads",
        "Safe query compiler: only catalogue identifiers, parameterised values, company scoping always enforced",
    ],
    tech_notes="reports_catalog.py, reports_engine.py, reports_jobs.py (15-minute scheduler tick)."
))

# ═══════════════════════════════════════════════════════════════════════════════
# 26. MANUFACTURING ERP (v2.3): PRODUCTION, QUALITY, COMMERCIAL
# ═══════════════════════════════════════════════════════════════════════════════
story.append(PageBreak())
story += section_header("26. Manufacturing ERP: Production, Quality, Commercial (v2.3)", "◆")
story.append(Paragraph(
    "Release 2.3 adds a complete manufacturing layer built to the requirements of an Ethiopian "
    "cable manufacturer's ERP tender (process mapping §7.2, sales & marketing §7.7, quality "
    "management §7.8). The three modules share the approval engine, document storage, "
    "Amharic interface, Ethiopian calendar and the existing inventory, procurement and "
    "general-ledger modules.", sBody))
story.append(Spacer(1, 3 * mm))

story.append(Paragraph("26.1 End-to-end process map", sH2))
story.append(Paragraph(
    "Customer purchase order → Sales Order (three designated approvers) → Planning & Engineering: "
    "Manufacturing Order, Technical Data Sheet, annual raw-material plan → Property Administration: "
    "store and purchase requisitions → Procurement office and management approval → quotations, "
    "supplier samples → Quality: incoming inspection → receipt and storage → release of TDS and "
    "Manufacturing Order → Production → in-process and final inspection → finished-goods inventory → "
    "market finished-goods store → dispatch → customer acceptance. The process-map screen shows every "
    "step with its live status for any sales order or manufacturing order and links to the owning module.",
    sBody))
story.append(Spacer(1, 3 * mm))

story.append(module_card(
    "Production", "/manufacturing/",
    "Plants, lines, machines, engineering data and the complete production-order cycle with shop-floor data capture.",
    [
        "Organisation: plants by facility / location / product group, work centres with capacity and cost rate, machines with status",
        "Engineering: versioned Technical Data Sheets (one approved per product), versioned Bills of Material for finished and semi-finished goods, routings with per-operation process parameters (die, nipple, zone temperature, diameter, lay length, thickness)",
        "Planning: weekly to annual production plans per line / variant / SKU, capacity planning (calendar × shifts vs planned hours), annual raw-material plan exploded from plan × BOM and submitted as store + purchase requisitions",
        "Production orders for make-to-stock and make-to-order (raised from sales orders) with gapless numbering and Planning → Release → Confirmation → Closing; release gated by incoming-inspection results and the approval engine",
        "Shop floor: hourly / shift output, input, rolls, length, weight, scrap by type, rework, lot and drum numbers; material issue / consumption / return; downtime by category and predefined reason; machine and labour time incl. setup",
        "Costing: planned vs actual per order and product; consumption and output journals posted to the ledger; finished-goods transfer to store and inventory receipt",
        "Reports (HTML + Excel): performance per machine, raw material converted to finished goods, finished goods delivered to store, raw-material status, scrap generated, utilisation & downtime, plan vs actual, line efficiency, order cycle, BOM per order",
    ],
    tech_notes="34 mfg_* tables; daily KPI job; MANUFACTURING_MODULE.md maps each tender requirement to a screen."
))
story.append(PageBreak())
story.append(module_card(
    "Quality Management", "/quality/",
    "Inspection plans, the full set of cable inspection forms, calibration, complaints, CAPA, NCR and audits.",
    [
        "Specification sets per product with IEC / Ethiopian Standard / ISO values and tolerances; automatic spec-vs-actual evaluation",
        "Raw material inspection with supplier disposition (accept / reject / return / replacement); cable in-process inspection; wire insulation inspection; final product inspection with Certificate of Analysis; wire packing summary; AAC / ABC conductor delivery reports",
        "Calibration register with valid / due-soon / expired status and daily reminders",
        "Customer complaints with root-cause analysis; corrective & preventive actions with overdue tracking; non-conformance reports with disposition; internal audits with checklists — each can raise the next",
        "Reports: periodic mean & standard deviation per parameter, stability trends, supplier compliance, material yield, SPC control charts (UCL/LCL, Cp/Cpk), defect rates, lot history card, non-conforming summaries, CAPA reminder reports, audit schedule / history",
        "Attachments (photos, test results, certificates) via document storage; webhook events on failed inspections and NCRs",
    ],
    tech_notes="quality_forms.py holds the pure evaluation and SPC maths; QUALITY_MODULE.md maps the tender list."
))
story.append(Spacer(1, 3 * mm))
story.append(module_card(
    "Commercial — Sales & Marketing", "/commercial/",
    "From proforma to cash for a make-to-order manufacturer, plus marketing performance tracking.",
    [
        "Customers with credit limits and terms, product catalog and price lists, discounts, territories, sales representatives and commissions",
        "Proforma invoice → Sales Order approved by three designated personnel → Manufacturing Order request to Planning & Engineering → Delivery Instruction → Dispatch → Invoice (VAT income + ERCA e-invoice) → receipts",
        "Inventory availability check and reservation, credit-limit control, sales returns and credit notes, sales forecasts, tender-format documents with header / footer / ISO document numbers and prepared / checked / approved signatures",
        "Marketing: campaigns with budget and attributed revenue, events, leads and conversion, competitor notes, segmentation and retention",
        "Reports: quotation / order / invoice / credit sales, customer balances, product revenue and pricing, delivery and fulfilment, forecast and trend, rep and territory, VAT and sales summary, executive dashboard",
    ],
    tech_notes="COMMERCIAL_MODULE.md maps the tender list; approval engine hook for sales_order decisions."
))

# ═══════════════════════════════════════════════════════════════════════════════
# 27. SECURITY SERVICES (v2.4): OPERATIONS + BANK RECONCILIATION
# ═══════════════════════════════════════════════════════════════════════════════
story.append(PageBreak())
story += section_header("27. Security Services: Operations & Bank Reconciliation (v2.4)", "◆")
story.append(Paragraph(
    "Release 2.4 adds the operations layer a manned-guarding company needs — who is posted "
    "where, on which shift, whether they turned up, what kit they carry and what the client "
    "is billed — plus a proper bank reconciliation for the finance team. Both modules reuse "
    "the existing employee records, payroll, contracts, inventory, approvals and the Amharic "
    "interface.", sBody))
story.append(Spacer(1, 3 * mm))
story.append(module_card(
    "Security Operations", "/secops/",
    "Client sites, posts, guard rosters, attendance, deployment control, kit and incidents, with a monthly feed into payroll.",
    [
        "Clients linked to contracts with a billing rate per guard-hour; sites with post orders, GPS, supervisor and required guard grade; posts with coverage (24h / day / night), guards required and armed flag",
        "Guard profiles on top of employee records: grade, licence and firearm-permit expiry, medical fitness, home site — expiring documents flagged on the dashboard and reminded 30 and 7 days ahead",
        "Weekly roster builder per site (posts × days × shifts) with double-booking checks, auto-fill from last week and publish; guards see their duties in self-service and on Telegram",
        "Attendance: supervisor bulk sheet, guard self check-in / check-out with optional GPS, Telegram check-in API, nightly no-show marking; hours, night hours, overtime and lateness computed per duty",
        "Deployment dashboard: posts uncovered today, guards on duty, absences and lateness, open incidents, coverage % per site; coverage-gap report for any period",
        "Kit register for uniforms, radios, torches, batons and firearms issued to guards or client sites (serial, size, condition, client-owned), outstanding-kit check on exit, inventory movements posted",
        "Incident reports with gapless numbers, severity, police reference and photo attachments",
        "Payroll feed per month (days present / absent, overtime pay and night allowance at labour-proclamation multipliers) exported in the payroll import layout; client billing-hours summary per site",
    ],
    tech_notes="SECURITY_OPS_MODULE.md maps each requirement to a screen; hourly rate = basic salary / (work days x hours per day)."
))
story.append(Spacer(1, 3 * mm))
story.append(module_card(
    "Bank Reconciliation", "/bank/",
    "Monthly reconciliation of every bank account against the general ledger.",
    [
        "Bank accounts mapped to ledger accounts (CBE, Awash, Dashen, Abyssinia, Zemen and others)",
        "Statement import from Excel or CSV with automatic column detection for common Ethiopian bank exports and duplicate protection",
        "Workbench: unmatched statement lines beside unreconciled ledger lines; auto-match on amount, date and reference, manual match / unmatch, exclusions",
        "Adjustments for bank charges, interest and corrections posted to the ledger from the workbench",
        "Reconciliation statement (statement balance +/- outstanding deposits and payments vs ledger balance), unreconciled-items ageing, bank-charges summary, cash position across accounts",
    ],
    tech_notes="Ledger tables are never altered; reconciled lines are tracked in the module's own table."
))

# ═══════════════════════════════════════════════════════════════════════════════
# 28. INTEGRATION MAP, BACKGROUND JOBS & LOCALISATION
# ═══════════════════════════════════════════════════════════════════════════════
story.append(PageBreak())
story += section_header("28. Integration Map, Background Jobs & Localisation", "◆")
story.append(Paragraph(
    "The modules are not silos. The table below lists the places where one module writes into "
    "another, which is what turns 38 modules into one system: a sales order approved in Commercial "
    "becomes a production order, a guard's attendance becomes overtime in Payroll, and every "
    "invoice, payment and adjustment ends in the general ledger.", sBody))
story.append(Spacer(1, 2 * mm))
story.append(Paragraph("28.1 Cross-module integration points", sH2))
integration_rows = [
    ["Commercial sales order (approved)", "Manufacturing", "Production order created from the sales order (make-to-order); MO number assigned gaplessly"],
    ["Manufacturing consumption / output", "Journal", "Material-issue and finished-goods journals posted to the ledger; finished goods received into inventory"],
    ["Quality raw-material inspection", "Manufacturing", "Rejected lots cannot be issued to a production order"],
    ["Commercial invoice", "VAT portal · ERCA", "Invoice posted as VAT income and numbered in the ERCA series; optional webhook event"],
    ["Security Ops attendance", "Payroll", "Monthly feed: days present, night hours, overtime at labour-proclamation multipliers, in the payroll import layout"],
    ["Security Ops kit issue", "Inventory", "Stock movement posted when the kit item is linked to an inventory item"],
    ["Bank reconciliation adjustments", "Journal", "Bank charges and interest posted to the mapped ledger account"],
    ["Fixed-asset depreciation run", "Journal", "Monthly depreciation expense / accumulated depreciation posting (day 1, 02:00)"],
    ["Mobile-money receipts", "VAT income / expenses", "Scored match suggestions; confirmed matches mark the record paid"],
    ["Any approvable entity", "Approval engine", "Purchase requisitions, leave, CAPA, sales orders, production orders and raw-material plans call request_approval(); decisions sync the source record"],
    ["Any business event", "Webhooks · Telegram", "Signed outbound deliveries with retry; Telegram digest and inline approve / reject"],
    ["Contracts · Quality · Security Ops attachments", "Document storage", "Nextcloud WebDAV when configured, local disk otherwise; preview and download in place"],
]
story.append(feature_table(["From", "To", "Mechanism"], integration_rows, col_widths=[48*mm, 32*mm, CW - 80*mm]))
story.append(Spacer(1, 3 * mm))

story.append(Paragraph("28.2 Scheduled background jobs (APScheduler, inside the web service)", sH2))
jobs_rows = [
    ["Approvals", "interval", "Escalation reminders for overdue steps; delegation expiry"],
    ["Fixed assets", "day 1 · 02:00", "Idempotent monthly depreciation run and GL posting"],
    ["Webhooks", "interval", "Retry pending deliveries with back-off; prune delivery logs"],
    ["Mobile money", "interval · daily", "Process provider notifications; auto-match receipts against VAT records"],
    ["Report builder", "every 15 min", "Run due daily / weekly / monthly schedules and e-mail the output"],
    ["Telegram", "07:30 daily · interval", "Digest to subscribers; outbox retry"],
    ["Manufacturing", "06:00 daily · Mon 05:30", "Daily KPIs per plant and line; past-due order flags"],
    ["Quality", "daily", "Calibration due / expired and CAPA overdue reminders"],
    ["Commercial", "06:30 daily · day 1", "Credit-limit check per customer; monthly forecast roll-forward"],
    ["Security Ops", "06:00 daily · day 1", "No-show marking, licence and permit expiry flags; monthly payroll feed"],
    ["Backup", "nightly (host cron)", "Database dump and uploads archive; heartbeat ping to the monitoring stack"],
]
story.append(feature_table(["Module", "Schedule", "Job"], jobs_rows, col_widths=[32*mm, 38*mm, CW - 70*mm]))
story.append(Spacer(1, 3 * mm))

story.append(Paragraph("28.3 Localisation in practice", sH2))
story.append(Paragraph(
    "Every screen, menu, report label and validation message is wrapped in the translation "
    "function; the Amharic catalogue covers all 10,900 wrapped strings with no untranslated "
    "entries. Dates are stored as ISO values and rendered in both calendars: the navigation bar "
    "shows today's Ethiopian date, every date column can show the Ethiopian date beside the "
    "Gregorian one, and every date input carries an Ethiopian-calendar badge and picker. The "
    "fiscal year follows Hamle 1 – Sene 30; Ge'ez numerals are available for formal documents. "
    "Figure 8 in Appendix A shows the dashboard in Amharic.", sBody))
story.append(Spacer(1, 2 * mm))
story.append(Paragraph("28.4 Module engineering pattern", sH2))
story.append(Paragraph(
    "Each module is three files: a data store (schema and queries, company-scoped), a router "
    "(screens and JSON endpoints) and an optional jobs file. The application registers routers "
    "through a tolerant factory, creates each store's tables with CREATE TABLE IF NOT EXISTS and "
    "wires the jobs at start-up, so a missing or failing optional module can never prevent the "
    "system from starting. Test coverage: 341 automated tests for the risk and screener tooling "
    "and module-level test suites for every 2.2 – 2.4 module (approval engine, webhooks signing, "
    "manufacturing logic, quality evaluation, security operations, bank matching).", sBody))

# ═══════════════════════════════════════════════════════════════════════════════
# APPENDIX A — APPLICATION SCREENS
# ═══════════════════════════════════════════════════════════════════════════════
story.append(PageBreak())
story += section_header("Appendix A — Application Screens", "◆")
story.append(Paragraph(
    "The following figures show representative EBMS screens across the modules, rendered at "
    "print resolution (3000 × 1920 px) in the layout and colour scheme of the application: grouped "
    "sidebar navigation, Gregorian and Ethiopian dates in the top bar, KPI cards, data tables and "
    "status badges. Figures 8 to 20 cover the modules added in releases 2.2 to 2.4. Data shown is "
    "illustrative sample data for a cable manufacturer and a guarding company.",
    sBody))
story.append(Spacer(1, 3 * mm))

_screenshots = [
    ("01_dashboard.png",
     "Figure 1 — Main Dashboard",
     "KPI cards aggregated from every module (employees, VAT payable for the current return, open CPOs, "
     "inventory alerts, bids, payroll, approvals waiting, production output), the latest ledger postings with "
     "their source module, and the overnight job summary (depreciation, Telegram digest, report schedules, "
     "credit check, no-show marking, backup)."),
    ("02_payroll.png",
     "Figure 2 — Payroll — Employee Register",
     "Employee register with department, position, basic salary, allowances and pension rate. Summary cards "
     "show gross payroll, PAYE under Proclamation 1395/2025 and the 7 % / 11 % pension split; guards' hours "
     "arrive from the Security Operations payroll feed. Actions: add, Excel import, calculate, payslips, bank file."),
    ("03_vat.png",
     "Figure 3 — VAT Portal — Financial Summary",
     "Gross income and expenses, output and input VAT and the net amount payable to the Ministry of Revenues, "
     "with the income register showing TIN, VAT type (standard, exempt, zero-rated export), VAT and net per "
     "record. The button opens the computed ERCA monthly return (Figure 9)."),
    ("04_letters.png",
     "Figure 4 — Letters & E-Signatures",
     "Letter register with sequential references, PM / FM / MD signature indicators (green signed, grey pending) "
     "and dispatch status. Compose, mail tracker, signature pads and templates are one click away."),
    ("05_inventory.png",
     "Figure 5 — Inventory Management",
     "Raw material, finished goods, spare parts and uniforms in one register with on-hand, reserved (from "
     "Commercial sales orders), minimum stock, unit cost and value; red badges mark items below the reorder point."),
    ("06_siem.png",
     "Figure 6 — SIEM Security Event Log",
     "Active alerts (brute force with automatic lockout, large imports, off-hours API-key use) above the full "
     "event log: timestamp, IP, user or API key, module, endpoint, severity and result for every mutation and job."),
    ("07_bids.png",
     "Figure 7 — Bid Tracker with Results and Confidential Documents",
     "Active tender register with deadlines, amounts and handlers; the bid-results table records every bidder's "
     "price and rank after the opening, and supplier price breakdowns are stored as confidential documents "
     "visible to administrators only."),
    ("08_amharic.png",
     "Figure 8 — Dashboard in Amharic with Ethiopian Calendar",
     "The same dashboard after switching the language: navigation, cards, table headings and statuses in "
     "Amharic, dates shown in both the Ethiopian (E.C.) and Gregorian calendars, and the Ethiopian date badge "
     "and picker that appears under every date field."),
    ("09_erca_vat_return.png",
     "Figure 9 — ERCA Monthly VAT Return, Invoice Series and Withholding",
     "The declaration lines (taxable, zero-rated and exempt sales, input VAT, credit carried forward, net payable) "
     "computed from the VAT portal for the Ethiopian month, exports to PDF, Excel and the audit package; the "
     "gapless invoice series with its tamper-evident hash chain; and the withholding register at 2 % and 30 %."),
    ("10_mobile_money.png",
     "Figure 10 — Mobile Money Reconciliation Workbench",
     "Telebirr, CBE Birr and M-Pesa balances, suggested matches between received payments and open income "
     "records scored on amount, date, reference and payer, the payment accounts with their capture mode, and the "
     "log of signed inbound provider notifications."),
    ("11_approvals.png",
     "Figure 11 — Approval Engine Inbox and Timeline",
     "Requests waiting for the signed-in approver across modules (purchase requisitions, sales orders, leave, "
     "CAPA, production orders, raw-material plans, payments) with step position, due date and one-click decisions, "
     "and the sequential three-approver timeline of a sales order above the amount band."),
    ("12_fixed_assets.png",
     "Figure 12 — Fixed Assets Register and Depreciation Run",
     "Asset register with Ethiopian tax classes, acquisition cost, method (straight-line, declining balance, "
     "sum-of-years, units of production), accumulated depreciation and net book value; the monthly run preview "
     "by category with its GL accounts, and the seeded tax classes."),
    ("13_report_builder.png",
     "Figure 13 — Report Builder",
     "Choose one of 28 whitelisted data sources, pick columns, filters (including the Ethiopian fiscal year), "
     "grouping and chart type, preview the result, export to Excel or PDF, or schedule it by e-mail."),
    ("14_production_orders.png",
     "Figure 14 — Manufacturing Orders and Shop-floor Logging",
     "Production orders with gapless MO numbers, linked sales orders, lifecycle status and progress; the hourly "
     "shop-floor log for one order (output, scrap, downtime with reason) and its BOM materials with planned, "
     "issued and consumed quantities and lot numbers."),
    ("15_process_map.png",
     "Figure 15 — End-to-end Process Map",
     "The sixteen-step customer-order-to-delivery flow (tender §7.2) with live status per sales order; each step "
     "names its owning department and links to the module that performs it."),
    ("16_quality_spc.png",
     "Figure 16 — Quality: Final Inspection, SPC, Calibration and CAPA",
     "A final product inspection evaluated automatically against IEC specification values, raising a "
     "non-conformance report on failure and issuing the certificate of analysis on pass; the SPC control chart "
     "with UCL / LCL and Cp / Cpk; the calibration register and open CAPA / NCR items."),
    ("17_commercial_pipeline.png",
     "Figure 17 — Commercial Order-to-Cash Pipeline",
     "Sales orders from proforma to receipt with approval progress, credit-limit status, stage, linked "
     "manufacturing order and invoice; below, credit control, forecast versus actual by territory and "
     "marketing campaigns with leads won."),
    ("18_security_ops.png",
     "Figure 18 — Security Operations Deployment Dashboard",
     "Posts uncovered today, guards on duty, absences and expiring licences; the weekly roster per site "
     "(posts × days × shifts) with an uncovered night shift highlighted; today's attendance with GPS and "
     "Telegram check-ins; and the monthly attendance-to-payroll feed."),
    ("19_bank_reconciliation.png",
     "Figure 19 — Bank Reconciliation Workbench",
     "Imported statement lines beside the ledger lines of the mapped account, auto-matched on amount, date and "
     "reference, with adjustments for bank charges and interest posted from the workbench and the reconciliation "
     "statement closing at zero difference."),
    ("20_customer_portal.png",
     "Figure 20 — Customer & Supplier Portal",
     "Mobile view of a customer's invoices with payment status and a support-ticket entry point; supplier view "
     "scoped to the supplier's own TIN with purchase orders, payments received and an RFQ response form. Portal "
     "users have their own identity, session and rate limiter."),
]

for idx, (fname, title, caption) in enumerate(_screenshots):
    img_path = os.path.join(SCREENSHOTS_DIR, fname)
    if not os.path.exists(img_path):
        story.append(Paragraph(f"[Screenshot not found: {fname}]", sNote))
        continue

    try:
        from PIL import Image as _PILImage
        with _PILImage.open(img_path) as _im:
            _ratio = _im.height / _im.width
    except Exception:
        _ratio = 640 / 1000
    img_obj = RLImage(img_path, width=CW, height=CW * _ratio)
    img_table = Table(
        [[img_obj]],
        colWidths=[CW],
        style=TableStyle([
            ("BOX",           (0,0), (-1,-1), 1.5, C_TEAL),
            ("TOPPADDING",    (0,0), (-1,-1), 0),
            ("BOTTOMPADDING", (0,0), (-1,-1), 0),
            ("LEFTPADDING",   (0,0), (-1,-1), 0),
            ("RIGHTPADDING",  (0,0), (-1,-1), 0),
        ])
    )
    cap_table = Table(
        [[Paragraph(caption, S(f"Cap{idx}",
                               fontName="Helvetica-Oblique", fontSize=8,
                               textColor=C_SUBTEXT, leading=11))]],
        colWidths=[CW],
        style=TableStyle([
            ("BACKGROUND",    (0,0), (-1,-1), C_LIGHT),
            ("TOPPADDING",    (0,0), (-1,-1), 4),
            ("BOTTOMPADDING", (0,0), (-1,-1), 4),
            ("LEFTPADDING",   (0,0), (-1,-1), 8),
            ("BOX",           (0,0), (-1,-1), 0.5, C_BORDER),
        ])
    )
    story.append(KeepTogether([Paragraph(f"<b>{title}</b>", sH2), img_table, cap_table, Spacer(1, 6 * mm)]))

# ═══════════════════════════════════════════════════════════════════════════════
# APPENDIX B — SAMPLE DATA SHEET
# ═══════════════════════════════════════════════════════════════════════════════
story += section_header("Appendix B — Sample Data Sheet", "◆")
story.append(Paragraph(
    "Representative sample records from each major module, "
    "illustrating the data fields, value formats, and Ethiopian-specific "
    "content stored in EBMS.",
    sBody))
story.append(Spacer(1, 3 * mm))

# B1 Employees
story.append(Paragraph("B1. Employee Register (Sample)", sH2))
story.append(feature_table(
    ["Emp ID", "Name", "Department", "Position", "Basic Salary", "Hire Date", "TIN"],
    [
        ["EMP-001", "Abebe Girma",      "Finance",    "Finance Manager",  "ETB 45,000", "2021-03-01", "0021384"],
        ["EMP-002", "Tigist Bekele",    "HR",         "HR Officer",       "ETB 32,000", "2022-06-15", "0038271"],
        ["EMP-003", "Yohannes Tadesse", "IT",         "Systems Admin",    "ETB 38,500", "2020-09-01", "0049153"],
        ["EMP-004", "Hiwot Alemu",      "Operations", "Project Manager",  "ETB 52,000", "2019-01-10", "0061847"],
        ["EMP-005", "Solomon Mengesha", "Finance",    "Accountant",       "ETB 28,000", "2023-02-20", "0074392"],
    ],
    col_widths=[18*mm, 35*mm, 26*mm, 35*mm, 26*mm, 22*mm, 18*mm]
))
story.append(Spacer(1, 3 * mm))

# B2 Payroll calc
story.append(Paragraph("B2. Payroll Calculation — March 2026 (EMP-004: Hiwot Alemu)", sH2))
story.append(feature_table(
    ["Component", "Amount (ETB)", "Notes"],
    [
        ["Basic Salary",              "52,000",   "Gross monthly basic"],
        ["Transport Allowance",       "2,000",    "Non-taxable per proclamation"],
        ["Housing Allowance",         "3,000",    "Taxable allowance"],
        ["Overtime (8 hrs x 1.25)",   "2,500",    "Regular overtime rate"],
        ["Gross Taxable Income",      "57,500",   "Basic + taxable allowances + OT"],
        ["Income Tax (PAYE)",         "-18,075",  "Proclamation 1395/2025: 57,500 x 35% - 2,050 quick deduction"],
        ["Employee Pension (7%)",     "-3,640",   "7% of basic salary"],
        ["CPO Deduction",             "0",        "No outstanding CPO this period"],
        ["NET PAY",                   "35,785",   "Deposited to CBE account"],
        ["Employer Pension (11%)",    "5,720",    "Additional cost to organisation"],
    ],
    col_widths=[65*mm, 38*mm, CW - 103*mm]
))
story.append(Spacer(1, 3 * mm))

# B3 VAT Income
story.append(Paragraph("B3. VAT Income Records (Sample — March 2026)", sH2))
story.append(feature_table(
    ["Date", "Description", "Client", "Gross (ETB)", "VAT Type", "VAT (ETB)", "Net (ETB)"],
    [
        ["2026-03-01", "Consultancy Invoice #042",  "Ethio Telecom", "380,000", "Std 15%", "49,565",  "330,435"],
        ["2026-03-03", "Software License Supply",   "CBE Treasury",  "120,000", "Std 15%", "15,652",  "104,348"],
        ["2026-03-08", "Training Services",         "Awash Bank",    "75,000",  "Exempt",  "0",       "75,000"],
        ["2026-03-12", "Equipment Rental",          "MOF Ethiopia",  "95,000",  "Std 15%", "12,391",  "82,609"],
        ["2026-03-15", "IT Support Contract Q1",    "MoBiSA",        "210,000", "Std 15%", "27,391",  "182,609"],
    ],
    col_widths=[22*mm, 46*mm, 28*mm, 24*mm, 18*mm, 20*mm, 22*mm]
))
story.append(Spacer(1, 3 * mm))

# B4 Letters
story.append(Paragraph("B4. Letter Register with Signature Timestamps (Sample)", sH2))
story.append(feature_table(
    ["Ref", "Date", "Subject", "Recipient", "PM Signed", "FM Signed", "MD Signed", "Status"],
    [
        ["REF-0024", "Mar 15", "Equipment Procurement Approval",  "Ministry of Finance", "15-Mar 21:00", "15-Mar 21:30", "15-Mar 22:00", "Sent"],
        ["REF-0023", "Mar 14", "Q1 Audit Report Submission",      "ERCA",                "14-Mar 16:00", "14-Mar 16:45", "14-Mar 17:30", "Sent"],
        ["REF-0022", "Mar 13", "Staff Training Schedule FY2026",  "HR Department",       "13-Mar 09:00", "13-Mar 09:30", "—",            "Pending"],
        ["REF-0021", "Mar 12", "Vendor Contract Renewal Notice",  "Ethio Telecom",       "12-Mar 14:00", "—",            "—",            "Pending"],
    ],
    col_widths=[16*mm, 14*mm, 44*mm, 28*mm, 24*mm, 24*mm, 24*mm, 20*mm]
))
story.append(Spacer(1, 3 * mm))

# B5 CPO
story.append(Paragraph("B5. CPO Records (Sample)", sH2))
story.append(feature_table(
    ["CPO ID", "Payee Name", "Date", "Amount (ETB)", "Bid Ref", "Returned", "Return Date"],
    [
        ["CPO-001", "Abebe Girma",        "2026-01-10", "45,000",  "BID-018", "Yes", "2026-03-05"],
        ["CPO-002", "Ethio Suppliers Ltd","2026-01-15", "120,000", "BID-019", "No",  "—"],
        ["CPO-003", "Solomon Mengesha",   "2026-02-01", "30,000",  "BID-020", "Yes", "2026-02-28"],
        ["CPO-004", "Global Tech PLC",    "2026-02-14", "280,000", "BID-021", "No",  "—"],
        ["CPO-005", "Tigist Bekele",      "2026-03-01", "22,500",  "BID-022", "No",  "—"],
    ],
    col_widths=[18*mm, 40*mm, 22*mm, 28*mm, 20*mm, 18*mm, 24*mm]
))
story.append(Spacer(1, 3 * mm))

# B6 Inventory
story.append(Paragraph("B6. Inventory Items (Sample)", sH2))
story.append(feature_table(
    ["SKU", "Item Name", "Category", "Stock", "Min", "Unit Price (ETB)", "Method", "Status"],
    [
        ["ITM-001", "Dell Laptop 15\" i7",    "IT Equipment", "12", "5",  "85,000",  "FIFO", "OK"],
        ["ITM-002", "Projector Epson EB-X51", "AV Equipment", "3",  "2",  "42,000",  "FIFO", "OK"],
        ["ITM-003", "HP Printer LaserJet",    "IT Equipment", "2",  "3",  "28,500",  "FIFO", "Low"],
        ["ITM-004", "Office Chair Ergonomic", "Furniture",    "8",  "4",  "7,200",   "FIFO", "OK"],
        ["ITM-005", "Generator 10KVA",        "Power",        "1",  "1",  "195,000", "FIFO", "OK"],
        ["ITM-006", "UPS 3KVA APC",           "Power",        "0",  "2",  "32,000",  "FIFO", "Low"],
    ],
    col_widths=[16*mm, 38*mm, 24*mm, 12*mm, 10*mm, 28*mm, 16*mm, 26*mm]
))
story.append(Spacer(1, 3 * mm))

# B7 SIEM Events
story.append(Paragraph("B7. SIEM Security Events (Sample)", sH2))
story.append(feature_table(
    ["Timestamp", "IP Address", "User", "Module", "Endpoint", "Status"],
    [
        ["2026-03-15 22:31:04", "192.168.1.10", "admin",    "payroll", "POST /payroll/calculate",        "success"],
        ["2026-03-15 22:28:17", "192.168.1.10", "admin",    "letters", "POST /letters/sign",              "success"],
        ["2026-03-15 21:55:42", "41.94.22.180", "testuser", "api",     "GET /api/v1/export/employees",    "success"],
        ["2026-03-15 21:42:11", "41.94.22.180", "—",        "auth",    "POST /auth/login",                "failed"],
        ["2026-03-15 21:41:55", "41.94.22.180", "—",        "auth",    "POST /auth/login",                "failed"],
        ["2026-03-15 20:14:33", "10.0.0.5",     "finance",  "vat",     "POST /vat/income/add",            "success"],
    ],
    col_widths=[36*mm, 26*mm, 20*mm, 18*mm, 52*mm, 18*mm]
))

# ── Final spacer ──────────────────────────────────────────────────────────────
story.append(Spacer(1, 8 * mm))
story.append(hr(C_GOLD, 1.5))
story.append(Paragraph(
    "Ethiopian Business Management System  ·  Technical Capabilities Reference  ·  "
    f"Generated {date.today().strftime('%B %d, %Y')}  ·  Prepared for prospective clients",
    S("Footer2", fontName="Helvetica-Oblique", fontSize=8,
      textColor=C_SUBTEXT, alignment=TA_CENTER)
))

# ── Build PDF ─────────────────────────────────────────────────────────────────
doc.build(story, onFirstPage=cover_page, onLaterPages=_footer)
print(f"PDF generated: {OUT}")
