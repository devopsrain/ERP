# Ethiopian Business Management System — Architecture Map

**Release 2.4.0 · updated 2026-11-02** (previous revision described 2.0.0). Companion documents:
`web/DB_DIAGRAM.md` (table-level schema), `web/CHANGELOG.md`, `MANUFACTURING_MODULE.md`, `QUALITY_MODULE.md`,
`COMMERCIAL_MODULE.md`, `SECURITY_OPS_MODULE.md`, `BANK_RECONCILIATION_MODULE.md`, `PAYMENT_PROVIDERS.md`,
`DELL_R430_FULL_DEPLOYMENT_GUIDE.md`, `monitoring/SETUP.md`, `nextcloud/SETUP.md`, `risk-sim/RUNBOOK.md`.

## High-Level Architecture

```
┌────────────────────────────────────────────────────────────────────────────────────┐
│                                   CLIENTS                                          │
│  Browser (Jinja2 SSR, EN/AM)  ·  Mobile app (REST /api/v2)  ·  Customer & supplier │
│  portal (/portal)  ·  Telegram bot  ·  3rd-party systems (API keys + webhooks)     │
└──────────────┬──────────────────────┬──────────────────────────┬───────────────────┘
               │ :80 → 301 → :443     │ :443                      │ Tailscale funnel
               ▼                      ▼                           ▼  (https, VPN-only LAN)
┌────────────────────────────────────────────────────────────────────────────────────┐
│                          NGINX  (reverse proxy, TLS termination)                   │
│   /api/*  → api_pool  (api:8001)      /*  → web_pool (web:8000)      /nginx-health │
│   gzip · 50 MB upload limit · security headers · Let's Encrypt cert (certbot)      │
└──────────┬─────────────────────────────┬───────────────────────────────────────────┘
           │                             │
     ┌─────▼─────┐               ┌───────▼─────┐        ┌──────────────────────────┐
     │  WEB APP  │               │  API APP    │        │  EVENT WORKER            │
     │ uvicorn   │               │ uvicorn     │        │ Redis pub/sub listener   │
     │ :8000     │               │ :8001       │        │ (payroll → journal, SIEM,│
     │ 2 workers │               │ 2 workers   │        │  backup log)             │
     │ + APScheduler jobs        │             │        └────────────┬─────────────┘
     └─────┬─────┘               └───────┬─────┘                     │
           ├─────────────────────────────┼───────────────────────────┤
     ┌─────▼─────────────────────────────▼───────────────────────────▼─────────────┐
     │                          SHARED INFRASTRUCTURE                               │
     │  ┌──────────────────┐  ┌──────────────┐  ┌────────────────────────────────┐  │
     │  │ PostgreSQL 16    │  │ Redis 7      │  │ Document storage facade        │  │
     │  │ :5432            │  │ :6379        │  │ web/document_storage.py        │  │
     │  │ ~230 tables      │  │ 256 MB LRU   │  │  ├─ Nextcloud (WebDAV + OCS    │  │
     │  │ RLS on 15 core   │  │ cache · pub/ │  │  │   share links) when         │  │
     │  │ tables, app-level│  │ sub · session│  │  │   NEXTCLOUD_* is set        │  │
     │  │ company_id on all│  │ store        │  │  └─ local disk fallback        │  │
     │  │ others           │  │              │  │     /app/web/data/…            │  │
     │  └──────────────────┘  └──────────────┘  └────────────────────────────────┘  │
     └──────────────────────────────────────────────────────────────────────────────┘

  SIDE STACKS (separate compose projects, no shared volumes or networks)
  ┌───────────────────────────┐ ┌──────────────────────────┐ ┌──────────────────────┐
  │ risk-sim/  :8080          │ │ nextcloud/               │ │ monitoring/  :3001   │
  │ Monte-Carlo VaR API +     │ │ Nextcloud + its own DB;  │ │ Uptime Kuma; HTTP,   │
  │ momentum screener job     │ │ EBMS talks WebDAV/OCS    │ │ TLS-expiry and push  │
  │ (yfinance, daily 07:00 UTC)│ │ over HTTPS               │ │ heartbeat monitors   │
  └───────────────────────────┘ └──────────────────────────┘ └──────────────────────┘
```

Compose services in the main stack: `web`, `api`, `event-worker`, `nginx`, `redis`, `postgres`
(volumes `app_data`, `redis_data`, `postgres_data`, `nginx_ssl`). Nginx binds `${HTTP_BIND_IP}:80` and
`${HTTPS_BIND_IP}:443` so that it never collides with the Tailscale funnel listener on the host.

---

## Request Flow (Input → Processing → Output)

```
 REQUEST                    MIDDLEWARE CHAIN                              RESPONSE
 ───────                    ────────────────                              ────────
 Browser                                                                 HTML page
 or API   ──►  Nginx  ──►  ┌──────────────────────────────────────┐  ──►  (EN or AM,
 client                    │ 1. Session decode (cookie)            │       G.C./E.C.
                           │ 2. CSRF validation                    │       dates)
                           │    (skipped: /portal/, /telegram/     │       or JSON
                           │     webhook, /webhooks/inbound/,      │
                           │     /i18n/)                           │
                           │ 3. Auth check (redirect / 401)        │
                           │    public: /portal/*, inbound hooks   │
                           │ 4. Company context (tenant)           │
                           │ 5. Module licence check (tier)        │
                           │ 6. Rate limiting (SlowAPI)            │
                           │ 7. Request logging (SIEM)             │
                           │ 8. Language resolution (i18n.get_lang)│
                           │ 9. Route handler                      │
                           │    ├─ Data store ──► Postgres          │
                           │    ├─ Cache ──► Redis                  │
                           │    ├─ Events ──► Redis pub/sub         │
                           │    ├─ approval_hooks.request_approval  │
                           │    ├─ document_storage (Nextcloud/disk)│
                           │    └─ webhook_data_store.emit(event)   │
                           │ 10. Sliding session refresh           │
                           └──────────────────────────────────────┘
```

---

## Module Map (45 routers · 37 data stores · 228 documented tables)

Each module follows the same pattern: `<mod>_data_store.py` (schema + queries, module-level
`ensure_schema()`), `<mod>_routes.py` (`APIRouter` with a prefix), optional `<mod>_jobs.py`
(`register_jobs(scheduler)`). `web/app.py` registers routers through `_reg(module, label)`, calls every
store's `ensure_schema()` lazily and wires the jobs, so a missing or broken optional module can never
stop the application from starting.

```
┌──────────────────────────┬──────────────────────────┬──────────────────────────┬─────────────────────────┐
│ ACCOUNTING & TAX         │ PEOPLE                   │ OPERATIONS & ASSETS      │ INDUSTRY SUITES (2.3/2.4)│
│                          │                          │                          │                         │
│ /accounts   chart (1)    │ /payroll  Ethiopian tax, │ /inventory (7)           │ /manufacturing (32)     │
│ /journal    double entry │   pension, payslips (6)  │ /procurement vendors,    │   plants, BOM, routings,│
│             (2)          │ /hrm leave, reviews,     │   PR→PO→GRN→invoice,     │   MO lifecycle, shop    │
│ /income-expense (2)      │   grievances, KPIs (10)  │   tenders (9)            │   floor, costing, KPIs  │
│ /transactions import &   │ /lms courses, quizzes,   │ /assets fixed assets &   │ /quality (17)           │
│   flagging (3)           │   certificates (9)       │   depreciation (5)       │   inspections, COA,     │
│ /vat 15 % VAT (3)        │ /comm chat channels (5)  │ /machinery fleet (7)     │   calibration, CAPA,    │
│ /erca VAT return,        │ /letters e-signatures    │ /bid tracker + results   │   NCR, audits, SPC      │
│   withholding, gapless   │   (json files)           │   (3)                    │ /commercial (31)        │
│   numbering (6)          │ /secops guards, sites,   │ /cpo (2)                 │   proforma→SO→MO→DI→    │
│ /payments mobile money   │   rosters, attendance,   │ /contract uploads (2)    │   dispatch→invoice      │
│   Telebirr/CBE Birr/     │   kit, incidents,        │ /project WBS, tasks,     │ /secops (15)            │
│   M-Pesa (5)             │   payroll feed (15)      │   site reports (6)       │   manned guarding ops   │
│ /bank reconciliation (6) │                          │ /ems venues, bookings (7)│                         │
│ /finance-mgmt GL, AR/AP, │                          │ /stakeholder shares,     │                         │
│   budgets, cost centres  │                          │   dividends (4)          │                         │
│   (9)                    │                          │                          │                         │
│ /forecast (reads others) │                          │                          │                         │
├──────────────────────────┴──────────────────────────┴──────────────────────────┴─────────────────────────┤
│ PLATFORM & ADMINISTRATION                                                                                 │
│ /auth (users, tokens, lockout) · /company multi-company portal · /provider tenant & licence admin        │
│ /approvals approval engine (5) · /reports report builder (3) · /webhooks + API keys (5)                  │
│ /portal customer & supplier portal (8) · /telegram bot (5) · /documents Nextcloud browser (4)            │
│ /i18n language switch · /siem (2) · /backup · /version · /overview · /sales marketing site               │
│ /api/v1 REST · /api/v2 mobile · /metrics · seamless UX (search, notifications, health)                   │
└───────────────────────────────────────────────────────────────────────────────────────────────────────────┘
 (n) = tables created by the module's data store.  Core tables (users, tenants, VAT, journal, inventory …)
 are created by aws-deployment/init_db.sql and documented in web/DB_DIAGRAM.md §1–17.
```

### Cross-module integration points

| From | To | Mechanism |
|------|----|-----------|
| Commercial sales order (approved) | Manufacturing production order | `manufacturing_data_store.create_order_from_sales_order` after the SO approval handler fires |
| Manufacturing consumption / output | Journal entries | GL postings from material issue and finished-goods transfer |
| Quality raw-material inspection | Manufacturing material issue | `latest_rm_result` blocks issue of rejected lots |
| Commercial invoice | VAT income + ERCA e-invoice | invoice posting writes `vat_income` and allocates a gapless ERCA number |
| Security Ops attendance | Payroll | monthly payroll feed (hours, night allowance, overtime) exported in the payroll import layout |
| Security Ops kit issue | Inventory | movement posted when the kit item is linked to an inventory item |
| Bank reconciliation adjustments | Journal entries | bank charges / interest posted to the mapped GL account |
| Fixed assets depreciation run | Journal entries | monthly job on day 1 at 02:00 |
| Mobile money payments | VAT income / expenses | reconciliation suggestions with match scores |
| Any entity (PR, leave, CAPA, SO, MO, RM plan) | Approval engine | `approval_hooks.request_approval(...)`; `register_on_decided` handlers sync the entity status |
| Any approval decision, payment, invoice … | External systems | `webhook_data_store` signed outbound deliveries with retry / back-off |
| Contracts, quality, secops attachments | Document storage | `document_storage` facade (Nextcloud or local disk) |

---

## Background Jobs (APScheduler in the web process)

| Module | Schedule | Job |
|--------|----------|-----|
| approvals | interval | escalation reminders for overdue steps |
| fixed_assets | day 1, 02:00 | idempotent monthly depreciation run + GL posting |
| webhooks | interval | retry pending deliveries; prune old logs |
| payments | interval / daily | process provider notifications; auto-match against VAT records |
| reports | every few minutes | run due report schedules and e-mail the output |
| telegram | 07:30 daily + interval | digest to subscribers; outbox retry |
| manufacturing | 06:00 daily, Mon 05:30 | daily KPIs per plant; past-due order flags |
| quality | daily | calibration due / CAPA overdue reminders |
| commercial | 06:30 daily, day 1 06:30 | credit-limit check; monthly forecast roll |
| secops | 06:00 daily, day 1 06:30 | no-show marking and expiring licences; monthly payroll feed |
| backup | configurable | database + uploads backup (`deploy/backup.sh` also pings Uptime Kuma) |

---

## Database Schema

The schema is documented table by table in `web/DB_DIAGRAM.md`. Summary by origin:

| Origin | Tables | Isolation |
|--------|--------|-----------|
| Core incl. payroll, HRM, finance, machinery, LMS (`DB_DIAGRAM.md` §1–17) | 47 | PostgreSQL RLS on 15 tables, `company_id` filters on the rest |
| Communication / Projects / Procurement / EMS / Contracts / Stakeholders (2.0, `DB_DIAGRAM.md` §18–22) | 33 | application-level `company_id` |
| Release 2.2 (approvals, fixed assets, webhooks, payments, ERCA, reports, portal, Telegram, documents) | 46 | application-level `company_id` |
| Release 2.3 (manufacturing, quality incl. 6 generated inspection tables, commercial) + `bid_results` | 81 | application-level `company_id` |
| Release 2.4 (security operations, bank reconciliation) | 21 | application-level `company_id` |

Every parent table added since 2.2 carries `company_id TEXT NOT NULL DEFAULT 'default'`; line and log tables
(order lines, approval steps, chat messages, Telegram outbox …) inherit tenancy through their parent row. All of
them are created with `CREATE TABLE IF NOT EXISTS` by the store's `ensure_schema()` at start-up, so upgrades need
no manual migration.
Gapless business numbers (ERCA invoices, MO, incidents, sales documents) come from per-module `*_sequences`
tables updated inside the writing transaction.

---

## Multi-Tenancy Isolation

```
                          REQUEST
                             │
                    ┌────────▼────────┐
                    │ Session Cookie   │  ← current_company_id
                    └────────┬────────┘
                             │
            ┌────────────────▼────────────────┐
            │ LAYER 1: App Middleware          │
            │ Sets request.state.company_id    │
            │ Auto-creates default tenant      │
            │ Caches tenant info in Redis      │
            └────────────────┬────────────────┘
                             │
            ┌────────────────▼────────────────┐
            │ LAYER 2: Module Licence Check    │
            │ Starter / Professional /         │
            │ Enterprise tiers gate modules    │
            └────────────────┬────────────────┘
                             │
            ┌────────────────▼────────────────┐
            │ LAYER 3: Data access             │
            │ Core tables: PostgreSQL RLS      │
            │   SET LOCAL app.current_company_id
            │ Module tables: every query is    │
            │   scoped by company_id in the    │
            │   data store                     │
            └─────────────────────────────────┘
```

Portal users (`portal_users`) are a separate principal type with their own session cookie, CSRF token and
rate limiter; they never obtain a staff session.

---

## Localisation (release 2.2)

```
web/i18n.py            _() Jinja global, get_lang(), |et_date, |dual_date, Ge'ez numerals
web/i18n_catalogue_*.py  per-area Amharic catalogues auto-merged at import (explicit core entries win)
web/ethiopian_calendar.py  JDN conversion, fiscal year Hamle 1 – Sene 30
static/js/ethiopian-calendar.js  E.C. badge + picker under every <input type="date">
/i18n/set/{lang}       language switch (session + cookie); Noto Sans Ethiopic loaded when Amharic is active
```

---

## Data Flow Examples

### Payroll Run (end-to-end)
```
User clicks "Run Payroll"
    │
    ▼
POST /payroll/run (month, year)
    │
    ├──► Read: employees (filtered by company_id)
    ├──► Read: allowance_definitions, deduction_definitions
    ├──► Read: secops_payroll_feed (optional — hours, night allowance, overtime for guards)
    ├──► Calculate: Ethiopian tax brackets, pension 7 % / 11 %
    │
    ├──► Write: payroll_data (one row per employee)
    ├──► Event: payroll.completed → Redis pub/sub
    │       ├──► Handler: auto-post journal_entries + journal_entry_lines
    │       ├──► Handler: log siem_events
    │       └──► Handler: backup_log entry
    │
    └──► Output: payroll summary page + payslips (PDF / Excel)
```

### Sales order to delivery (release 2.3)
```
Proforma ──► Sales order ──► approval engine (3 designated approvers)
                                  │ on approve: commercial handler
                                  ▼
                       Manufacturing order request ──► Production order (MO-YYYY-NNNNNN)
                                  │   plan → release → confirm (shop-floor logs) → close
                                  ▼
                       Finished goods → store ──► Delivery instruction ──► Dispatch
                                  ▼
                       Invoice ──► vat_income + ERCA number + optional webhook ──► Receipts
```

### Document upload (contracts, quality, security operations)
```
POST /contract/{id}/upload
    │
    ├──► document_storage.store(module="contract", file)
    │       ├── NEXTCLOUD_* set:  WebDAV PUT → Nextcloud, OCS share link, metadata row
    │       └── otherwise:        web/data/<module>/<id>/<file>, metadata row
    │
    └──► Inline preview / download via /contract/{id}/file/{doc_id}
```

### Inbound mobile-money notification
```
POST /webhooks/inbound/{provider}   (public, signature-verified, CSRF exempt)
    │
    ├──► webhook_inbound_log (raw payload, verification result)
    ├──► payments.process_inbound → payments row (idempotent on provider reference)
    └──► nightly auto-match job → suggestions against vat_income / vat_expenses
```

---

## Cache Strategy

```
┌──────────────┐     cache hit     ┌──────────────┐
│  Route       │ ◄──────────────── │  Redis        │
│  Handler     │                   │  (256MB LRU)  │
│              │ ──── cache miss ──►│  namespace:   │
│              │      ↓            │  acct:*       │
│              │  ┌───▼────┐       │               │
│              │  │Postgres│       │  Key patterns: │
│              │  │ query  │       │  tenant:{cid} │
│              │  └───┬────┘       │  inv:{cid}    │
│              │      │            │  txn:{cid}:p* │
│              │  ◄───┘ set cache  │  dash:{cid}   │
└──────────────┘ ──────────────── ►└──────────────┘
                                         │
                 On mutation:            │
                 invalidate_company_cache()
                 deletes per-module keys
```

---

## Auth & Security

```
┌───────────────────────────────────────────────────────────────┐
│                      SECURITY LAYERS                           │
├───────────────────────────────────────────────────────────────┤
│ 1. Network: server reachable only on the LAN and through the  │
│    Tailscale VPN / funnel; nginx bound to the LAN IP           │
│ 2. TLS termination (nginx, Let's Encrypt, auto-renew)         │
│ 3. Rate limiting (SlowAPI); separate limiter for the portal   │
│ 4. CSRF token validation (session + hidden field)             │
│ 5. Session auth (bcrypt passwords, 30 min sliding timeout)    │
│ 6. Bearer token auth (SHA-256 hashed API tokens / API keys    │
│    with scopes, per tenant)                                   │
│ 7. Signed webhooks (HMAC) in and out; SSRF guard on outbound  │
│ 8. Privilege levels (10 = viewer → 99 = super_admin)          │
│ 9. Account lockout (5 failures → 30 min lock)                 │
│ 10. Row-Level Security on core tables + company_id scoping    │
│ 11. SIEM audit logging; portal_audit; document_audit          │
│ 12. Security headers (CSP, HSTS, X-Frame-Options)             │
│ 13. Request size limit (25 MB default, 50 MB at nginx)        │
│ 14. Password policy (12+ chars, complexity, history)          │
│ 15. No built-in demo accounts: the first super-admin is       │
│    created from DEFAULT_ADMIN_* env vars (or a random         │
│    password logged once) and the variables are then removed   │
│ 16. Tamper-evident hash chain on ERCA invoice numbering       │
└───────────────────────────────────────────────────────────────┘
```

---

## Deployment Topology (reference installation)

```
Dell PowerEdge R430 · Ubuntu · Docker Compose
  /opt/ebms/Accounting        main stack (deploy/update.sh: git pull → migrate gate → rebuild)
  /opt/ebms/Accounting/risk-sim   side stack :8080 (deploy/update-risksim.sh)
  /opt/ebms/Accounting/nextcloud  side stack (deploy/update-nextcloud.sh)
  /opt/ebms/Accounting/monitoring Uptime Kuma :3001 (deploy/update-monitoring.sh)
  deploy/fix-https.sh          pins nginx to the LAN IP, re-points the Tailscale funnel, renews the cert
  deploy/backup.sh             nightly dump + uploads → S3-compatible bucket, heartbeat to Uptime Kuma
Access: LAN https://<lan-ip>, public name via Tailscale funnel; the server is never exposed directly.
Secrets live only in .env / override files on the server, never in git.
```
