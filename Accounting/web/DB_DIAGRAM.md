# 🗄️ Database Architecture — Ethiopian Business Management System
**v2.4.0 · PostgreSQL · Multi-tenant (RLS on core tables, company_id scoping elsewhere) · Updated 2026-11-02 (schema sections 1–17 generated 2026-04-21)**

---

## 📋 Quick Navigation

| # | Module | Tables | RLS |
|---|---|---|---|
| 1 | [🔐 Auth & Security](#1--auth--security) | `users` · `login_history` · `api_tokens` · `refresh_tokens` · `password_reset_tokens` | — |
| 2 | [🏢 Tenant / Multi-company](#2--tenant--multi-company) | `tenants` · `licenses` · `license_audit` | — |
| 3 | [🧾 VAT](#3--vat) | `vat_income` · `vat_expenses` · `vat_capital` | ✅ |
| 4 | [💰 Income & Expense](#4--income--expense) | `income_records` · `expense_records` | ✅ |
| 5 | [📒 Journal Entries](#5--journal-entries) | `journal_entries` · `journal_entry_lines` | ✅ |
| 6 | [📊 Chart of Accounts](#6--chart-of-accounts) | `chart_of_accounts` | ✅ |
| 7 | [🔄 Transactions](#7--transactions) | `transactions` · `flagged_accounts` · `transaction_import_history` | ✅ |
| 8 | [👥 Employees & Payroll](#8--employees--payroll) | `employees` · `payroll_data` · `allowance_definitions` · `deduction_definitions` · `employee_allowances` · `employee_deductions` | ✅ |
| 9 | [🏛️ HRM](#9--hrm) | `hrm_payroll_runs` · `hrm_leave_requests` · `hrm_training_records` · `hrm_performance_reviews` · `hrm_grievances` | — |
| 10 | [📈 Finance Management](#10--finance-management) | `fin_gl_entries` · `fin_ar_ap` · `fin_assets` · `fin_budgets` · `fin_shareholders` · `fin_dividends` | — |
| 11 | [📦 Inventory](#11--inventory) | 7 tables | ✅ |
| 12 | [📝 Bid Tracker](#12--bid-tracker) | `bid_records` · `bid_documents_meta` · `bid_results` | ✅ |
| 13 | [📋 CPO](#13--cpo) | `cpo_records` · `cpo_import_history` | ✅ |
| 14 | [⚙️ Machinery](#14--machinery) | 7 tables | — |
| 15 | [🎓 LMS](#15--lms) | `lms_courses` · `lms_learning_paths` · `lms_enrollments` · `lms_certificates` | — |
| 16 | [🛡️ SIEM](#16--siem) | `siem_events` · `siem_alerts` | — |
| 17 | [🗂️ System](#17--system) | `backup_log` · `version_registry` · `sales_contacts` | — |
| 18 | [💬 Communication](#18--communication) | `comm_channels` · `comm_messages` · `comm_reactions` · `comm_user_status` · `comm_file_metadata` | — |
| 19 | [📁 Project Management](#19--project-management) | `pm_projects` · `pm_wbs_elements` · `pm_tasks` · `pm_site_reports` · `pm_contractors` · `pm_payments` | — |
| 20 | [🛒 Procurement](#20--procurement) | `proc_vendors` · `proc_purchase_requisitions` · `proc_purchase_orders` · `proc_po_lines` · `proc_grn` · `proc_invoices` · `proc_tenders` · `proc_tender_bids` · `proc_plans` | — |
| 21 | [🎪 Event Management](#21--event-management) | `ems_venues` · `ems_bookings` · `ems_service_items` · `ems_booking_services` · `ems_clients` · `ems_visitors` · `ems_appointments` | — |
| 22 | [📜 Contracts & Stakeholders](#22--contracts--stakeholders) | `contracts` · `contract_events` · `sh_shareholders` · `sh_share_transactions` · `sh_dividends` · `sh_dividend_payments` | — |
| 23 | [✅ Approval Engine](#23--approval-engine) | `approval_workflows` · `approval_steps` · `approval_requests` · `approval_actions` · `approval_delegations` | — |
| 24 | [🏗️ Fixed Assets](#24--fixed-assets) | `fixed_asset_categories` · `fixed_assets` · `fixed_asset_depreciation` · `fixed_asset_disposals` · `fixed_asset_maintenance` | — |
| 25 | [🔗 Webhooks & API Keys](#25--webhooks--api-keys) | `api_keys` · `webhook_endpoints` · `webhook_deliveries` · `webhook_inbound_log` · `webhook_inbound_secrets` | — |
| 26 | [📱 Mobile Money Payments](#26--mobile-money-payments) | `payment_accounts` · `payments` · `payment_statement_imports` · `payment_provider_settings` · `payment_inbound_processed` | — |
| 27 | [🧾 ERCA Tax Outputs](#27--erca-tax-outputs) | `erca_company_profile` · `erca_vat_returns` · `erca_withholding` · `erca_invoice_series` · `erca_invoices` · `erca_number_gaps_audit` | — |
| 28 | [📑 Report Builder](#28--report-builder) | `report_definitions` · `report_schedules` · `report_runs` | — |
| 29 | [🌐 Portal, Telegram & Documents](#29--portal-telegram--documents) | 17 tables | — |
| 30 | [🏭 Manufacturing](#30--manufacturing) | 32 tables | — |
| 31 | [🔬 Quality Management](#31--quality-management) | 17 tables | — |
| 32 | [🤝 Commercial (Sales & Marketing)](#32--commercial-sales--marketing) | 31 tables | — |
| 33 | [🛡️ Security Operations](#33--security-operations) | 15 tables | — |
| 34 | [🏦 Bank Reconciliation](#34--bank-reconciliation) | `bank_accounts` · `bank_statements` · `bank_statement_lines` · `bank_reconciliations` · `bank_adjustments` · `bank_reconciled_ledger_lines` | — |

**Total: 228 tables · 15 RLS-protected (core) · 5 hard FK constraints · all module tables added in 2.0–2.4 are scoped by `company_id` at application level**

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                        BROWSER / API CLIENT                         │
└────────────────────────────┬────────────────────────────────────────┘
                             │  HTTP
┌────────────────────────────▼────────────────────────────────────────┐
│                    FastAPI Route Handlers                            │
│  • Reads company_id from  request.session["current_company_id"]     │
│  • Injects company_id into every record dict before write           │
│  • Calls _invalidate_cache(company_id) after every write            │
└────────────────────────────┬────────────────────────────────────────┘
                             │
              ┌──────────────┴──────────────┐
              │                             │
┌─────────────▼──────────┐    ┌─────────────▼──────────────┐
│   get_tenant_cursor()   │    │      get_conn()             │
│                         │    │                             │
│  SET LOCAL              │    │  Application-level          │
│  app.current_company_id │    │  WHERE company_id = ?       │
│  → PostgreSQL RLS       │    │  (fallback when no RLS)     │
└─────────────┬───────────┘    └─────────────┬──────────────┘
              │                              │
              └──────────────┬───────────────┘
                             │
┌────────────────────────────▼────────────────────────────────────────┐
│                    PostgreSQL (AWS RDS)                              │
│                                                                     │
│   ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────────┐  │
│   │  users   │  │ tenants  │  │employees │  │  fin_gl_entries  │  │
│   └──────────┘  └──────────┘  └──────────┘  └──────────────────┘  │
│       ...            ...           ...              ...             │
│                                                                     │
│   Row-Level Security (RLS): 15 tables enforce                       │
│   company_id isolation at the PostgreSQL engine level               │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Primary Key Convention

| Pattern | Example tables | Notes |
|---|---|---|
| `TEXT` UUID (app-generated) | `users`, `vat_income`, `bid_records` | `str(uuid.uuid4())` in Python |
| `VARCHAR(64)` (app-generated) | `machinery_assets`, `lms_courses`, `hrm_*` | Same UUID, shorter type |
| **Composite PK** | `chart_of_accounts`, `payroll_data`, `employee_allowances` | Two or more columns together form the PK |
| `UUID` (DB-generated) | `sales_contacts` | `DEFAULT gen_random_uuid()` |
| `TEXT` (domain key) | `allowance_definitions`, `deduction_definitions` | Human-readable name IS the PK |

---

## 1 · 🔐 Auth & Security

```mermaid
erDiagram
    users {
        TEXT user_id       PK "🔑 UUID — root identity"
        TEXT username      UK "UNIQUE"
        TEXT password_hash    "bcrypt hash"
        TEXT full_name
        TEXT email
        TEXT privilege_level  "viewer|operator|admin|super_admin"
        BOOLEAN is_active
        INT  failed_login_count
        TEXT locked_until
        TEXT created_at
        TEXT last_login
    }

    login_history {
        TEXT    login_id   PK "🔑 UUID"
        TEXT    user_id    FK "→ users.user_id"
        TEXT    username
        TEXT    timestamp
        TEXT    ip_address
        TEXT    user_agent
        TEXT    device_name
    }

    api_tokens {
        TEXT    id         PK "🔑 16-hex lookup key"
        TEXT    user_id    FK "→ users.user_id CASCADE DEL"
        TEXT    secret_hash   "SHA-256 of token secret"
        TEXT    label
        BOOLEAN is_active
        TEXT    created_at
        TEXT    last_used_at
    }

    refresh_tokens {
        VARCHAR token_id   PK "🔑 UUID"
        VARCHAR user_id    FK "→ users.user_id CASCADE DEL"
        VARCHAR token_hash    "SHA-256"
        TIMESTAMP issued_at
        TIMESTAMP expires_at
        TIMESTAMP revoked_at
        VARCHAR device_hint
    }

    password_reset_tokens {
        TEXT    token      PK "🔑 random hex"
        TEXT    user_id    FK "→ users.user_id"
        TIMESTAMP expires_at
        BOOLEAN used
    }

    users ||--o{ login_history         : "records login events"
    users ||--o{ api_tokens            : "owns API tokens"
    users ||--o{ refresh_tokens        : "holds JWT refresh tokens"
    users ||--o{ password_reset_tokens : "receives reset links"
```

> **Hard FK constraints:** `api_tokens.user_id` and `refresh_tokens.user_id` have `ON DELETE CASCADE` declared in DDL. `login_history` and `password_reset_tokens` are app-enforced only.

---

## 2 · 🏢 Tenant / Multi-company

```mermaid
erDiagram
    tenants {
        TEXT company_id         PK "🔑 slug e.g. acme-et"
        TEXT company_name
        TEXT tin_number
        TEXT subscription_tier     "basic|professional|enterprise"
        TEXT subscription_status   "active|suspended|expired"
        TEXT subscription_start
        TEXT subscription_end
        INT  max_users
        INT  max_employees
        TEXT license_key
        BOOLEAN is_active
        TEXT created_at
        TEXT updated_at
        TEXT created_by
    }

    licenses {
        TEXT    license_id  PK "🔑 UUID"
        TEXT    company_id  FK "→ tenants.company_id"
        TEXT    module_name    "vat|payroll|inventory|..."
        BOOLEAN is_enabled
        TEXT    granted_at
        TEXT    expires_at
        TEXT    granted_by
    }

    license_audit {
        TEXT audit_id    PK "🔑 UUID"
        TEXT company_id  FK "→ tenants.company_id"
        TEXT module_name
        TEXT action         "grant|revoke|suspend"
        TEXT performed_by
        TEXT timestamp
        TEXT details
    }

    tenants ||--o{ licenses      : "has module licenses"
    tenants ||--o{ license_audit : "generates audit trail"
```

> **`tenants.company_id`** is the root tenant key referenced logically by every multi-tenant table in the system (via app-level `WHERE company_id = ?` or PostgreSQL RLS).

---

## 3 · 🧾 VAT

> ✅ All three tables have RLS policies — `SET LOCAL app.current_company_id` required.

```mermaid
erDiagram
    vat_income {
        TEXT      income_id      PK "🔑 UUID"
        TEXT      company_id     FK "→ tenants (RLS)"
        DATE      contract_date
        TEXT      description
        TEXT      category
        FLOAT     gross_amount
        TEXT      vat_type          "standard|exempt|zero"
        FLOAT     vat_rate
        FLOAT     vat_amount
        FLOAT     net_amount
        TEXT      customer_name
        TEXT      customer_tin
        TEXT      invoice_number
        TIMESTAMP created_date
        TIMESTAMP updated_date
        TEXT      created_by
        BOOLEAN   is_active
    }

    vat_expenses {
        TEXT      expense_id     PK "🔑 UUID"
        TEXT      company_id     FK "→ tenants (RLS)"
        DATE      expense_date
        TEXT      description
        TEXT      category
        FLOAT     gross_amount
        TEXT      vat_type
        FLOAT     vat_rate
        FLOAT     vat_amount
        FLOAT     net_amount
        TEXT      supplier_name
        TEXT      supplier_tin
        TEXT      receipt_number
        TIMESTAMP created_date
        TIMESTAMP updated_date
        TEXT      created_by
        BOOLEAN   is_active
    }

    vat_capital {
        TEXT      capital_id     PK "🔑 UUID"
        TEXT      company_id     FK "→ tenants (RLS)"
        DATE      investment_date
        TEXT      description
        TEXT      capital_type
        FLOAT     amount
        TEXT      vat_type
        FLOAT     vat_rate
        FLOAT     vat_amount
        TEXT      investor_name
        TEXT      investor_tin
        TIMESTAMP created_date
        TIMESTAMP updated_date
        TEXT      created_by
        BOOLEAN   is_active
    }

    tenants ||--o{ vat_income    : "company_id (RLS)"
    tenants ||--o{ vat_expenses  : "company_id (RLS)"
    tenants ||--o{ vat_capital   : "company_id (RLS)"
```

---

## 4 · 💰 Income & Expense

> ✅ Both tables have RLS policies.

```mermaid
erDiagram
    income_records {
        TEXT  id               PK "🔑 UUID"
        TEXT  company_id       FK "→ tenants (RLS)"
        TEXT  date
        TEXT  description
        TEXT  category
        TEXT  client_name
        TEXT  client_tin
        FLOAT gross_amount
        FLOAT tax_rate
        FLOAT tax_amount
        FLOAT net_amount
        TEXT  payment_method
        TEXT  reference_number
        TEXT  created_at
    }

    expense_records {
        TEXT    id             PK "🔑 UUID"
        TEXT    company_id     FK "→ tenants (RLS)"
        TEXT    date
        TEXT    description
        TEXT    category
        TEXT    supplier_name
        TEXT    supplier_tin
        FLOAT   gross_amount
        FLOAT   tax_rate
        FLOAT   tax_amount
        FLOAT   net_amount
        TEXT    payment_method
        TEXT    receipt_number
        BOOLEAN is_deductible
        TEXT    created_at
    }

    tenants ||--o{ income_records  : "company_id (RLS)"
    tenants ||--o{ expense_records : "company_id (RLS)"
```

---

## 5 · 📒 Journal Entries

> ✅ `journal_entries` has RLS. `journal_entry_lines` is protected via parent JOIN.

```mermaid
erDiagram
    journal_entries {
        TEXT   entry_id        PK "🔑 UUID"
        TEXT   company_id      FK "→ tenants (RLS)"
        TEXT   entry_date
        TEXT   description
        TEXT   reference_number
        FLOAT  total_debit
        FLOAT  total_credit
        TEXT   created_by
        TEXT   created_date
        TEXT   status             "posted|draft|void"
        BOOLEAN is_active
    }

    journal_entry_lines {
        TEXT   line_id         PK "🔑 UUID"
        TEXT   entry_id        FK "→ journal_entries.entry_id"
        TEXT   account_code
        TEXT   account_name
        TEXT   description
        FLOAT  debit_amount
        FLOAT  credit_amount
        INT    line_number
        TEXT   created_date
        BOOLEAN is_active
    }

    tenants         ||--o{ journal_entries     : "company_id (RLS)"
    journal_entries ||--o{ journal_entry_lines : "entry_id (1-many lines)"
```

> `total_debit` must equal `total_credit` — enforced at the application layer, not DB constraint.

---

## 6 · 📊 Chart of Accounts

> ✅ RLS enabled. Composite primary key: `(account_code, company_id)`.

```mermaid
erDiagram
    chart_of_accounts {
        TEXT    account_code   PK "🔑 Composite PK part 1"
        TEXT    company_id     PK "🔑 Composite PK part 2 (→ tenants RLS)"
        TEXT    account_name
        TEXT    account_type      "Asset|Liability|Equity|Revenue|Expense"
        TEXT    account_subtype
        TEXT    parent_account    "Self-ref tree (no FK constraint)"
        TEXT    description
        BOOLEAN is_active
        TEXT    normal_balance    "debit|credit"
        FLOAT   current_balance
        TEXT    created_date
        TEXT    modified_date
    }
```

> **Composite PK** means account code `1000` can exist independently for each tenant. `parent_account` references `account_code` within the same company (tree structure) — enforced by app logic only.

---

## 7 · 🔄 Transactions

> ✅ `transactions` and `flagged_accounts` have RLS.

```mermaid
erDiagram
    transactions {
        TEXT    id                   PK "🔑 UUID"
        TEXT    company_id           FK "→ tenants (RLS)"
        TEXT    import_batch_id         "groups rows from same import"
        TEXT    date
        TEXT    account_code
        TEXT    account_name
        TEXT    description
        TEXT    counterparty
        FLOAT   debit
        FLOAT   credit
        FLOAT   balance
        TEXT    currency
        BOOLEAN is_flagged
        TEXT    flag_reason
        BOOLEAN has_individual_name
        TEXT    review_status           "pending|reviewed|cleared"
        TEXT    reviewer_notes
        TEXT    created_at
    }

    flagged_accounts {
        TEXT    id           PK "🔑 UUID"
        TEXT    account_code
        TEXT    account_name
        TEXT    flag_reason
        BOOLEAN auto_flagged
        TEXT    created_at
    }

    transaction_import_history {
        TEXT   id             PK "🔑 UUID"
        TEXT   filename
        TEXT   import_date
        BIGINT total_rows
        BIGINT imported_rows
        BIGINT flagged_rows
        BIGINT individual_name_rows
        BIGINT errors
        TEXT   status
    }

    tenants ||--o{ transactions : "company_id (RLS)"
```

---

## 8 · 👥 Employees & Payroll

> ✅ `employees` has RLS. Payroll uses a 3-column composite PK. Allowance/deduction tables use a junction pattern.

```mermaid
erDiagram
    employees {
        TEXT      employee_id        PK "🔑 e.g. EMP-001"
        TEXT      company_id         FK "→ tenants (RLS)"
        TEXT      name
        TEXT      category              "permanent|contract|daily"
        FLOAT     basic_salary
        DATE      hire_date
        TEXT      department
        TEXT      position
        TEXT      bank_account
        TEXT      tin_number
        TEXT      pension_number
        INT       work_days_per_month
        INT       work_hours_per_day
        BOOLEAN   is_active
        TIMESTAMP created_date
        TIMESTAMP updated_date
        DATE      date_of_birth
        VARCHAR   phone_number
        VARCHAR   manager
    }

    payroll_data {
        TEXT  employee_id     PK "🔑 Composite PK part 1"
        INT   month           PK "🔑 Composite PK part 2 (1-12)"
        INT   year            PK "🔑 Composite PK part 3"
        FLOAT gross_salary
        FLOAT net_salary
        FLOAT pension
        FLOAT income_tax
        FLOAT total_deductions
        TEXT  company_id      FK "→ tenants"
    }

    allowance_definitions {
        TEXT  allowance_name  PK "🔑 Domain key — name IS the PK"
        TEXT  allowance_type     "fixed|percentage"
        FLOAT allowance_value
    }

    deduction_definitions {
        TEXT  deduction_name  PK "🔑 Domain key — name IS the PK"
        TEXT  deduction_type     "fixed|percentage"
        FLOAT deduction_value
    }

    employee_allowances {
        TEXT employee_id    PK "🔑 Composite PK part 1"
        TEXT allowance_name PK "🔑 Composite PK part 2"
    }

    employee_deductions {
        TEXT employee_id    PK "🔑 Composite PK part 1"
        TEXT deduction_name PK "🔑 Composite PK part 2"
    }

    tenants               ||--o{ employees           : "company_id (RLS)"
    tenants               ||--o{ payroll_data         : "company_id"
    employees             ||--o{ payroll_data         : "one employee — many monthly records"
    employees             ||--o{ employee_allowances  : "which allowances apply"
    employees             ||--o{ employee_deductions  : "which deductions apply"
    allowance_definitions ||--o{ employee_allowances  : "definition lookup"
    deduction_definitions ||--o{ employee_deductions  : "definition lookup"
```

> **Payroll composite PK** `(employee_id, month, year)` enforces one payroll record per employee per period — `ON CONFLICT DO UPDATE` keeps recalculation idempotent.

---

## 9 · 🏛️ HRM

```mermaid
erDiagram
    hrm_payroll_runs {
        VARCHAR run_id         PK "🔑 UUID"
        VARCHAR company_id     FK "→ tenants"
        VARCHAR payroll_month     "YYYY-MM"
        VARCHAR contract_type
        VARCHAR grade
        NUMERIC gross_pay
        NUMERIC allowances
        NUMERIC deductions
        NUMERIC overtime_pay
        NUMERIC tax_amount
        NUMERIC pension_amount
        NUMERIC net_pay
        VARCHAR status            "draft|approved|paid"
        VARCHAR approved_by
        VARCHAR created_by
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }

    hrm_leave_requests {
        VARCHAR leave_id      PK "🔑 UUID"
        VARCHAR company_id    FK "→ tenants"
        VARCHAR employee_id   FK "→ employees.employee_id"
        VARCHAR leave_type       "annual|sick|maternity|..."
        DATE    start_date
        DATE    end_date
        INT     days_requested
        TEXT    reason
        VARCHAR status           "pending|approved|rejected"
        VARCHAR approver_id
        TEXT    approver_note
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }

    hrm_training_records {
        VARCHAR training_id   PK "🔑 UUID"
        VARCHAR company_id    FK "→ tenants"
        VARCHAR employee_id   FK "→ employees.employee_id"
        VARCHAR training_name
        DATE    planned_date
        DATE    completion_date
        VARCHAR result
        NUMERIC score
        VARCHAR status           "planned|in_progress|completed"
        TIMESTAMP created_at
    }

    hrm_performance_reviews {
        VARCHAR review_id     PK "🔑 UUID"
        VARCHAR company_id    FK "→ tenants"
        VARCHAR employee_id   FK "→ employees.employee_id"
        VARCHAR review_period    "2026-Q1"
        NUMERIC kpi_score
        NUMERIC okr_score
        TEXT    disciplinary_note
        BOOLEAN promotion_recommended
        NUMERIC increment_percent
        VARCHAR reviewer_id
        VARCHAR status
        TIMESTAMP created_at
    }

    hrm_grievances {
        VARCHAR grievance_id  PK "🔑 UUID"
        VARCHAR company_id    FK "→ tenants"
        VARCHAR employee_id   FK "→ employees.employee_id"
        VARCHAR title
        TEXT    details
        VARCHAR status           "open|under_review|resolved|closed"
        TEXT    resolution_note
        TIMESTAMP created_at
        TIMESTAMP resolved_at
    }

    tenants   ||--o{ hrm_payroll_runs        : "company_id"
    tenants   ||--o{ hrm_leave_requests      : "company_id"
    tenants   ||--o{ hrm_training_records    : "company_id"
    tenants   ||--o{ hrm_performance_reviews : "company_id"
    tenants   ||--o{ hrm_grievances          : "company_id"
    employees ||--o{ hrm_leave_requests      : "employee_id"
    employees ||--o{ hrm_training_records    : "employee_id"
    employees ||--o{ hrm_performance_reviews : "employee_id"
    employees ||--o{ hrm_grievances          : "employee_id"
```

---

## 10 · 📈 Finance Management

```mermaid
erDiagram
    fin_gl_entries {
        VARCHAR entry_id      PK "🔑 UUID"
        VARCHAR company_id    FK "→ tenants"
        DATE    entry_date
        VARCHAR account_code
        VARCHAR account_name
        VARCHAR cost_center
        NUMERIC amount
        VARCHAR entry_type       "debit|credit"
        VARCHAR reference
        TEXT    description
        VARCHAR created_by
        TIMESTAMP created_at
    }

    fin_ar_ap {
        VARCHAR txn_id        PK "🔑 UUID"
        VARCHAR company_id    FK "→ tenants"
        VARCHAR txn_type         "AR|AP"
        VARCHAR party_name
        VARCHAR invoice_no
        DATE    due_date
        NUMERIC amount
        NUMERIC paid_amount
        VARCHAR status           "open|partial|paid|overdue"
        TIMESTAMP created_at
    }

    fin_assets {
        VARCHAR asset_id      PK "🔑 UUID"
        VARCHAR company_id    FK "→ tenants"
        VARCHAR asset_name
        VARCHAR category
        DATE    acquisition_date
        NUMERIC acquisition_cost
        INT     useful_life_years
        VARCHAR depreciation_method  "straight_line|declining_balance"
        NUMERIC accumulated_depreciation
        NUMERIC book_value
        VARCHAR status           "active|disposed|fully_depreciated"
        TIMESTAMP created_at
    }

    fin_budgets {
        VARCHAR budget_id     PK "🔑 UUID"
        VARCHAR company_id    FK "→ tenants"
        INT     fiscal_year
        VARCHAR cost_center
        VARCHAR account_code
        NUMERIC budget_amount
        NUMERIC forecast_amount
        TIMESTAMP created_at
    }

    fin_shareholders {
        VARCHAR shareholder_id PK "🔑 UUID"
        VARCHAR company_id     FK "→ tenants"
        VARCHAR full_name
        VARCHAR national_id
        NUMERIC shares_owned
        VARCHAR share_class       "ordinary|preference"
        NUMERIC ownership_percent
        TIMESTAMP created_at
    }

    fin_dividends {
        VARCHAR dividend_id   PK "🔑 UUID"
        VARCHAR company_id    FK "→ tenants"
        DATE    declaration_date
        INT     fiscal_year
        NUMERIC total_amount
        VARCHAR status           "declared|paid|cancelled"
        TEXT    notes
        TIMESTAMP created_at
    }

    tenants ||--o{ fin_gl_entries   : "company_id"
    tenants ||--o{ fin_ar_ap        : "company_id"
    tenants ||--o{ fin_assets       : "company_id"
    tenants ||--o{ fin_budgets      : "company_id"
    tenants ||--o{ fin_shareholders : "company_id"
    tenants ||--o{ fin_dividends    : "company_id"
```

> **EOY Forecast** reads from `fin_gl_entries` (accounts `4xxx` = revenue, `5xxx/6xxx` = expense) and applies linear regression over observed months to project year-end totals.

---

## 11 · 📦 Inventory

> ✅ `inventory_items`, `inventory_categories`, `inventory_movements`, `inventory_requisitions` have RLS.

```mermaid
erDiagram
    inventory_items {
        TEXT    id              PK "🔑 UUID"
        TEXT    company_id      FK "→ tenants (RLS)"
        TEXT    sku
        TEXT    name
        TEXT    category
        TEXT    unit
        FLOAT   unit_price
        FLOAT   cost_price
        TEXT    serial_number
        TEXT    barcode
        FLOAT   current_stock
        FLOAT   min_stock_level
        FLOAT   reorder_point
        FLOAT   reorder_quantity
        TEXT    location
        TEXT    valuation_method  "FIFO|LIFO|WAC"
        TEXT    status            "active|deleted"
        TEXT    created_at
        TEXT    updated_at
    }

    inventory_categories {
        TEXT id              PK "🔑 UUID"
        TEXT company_id      FK "→ tenants (RLS)"
        TEXT name
        TEXT description
        TEXT parent_category    "Self-referencing tree"
        TEXT created_at
    }

    inventory_movements {
        TEXT  id              PK "🔑 UUID"
        TEXT  item_id         FK "→ inventory_items.id"
        TEXT  company_id         "(RLS)"
        TEXT  movement_type      "receipt|issue|transfer|adjustment"
        FLOAT quantity
        FLOAT unit_cost
        FLOAT total_cost
        TEXT  from_location
        TEXT  to_location
        TEXT  reference_number
        TEXT  approval_status    "pending|approved"
        TEXT  date
        TEXT  created_at
    }

    inventory_allocations {
        TEXT  id              PK "🔑 UUID"
        TEXT  item_id         FK "→ inventory_items.id"
        TEXT  company_id
        TEXT  event_name
        FLOAT allocated_quantity
        FLOAT returned_quantity
        TEXT  allocation_date
        TEXT  expected_return_date
        TEXT  status             "active|returned|overdue"
        TEXT  allocated_by
        TEXT  created_at
    }

    inventory_maintenance {
        TEXT  id              PK "🔑 UUID"
        TEXT  item_id         FK "→ inventory_items.id"
        TEXT  company_id
        TEXT  maintenance_type
        TEXT  scheduled_date
        TEXT  completed_date
        TEXT  status             "scheduled|in_progress|completed"
        FLOAT cost
        TEXT  created_at
    }

    inventory_requisitions {
        TEXT  id              PK "🔑 UUID"
        TEXT  item_id         FK "→ inventory_items.id"
        TEXT  company_id         "(RLS)"
        FLOAT quantity_needed
        FLOAT current_stock
        FLOAT estimated_cost
        TEXT  priority           "low|medium|high|critical"
        TEXT  status             "pending|approved|ordered|received"
        TEXT  requested_by
        TEXT  approved_by
        TEXT  supplier
        TEXT  date
        TEXT  created_at
    }

    inventory_import_history {
        TEXT   id           PK "🔑 UUID"
        TEXT   filename
        TEXT   import_type
        TEXT   import_date
        BIGINT total_rows
        BIGINT imported_rows
        BIGINT errors
        TEXT   status
    }

    tenants           ||--o{ inventory_items        : "company_id (RLS)"
    inventory_items   ||--o{ inventory_movements    : "item_id"
    inventory_items   ||--o{ inventory_allocations  : "item_id"
    inventory_items   ||--o{ inventory_maintenance  : "item_id"
    inventory_items   ||--o{ inventory_requisitions : "item_id"
```

---

## 12 · 📝 Bid Tracker

> ✅ `bid_records` has RLS.

```mermaid
erDiagram
    bid_records {
        TEXT    id                   PK "🔑 UUID"
        TEXT    company_id           FK "→ tenants (RLS)"
        TEXT    title
        TEXT    reference_number
        TEXT    organization
        TEXT    description
        TEXT    category
        TEXT    status                  "open|submitted|won|lost|cancelled"
        TEXT    deadline
        TEXT    submission_date
        FLOAT   bid_amount
        TEXT    currency
        TEXT    case_handler_name
        TEXT    case_handler_email
        BIGINT  reminder_days_before
        BOOLEAN reminder_sent
        TEXT    notes
        TEXT    created_at
        TEXT    updated_at
    }

    bid_documents_meta {
        TEXT   id                PK "🔑 UUID"
        TEXT   bid_id            FK "→ bid_records.id"
        TEXT   filename             "stored filename on disk/S3"
        TEXT   original_filename    "user-uploaded name"
        TEXT   doc_type
        TEXT   description
        TEXT   uploaded_by
        BIGINT file_size
        TEXT   uploaded_at
    }

    bid_results {
        TEXT      id              PK "🔑 UUID — bid-opening record"
        TEXT      bid_id          FK "→ bid_records.id"
        TEXT      company_id         "→ tenants (app filter)"
        TEXT      bidder_name        "competing bidder"
        NUMERIC   price
        TEXT      currency           "ETB default"
        BOOLEAN   is_winner
        BOOLEAN   is_ours            "marks our own bid line"
        NUMERIC   technical_score
        TEXT      notes
        TEXT      recorded_by
        TIMESTAMP created_at
    }

    tenants     ||--o{ bid_records        : "company_id (RLS)"
    bid_records ||--o{ bid_documents_meta : "one bid — many documents"
    bid_records ||--o{ bid_results : "one bid — many competing results"
```

---

## 13 · 📋 CPO

> ✅ `cpo_records` has RLS.

```mermaid
erDiagram
    cpo_records {
        TEXT  id             PK "🔑 UUID"
        TEXT  company_id     FK "→ tenants (RLS)"
        TEXT  import_batch_id
        TEXT  name
        TEXT  date
        FLOAT amount
        TEXT  bid_name
        TEXT  is_returned       "true|false as TEXT"
        TEXT  returned_date
        TEXT  created_at
    }

    cpo_import_history {
        TEXT   id           PK "🔑 UUID"
        TEXT   filename
        TEXT   import_date
        BIGINT total_rows
        BIGINT imported_rows
        BIGINT errors
        TEXT   status
    }

    tenants ||--o{ cpo_records : "company_id (RLS)"
```

---

## 14 · ⚙️ Machinery

```mermaid
erDiagram
    machinery_assets {
        VARCHAR asset_id           PK "🔑 UUID"
        VARCHAR company_id         FK "→ tenants"
        VARCHAR internal_code      UK "UNIQUE — used for QR codes"
        VARCHAR serial_number
        VARCHAR name
        VARCHAR category              "heavy_equipment|vehicle|tools|..."
        VARCHAR status                "available|in_use|maintenance|retired"
        VARCHAR ownership_type        "owned|leased|rented"
        VARCHAR fuel_type
        VARCHAR current_site_id    FK "→ machinery_sites.site_id"
        VARCHAR primary_operator_id
        JSONB   technical_specs       "engine_hours capacity etc."
        JSONB   gps_location
        JSONB   financial             "purchase_cost current_value"
        DECIMAL next_service_due_hours
        DATE    next_service_due_date
        BOOLEAN maintenance_blocked
        JSONB   documents
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }

    machinery_sites {
        VARCHAR site_id         PK "🔑 UUID"
        VARCHAR company_id      FK "→ tenants"
        VARCHAR name
        VARCHAR site_type          "project|yard|workshop"
        TEXT    address
        VARCHAR project_id
        VARCHAR project_name
        VARCHAR site_manager_name
        BOOLEAN is_active
        TIMESTAMP created_at
    }

    machinery_transfers {
        VARCHAR transfer_id     PK "🔑 UUID"
        VARCHAR company_id      FK "→ tenants"
        VARCHAR asset_id        FK "→ machinery_assets.asset_id"
        VARCHAR from_site_id    FK "→ machinery_sites.site_id"
        VARCHAR to_site_id      FK "→ machinery_sites.site_id"
        VARCHAR status             "requested|approved|in_transit|completed|rejected"
        DATE    requested_date
        VARCHAR requested_by_name
        DATE    departure_date
        DATE    arrival_date
        DECIMAL transport_cost
        TEXT    reason
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }

    machinery_maintenance {
        VARCHAR work_order_id   PK "🔑 UUID"
        VARCHAR work_order_number  "human-readable WO number"
        VARCHAR company_id      FK "→ tenants"
        VARCHAR asset_id        FK "→ machinery_assets.asset_id"
        VARCHAR maintenance_type   "preventive|corrective|emergency"
        VARCHAR status             "scheduled|in_progress|completed|cancelled"
        DATE    scheduled_date
        DECIMAL engine_hours_at_service
        TEXT    work_performed
        JSONB   parts_used
        DECIMAL labor_hours
        DECIMAL total_cost
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }

    machinery_shift_logs {
        VARCHAR log_id          PK "🔑 UUID"
        VARCHAR company_id      FK "→ tenants"
        VARCHAR asset_id        FK "→ machinery_assets.asset_id"
        VARCHAR operator_id
        DATE    shift_date
        TIMESTAMP shift_start
        TIMESTAMP shift_end
        DECIMAL engine_hours_start
        DECIMAL engine_hours_end
        DECIMAL fuel_consumed_liters
        VARCHAR site_id         FK "→ machinery_sites.site_id"
        BOOLEAN incidents_reported
        TIMESTAMP created_at
    }

    machinery_fuel_logs {
        VARCHAR fuel_log_id     PK "🔑 UUID"
        VARCHAR company_id      FK "→ tenants"
        VARCHAR asset_id        FK "→ machinery_assets.asset_id"
        DECIMAL quantity_liters
        DECIMAL unit_price
        DECIMAL total_cost
        DECIMAL engine_hours
        VARCHAR site_id         FK "→ machinery_sites.site_id"
        VARCHAR receipt_number
        TIMESTAMP fueled_at
    }

    machinery_certifications {
        VARCHAR certification_id PK "🔑 UUID"
        VARCHAR company_id       FK "→ tenants"
        VARCHAR name
        VARCHAR certification_type
        INT     validity_period_months
        JSONB   required_for_categories
        BOOLEAN is_mandatory
        VARCHAR lms_course_id    FK "→ lms_courses.course_id"
        TIMESTAMP created_at
    }

    machinery_sites    ||--o{ machinery_assets       : "current_site_id"
    machinery_assets   ||--o{ machinery_transfers    : "asset_id"
    machinery_sites    ||--o{ machinery_transfers    : "from or to site"
    machinery_assets   ||--o{ machinery_maintenance  : "asset_id"
    machinery_assets   ||--o{ machinery_shift_logs   : "asset_id"
    machinery_assets   ||--o{ machinery_fuel_logs    : "asset_id"
    machinery_sites    ||--o{ machinery_shift_logs   : "site_id"
    machinery_sites    ||--o{ machinery_fuel_logs    : "site_id"
```

---

## 15 · 🎓 LMS

```mermaid
erDiagram
    lms_courses {
        VARCHAR course_id          PK "🔑 UUID"
        VARCHAR company_id         FK "→ tenants"
        VARCHAR title
        TEXT    description
        VARCHAR content_type          "text|video|scorm|pdf"
        TEXT    content_url
        INT     duration_minutes
        VARCHAR category
        JSONB   tags
        VARCHAR skill_level           "beginner|intermediate|advanced"
        INT     passing_score
        INT     max_attempts
        BOOLEAN is_compliance_required
        VARCHAR compliance_category
        INT     validity_period_days
        VARCHAR status                "draft|published|archived"
        VARCHAR created_by
        INT     total_enrollments
        DECIMAL completion_rate
        DECIMAL average_score
        TIMESTAMP created_at
        TIMESTAMP published_at
    }

    lms_learning_paths {
        VARCHAR path_id          PK "🔑 UUID"
        VARCHAR company_id       FK "→ tenants"
        VARCHAR title
        TEXT    description
        JSONB   course_ids          "ordered list of course_id"
        JSONB   target_roles
        JSONB   target_departments
        BOOLEAN grants_certification
        VARCHAR certification_name
        INT     certification_validity_days
        VARCHAR status
        VARCHAR created_by
        TIMESTAMP created_at
    }

    lms_enrollments {
        VARCHAR enrollment_id    PK "🔑 UUID"
        VARCHAR company_id       FK "→ tenants"
        VARCHAR user_id          FK "→ users.user_id"
        VARCHAR course_id        FK "→ lms_courses.course_id (nullable)"
        VARCHAR learning_path_id FK "→ lms_learning_paths.path_id (nullable)"
        VARCHAR assignment_type     "self_enrolled|assigned|mandatory"
        VARCHAR status              "enrolled|in_progress|completed|expired"
        DECIMAL progress_percent
        DECIMAL score
        INT     attempts
        INT     time_spent_minutes
        JSONB   course_progress
        TIMESTAMP started_at
        TIMESTAMP completed_at
        TIMESTAMP last_accessed_at
    }

    lms_certificates {
        VARCHAR certificate_id   PK "🔑 UUID"
        VARCHAR company_id       FK "→ tenants"
        VARCHAR user_id          FK "→ users.user_id"
        VARCHAR course_id        FK "→ lms_courses.course_id"
        VARCHAR learning_path_id FK "→ lms_learning_paths.path_id (nullable)"
        VARCHAR certificate_number  UK "UNIQUE"
        VARCHAR course_title
        DATE    issue_date
        DATE    expiry_date
        DECIMAL score
        VARCHAR status              "valid|expired|revoked"
        BOOLEAN is_compliance_certificate
    }

    lms_courses        ||--o{ lms_enrollments         : "course_id"
    lms_learning_paths ||--o{ lms_enrollments         : "learning_path_id"
    users              ||--o{ lms_enrollments         : "user_id"
    lms_courses        ||--o{ lms_certificates        : "course_id"
    users              ||--o{ lms_certificates        : "user_id"
    lms_courses        ||--o{ machinery_certifications : "lms_course_id cross-module"
```

---

## 16 · 🛡️ SIEM

```mermaid
erDiagram
    siem_events {
        TEXT event_id        PK "🔑 UUID"
        TEXT timestamp
        TEXT ip_address
        TEXT username
        TEXT module             "payroll|vat|inventory|..."
        TEXT endpoint           "URL path"
        TEXT http_method
        TEXT filename           "uploaded file name if any"
        INT  file_size_bytes
        INT  records_imported
        TEXT status             "success|failure|warning"
        TEXT details
        TEXT user_agent
        TEXT referer
        TEXT content_type
    }

    siem_alerts {
        TEXT    alert_id     PK "🔑 UUID"
        TEXT    event_id     FK "→ siem_events.event_id"
        TEXT    timestamp
        TEXT    severity        "low|medium|high|critical"
        TEXT    rule            "which detection rule fired"
        TEXT    message
        TEXT    ip_address
        BOOLEAN acknowledged
    }

    siem_events ||--o{ siem_alerts : "event triggers alert"
```

> Every successful `POST/PUT/PATCH/DELETE` is recorded in `siem_events` by the audit-trail middleware in `app.py`.

---

## 17 · 🗂️ System

```mermaid
erDiagram
    backup_log {
        TEXT   id               PK "🔑 gen_random_uuid()"
        TEXT   archive_name
        TEXT   archive_path
        INT    file_count
        BIGINT original_size
        BIGINT compressed_size
        FLOAT  compression_ratio
        TEXT   timestamp
        TEXT   triggered_by
        TEXT   label
    }

    version_registry {
        TEXT    version_id  PK "🔑 UUID"
        TEXT    version     UK "UNIQUE e.g. 2.0.0"
        TEXT    label
        TEXT    description
        TEXT    created_at
        BOOLEAN is_active      "only one row true at a time"
        TEXT    changelog
    }

    sales_contacts {
        UUID      contact_id   PK "🔑 gen_random_uuid() DB-native UUID"
        VARCHAR   full_name
        VARCHAR   email
        VARCHAR   company_name
        VARCHAR   tier_interest
        TEXT      message
        VARCHAR   ip_address
        TIMESTAMP submitted_at
        BOOLEAN   is_read
        TEXT      notes
    }
```

---

## 18 · 💬 Communication

> ➖ No PostgreSQL RLS. `comm_channels` carries `company_id` and is isolated by application-level `WHERE company_id = %s` filters; messages, reactions, status and file metadata inherit tenancy through their channel/message parent.

```mermaid
erDiagram
    comm_channels {
        TEXT      id           PK "🔑 UUID"
        TEXT      company_id      "→ tenants (app filter)"
        TEXT      name
        TEXT      type            "direct|group"
        TEXT      created_by
        TIMESTAMP created_at
        BOOLEAN   is_archived
    }

    comm_messages {
        TEXT      id           PK "🔑 UUID"
        TEXT      channel_id   FK "→ comm_channels.id"
        TEXT      sender_id
        TEXT      sender_name
        TEXT      content
        TEXT      type            "text|file"
        TEXT      parent_id    FK "→ comm_messages.id (thread reply)"
        BOOLEAN   is_pinned
        BOOLEAN   is_edited
        TIMESTAMP deleted_at      "soft delete"
        TIMESTAMP created_at
    }

    comm_reactions {
        TEXT      id           PK "🔑 UUID"
        TEXT      message_id   FK "→ comm_messages.id"
        TEXT      user_id
        TEXT      emoji
        TIMESTAMP created_at      "UNIQUE(message_id,user_id,emoji)"
    }

    comm_user_status {
        TEXT      user_id      PK "🔑 one row per user"
        TEXT      status_text
        BOOLEAN   dnd_enabled
        TIMESTAMP last_seen
    }

    comm_file_metadata {
        TEXT      id            PK "🔑 UUID"
        TEXT      message_id    FK "→ comm_messages.id"
        TEXT      filename         "stored filename"
        TEXT      original_name    "user-uploaded name"
        BIGINT    file_size
        TEXT      mime_type
        TEXT      storage_path
        TIMESTAMP uploaded_at
    }

    comm_channels ||--o{ comm_messages      : "one channel — many messages"
    comm_messages ||--o{ comm_messages      : "parent_id (thread replies)"
    comm_messages ||--o{ comm_reactions     : "one message — many reactions"
    comm_messages ||--o{ comm_file_metadata : "one message — many files"
```

---

## 19 · 📁 Project Management

> ➖ No PostgreSQL RLS. `pm_projects`, `pm_contractors` and `pm_payments` carry `company_id` and are isolated by application-level `WHERE` filters; WBS elements, tasks and site reports inherit tenancy via `project_id`.

```mermaid
erDiagram
    pm_projects {
        TEXT      id              PK "🔑 UUID"
        TEXT      company_id         "→ tenants (app filter)"
        TEXT      name
        TEXT      classification     "internal|..."
        TEXT      status             "planning|active|on_hold|completed|cancelled"
        DATE      start_date
        DATE      end_date
        NUMERIC   total_budget
        NUMERIC   material_costs
        NUMERIC   consultant_fees
        NUMERIC   internal_labor
        TEXT      created_by
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }

    pm_wbs_elements {
        TEXT      id          PK "🔑 UUID"
        TEXT      project_id  FK "→ pm_projects.id"
        TEXT      parent_id   FK "→ pm_wbs_elements.id (self-ref)"
        TEXT      title
        INTEGER   sequence
        TIMESTAMP created_at
    }

    pm_tasks {
        TEXT      id              PK "🔑 UUID"
        TEXT      wbs_element_id  FK "→ pm_wbs_elements.id"
        TEXT      project_id      FK "→ pm_projects.id"
        TEXT      title
        TEXT      description
        TEXT      assigned_to
        TEXT      status             "not_started|in_progress|completed|blocked"
        TEXT      priority           "low|medium|high|critical"
        TEXT      depends_on      FK "→ pm_tasks.id (prerequisite)"
        NUMERIC   est_hours
        NUMERIC   actual_hours
        DATE      due_date
        TIMESTAMP completed_at
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }

    pm_site_reports {
        TEXT      id              PK "🔑 UUID"
        TEXT      project_id      FK "→ pm_projects.id"
        DATE      report_date
        TEXT      weather
        TEXT      progress_notes
        TEXT      issues_logged
        TEXT      submitted_by
        TIMESTAMP created_at
    }

    pm_contractors {
        TEXT      id          PK "🔑 UUID"
        TEXT      company_id     "→ tenants (app filter)"
        TEXT      name
        TEXT      type           "contractor|consultant"
        TEXT      specialty
        TEXT      phone
        TEXT      email
        TEXT      tin
        INTEGER   rating
        TEXT      notes
        BOOLEAN   is_active
        TIMESTAMP created_at
    }

    pm_payments {
        TEXT      id            PK "🔑 UUID"
        TEXT      project_id    FK "→ pm_projects.id"
        TEXT      company_id       "→ tenants (app filter)"
        DATE      payment_date
        NUMERIC   amount
        TEXT      payee
        TEXT      payment_type     "material|consultant|labor|other"
        TEXT      reference
        TEXT      notes
        TIMESTAMP created_at
    }

    pm_projects     ||--o{ pm_wbs_elements : "one project — many WBS elements"
    pm_wbs_elements ||--o{ pm_wbs_elements : "parent_id (hierarchy)"
    pm_wbs_elements ||--o{ pm_tasks        : "one WBS element — many tasks"
    pm_projects     ||--o{ pm_tasks        : "project_id (denormalised)"
    pm_projects     ||--o{ pm_site_reports : "one project — many site reports"
    pm_projects     ||--o{ pm_payments     : "one project — many payments"
```

---

## 20 · 🛒 Procurement

> ➖ No PostgreSQL RLS. Header tables carry `company_id` and are isolated by application-level `WHERE` filters; `proc_po_lines` and `proc_tender_bids` inherit tenancy via their PO / tender parent.

```mermaid
erDiagram
    proc_vendors {
        TEXT      id         PK "🔑 UUID"
        TEXT      company_id    "→ tenants (app filter)"
        TEXT      name
        TEXT      category
        TEXT      tin_number
        TEXT      email
        TEXT      phone
        TEXT      address
        NUMERIC   rating        "0.0–5.0"
        TEXT      status        "active|blacklisted|suspended"
        TIMESTAMP created_at
    }

    proc_purchase_requisitions {
        TEXT      id             PK "🔑 UUID"
        TEXT      company_id        "→ tenants (app filter)"
        TEXT      department
        TEXT      title
        TEXT      description
        NUMERIC   total_amount
        TEXT      status            "draft|pending|approved|rejected"
        TEXT      requested_by
        TEXT      approved_by
        TEXT      rejection_note
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }

    proc_purchase_orders {
        TEXT      id              PK "🔑 UUID"
        TEXT      company_id         "→ tenants (app filter)"
        TEXT      pr_id           FK "→ proc_purchase_requisitions.id (nullable)"
        TEXT      vendor_id       FK "→ proc_vendors.id"
        TEXT      title
        DATE      delivery_date
        TEXT      payment_terms      "net30 default"
        NUMERIC   total_amount
        TEXT      status             "open|delivered|matched|cancelled"
        BOOLEAN   grn_received
        BOOLEAN   invoice_matched
        TEXT      created_by
        TIMESTAMP created_at
    }

    proc_po_lines {
        TEXT      id          PK "🔑 UUID"
        TEXT      po_id       FK "→ proc_purchase_orders.id"
        TEXT      description
        NUMERIC   quantity
        TEXT      unit
        NUMERIC   unit_price
        NUMERIC   total
    }

    proc_grn {
        TEXT      id            PK "🔑 UUID — goods received note"
        TEXT      company_id       "→ tenants (app filter)"
        TEXT      po_id         FK "→ proc_purchase_orders.id"
        DATE      received_date
        TEXT      received_by
        TEXT      notes
        TEXT      status           "pending|accepted|rejected"
        TIMESTAMP created_at
    }

    proc_invoices {
        TEXT      id             PK "🔑 UUID"
        TEXT      company_id        "→ tenants (app filter)"
        TEXT      po_id          FK "→ proc_purchase_orders.id"
        TEXT      invoice_number
        DATE      invoice_date
        NUMERIC   amount
        TEXT      status            "pending|matched|paid|disputed"
        TIMESTAMP created_at
    }

    proc_tenders {
        TEXT      id           PK "🔑 UUID"
        TEXT      company_id      "→ tenants (app filter)"
        TEXT      title
        TEXT      description
        TIMESTAMP rfq_deadline
        TEXT      status          "open|closed|awarded|cancelled"
        TEXT      awarded_to      "vendor id"
        TEXT      created_by
        TIMESTAMP created_at
    }

    proc_tender_bids {
        TEXT      id           PK "🔑 UUID"
        TEXT      tender_id    FK "→ proc_tenders.id"
        TEXT      vendor_id    FK "→ proc_vendors.id"
        TEXT      vendor_name     "denormalised"
        NUMERIC   amount
        TEXT      notes
        TIMESTAMP submitted_at
    }

    proc_plans {
        TEXT      id               PK "🔑 UUID — annual procurement plan line"
        TEXT      company_id          "→ tenants (app filter)"
        INTEGER   fiscal_year
        TEXT      department
        TEXT      title
        TEXT      description
        NUMERIC   estimated_amount
        INTEGER   planned_quarter     "1..4"
        TEXT      status              "draft|submitted|approved|rejected"
        TEXT      submitted_by
        TEXT      approved_by
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }

    proc_purchase_requisitions ||--o{ proc_purchase_orders : "one PR — many POs"
    proc_vendors               ||--o{ proc_purchase_orders : "one vendor — many POs"
    proc_purchase_orders       ||--o{ proc_po_lines        : "one PO — many lines"
    proc_purchase_orders       ||--o{ proc_grn             : "one PO — many GRNs"
    proc_purchase_orders       ||--o{ proc_invoices        : "one PO — many invoices"
    proc_tenders               ||--o{ proc_tender_bids     : "one tender — many bids"
    proc_vendors               ||--o{ proc_tender_bids     : "one vendor — many bids"
```

---

## 21 · 🎪 Event Management

> ➖ No PostgreSQL RLS. All tables except `ems_booking_services` carry `company_id` and are isolated by application-level `WHERE` filters; booking service lines inherit tenancy via `booking_id`.

```mermaid
erDiagram
    ems_venues {
        TEXT      id             PK "🔑 UUID"
        TEXT      company_id        "→ tenants (app filter)"
        TEXT      name
        INTEGER   capacity
        NUMERIC   hourly_rate
        TEXT      layout_options    "CSV: banquet,theatre,classroom"
        TEXT      description
        BOOLEAN   is_active
        TIMESTAMP created_at
    }

    ems_bookings {
        TEXT      id             PK "🔑 UUID"
        TEXT      company_id        "→ tenants (app filter)"
        TEXT      venue_id       FK "→ ems_venues.id"
        TEXT      client_id      FK "→ ems_clients.id (optional, '' if walk-in)"
        TEXT      client_name
        TEXT      client_phone
        TEXT      event_name
        TIMESTAMP setup_start
        TIMESTAMP event_start
        TIMESTAMP event_end
        TIMESTAMP teardown_end      "indexed with venue_id for clash checks"
        TEXT      status            "tentative|confirmed|cancelled"
        NUMERIC   hall_rent
        NUMERIC   services_total
        NUMERIC   total_amount
        TEXT      notes
        TEXT      created_by
        TIMESTAMP created_at
    }

    ems_service_items {
        TEXT      id          PK "🔑 UUID"
        TEXT      company_id     "→ tenants (app filter)"
        TEXT      name
        TEXT      category       "food|av|seating|decoration|other"
        TEXT      unit
        NUMERIC   unit_price
        BOOLEAN   is_active
        TIMESTAMP created_at
    }

    ems_booking_services {
        TEXT      id           PK "🔑 UUID"
        TEXT      booking_id   FK "→ ems_bookings.id"
        TEXT      service_id   FK "→ ems_service_items.id"
        TEXT      service_name    "denormalised"
        NUMERIC   quantity
        NUMERIC   unit_price
        NUMERIC   subtotal
    }

    ems_clients {
        TEXT      id           PK "🔑 UUID"
        TEXT      company_id      "→ tenants (app filter)"
        TEXT      name
        TEXT      organization
        TEXT      phone
        TEXT      email
        TEXT      tin
        TEXT      notes
        TIMESTAMP created_at
    }

    ems_visitors {
        TEXT      id          PK "🔑 UUID — reception log"
        TEXT      company_id     "→ tenants (app filter)"
        TEXT      name
        TEXT      phone
        TEXT      email
        TEXT      purpose
        TEXT      host
        TIMESTAMP checkin_at
        TIMESTAMP checkout_at    "NULL while on site"
    }

    ems_appointments {
        TEXT      id           PK "🔑 UUID"
        TEXT      company_id      "→ tenants (app filter)"
        TEXT      visitor_name
        TEXT      phone
        TEXT      email
        TEXT      host
        TIMESTAMP scheduled_at
        TEXT      status          "pending|confirmed|cancelled|completed"
        TEXT      notes
        TIMESTAMP created_at
    }

    ems_venues        ||--o{ ems_bookings         : "one venue — many bookings"
    ems_clients       ||--o{ ems_bookings         : "one client — many bookings"
    ems_bookings      ||--o{ ems_booking_services : "one booking — many service lines"
    ems_service_items ||--o{ ems_booking_services : "one catalogue item — many lines"
```

---

## 22 · 📜 Contracts & Stakeholders

> ➖ No PostgreSQL RLS. `contracts`, `sh_shareholders`, `sh_share_transactions` and `sh_dividends` carry `company_id` and are isolated by application-level `WHERE` filters; `contract_events` and `sh_dividend_payments` inherit tenancy via their parent.

```mermaid
erDiagram
    contracts {
        TEXT      id              PK "🔑 UUID"
        TEXT      company_id         "→ tenants (app filter)"
        TEXT      title
        TEXT      party_type         "vendor|consultant|client|other"
        TEXT      party_name
        TEXT      party_reference    "free-text id of vendor/client"
        TEXT      contract_type      "service|supply|lease|employment|other"
        NUMERIC   value
        TEXT      currency           "ETB default"
        DATE      start_date
        DATE      end_date
        TEXT      status             "draft|active|expired|terminated|renewed"
        TEXT      renewal_of      FK "→ contracts.id (prior contract)"
        TEXT      terms
        TEXT      created_by
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }

    contract_events {
        TEXT      id          PK "🔑 UUID"
        TEXT      contract_id FK "→ contracts.id"
        TEXT      event_type     "created|activated|amended|renewed|terminated|expired|note"
        TEXT      note
        TEXT      actor
        TIMESTAMP created_at
    }

    sh_shareholders {
        TEXT      id          PK "🔑 UUID"
        TEXT      company_id     "→ tenants (app filter)"
        TEXT      name
        TEXT      type           "individual|institutional"
        TEXT      tin
        TEXT      phone
        TEXT      email
        TEXT      address
        DATE      joined_date
        BOOLEAN   is_active
        TIMESTAMP created_at
    }

    sh_share_transactions {
        TEXT      id              PK "🔑 UUID"
        TEXT      company_id         "→ tenants (app filter)"
        TEXT      shareholder_id  FK "→ sh_shareholders.id"
        TEXT      txn_type           "purchase|transfer_in|transfer_out|sale"
        NUMERIC   shares
        NUMERIC   price_per_share
        DATE      txn_date
        TEXT      reference
        TEXT      notes
        TIMESTAMP created_at
    }

    sh_dividends {
        TEXT      id               PK "🔑 UUID"
        TEXT      company_id          "→ tenants (app filter)"
        TEXT      title
        INTEGER   fiscal_year
        NUMERIC   total_amount
        NUMERIC   per_share_amount    "6 dp"
        DATE      declared_date
        DATE      payment_date
        TEXT      status              "declared|approved|paid"
        TIMESTAMP created_at
    }

    sh_dividend_payments {
        TEXT      id             PK "🔑 UUID"
        TEXT      dividend_id    FK "→ sh_dividends.id"
        TEXT      shareholder_id FK "→ sh_shareholders.id"
        NUMERIC   shares_held
        NUMERIC   amount
        BOOLEAN   paid
        DATE      paid_date
    }

    contracts       ||--o{ contract_events       : "one contract — many events"
    contracts       ||--o{ contracts             : "renewal_of (renewal chain)"
    sh_shareholders ||--o{ sh_share_transactions : "one shareholder — many share txns"
    sh_dividends    ||--o{ sh_dividend_payments  : "one declaration — one line per shareholder"
    sh_shareholders ||--o{ sh_dividend_payments  : "one shareholder — many dividend lines"
```

---

## 23 · ✅ Approval Engine

> ➖ No PostgreSQL RLS. `approval_workflows`, `approval_requests` and `approval_delegations` carry `company_id TEXT NOT NULL DEFAULT 'default'` and are isolated by application-level `WHERE` filters. This module has the only two **hard FK constraints** in this batch: `approval_steps.workflow_id` and `approval_actions.request_id`, both `ON DELETE CASCADE`.

```mermaid
erDiagram
    approval_workflows {
        TEXT      id           PK "🔑 UUID"
        TEXT      company_id      "→ tenants (app filter)"
        TEXT      name
        TEXT      entity_type     "purchase_requisition|leave|expense|payment|generic"
        TEXT      description
        NUMERIC   min_amount      "routing band (nullable)"
        NUMERIC   max_amount      "routing band (nullable)"
        TEXT      currency        "ETB default"
        BOOLEAN   is_active
        TEXT      created_by
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }

    approval_steps {
        TEXT      id             PK "🔑 UUID"
        TEXT      workflow_id    FK "→ approval_workflows.id ON DELETE CASCADE (hard FK)"
        INTEGER   step_order
        TEXT      name
        TEXT      approver_type     "role|user|manager_of_requester"
        TEXT      approver_value    "role name or username"
        BOOLEAN   require_all
        INTEGER   sla_hours
        TIMESTAMP created_at
    }

    approval_requests {
        TEXT      id           PK "🔑 UUID"
        TEXT      company_id      "→ tenants (app filter)"
        TEXT      workflow_id  FK "→ approval_workflows.id"
        TEXT      entity_type
        TEXT      entity_id       "id of the record awaiting approval"
        TEXT      title
        NUMERIC   amount
        TEXT      currency
        TEXT      requested_by
        TEXT      status          "pending|approved|rejected|cancelled"
        INTEGER   current_step
        JSONB     payload         "snapshot of the entity"
        TIMESTAMP created_at
        TIMESTAMP updated_at
        TIMESTAMP decided_at
    }

    approval_actions {
        TEXT      id           PK "🔑 UUID"
        TEXT      request_id   FK "→ approval_requests.id ON DELETE CASCADE (hard FK)"
        INTEGER   step_order
        TEXT      actor
        TEXT      on_behalf_of    "delegator when a delegate acts"
        TEXT      action          "approve|reject|comment|delegate"
        TEXT      comment
        TEXT      delegate_to     "target of a per-request delegate action"
        TIMESTAMP created_at
    }

    approval_delegations {
        TEXT      id          PK "🔑 UUID"
        TEXT      company_id     "→ tenants (app filter)"
        TEXT      from_user
        TEXT      to_user
        DATE      starts_on      "CURRENT_DATE default"
        DATE      ends_on        "NULL = open-ended"
        TEXT      note
        TIMESTAMP created_at
    }

    approval_workflows ||--o{ approval_steps    : "one workflow — ordered steps (CASCADE)"
    approval_workflows ||--o{ approval_requests : "one workflow — many requests"
    approval_requests  ||--o{ approval_actions  : "one request — many actions (CASCADE)"
```

---

## 24 · 🏗️ Fixed Assets

> ➖ No PostgreSQL RLS. Every table carries `company_id TEXT NOT NULL DEFAULT 'default'` and is isolated by application-level `WHERE` filters. `fixed_assets` is `UNIQUE(company_id, asset_tag)`; `fixed_asset_depreciation` is `UNIQUE(asset_id, period)`.

```mermaid
erDiagram
    fixed_asset_categories {
        TEXT      id                                  PK "🔑 UUID"
        TEXT      company_id                             "→ tenants (app filter)"
        TEXT      name
        TEXT      code                                   "BLDG|VEH|FURN|INTG|COMP|OTHR seeded"
        TEXT      default_method                         "straight_line|declining_balance|units"
        INTEGER   default_useful_life_months
        NUMERIC   default_salvage_pct
        NUMERIC   default_declining_rate
        TEXT      gl_asset_account
        TEXT      gl_depreciation_expense_account
        TEXT      gl_accumulated_depreciation_account
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }

    fixed_assets {
        TEXT      id                 PK "🔑 UUID"
        TEXT      company_id            "→ tenants (app filter)"
        TEXT      asset_tag             "UNIQUE per company"
        TEXT      name
        TEXT      category_id        FK "→ fixed_asset_categories.id (nullable)"
        TEXT      description
        TEXT      serial_number
        TEXT      location
        TEXT      custodian
        TEXT      supplier
        DATE      purchase_date
        DATE      in_service_date
        NUMERIC   cost
        NUMERIC   salvage_value
        INTEGER   useful_life_months
        TEXT      method                "straight_line|declining_balance|units"
        NUMERIC   declining_rate
        NUMERIC   total_units           "units-of-production basis"
        TEXT      status                "active|disposed|..."
        TEXT      currency              "ETB default"
        TEXT      notes
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }

    fixed_asset_depreciation {
        TEXT      id          PK "🔑 UUID"
        TEXT      company_id     "→ tenants (app filter)"
        TEXT      asset_id    FK "→ fixed_assets.id"
        TEXT      period         "YYYY-MM; UNIQUE(asset_id,period)"
        NUMERIC   amount
        NUMERIC   accumulated
        NUMERIC   book_value
        NUMERIC   units_used
        BOOLEAN   posted         "pushed to journal"
        TEXT      journal_ref    "→ journal_entries (soft link)"
        TIMESTAMP created_at
    }

    fixed_asset_disposals {
        TEXT      id                     PK "🔑 UUID"
        TEXT      company_id                "→ tenants (app filter)"
        TEXT      asset_id               FK "→ fixed_assets.id"
        DATE      disposed_on
        NUMERIC   proceeds
        NUMERIC   book_value_at_disposal
        NUMERIC   gain_loss
        TEXT      method                    "sale|scrap|donation|..."
        TEXT      notes
        TIMESTAMP created_at
    }

    fixed_asset_maintenance {
        TEXT      id          PK "🔑 UUID"
        TEXT      company_id     "→ tenants (app filter)"
        TEXT      asset_id    FK "→ fixed_assets.id"
        DATE      date
        TEXT      description
        NUMERIC   cost
        TEXT      vendor
        TIMESTAMP created_at
    }

    fixed_asset_categories ||--o{ fixed_assets             : "one category — many assets"
    fixed_assets           ||--o{ fixed_asset_depreciation : "one asset — one row per period"
    fixed_assets           ||--o{ fixed_asset_disposals    : "one asset — disposal record(s)"
    fixed_assets           ||--o{ fixed_asset_maintenance  : "one asset — many maintenance events"
```

---

## 25 · 🔗 Webhooks & API Keys

> ➖ No PostgreSQL RLS. `api_keys`, `webhook_endpoints`, `webhook_deliveries` and `webhook_inbound_secrets` carry `company_id TEXT NOT NULL DEFAULT 'default'` and are isolated by application-level `WHERE` filters; `webhook_inbound_log.company_id` is nullable because the tenant is resolved only after signature verification. `webhook_deliveries` has a partial unique index on `(endpoint_id, dedupe_key)`; `webhook_inbound_secrets` is `UNIQUE(company_id, source)`.

```mermaid
erDiagram
    api_keys {
        TEXT      id           PK "🔑 UUID"
        TEXT      company_id      "→ tenants (app filter)"
        TEXT      name
        TEXT      prefix          "first chars shown in UI, indexed"
        TEXT      key_hash        "salted hash — raw key never stored"
        TEXT      salt
        JSONB     scopes          "[] list of scope strings"
        TEXT      created_by
        TIMESTAMP created_at
        TIMESTAMP last_used_at
        TIMESTAMP expires_at
        TIMESTAMP revoked_at
    }

    webhook_endpoints {
        TEXT      id           PK "🔑 UUID"
        TEXT      company_id      "→ tenants (app filter)"
        TEXT      url
        TEXT      description
        TEXT      secret          "HMAC-SHA256 signing secret"
        JSONB     events          "[] subscribed event names"
        BOOLEAN   is_active
        TEXT      created_by
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }

    webhook_deliveries {
        TEXT      id               PK "🔑 UUID"
        TEXT      endpoint_id      FK "→ webhook_endpoints.id"
        TEXT      company_id          "→ tenants (app filter)"
        TEXT      event               "e.g. invoice.paid"
        JSONB     payload
        TEXT      status              "pending|failed|success|dead"
        INTEGER   attempts
        TIMESTAMP next_attempt_at     "retry scheduler"
        INTEGER   last_status_code
        TEXT      last_error
        TEXT      last_response
        JSONB     attempt_log         "[] per-attempt history"
        TEXT      dedupe_key          "partial UNIQUE(endpoint_id,dedupe_key)"
        TIMESTAMP created_at
        TIMESTAMP delivered_at
    }

    webhook_inbound_log {
        TEXT      id           PK "🔑 UUID"
        TEXT      company_id      "nullable — resolved after verification"
        TEXT      source          "telebirr|cbebirr|mpesa|..."
        JSONB     headers
        TEXT      body            "raw request body"
        TIMESTAMP received_at
        BOOLEAN   verified        "signature check result"
    }

    webhook_inbound_secrets {
        TEXT      id           PK "🔑 UUID"
        TEXT      company_id      "→ tenants (app filter)"
        TEXT      source          "UNIQUE(company_id,source)"
        TEXT      secret
        TIMESTAMP created_at
    }

    webhook_endpoints ||--o{ webhook_deliveries : "one endpoint — many deliveries"
```

---

## 26 · 📱 Mobile Money Payments

> ➖ No PostgreSQL RLS. `payment_accounts`, `payments`, `payment_statement_imports` and `payment_provider_settings` carry `company_id TEXT NOT NULL DEFAULT 'default'` and are isolated by application-level `WHERE` filters; `payment_inbound_processed` is keyed by the inbound webhook log id and has no tenant column. `payments` has a partial unique index on `(company_id, provider, provider_txn_id)` for idempotent imports.

```mermaid
erDiagram
    payment_accounts {
        TEXT      id              PK "🔑 UUID"
        TEXT      company_id         "→ tenants (app filter)"
        TEXT      provider           "telebirr|cbebirr|mpesa|bank|cash"
        TEXT      name
        TEXT      account_number     "short code / till / merchant id / bank acct"
        TEXT      currency           "ETB default"
        BOOLEAN   is_active
        NUMERIC   opening_balance
        TEXT      notes
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }

    payments {
        TEXT      id              PK "🔑 UUID"
        TEXT      company_id         "→ tenants (app filter)"
        TEXT      account_id      FK "→ payment_accounts.id (nullable)"
        TEXT      provider
        TEXT      direction          "in|out"
        NUMERIC   amount
        TEXT      currency
        NUMERIC   fee
        TEXT      payer_name
        TEXT      payer_msisdn
        TEXT      payee_name
        TEXT      payee_msisdn
        TEXT      provider_txn_id    "partial UNIQUE(company_id,provider,provider_txn_id)"
        TEXT      reference
        TEXT      narration
        TIMESTAMP paid_at
        TEXT      status             "pending|completed|failed|reversed"
        TEXT      source             "manual|statement_import|notification|api"
        JSONB     raw                "original provider payload"
        TEXT      matched_type       "income|expense|invoice|NULL"
        TEXT      matched_id         "→ income_records / expense_records / invoice (soft link)"
        TIMESTAMP matched_at
        TEXT      matched_by
        BOOLEAN   reconciled
        TIMESTAMP reconciled_at
        TEXT      reconciled_by
        TEXT      created_by
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }

    payment_statement_imports {
        TEXT      id              PK "🔑 UUID"
        TEXT      company_id         "→ tenants (app filter)"
        TEXT      account_id      FK "→ payment_accounts.id (nullable)"
        TEXT      provider
        TEXT      filename
        INTEGER   rows_total
        INTEGER   rows_imported
        INTEGER   rows_duplicate
        INTEGER   rows_error
        TEXT      errors             "newline-separated"
        TEXT      imported_by
        TIMESTAMP imported_at
    }

    payment_provider_settings {
        TEXT      company_id   PK "🔑 composite with provider"
        TEXT      provider     PK "🔑 telebirr|cbebirr|mpesa|..."
        JSONB     settings        "non-secret: short code, merchant name, callback secret ref"
        TEXT      updated_by
        TIMESTAMP updated_at
    }

    payment_inbound_processed {
        TEXT      log_id       PK "🔑 = webhook_inbound_log.id"
        TEXT      source
        TEXT      payment_id   FK "→ payments.id (nullable)"
        TEXT      outcome         "created|duplicate|rejected|invalid|error"
        TEXT      detail
        TIMESTAMP processed_at
    }

    payment_accounts    ||--o{ payments                  : "one account — many payments"
    payment_accounts    ||--o{ payment_statement_imports : "one account — many statement imports"
    payments            ||--o| payment_inbound_processed : "payment created from inbound notification"
    webhook_inbound_log ||--o| payment_inbound_processed : "log_id (idempotency marker)"
```

---

## 27 · 🧾 ERCA Tax Outputs

> ➖ No PostgreSQL RLS. Every table carries `company_id TEXT NOT NULL DEFAULT 'default'` and is isolated by application-level `WHERE` filters; `erca_company_profile` uses `company_id` as its primary key (one profile per tenant). Uniqueness: `erca_vat_returns(company_id, period_year, period_month)`, `erca_invoice_series(company_id, series_code)`, `erca_invoices(company_id, number)`.

```mermaid
erDiagram
    erca_company_profile {
        TEXT      company_id        PK "🔑 one row per tenant"
        TEXT      tin
        TEXT      vat_reg_no
        TEXT      taxpayer_name
        TEXT      taxpayer_name_am     "Amharic name"
        TEXT      tax_centre
        TEXT      region
        TEXT      city
        TEXT      sub_city
        TEXT      woreda
        TEXT      house_no
        TEXT      phone
        TEXT      email
        TEXT      category             "A|B|C taxpayer category"
        TIMESTAMP updated_at
    }

    erca_vat_returns {
        TEXT      id              PK "🔑 UUID"
        TEXT      company_id         "→ tenants (app filter)"
        INTEGER   period_year        "UNIQUE with company_id + month"
        INTEGER   period_month
        TEXT      status             "draft|finalized|filed"
        JSONB     lines              "VAT form line values"
        JSONB     totals
        TIMESTAMP computed_at
        TEXT      finalized_by
        TIMESTAMP finalized_at
        DATE      filed_on
        TEXT      erca_reference     "ERCA acknowledgement no."
    }

    erca_withholding {
        TEXT      id               PK "🔑 UUID"
        TEXT      company_id          "→ tenants (app filter)"
        TEXT      payee_name
        TEXT      payee_tin
        BOOLEAN   has_tin             "drives 2% vs 30% rate"
        TEXT      transaction_type    "goods|services|import|other"
        NUMERIC   gross_amount
        NUMERIC   withheld_rate       "4 dp"
        NUMERIC   withheld_amount
        DATE      payment_date
        TEXT      invoice_ref
        TEXT      receipt_no          "WHT receipt number"
        TEXT      expense_id          "→ expense_records (soft link)"
        TEXT      created_by
        TIMESTAMP created_at
    }

    erca_invoice_series {
        TEXT      id           PK "🔑 UUID"
        TEXT      company_id      "→ tenants (app filter)"
        TEXT      series_code     "INV|RCT|CN|WHT seeded; UNIQUE per company"
        TEXT      prefix
        BIGINT    next_number     "sequence counter"
        INTEGER   pad             "zero-pad width"
        TEXT      kind            "invoice|receipt|credit_note|withholding_receipt"
        BOOLEAN   is_active
        TEXT      machine_id      "fiscal device id (optional)"
        TIMESTAMP created_at
    }

    erca_invoices {
        TEXT      id                   PK "🔑 UUID"
        TEXT      company_id              "→ tenants (app filter)"
        TEXT      series_id            FK "→ erca_invoice_series.id"
        TEXT      number                  "UNIQUE(company_id,number)"
        TEXT      kind
        TIMESTAMP issued_at
        TEXT      customer_name
        TEXT      customer_tin
        JSONB     items                   "[] line items"
        NUMERIC   subtotal
        NUMERIC   vat_amount
        NUMERIC   total
        NUMERIC   withholding_expected
        TEXT      status                  "issued|voided"
        TEXT      void_reason
        TIMESTAMP voided_at
        TEXT      linked_income_id        "→ income_records (soft link)"
        TEXT      created_by
        TIMESTAMP created_at
        TEXT      hash                    "tamper-evidence hash"
    }

    erca_number_gaps_audit {
        TEXT      id          PK "🔑 UUID"
        TEXT      company_id     "→ tenants (app filter)"
        TEXT      series_id   FK "→ erca_invoice_series.id"
        TEXT      number         "skipped/voided number"
        TEXT      reason
        TEXT      actor
        TIMESTAMP created_at
    }

    erca_invoice_series ||--o{ erca_invoices          : "one series — many numbered documents"
    erca_invoice_series ||--o{ erca_number_gaps_audit : "one series — many gap records"
```

---

## 28 · 📑 Report Builder

> ➖ No PostgreSQL RLS. All three tables carry `company_id TEXT NOT NULL DEFAULT 'default'` and are isolated by application-level `WHERE` filters.

```mermaid
erDiagram
    report_definitions {
        TEXT      id           PK "🔑 UUID"
        TEXT      company_id      "→ tenants (app filter)"
        TEXT      name
        TEXT      description
        TEXT      source_key      "registered data source"
        JSONB     columns         "[] selected columns"
        JSONB     filters         "[] filter clauses"
        JSONB     group_by        "[]"
        JSONB     aggregates      "[]"
        JSONB     sort            "[]"
        TEXT      date_column
        TEXT      date_preset     "all|this_month|..."
        INTEGER   limit           "row cap, default 5000 (quoted identifier)"
        JSONB     chart           "chart config (nullable)"
        BOOLEAN   is_shared
        BOOLEAN   is_template
        TEXT      created_by
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }

    report_schedules {
        TEXT      id            PK "🔑 UUID"
        TEXT      company_id       "→ tenants (app filter)"
        TEXT      report_id     FK "→ report_definitions.id"
        TEXT      frequency        "daily|weekly|monthly"
        INTEGER   hour
        INTEGER   minute
        INTEGER   weekday          "0=Mon..6=Sun (weekly)"
        INTEGER   day_of_month     "1..31 (monthly, clamped)"
        TEXT      format           "pdf|xlsx|csv"
        TEXT      recipients       "comma-separated emails"
        TEXT      subject
        BOOLEAN   is_active
        TIMESTAMP last_run_at
        TIMESTAMP next_run_at      "indexed with is_active"
        TEXT      created_by
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }

    report_runs {
        TEXT      id            PK "🔑 UUID"
        TEXT      company_id       "→ tenants (app filter)"
        TEXT      report_id     FK "→ report_definitions.id"
        TEXT      schedule_id   FK "→ report_schedules.id (NULL = manual run)"
        TIMESTAMP started_at
        TIMESTAMP finished_at
        TEXT      status           "running|ok|error"
        INTEGER   row_count
        TEXT      error
        TEXT      output_path
        TEXT      output_format
        TEXT      triggered_by
    }

    report_definitions ||--o{ report_schedules : "one report — many schedules"
    report_definitions ||--o{ report_runs      : "one report — many runs"
    report_schedules   ||--o{ report_runs      : "one schedule — many runs"
```

---

## 29 · 🌐 Portal, Telegram & Documents

> ➖ No PostgreSQL RLS. Header tables (`portal_users`, `portal_tickets`, `portal_documents`, `portal_rfqs`, `portal_audit`, `telegram_links`, `telegram_link_codes`, `documents`, `document_folders`, `document_audit`) carry `company_id TEXT NOT NULL DEFAULT 'default'` and are isolated by application-level `WHERE` filters. Child tables inherit tenancy via their parent; the Telegram `chat_id`-keyed tables resolve the tenant through `telegram_links`. `telegram_links`, `telegram_outbox` and `telegram_updates_log` are the only tables in this batch using `SERIAL` integer keys. `portal_users` is unique on `(company_id, kind, LOWER(email))`.

```mermaid
erDiagram
    portal_users {
        TEXT      id                PK "🔑 UUID"
        TEXT      company_id           "→ tenants (app filter)"
        TEXT      kind                 "customer|supplier"
        TEXT      email                "UNIQUE(company_id,kind,LOWER(email))"
        TEXT      full_name
        TEXT      org_name
        TEXT      tin
        TEXT      phone
        TEXT      party_key            "links to vendor/client record"
        TEXT      password_hash        "NULL until invite accepted"
        BOOLEAN   is_active
        INTEGER   failed_attempts
        TIMESTAMP locked_until
        TEXT      invite_token
        TIMESTAMP invite_expires_at
        TEXT      reset_token
        TIMESTAMP reset_expires_at
        TIMESTAMP last_login_at
        TEXT      created_by
        TIMESTAMP created_at
    }

    portal_tickets {
        TEXT      id              PK "🔑 UUID"
        TEXT      company_id         "→ tenants (app filter)"
        TEXT      portal_user_id  FK "→ portal_users.id"
        TEXT      subject
        TEXT      body
        TEXT      status             "open|in_progress|resolved|closed"
        TEXT      priority           "low|normal|high"
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }

    portal_ticket_messages {
        TEXT      id           PK "🔑 UUID"
        TEXT      ticket_id    FK "→ portal_tickets.id"
        TEXT      author_kind     "portal|staff"
        TEXT      author
        TEXT      body
        TIMESTAMP created_at
    }

    portal_documents {
        TEXT      id              PK "🔑 UUID"
        TEXT      company_id         "→ tenants (app filter)"
        TEXT      portal_user_id  FK "→ portal_users.id"
        TEXT      kind               "quote|invoice|delivery_note|other"
        TEXT      filename
        TEXT      stored_path
        BIGINT    size
        TEXT      related_ref        "PO / invoice number"
        TIMESTAMP uploaded_at
        TEXT      status             "received|accepted|rejected"
        TEXT      staff_note
    }

    portal_rfqs {
        TEXT      id           PK "🔑 UUID"
        TEXT      company_id      "→ tenants (app filter)"
        TEXT      title
        TEXT      description
        TIMESTAMP due_at
        TEXT      status          "open|closed|awarded"
        TEXT      created_by
        TIMESTAMP created_at
    }

    portal_rfq_invitations {
        TEXT      rfq_id          PK, FK "🔑 → portal_rfqs.id"
        TEXT      portal_user_id  PK, FK "🔑 → portal_users.id"
        TEXT      status             "invited|responded|declined"
        TIMESTAMP invited_at
    }

    portal_rfq_responses {
        TEXT      id              PK "🔑 UUID"
        TEXT      rfq_id          FK "→ portal_rfqs.id"
        TEXT      portal_user_id  FK "→ portal_users.id; UNIQUE(rfq_id,portal_user_id)"
        NUMERIC   amount
        TEXT      currency           "ETB default"
        INTEGER   delivery_days
        TEXT      notes
        TEXT      attachment_path
        TIMESTAMP submitted_at
    }

    portal_audit {
        TEXT      id              PK "🔑 UUID"
        TEXT      company_id         "→ tenants (app filter)"
        TEXT      portal_user_id  FK "→ portal_users.id (nullable)"
        TEXT      action             "login|login_failed|upload|..."
        TEXT      ip
        TEXT      ua                 "user agent"
        TIMESTAMP created_at
    }

    telegram_links {
        SERIAL    id                PK "🔑 auto-increment"
        TEXT      company_id           "→ tenants (app filter)"
        TEXT      username             "→ users.username (EBMS login)"
        BIGINT    chat_id              "UNIQUE Telegram chat"
        TEXT      telegram_username
        TEXT      first_name
        TIMESTAMP linked_at
        BOOLEAN   is_active
    }

    telegram_link_codes {
        TEXT      code        PK "🔑 6-char code, 15-min TTL"
        TEXT      username       "→ users.username"
        TEXT      company_id     "→ tenants (app filter)"
        TIMESTAMP expires_at
        TIMESTAMP used_at
    }

    telegram_subscriptions {
        BIGINT    chat_id     PK, FK "🔑 → telegram_links.chat_id"
        TEXT      topic       PK     "🔑 bids|payments|security_alerts|siem_critical|..."
        TIMESTAMP created_at
    }

    telegram_outbox {
        SERIAL    id              PK "🔑 auto-increment"
        BIGINT    chat_id         FK "→ telegram_links.chat_id"
        TEXT      text
        TEXT      parse_mode         "HTML default"
        TEXT      status             "pending|sent|failed"
        INTEGER   attempts           "max 5"
        TEXT      last_error
        TIMESTAMP next_attempt_at
        TIMESTAMP created_at
        TIMESTAMP sent_at
    }

    telegram_updates_log {
        SERIAL    id          PK "🔑 auto-increment"
        BIGINT    update_id      "UNIQUE Telegram update id"
        BIGINT    chat_id
        TEXT      text           "inbound message"
        BOOLEAN   handled
        TEXT      response       "bot reply"
        TIMESTAMP received_at
    }

    documents {
        TEXT      id            PK "🔑 UUID"
        TEXT      company_id       "→ tenants (app filter)"
        TEXT      module           "contracts|letters|projects|procurement|general|..."
        TEXT      entity_id        "owning record id in that module"
        TEXT      filename
        TEXT      content_type
        BIGINT    size
        TEXT      backend          "nextcloud|local"
        TEXT      remote_path      "ROOT-relative WebDAV path"
        TEXT      local_path       "absolute path on disk"
        TEXT      sha256
        JSONB     tags             "[]"
        TEXT      uploaded_by
        TIMESTAMP uploaded_at
        TIMESTAMP deleted_at       "soft delete"
        INTEGER   version
        TEXT      previous_id   FK "→ documents.id (prior version)"
    }

    document_share_links {
        TEXT      id           PK "🔑 UUID"
        TEXT      document_id  FK "→ documents.id"
        TEXT      url             "Nextcloud public share URL"
        TIMESTAMP expires_at
        TEXT      created_by
        TIMESTAMP created_at
    }

    document_folders {
        TEXT      id           PK "🔑 UUID"
        TEXT      company_id      "→ tenants (app filter)"
        TEXT      name
        TEXT      module
        TEXT      path            "ROOT-relative folder path"
        TEXT      created_by
        TIMESTAMP created_at
    }

    document_audit {
        TEXT      id           PK "🔑 UUID"
        TEXT      company_id      "→ tenants (app filter)"
        TEXT      document_id  FK "→ documents.id (nullable)"
        TEXT      action          "upload|download|delete|share|sync"
        TEXT      actor
        TEXT      ip
        TIMESTAMP created_at
    }

    portal_users   ||--o{ portal_tickets         : "one portal user — many tickets"
    portal_tickets ||--o{ portal_ticket_messages : "one ticket — many messages"
    portal_users   ||--o{ portal_documents       : "one portal user — many uploads"
    portal_rfqs    ||--o{ portal_rfq_invitations : "one RFQ — many invited suppliers"
    portal_users   ||--o{ portal_rfq_invitations : "one supplier — many invitations"
    portal_rfqs    ||--o{ portal_rfq_responses   : "one RFQ — one response per supplier"
    portal_users   ||--o{ portal_rfq_responses   : "one supplier — many responses"
    portal_users   ||--o{ portal_audit           : "one portal user — many audit rows"

    telegram_links ||--o{ telegram_subscriptions : "one chat — many topics"
    telegram_links ||--o{ telegram_outbox        : "one chat — many queued messages"
    telegram_links ||--o{ telegram_updates_log   : "chat_id (inbound updates)"

    documents        ||--o{ document_share_links : "one document — many share links"
    documents        ||--o{ documents            : "previous_id (version chain)"
    documents        ||--o{ document_audit       : "one document — many audit rows"
```

---

## 30 · 🏭 Manufacturing

> ⚠️ No RLS policies. Every header table carries `company_id TEXT NOT NULL DEFAULT 'default'` and is isolated by application-level `WHERE company_id = %s` filters in `manufacturing_data_store.py`. Pure child/line tables (`mfg_bom_lines`, `mfg_routing_ops`, `mfg_downtime_reasons`, `mfg_plan_lines`, `mfg_rm_plan_lines`, `mfg_order_operations`, `mfg_order_materials`, `mfg_order_events`) have **no** `company_id` and inherit isolation through their parent. No `FOREIGN KEY` constraints — all links are soft `*_id` TEXT columns. Unique keys: `mfg_products(company_id, code)`, `mfg_production_orders(company_id, order_no)`, `mfg_daily_kpis(company_id, kpi_date, work_center_id, machine_id)`. Schema source: `web/manufacturing_data_store.py` (`_SCHEMA`).

**30a · Settings & plant structure**

```mermaid
erDiagram
    mfg_sequences {
        TEXT    company_id   PK "composite PK (company_id, seq_name)"
        TEXT    seq_name     PK "e.g. production order number series"
        BIGINT  next_val        "gapless counter"
    }

    mfg_settings {
        TEXT      company_id                PK "one row per company"
        TEXT      gl_wip_account            FK "→ chart_of_accounts.account_code"
        TEXT      gl_raw_material_account   FK "→ chart_of_accounts.account_code"
        TEXT      gl_finished_goods_account FK "→ chart_of_accounts.account_code"
        TEXT      gl_scrap_account          FK "→ chart_of_accounts.account_code"
        TEXT      default_plant_id          FK "→ mfg_plants.id"
        BOOLEAN   mto_auto_release             "auto-release make-to-order MOs"
        TIMESTAMP updated_at
    }

    mfg_plants {
        TEXT      id            PK "🔑 UUID"
        TEXT      company_id    FK "→ tenants (app filter)"
        TEXT      code
        TEXT      name
        TEXT      location
        TEXT      product_group
        BOOLEAN   is_active
        TIMESTAMP created_at
    }

    mfg_work_centers {
        TEXT      id                    PK "🔑 UUID"
        TEXT      company_id            FK "→ tenants (app filter)"
        TEXT      plant_id              FK "→ mfg_plants.id"
        TEXT      code
        TEXT      name
        TEXT      type                     "drawing|stranding|insulation|sheathing|armouring|packing|other"
        NUMERIC   std_capacity_per_hour
        TEXT      capacity_unit            "kg|m"
        NUMERIC   cost_rate_per_hour
        BOOLEAN   is_active
        TIMESTAMP created_at
    }

    mfg_machines {
        TEXT      id                    PK "🔑 UUID"
        TEXT      company_id            FK "→ tenants (app filter)"
        TEXT      work_center_id        FK "→ mfg_work_centers.id"
        TEXT      code
        TEXT      name
        TEXT      manufacturer
        TEXT      model
        DATE      install_date
        NUMERIC   std_capacity_per_hour
        TEXT      status                   "active|maintenance|down|retired"
        TIMESTAMP created_at
    }

    mfg_calendar {
        TEXT id          PK "🔑 UUID"
        TEXT company_id  FK "→ tenants (app filter)"
        TEXT plant_id    FK "→ mfg_plants.id"
        DATE date
        TEXT kind           "holiday|shutdown|maintenance|overhaul|renovation|upgrade"
        TEXT description
    }

    mfg_shifts {
        TEXT    id              PK "🔑 UUID"
        TEXT    company_id      FK "→ tenants (app filter)"
        TEXT    work_center_id  FK "→ mfg_work_centers.id"
        TEXT    name
        TIME    start_time
        TIME    end_time
        TEXT    shift_leader
        TEXT    line_supervisor
        BOOLEAN is_active
    }

    mfg_downtime_categories {
        TEXT    id          PK "🔑 UUID"
        TEXT    company_id  FK "→ tenants (app filter)"
        TEXT    name
        BOOLEAN is_active
    }

    mfg_downtime_reasons {
        TEXT id           PK "🔑 UUID (no company_id)"
        TEXT category_id  FK "→ mfg_downtime_categories.id"
        TEXT name
    }

    mfg_scrap_types {
        TEXT id          PK "🔑 UUID"
        TEXT company_id  FK "→ tenants (app filter)"
        TEXT name
    }

    mfg_material_costs {
        TEXT    company_id     PK "composite PK (company_id, material_code)"
        TEXT    material_code  PK "raw-material code"
        TEXT    material_name
        TEXT    unit              "kg|…"
        NUMERIC std_cost          "standard cost per unit"
        TEXT    currency          "ETB"
    }

    mfg_plants             ||--o{ mfg_work_centers       : "plant_id"
    mfg_plants             ||--o{ mfg_calendar           : "plant_id (holidays / shutdowns)"
    mfg_plants             |o--o| mfg_settings           : "default_plant_id"
    mfg_work_centers       ||--o{ mfg_machines           : "work_center_id"
    mfg_work_centers       ||--o{ mfg_shifts             : "work_center_id"
    mfg_downtime_categories ||--o{ mfg_downtime_reasons  : "category_id"
    chart_of_accounts      ||--o{ mfg_settings           : "gl_*_account (WIP, RM, FG, scrap)"
```

**30b · Product engineering & planning**

```mermaid
erDiagram
    mfg_products {
        TEXT      id                  PK "🔑 UUID"
        TEXT      company_id          FK "→ tenants (app filter)"
        TEXT      code                   "UNIQUE per company"
        TEXT      name
        TEXT      product_type           "finished|semi_finished"
        NUMERIC   size_mm2
        TEXT      color
        TEXT      unit                   "m|kg"
        NUMERIC   std_length_per_roll
        TEXT      sku                    "matches inventory_items.sku"
        TEXT      inventory_item_id   FK "→ inventory_items.id"
        BOOLEAN   is_active
        ETC       more_columns           "(+2 more columns)"
    }

    mfg_tds {
        TEXT      id           PK "🔑 UUID — technical data sheet"
        TEXT      company_id   FK "→ tenants (app filter)"
        TEXT      product_id   FK "→ mfg_products.id"
        INTEGER   version
        TEXT      status          "draft|approved|…"
        JSONB     parameters      "process parameters"
        TEXT      approved_by
        TIMESTAMP approved_at
        TEXT      file_doc_id  FK "→ documents.id"
        ETC       more_columns    "(+3 more columns)"
    }

    mfg_bom_headers {
        TEXT      id           PK "🔑 UUID"
        TEXT      company_id   FK "→ tenants (app filter)"
        TEXT      product_id   FK "→ mfg_products.id"
        TEXT      tds_id       FK "→ mfg_tds.id"
        INTEGER   version
        TEXT      status          "draft|…"
        NUMERIC   output_qty
        TEXT      output_unit
        ETC       more_columns    "(+2 more columns)"
    }

    mfg_bom_lines {
        TEXT    id                    PK "🔑 UUID (no company_id)"
        TEXT    bom_id                FK "→ mfg_bom_headers.id"
        TEXT    component_product_id  FK "→ mfg_products.id (semi-finished)"
        TEXT    material_code            "→ mfg_material_costs.material_code"
        TEXT    material_name
        NUMERIC qty_per_output
        TEXT    unit
        NUMERIC scrap_pct
        BOOLEAN is_semi_finished
        TEXT    work_center_id        FK "→ mfg_work_centers.id"
        INTEGER operation_seq
    }

    mfg_routings {
        TEXT      id          PK "🔑 UUID"
        TEXT      company_id  FK "→ tenants (app filter)"
        TEXT      product_id  FK "→ mfg_products.id"
        INTEGER   version
        TEXT      status         "draft|…"
        TEXT      notes
        TIMESTAMP created_at
    }

    mfg_routing_ops {
        TEXT    id                        PK "🔑 UUID (no company_id)"
        TEXT    routing_id                FK "→ mfg_routings.id"
        INTEGER seq                          "10, 20, 30…"
        TEXT    work_center_id            FK "→ mfg_work_centers.id"
        TEXT    operation_name
        NUMERIC std_setup_minutes
        NUMERIC std_run_minutes_per_unit
        JSONB   process_params
    }

    mfg_production_plans {
        TEXT      id           PK "🔑 UUID"
        TEXT      company_id   FK "→ tenants (app filter)"
        TEXT      plant_id     FK "→ mfg_plants.id"
        TEXT      period_type     "weekly|monthly|quarterly|annual"
        DATE      period_start
        DATE      period_end
        TEXT      status          "draft|approved|closed"
        ETC       more_columns    "(+3 more columns)"
    }

    mfg_plan_lines {
        TEXT    id              PK "🔑 UUID (no company_id)"
        TEXT    plan_id         FK "→ mfg_production_plans.id"
        TEXT    product_id      FK "→ mfg_products.id"
        TEXT    work_center_id  FK "→ mfg_work_centers.id"
        NUMERIC planned_qty
        TEXT    unit
        NUMERIC planned_hours
        TEXT    basis              "demand|capacity|trend"
    }

    mfg_capacity_plans {
        TEXT      id               PK "🔑 UUID"
        TEXT      company_id       FK "→ tenants (app filter)"
        TEXT      work_center_id   FK "→ mfg_work_centers.id"
        DATE      period_start
        DATE      period_end
        NUMERIC   available_hours
        NUMERIC   planned_hours
        NUMERIC   utilisation_pct
        ETC       more_columns        "(+2 more columns)"
    }

    mfg_raw_material_plans {
        TEXT      id                   PK "🔑 UUID"
        TEXT      company_id           FK "→ tenants (app filter)"
        INTEGER   year
        TEXT      production_plan_id   FK "→ mfg_production_plans.id"
        TEXT      status                  "draft|submitted|approved"
        TEXT      store_req_ids           "→ inventory_requisitions ids (csv)"
        TEXT      purchase_req_id         "→ procurement purchase requisition"
        TEXT      approval_request_id  FK "→ approval_requests.id"
        TIMESTAMP approved_at
        ETC       more_columns            "(+5 more columns)"
    }

    mfg_rm_plan_lines {
        TEXT    id              PK "🔑 UUID (no company_id)"
        TEXT    plan_id         FK "→ mfg_raw_material_plans.id"
        TEXT    material_code      "→ mfg_material_costs.material_code"
        TEXT    material_name
        TEXT    unit
        NUMERIC required_qty
        NUMERIC on_hand_qty        "from inventory_items.current_stock"
        NUMERIC to_procure_qty
    }

    mfg_products           ||--o{ mfg_tds                : "product_id (versioned)"
    mfg_products           ||--o{ mfg_bom_headers        : "product_id (versioned)"
    mfg_products           ||--o{ mfg_routings           : "product_id (versioned)"
    mfg_products           ||--o{ mfg_bom_lines          : "component_product_id"
    mfg_products           ||--o{ mfg_plan_lines         : "product_id"
    mfg_tds                |o--o{ mfg_bom_headers        : "tds_id"
    mfg_bom_headers        ||--o{ mfg_bom_lines          : "one BOM — many components"
    mfg_routings           ||--o{ mfg_routing_ops        : "one routing — many operations"
    mfg_production_plans   ||--o{ mfg_plan_lines         : "one plan — many lines"
    mfg_production_plans   |o--o{ mfg_raw_material_plans : "production_plan_id"
    mfg_raw_material_plans ||--o{ mfg_rm_plan_lines      : "one RM plan — many lines"
    inventory_items        |o--o| mfg_products           : "inventory_item_id / sku sync"
    approval_requests      |o--o| mfg_raw_material_plans : "approval_request_id"
```

**30c · Execution & logs**

```mermaid
erDiagram
    mfg_production_orders {
        TEXT      id                   PK "🔑 UUID"
        TEXT      company_id           FK "→ tenants (app filter)"
        TEXT      order_no                "UNIQUE per company (MO number)"
        TEXT      product_id           FK "→ mfg_products.id"
        TEXT      tds_id               FK "→ mfg_tds.id"
        TEXT      bom_id               FK "→ mfg_bom_headers.id"
        TEXT      routing_id           FK "→ mfg_routings.id"
        TEXT      plant_id             FK "→ mfg_plants.id"
        TEXT      order_type              "make_to_stock|make_to_order"
        TEXT      source_ref              "commercial_sales_orders.so_no"
        TEXT      customer_name
        NUMERIC   qty_ordered
        TEXT      unit
        DATE      delivery_date
        TEXT      priority                "normal|…"
        TEXT      status                  "planned|released|in_progress|confirmed|closed|cancelled"
        TEXT      approval_status         "none|pending|approved|rejected"
        TEXT      approval_request_id  FK "→ approval_requests.id"
        NUMERIC   qty_produced
        NUMERIC   qty_scrap
        NUMERIC   planned_cost
        NUMERIC   actual_cost
        TEXT      gl_status               "posted|…"
        TEXT      gl_entry_id          FK "→ journal_entries (WIP posting)"
        ETC       more_columns            "(+16 more columns)"
    }

    mfg_order_operations {
        TEXT      id              PK "🔑 UUID (no company_id)"
        TEXT      order_id        FK "→ mfg_production_orders.id"
        INTEGER   seq
        TEXT      work_center_id  FK "→ mfg_work_centers.id"
        TEXT      machine_id      FK "→ mfg_machines.id"
        TEXT      operation_name
        NUMERIC   planned_qty
        TEXT      status             "pending|…"
        ETC       more_columns       "(+3 more columns)"
    }

    mfg_order_materials {
        TEXT    id             PK "🔑 UUID (no company_id)"
        TEXT    order_id       FK "→ mfg_production_orders.id"
        TEXT    material_code     "→ mfg_material_costs.material_code"
        TEXT    material_name
        TEXT    unit
        NUMERIC planned_qty
        NUMERIC issued_qty
        NUMERIC consumed_qty
        NUMERIC returned_qty
        TEXT    lot_no
    }

    mfg_order_events {
        TEXT      id          PK "🔑 UUID (no company_id)"
        TEXT      order_id    FK "→ mfg_production_orders.id"
        TEXT      event_type     "note|released|approval_requested|…"
        TEXT      note
        TEXT      actor
        TIMESTAMP created_at
    }

    mfg_production_logs {
        TEXT      id             PK "🔑 UUID"
        TEXT      company_id     FK "→ tenants (app filter)"
        TEXT      order_id       FK "→ mfg_production_orders.id"
        TEXT      operation_id   FK "→ mfg_order_operations.id"
        TEXT      machine_id     FK "→ mfg_machines.id"
        TEXT      shift_id       FK "→ mfg_shifts.id"
        DATE      log_date
        NUMERIC   input_qty
        NUMERIC   output_qty
        INTEGER   output_rolls
        NUMERIC   scrap_qty
        TEXT      scrap_type_id  FK "→ mfg_scrap_types.id"
        NUMERIC   rework_qty
        TEXT      lot_no
        TEXT      drum_no
        TEXT      operator
        ETC       more_columns      "(+9 more columns)"
    }

    mfg_material_issues {
        TEXT      id             PK "🔑 UUID"
        TEXT      company_id     FK "→ tenants (app filter)"
        TEXT      order_id       FK "→ mfg_production_orders.id"
        TEXT      material_code     "→ mfg_material_costs.material_code"
        NUMERIC   qty
        TEXT      unit
        TEXT      kind              "issue|return|consumption"
        TEXT      lot_no
        NUMERIC   unit_cost
        TEXT      gl_status
        TEXT      gl_entry_id    FK "→ journal_entries (RM → WIP)"
        ETC       more_columns      "(+5 more columns)"
    }

    mfg_downtime_logs {
        TEXT      id              PK "🔑 UUID"
        TEXT      company_id      FK "→ tenants (app filter)"
        TEXT      machine_id      FK "→ mfg_machines.id"
        TEXT      work_center_id  FK "→ mfg_work_centers.id"
        TEXT      order_id        FK "→ mfg_production_orders.id"
        TEXT      shift_id        FK "→ mfg_shifts.id"
        TIMESTAMP started_at
        TIMESTAMP ended_at
        NUMERIC   minutes
        TEXT      category_id     FK "→ mfg_downtime_categories.id"
        TEXT      reason_id       FK "→ mfg_downtime_reasons.id"
        ETC       more_columns       "(+3 more columns)"
    }

    mfg_labor_logs {
        TEXT      id              PK "🔑 UUID"
        TEXT      company_id      FK "→ tenants (app filter)"
        TEXT      order_id        FK "→ mfg_production_orders.id"
        TEXT      work_center_id  FK "→ mfg_work_centers.id"
        TEXT      shift_id        FK "→ mfg_shifts.id"
        DATE      date
        INTEGER   workers
        NUMERIC   hours
        NUMERIC   setup_hours
        NUMERIC   run_hours
        ETC       more_columns       "(+1 more column)"
    }

    mfg_fg_transfers {
        TEXT      id                     PK "🔑 UUID"
        TEXT      company_id             FK "→ tenants (app filter)"
        TEXT      order_id               FK "→ mfg_production_orders.id"
        TEXT      product_id             FK "→ mfg_products.id"
        NUMERIC   qty
        INTEGER   rolls
        NUMERIC   length_m
        NUMERIC   weight_kg
        TEXT      from_store                "Property Administration"
        TEXT      to_store                  "Market Finished Goods Store"
        TEXT      ref_no
        BOOLEAN   inventory_movement_ok     "posted to inventory_movements"
        ETC       more_columns              "(+3 more columns)"
    }

    mfg_daily_kpis {
        TEXT      id                PK "🔑 UUID"
        TEXT      company_id        FK "→ tenants (app filter)"
        DATE      kpi_date             "UNIQUE with work_center_id, machine_id"
        TEXT      work_center_id    FK "→ mfg_work_centers.id"
        TEXT      machine_id        FK "→ mfg_machines.id"
        NUMERIC   input_qty
        NUMERIC   output_qty
        NUMERIC   scrap_qty
        NUMERIC   planned_qty
        NUMERIC   run_hours
        NUMERIC   downtime_minutes
        NUMERIC   yield_pct
        NUMERIC   utilisation_pct
        ETC       more_columns         "(+2 more columns)"
    }

    mfg_products           ||--o{ mfg_production_orders : "product_id"
    mfg_production_orders  ||--o{ mfg_order_operations  : "one MO — many operations"
    mfg_production_orders  ||--o{ mfg_order_materials   : "one MO — many planned materials"
    mfg_production_orders  ||--o{ mfg_order_events      : "audit trail"
    mfg_production_orders  ||--o{ mfg_production_logs   : "hourly / shift output"
    mfg_production_orders  ||--o{ mfg_material_issues   : "RM issues & returns"
    mfg_production_orders  |o--o{ mfg_downtime_logs     : "order_id (optional)"
    mfg_production_orders  |o--o{ mfg_labor_logs        : "order_id (optional)"
    mfg_production_orders  ||--o{ mfg_fg_transfers      : "FG to market store"
    mfg_order_operations   |o--o{ mfg_production_logs   : "operation_id"
    mfg_machines           |o--o{ mfg_production_logs   : "machine_id"
    mfg_machines           |o--o{ mfg_downtime_logs     : "machine_id"
    mfg_machines           |o--o{ mfg_daily_kpis        : "machine_id (rollup)"
    mfg_downtime_reasons   |o--o{ mfg_downtime_logs     : "reason_id"
    mfg_scrap_types        |o--o{ mfg_production_logs   : "scrap_type_id"
    commercial_mo_requests |o--o| mfg_production_orders : "mfg_order_id / source_ref = so_no"
    approval_requests      |o--o| mfg_production_orders : "approval_request_id (release approval)"
    journal_entries        |o--o| mfg_production_orders : "gl_entry_id (WIP / FG posting)"
    journal_entries        |o--o| mfg_material_issues   : "gl_entry_id"
    inventory_movements    |o--o| mfg_fg_transfers      : "inventory_movement_ok"
```

---

## 31 · 🔬 Quality Management

> ⚠️ No RLS policies. All 17 tables carry `company_id TEXT NOT NULL DEFAULT 'default'` and are isolated by application-level `WHERE company_id = %s` filters in `quality_data_store.py`. No `FOREIGN KEY` constraints. The six inspection-header tables are generated at startup from `INSPECTION_KINDS` in `quality_forms.py`: each gets the same 18-column common header (`id, company_id, ref_no, inspection_date, spec_set_id, status, overall_result, remarks, prepared_by, received_by, inspected_by, checked_by, approved_by, submitted_at, approved_at, created_by, created_at, updated_at`) plus kind-specific fields (`number` → NUMERIC, `date` → DATE, everything else TEXT) and hidden link columns. `quality_inspection_lines` is polymorphic: `(inspection_kind, inspection_id)` points at whichever header table matches. Unique key: `quality_equipment(company_id, equipment_tag)`. Schema source: `web/quality_data_store.py` (`_SCHEMA`, `_inspection_ddl()`).

**31a · Specifications & inspections**

```mermaid
erDiagram
    quality_sequences {
        TEXT    company_id  PK "composite PK (company_id, kind, year)"
        TEXT    kind        PK "coa|complaint|capa|ncr|audit|rm|inprocess|…"
        INTEGER year        PK
        INTEGER last_no        "gapless per year"
    }

    quality_spec_sets {
        TEXT      id            PK "🔑 UUID"
        TEXT      company_id    FK "→ tenants (app filter)"
        TEXT      name
        TEXT      applies_to       "raw_material|in_process|final|packaging|audit"
        TEXT      product_code     "→ mfg_products.code (optional)"
        TEXT      product_type
        TEXT      standard         "IEC / ES standard"
        TEXT      version
        TEXT      status           "draft|active|obsolete"
        ETC       more_columns     "(+4 more columns)"
    }

    quality_spec_params {
        TEXT    id             PK "🔑 UUID"
        TEXT    company_id     FK "→ tenants (app filter)"
        TEXT    spec_set_id    FK "→ quality_spec_sets.id"
        TEXT    parameter
        TEXT    unit
        TEXT    spec_kind         "range|min|max|nominal"
        NUMERIC nominal
        NUMERIC min_value
        NUMERIC max_value
        NUMERIC tolerance_pct
        BOOLEAN mandatory
        INTEGER seq
        ETC     more_columns      "(+2 more columns)"
    }

    quality_inspection_lines {
        TEXT    id               PK "🔑 UUID"
        TEXT    company_id       FK "→ tenants (app filter)"
        TEXT    inspection_kind     "rm|inprocess|insulation|final|packing|conductor"
        TEXT    inspection_id    FK "→ quality_*_inspections.id (polymorphic)"
        INTEGER seq
        TEXT    parameter
        TEXT    unit
        TEXT    spec_kind           "range|min|max|nominal"
        NUMERIC spec_min
        NUMERIC spec_max
        NUMERIC measured_value
        TEXT    result              "pass|fail|na"
        BOOLEAN mandatory
        ETC     more_columns        "(+4 more columns)"
    }

    quality_rm_inspections {
        TEXT      id                       PK "🔑 UUID — RMI-yyyy-nnn"
        TEXT      company_id               FK "→ tenants (app filter)"
        TEXT      ref_no
        DATE      inspection_date
        TEXT      spec_set_id              FK "→ quality_spec_sets.id"
        TEXT      status                      "draft|submitted|approved"
        TEXT      overall_result              "pass|fail|conditional|na"
        TEXT      type_of_material
        TEXT      material_code               "→ mfg_material_costs.material_code"
        TEXT      supplier_name
        TEXT      supplier_id                 "procurement vendor id (hidden)"
        TEXT      purchase_requisition_no     "procurement PR number"
        TEXT      lot_no                      "gates MO release in manufacturing"
        NUMERIC   quantity
        TEXT      unit
        TEXT      disposition                 "accept|reject|…"
        ETC       more_columns                "(+15 more columns)"
    }

    quality_inprocess_inspections {
        TEXT      id                   PK "🔑 UUID — IPI-yyyy-nnn"
        TEXT      company_id           FK "→ tenants (app filter)"
        TEXT      ref_no
        DATE      inspection_date
        TEXT      spec_set_id          FK "→ quality_spec_sets.id"
        TEXT      status                  "draft|submitted|approved"
        TEXT      overall_result          "pass|fail|conditional|na"
        TEXT      order_number            "→ mfg_production_orders.order_no"
        TEXT      production_order_id  FK "→ mfg_production_orders.id (hidden)"
        TEXT      product_type_mm2
        TEXT      machine_name
        TEXT      machine_id           FK "→ mfg_machines.id (hidden)"
        TEXT      process_type            "drawing|stranding|sheathing"
        TEXT      lot_no                  "lot / drum no."
        ETC       more_columns            "(+14 more columns)"
    }

    quality_insulation_inspections {
        TEXT      id                   PK "🔑 UUID — WII-yyyy-nnn"
        TEXT      company_id           FK "→ tenants (app filter)"
        TEXT      ref_no
        DATE      inspection_date
        TEXT      spec_set_id          FK "→ quality_spec_sets.id"
        TEXT      status                  "draft|submitted|approved"
        TEXT      overall_result          "pass|fail|conditional|na"
        TEXT      order_number            "→ mfg_production_orders.order_no"
        TEXT      production_order_id  FK "→ mfg_production_orders.id (hidden)"
        TEXT      product_type_mm2
        TEXT      machine_name
        TEXT      machine_id           FK "→ mfg_machines.id (hidden)"
        TEXT      colour_code
        NUMERIC   actual_length_m
        TEXT      product_defect
        ETC       more_columns            "(+15 more columns)"
    }

    quality_final_inspections {
        TEXT      id                   PK "🔑 UUID — FPI-yyyy-nnn"
        TEXT      company_id           FK "→ tenants (app filter)"
        TEXT      ref_no
        DATE      inspection_date
        TEXT      spec_set_id          FK "→ quality_spec_sets.id"
        TEXT      status                  "draft|submitted|approved"
        TEXT      overall_result          "pass|fail|conditional|na"
        TEXT      customer_name
        TEXT      customer_id          FK "→ commercial_customers.id (hidden)"
        TEXT      cable_type_mm2
        TEXT      standard                "IEC 60502-1 / ES 3163"
        TEXT      order_number            "→ mfg_production_orders.order_no"
        TEXT      production_order_id  FK "→ mfg_production_orders.id (hidden)"
        TEXT      drum_number
        TEXT      lot_no
        TEXT      test_result             "pass|fail"
        TEXT      certificate_number      "COA number (hidden, from quality_sequences)"
        ETC       more_columns            "(+16 more columns)"
    }

    quality_packing_summaries {
        TEXT      id                      PK "🔑 UUID — WPS-yyyy-nnn"
        TEXT      company_id              FK "→ tenants (app filter)"
        TEXT      ref_no
        DATE      inspection_date
        TEXT      spec_set_id             FK "→ quality_spec_sets.id"
        TEXT      status                     "draft|submitted|approved"
        TEXT      overall_result             "pass|fail|conditional|na"
        TEXT      order_number               "→ mfg_production_orders.order_no"
        TEXT      production_order_id     FK "→ mfg_production_orders.id (hidden)"
        TEXT      product_type_mm2
        TEXT      colour
        NUMERIC   rolls_count
        NUMERIC   input_length_m
        NUMERIC   total_length_m
        NUMERIC   scrap_kg
        ETC       more_columns               "(+14 more columns)"
    }

    quality_conductor_delivery_reports {
        TEXT      id                   PK "🔑 UUID — CDR-yyyy-nnn"
        TEXT      company_id           FK "→ tenants (app filter)"
        TEXT      ref_no
        DATE      inspection_date
        TEXT      spec_set_id          FK "→ quality_spec_sets.id"
        TEXT      status                  "draft|submitted|approved"
        TEXT      overall_result          "pass|fail|conditional|na"
        TEXT      conductor_kind          "AAC|ABC"
        TEXT      order_number            "→ mfg_production_orders.order_no"
        TEXT      production_order_id  FK "→ mfg_production_orders.id (hidden)"
        TEXT      product_type_mm2
        TEXT      customer_name
        TEXT      customer_id          FK "→ commercial_customers.id (hidden)"
        NUMERIC   length_m
        NUMERIC   number_of_drums
        ETC       more_columns            "(+13 more columns)"
    }

    quality_spec_sets        ||--o{ quality_spec_params                : "one spec set — many parameters"
    quality_spec_sets        |o--o{ quality_rm_inspections             : "spec_set_id"
    quality_spec_sets        |o--o{ quality_final_inspections          : "spec_set_id (also inprocess/insulation/packing/conductor)"
    quality_rm_inspections   ||--o{ quality_inspection_lines           : "inspection_kind = rm"
    quality_inprocess_inspections ||--o{ quality_inspection_lines      : "inspection_kind = inprocess"
    quality_insulation_inspections ||--o{ quality_inspection_lines     : "inspection_kind = insulation"
    quality_final_inspections ||--o{ quality_inspection_lines          : "inspection_kind = final"
    quality_packing_summaries ||--o{ quality_inspection_lines          : "inspection_kind = packing"
    quality_conductor_delivery_reports ||--o{ quality_inspection_lines : "inspection_kind = conductor"
    mfg_production_orders    |o--o{ quality_inprocess_inspections      : "production_order_id / order_number"
    mfg_production_orders    |o--o{ quality_insulation_inspections     : "production_order_id / order_number"
    mfg_production_orders    |o--o{ quality_final_inspections          : "production_order_id / order_number"
    mfg_production_orders    |o--o{ quality_packing_summaries          : "production_order_id / order_number"
    mfg_production_orders    |o--o{ quality_conductor_delivery_reports : "production_order_id / order_number"
    mfg_machines             |o--o{ quality_inprocess_inspections      : "machine_id"
    commercial_customers     |o--o{ quality_final_inspections          : "customer_id"
```

**31b · Equipment, complaints, CAPA, NCR & audits**

```mermaid
erDiagram
    quality_equipment {
        TEXT      id                            PK "🔑 UUID"
        TEXT      company_id                    FK "→ tenants (app filter)"
        TEXT      equipment_name
        TEXT      equipment_tag                    "UNIQUE per company"
        TEXT      location
        INTEGER   calibration_frequency_months
        DATE      last_calibration_date
        DATE      next_due_date
        TEXT      performed_by                     "internal|external"
        TEXT      certificate_number
        TEXT      certificate_doc_id            FK "→ documents.id"
        TEXT      status                           "valid|due_soon|expired|unknown"
        ETC       more_columns                     "(+5 more columns)"
    }

    quality_calibration_records {
        TEXT      id                  PK "🔑 UUID"
        TEXT      company_id          FK "→ tenants (app filter)"
        TEXT      equipment_id        FK "→ quality_equipment.id"
        DATE      calibration_date
        DATE      next_due_date
        TEXT      performed_by           "internal|external"
        TEXT      provider
        TEXT      certificate_number
        TEXT      result                 "pass|adjusted|fail"
        ETC       more_columns           "(+4 more columns)"
    }

    quality_complaints {
        TEXT      id                   PK "🔑 UUID"
        TEXT      company_id           FK "→ tenants (app filter)"
        TEXT      complaint_no            "CMP-yyyy-nnn"
        TEXT      customer_name
        TEXT      customer_id          FK "→ commercial_customers.id"
        TEXT      batch_number
        TEXT      complaint_type          "electrical|physical|packaging|other"
        DATE      date_received
        TEXT      status                  "open|investigating|resolved|closed"
        TEXT      root_cause_analysis
        TEXT      linked_capa_id       FK "→ quality_capa.id"
        TEXT      resolution
        TIMESTAMP closed_at
        ETC       more_columns            "(+8 more columns)"
    }

    quality_capa {
        TEXT      id                   PK "🔑 UUID"
        TEXT      company_id           FK "→ tenants (app filter)"
        TEXT      capa_no                 "CAPA-yyyy-nnn"
        DATE      initiated_date
        TEXT      nc_kind                 "actual|potential"
        TEXT      action_type             "corrective|preventive"
        TEXT      responsible_person
        DATE      target_date
        DATE      completion_date
        TEXT      status                  "open|in_progress|pending_verification|closed|overdue"
        TEXT      source                  "complaint|ncr|audit|other"
        TEXT      source_id            FK "→ complaint / NCR / audit id"
        TEXT      effectiveness_check
        TIMESTAMP closed_at
        ETC       more_columns            "(+10 more columns)"
    }

    quality_ncrs {
        TEXT      id                      PK "🔑 UUID"
        TEXT      company_id              FK "→ tenants (app filter)"
        TEXT      ncr_no                     "NCR-yyyy-nnn"
        DATE      date_of_inspection
        TEXT      ncr_type                   "inspection|measurement|analysis"
        TEXT      product_or_material
        TEXT      item_kind                  "raw_material|packaging|finished_good|process"
        TEXT      disposition                "use_as_is|rework|reject|return_to_supplier|scrap"
        TEXT      status                     "open|dispositioned|closed"
        TEXT      linked_capa_id          FK "→ quality_capa.id"
        TEXT      source_inspection_kind     "rm|inprocess|insulation|final|packing|conductor"
        TEXT      source_inspection_id    FK "→ quality_*_inspections.id (polymorphic)"
        TEXT      lot_no
        NUMERIC   quantity
        TEXT      unit
        ETC       more_columns               "(+14 more columns)"
    }

    quality_audits {
        TEXT      id                  PK "🔑 UUID"
        TEXT      company_id          FK "→ tenants (app filter)"
        TEXT      audit_no               "AUD-yyyy-nnn"
        TEXT      scope
        TEXT      standard               "ISO 9001:2015"
        DATE      planned_date
        DATE      actual_date
        TEXT      auditor
        TEXT      auditee_department
        TEXT      status                 "planned|done|closed"
        ETC       more_columns           "(+4 more columns)"
    }

    quality_audit_checklist {
        TEXT    id               PK "🔑 UUID"
        TEXT    company_id       FK "→ tenants (app filter)"
        TEXT    audit_id         FK "→ quality_audits.id"
        INTEGER seq
        TEXT    item
        TEXT    requirement_ref     "ISO clause"
        TEXT    result              "conforming|minor_nc|major_nc|observation|na"
        TEXT    evidence
        TEXT    capa_id          FK "→ quality_capa.id"
    }

    quality_equipment   ||--o{ quality_calibration_records : "one instrument — many calibrations"
    quality_audits      ||--o{ quality_audit_checklist     : "one audit — many checklist items"
    quality_capa        |o--o{ quality_complaints          : "linked_capa_id"
    quality_capa        |o--o{ quality_ncrs                : "linked_capa_id"
    quality_capa        |o--o{ quality_audit_checklist     : "capa_id"
    quality_complaints  |o--o{ quality_capa                : "source = complaint, source_id"
    quality_ncrs        |o--o{ quality_capa                : "source = ncr, source_id"
    quality_audits      |o--o{ quality_capa                : "source = audit, source_id"
    quality_final_inspections |o--o{ quality_ncrs          : "source_inspection_kind / source_inspection_id (any kind)"
    commercial_customers |o--o{ quality_complaints         : "customer_id"
    documents           |o--o| quality_equipment           : "certificate_doc_id"
```

---

## 32 · 🤝 Commercial (Sales & Marketing)

> ⚠️ No RLS policies. All 31 tables carry `company_id TEXT NOT NULL DEFAULT 'default'` (PK on `commercial_settings`, part of the composite PK on `commercial_sequences`) and are isolated by application-level `WHERE company_id = %s` filters in `commercial_data_store.py`. No `FOREIGN KEY` constraints. Document numbers are unique per company (`proforma_no`, `so_no`, `request_no`, `di_no`, `dispatch_no`, `invoice_no`, `receipt_no`, `rn_no`); `commercial_customers(company_id, code)` is unique where `code <> ''`; `commercial_commissions(invoice_id, sales_rep_id)` and `commercial_so_approvals(so_id, seq)` are unique. Schema source: `web/commercial_data_store.py` (`_SCHEMA`).

**32a · Master data & pricing**

```mermaid
erDiagram
    commercial_sequences {
        TEXT    company_id   PK "composite PK (company_id, doc_type, year)"
        TEXT    doc_type     PK "proforma|sales_order|mo_request|delivery_instruction|dispatch|invoice|receipt|return|credit_note"
        INTEGER year         PK
        INTEGER next_number
    }

    commercial_settings {
        TEXT      company_id             PK "one row per company"
        JSONB     so_approvers              "ordered approver chain for sales orders"
        TEXT      default_price_list_id  FK "→ commercial_price_lists.id"
        TEXT      invoice_series_code       "INV"
        BOOLEAN   allow_over_credit
        NUMERIC   default_vat_rate          "0.15"
        INTEGER   default_credit_days       "30"
        ETC       more_columns              "(+4 more columns)"
    }

    commercial_territories {
        TEXT      id          PK "🔑 UUID"
        TEXT      company_id  FK "→ tenants (app filter)"
        TEXT      name
        TEXT      region
        TIMESTAMP created_at
    }

    commercial_sales_reps {
        TEXT      id              PK "🔑 UUID"
        TEXT      company_id      FK "→ tenants (app filter)"
        TEXT      name
        TEXT      username        FK "→ users.username"
        TEXT      territory_id    FK "→ commercial_territories.id"
        NUMERIC   commission_pct
        TEXT      phone
        TEXT      email
        BOOLEAN   is_active
        TIMESTAMP created_at
    }

    commercial_customers {
        TEXT      id                 PK "🔑 UUID"
        TEXT      company_id         FK "→ tenants (app filter)"
        TEXT      code                  "UNIQUE per company when set"
        TEXT      name
        TEXT      tin                   "tax ID"
        TEXT      territory_id       FK "→ commercial_territories.id"
        TEXT      sales_rep_id       FK "→ commercial_sales_reps.id"
        TEXT      segment               "other|…"
        NUMERIC   credit_limit
        INTEGER   credit_terms_days
        TEXT      portal_user_id     FK "→ users.id (customer portal)"
        BOOLEAN   is_active
        ETC       more_columns          "(+9 more columns)"
    }

    commercial_products {
        TEXT      id            PK "🔑 UUID"
        TEXT      company_id    FK "→ tenants (app filter)"
        TEXT      item_code        "UNIQUE per company; = inventory sku"
        TEXT      product_code     "→ mfg_products.code"
        TEXT      description
        TEXT      size_mm2
        TEXT      color
        TEXT      unit             "m|…"
        NUMERIC   list_price
        TEXT      currency         "ETB"
        NUMERIC   vat_rate         "0.15"
        TEXT      category
        BOOLEAN   is_active
        ETC       more_columns     "(+3 more columns)"
    }

    commercial_price_lists {
        TEXT      id          PK "🔑 UUID"
        TEXT      company_id  FK "→ tenants (app filter)"
        TEXT      name
        DATE      valid_from
        DATE      valid_to
        TEXT      currency       "ETB"
        BOOLEAN   is_active
        TIMESTAMP created_at
    }

    commercial_price_list_items {
        TEXT    id             PK "🔑 UUID"
        TEXT    company_id     FK "→ tenants (app filter)"
        TEXT    price_list_id  FK "→ commercial_price_lists.id"
        TEXT    item_code         "→ commercial_products.item_code"
        NUMERIC unit_price
        NUMERIC min_qty           "quantity break"
    }

    commercial_discounts {
        TEXT      id               PK "🔑 UUID"
        TEXT      company_id       FK "→ tenants (app filter)"
        TEXT      name
        TEXT      kind                "percent|amount"
        NUMERIC   value
        TEXT      applies_to          "customer|segment|product|order"
        TEXT      target              "customer id / segment / item_code"
        NUMERIC   min_order_value
        DATE      valid_from
        DATE      valid_to
        BOOLEAN   is_active
        TIMESTAMP created_at
    }

    commercial_territories ||--o{ commercial_sales_reps       : "territory_id"
    commercial_territories |o--o{ commercial_customers        : "territory_id"
    commercial_sales_reps  |o--o{ commercial_customers        : "sales_rep_id (account owner)"
    commercial_price_lists ||--o{ commercial_price_list_items : "one list — many item prices"
    commercial_price_lists |o--o| commercial_settings         : "default_price_list_id"
    commercial_products    ||--o{ commercial_price_list_items : "item_code"
    mfg_products           |o--o{ commercial_products         : "product_code (import_from_manufacturing)"
    inventory_items        |o--o| commercial_products         : "item_code = sku (stock check)"
    users                  |o--o| commercial_sales_reps       : "username"
    users                  |o--o| commercial_customers        : "portal_user_id"
```

**32b · Order-to-dispatch**

```mermaid
erDiagram
    commercial_proformas {
        TEXT      id              PK "🔑 UUID"
        TEXT      company_id      FK "→ tenants (app filter)"
        TEXT      proforma_no        "UNIQUE per company"
        TEXT      customer_id     FK "→ commercial_customers.id"
        TEXT      customer_name
        DATE      proforma_date
        DATE      valid_until
        TEXT      currency           "ETB"
        NUMERIC   subtotal
        NUMERIC   discount_total
        NUMERIC   vat_total
        NUMERIC   grand_total
        TEXT      status             "draft|sent|accepted|expired|converted"
        TEXT      sales_order_id  FK "→ commercial_sales_orders.id (converted)"
        ETC       more_columns       "(+13 more columns)"
    }

    commercial_proforma_lines {
        TEXT    id           PK "🔑 UUID"
        TEXT    company_id   FK "→ tenants (app filter)"
        TEXT    proforma_id  FK "→ commercial_proformas.id"
        INTEGER line_no
        TEXT    item_code       "→ commercial_products.item_code"
        TEXT    description
        TEXT    unit
        NUMERIC quantity
        NUMERIC unit_price
        NUMERIC discount
        NUMERIC line_total
        ETC     more_columns    "(+3 more columns)"
    }

    commercial_sales_orders {
        TEXT      id                   PK "🔑 UUID"
        TEXT      company_id           FK "→ tenants (app filter)"
        TEXT      so_no                   "UNIQUE per company; = mfg source_ref"
        TEXT      customer_id          FK "→ commercial_customers.id"
        TEXT      customer_name
        TEXT      proforma_id          FK "→ commercial_proformas.id"
        DATE      order_date
        DATE      required_date
        TEXT      status                  "draft|pending_approval|approved|rejected|in_production|ready|partially_delivered|delivered|invoiced|closed|cancelled"
        TEXT      currency                "ETB"
        NUMERIC   subtotal
        NUMERIC   discount_total
        NUMERIC   vat_total
        NUMERIC   grand_total
        BOOLEAN   credit_sale
        TEXT      payment_terms
        TEXT      sales_rep_id         FK "→ commercial_sales_reps.id"
        TEXT      territory_id         FK "→ commercial_territories.id"
        TEXT      approval_request_id  FK "→ approval_requests.id"
        TEXT      credit_override_by      "user who allowed over-credit sale"
        TIMESTAMP approved_at
        TIMESTAMP closed_at
        ETC       more_columns            "(+20 more columns)"
    }

    commercial_so_lines {
        TEXT    id             PK "🔑 UUID"
        TEXT    company_id     FK "→ tenants (app filter)"
        TEXT    so_id          FK "→ commercial_sales_orders.id"
        INTEGER line_no
        TEXT    item_code         "→ commercial_products.item_code"
        TEXT    product_code      "→ mfg_products.code"
        NUMERIC quantity
        NUMERIC unit_price
        NUMERIC discount
        NUMERIC line_total
        NUMERIC reserved_qty
        NUMERIC delivered_qty
        NUMERIC invoiced_qty
        TEXT    mo_no             "→ mfg_production_orders.order_no"
        TEXT    mo_request_id  FK "→ commercial_mo_requests.id"
        ETC     more_columns      "(+5 more columns)"
    }

    commercial_so_approvals {
        TEXT      id          PK "🔑 UUID"
        TEXT      company_id  FK "→ tenants (app filter)"
        TEXT      so_id       FK "→ commercial_sales_orders.id"
        INTEGER   seq            "UNIQUE with so_id — approval chain step"
        TEXT      role_label
        TEXT      approver       "designated username or role"
        TEXT      decided_by
        TEXT      decision       "''|approved|rejected"
        TIMESTAMP decided_at
        TEXT      comment
    }

    commercial_reservations {
        TEXT      id           PK "🔑 UUID"
        TEXT      company_id   FK "→ tenants (app filter)"
        TEXT      so_id        FK "→ commercial_sales_orders.id"
        TEXT      so_line_id   FK "→ commercial_so_lines.id"
        TEXT      item_code       "→ inventory_items.sku"
        NUMERIC   quantity
        TEXT      status          "active|released|consumed"
        TEXT      reserved_by
        TIMESTAMP created_at
        TIMESTAMP released_at
    }

    commercial_mo_requests {
        TEXT      id             PK "🔑 UUID"
        TEXT      company_id     FK "→ tenants (app filter)"
        TEXT      request_no        "UNIQUE per company"
        TEXT      so_id          FK "→ commercial_sales_orders.id"
        TEXT      so_line_id     FK "→ commercial_so_lines.id"
        TEXT      so_no
        TEXT      customer_name
        TEXT      product_code      "→ mfg_products.code"
        TEXT      item_code
        NUMERIC   quantity
        TEXT      unit
        TEXT      packing
        TEXT      cutting_length
        DATE      delivery_date
        TEXT      to_factory        "target plant"
        TEXT      status            "requested|sent|accepted|in_production|completed|cancelled"
        TEXT      mo_no             "→ mfg_production_orders.order_no"
        TEXT      mfg_order_id   FK "→ mfg_production_orders.id"
        ETC       more_columns      "(+12 more columns)"
    }

    commercial_delivery_instructions {
        TEXT      id             PK "🔑 UUID"
        TEXT      company_id     FK "→ tenants (app filter)"
        TEXT      di_no             "UNIQUE per company"
        TEXT      so_id          FK "→ commercial_sales_orders.id"
        TEXT      so_no
        TEXT      customer_id    FK "→ commercial_customers.id"
        TEXT      customer_name
        DATE      di_date
        TEXT      deliver_to
        TEXT      warehouse         "issuing store"
        TEXT      status            "open|dispatched|completed|cancelled"
        ETC       more_columns      "(+9 more columns)"
    }

    commercial_di_lines {
        TEXT    id            PK "🔑 UUID"
        TEXT    company_id    FK "→ tenants (app filter)"
        TEXT    di_id         FK "→ commercial_delivery_instructions.id"
        TEXT    so_line_id    FK "→ commercial_so_lines.id"
        INTEGER line_no
        TEXT    product_code
        TEXT    item_code
        NUMERIC quantity
        TEXT    unit
        ETC     more_columns     "(+4 more columns)"
    }

    commercial_dispatches {
        TEXT      id             PK "🔑 UUID"
        TEXT      company_id     FK "→ tenants (app filter)"
        TEXT      dispatch_no       "UNIQUE per company"
        TEXT      di_id          FK "→ commercial_delivery_instructions.id"
        TEXT      so_id          FK "→ commercial_sales_orders.id"
        TEXT      vehicle
        TEXT      driver
        TIMESTAMP dispatched_at
        TEXT      received_by
        TIMESTAMP delivered_at
        TIMESTAMP accepted_at
        TEXT      status            "planned|dispatched|delivered|accepted|rejected"
        ETC       more_columns      "(+5 more columns)"
    }

    commercial_customers             |o--o{ commercial_proformas             : "customer_id"
    commercial_customers             |o--o{ commercial_sales_orders          : "customer_id"
    commercial_customers             |o--o{ commercial_delivery_instructions : "customer_id"
    commercial_proformas             ||--o{ commercial_proforma_lines        : "one proforma — many lines"
    commercial_proformas             |o--o| commercial_sales_orders          : "proforma_id / sales_order_id (conversion)"
    commercial_sales_orders          ||--o{ commercial_so_lines              : "one SO — many lines"
    commercial_sales_orders          ||--o{ commercial_so_approvals          : "approval chain (seq)"
    commercial_sales_orders          ||--o{ commercial_reservations          : "stock reservations"
    commercial_so_lines              ||--o{ commercial_reservations          : "so_line_id"
    commercial_sales_orders          ||--o{ commercial_mo_requests           : "make-to-order lines"
    commercial_so_lines              |o--o| commercial_mo_requests           : "so_line_id / mo_request_id"
    commercial_sales_orders          ||--o{ commercial_delivery_instructions : "so_id"
    commercial_delivery_instructions ||--o{ commercial_di_lines              : "one DI — many lines"
    commercial_so_lines              |o--o{ commercial_di_lines              : "so_line_id"
    commercial_delivery_instructions ||--o{ commercial_dispatches            : "one DI — many dispatches"
    commercial_sales_reps            |o--o{ commercial_sales_orders          : "sales_rep_id"
    approval_requests                |o--o| commercial_sales_orders          : "approval_request_id"
    mfg_production_orders            |o--o| commercial_mo_requests           : "mfg_order_id (create_order_from_sales_order)"
    inventory_items                  |o--o{ commercial_reservations          : "item_code = sku"
```

**32c · Invoicing, receipts, returns & marketing**

```mermaid
erDiagram
    commercial_invoices {
        TEXT      id               PK "🔑 UUID"
        TEXT      company_id       FK "→ tenants (app filter)"
        TEXT      invoice_no          "UNIQUE per company"
        TEXT      so_id            FK "→ commercial_sales_orders.id"
        TEXT      so_no
        TEXT      customer_id      FK "→ commercial_customers.id"
        TEXT      customer_name
        TEXT      customer_tin
        DATE      invoice_date
        DATE      due_date
        TEXT      currency            "ETB"
        NUMERIC   subtotal
        NUMERIC   vat_total
        NUMERIC   grand_total
        NUMERIC   paid_total
        NUMERIC   credited_total
        BOOLEAN   credit_sale
        TEXT      status              "issued|partially_paid|paid|overdue|cancelled"
        TEXT      sales_rep_id     FK "→ commercial_sales_reps.id"
        TEXT      vat_income_id    FK "→ vat_income.id (VAT module)"
        TEXT      erca_invoice_id  FK "→ erca_invoices.id"
        TEXT      erca_number         "ERCA fiscal receipt no."
        ETC       more_columns        "(+13 more columns)"
    }

    commercial_invoice_lines {
        TEXT    id           PK "🔑 UUID"
        TEXT    company_id   FK "→ tenants (app filter)"
        TEXT    invoice_id   FK "→ commercial_invoices.id"
        TEXT    so_line_id   FK "→ commercial_so_lines.id"
        INTEGER line_no
        TEXT    item_code       "→ commercial_products.item_code"
        NUMERIC quantity
        NUMERIC unit_price
        NUMERIC discount
        NUMERIC line_total
        ETC     more_columns    "(+4 more columns)"
    }

    commercial_receipts {
        TEXT      id           PK "🔑 UUID"
        TEXT      company_id   FK "→ tenants (app filter)"
        TEXT      receipt_no      "UNIQUE per company"
        TEXT      invoice_id   FK "→ commercial_invoices.id"
        NUMERIC   amount
        TEXT      method          "cash|bank|telebirr|cbebirr|mpesa|cheque"
        TEXT      reference
        TIMESTAMP received_at
        TEXT      received_by
        TEXT      source          "manual|payments_module|api"
        TEXT      payment_id   FK "→ payments.id"
    }

    commercial_returns {
        TEXT      id              PK "🔑 UUID"
        TEXT      company_id      FK "→ tenants (app filter)"
        TEXT      rn_no              "UNIQUE per company (return note)"
        TEXT      invoice_id      FK "→ commercial_invoices.id"
        TEXT      so_id           FK "→ commercial_sales_orders.id"
        TEXT      customer_id     FK "→ commercial_customers.id"
        DATE      return_date
        TEXT      reason
        TEXT      status             "draft|approved|credited|rejected"
        TEXT      credit_note_no
        NUMERIC   subtotal
        NUMERIC   vat_total
        NUMERIC   amount
        ETC       more_columns       "(+5 more columns)"
    }

    commercial_return_lines {
        TEXT    id           PK "🔑 UUID"
        TEXT    company_id   FK "→ tenants (app filter)"
        TEXT    return_id    FK "→ commercial_returns.id"
        INTEGER line_no
        TEXT    item_code
        TEXT    description
        TEXT    unit
        NUMERIC quantity
        NUMERIC unit_price
        NUMERIC line_total
    }

    commercial_forecasts {
        TEXT      id              PK "🔑 UUID"
        TEXT      company_id      FK "→ tenants (app filter)"
        TEXT      period             "YYYY-MM"
        TEXT      item_code          "→ commercial_products.item_code"
        TEXT      territory_id    FK "→ commercial_territories.id"
        NUMERIC   forecast_qty
        NUMERIC   forecast_value
        TEXT      method             "moving_avg|linear|manual"
        JSONB     detail
        TIMESTAMP generated_at
        TEXT      generated_by
    }

    commercial_commissions {
        TEXT      id                 PK "🔑 UUID"
        TEXT      company_id         FK "→ tenants (app filter)"
        TEXT      sales_rep_id       FK "→ commercial_sales_reps.id (UNIQUE with invoice_id)"
        TEXT      invoice_id         FK "→ commercial_invoices.id"
        NUMERIC   base_amount
        NUMERIC   pct
        NUMERIC   commission_amount
        TEXT      period                "YYYY-MM"
        TEXT      status                "accrued|paid"
        TIMESTAMP paid_at
        TIMESTAMP created_at
    }

    commercial_campaigns {
        TEXT      id                  PK "🔑 UUID"
        TEXT      company_id          FK "→ tenants (app filter)"
        TEXT      name
        TEXT      channel
        TEXT      segment
        DATE      start_date
        DATE      end_date
        NUMERIC   budget
        NUMERIC   spent
        INTEGER   leads
        INTEGER   conversions
        NUMERIC   revenue_attributed
        TEXT      status                 "planned|active|paused|completed|cancelled"
        ETC       more_columns           "(+3 more columns)"
    }

    commercial_marketing_events {
        TEXT      id           PK "🔑 UUID"
        TEXT      company_id   FK "→ tenants (app filter)"
        TEXT      campaign_id  FK "→ commercial_campaigns.id"
        TEXT      name
        DATE      event_date
        TEXT      location
        INTEGER   attendees
        INTEGER   leads
        NUMERIC   cost
        TEXT      notes
        TIMESTAMP created_at
    }

    commercial_leads {
        TEXT      id                     PK "🔑 UUID"
        TEXT      company_id             FK "→ tenants (app filter)"
        TEXT      campaign_id            FK "→ commercial_campaigns.id"
        TEXT      name
        TEXT      company                   "prospect organisation"
        TEXT      segment
        TEXT      source
        TEXT      status                    "new|contacted|qualified|won|lost"
        NUMERIC   est_value
        TEXT      owner
        TEXT      converted_customer_id  FK "→ commercial_customers.id"
        ETC       more_columns              "(+5 more columns)"
    }

    commercial_competitors {
        TEXT      id              PK "🔑 UUID"
        TEXT      company_id      FK "→ tenants (app filter)"
        TEXT      name
        TEXT      product
        NUMERIC   price_observed
        DATE      observed_on
        TEXT      region
        TEXT      notes
        TEXT      created_by
        TIMESTAMP created_at
    }

    commercial_events {
        TEXT      id           PK "🔑 UUID"
        TEXT      company_id   FK "→ tenants (app filter)"
        TEXT      entity_type     "sales_order|invoice|proforma|…"
        TEXT      entity_id    FK "→ any commercial_* row (polymorphic)"
        TEXT      event           "note|mo_request|approved|…"
        TEXT      note
        TEXT      actor
        TIMESTAMP created_at
    }

    commercial_sales_orders ||--o{ commercial_invoices         : "so_id"
    commercial_customers    |o--o{ commercial_invoices         : "customer_id"
    commercial_invoices     ||--o{ commercial_invoice_lines    : "one invoice — many lines"
    commercial_so_lines     |o--o{ commercial_invoice_lines    : "so_line_id"
    commercial_invoices     ||--o{ commercial_receipts         : "one invoice — many receipts"
    commercial_invoices     |o--o{ commercial_returns          : "invoice_id"
    commercial_returns      ||--o{ commercial_return_lines     : "one return — many lines"
    commercial_invoices     ||--o{ commercial_commissions      : "invoice_id"
    commercial_sales_reps   ||--o{ commercial_commissions      : "sales_rep_id"
    commercial_territories  |o--o{ commercial_forecasts        : "territory_id"
    commercial_campaigns    |o--o{ commercial_marketing_events : "campaign_id"
    commercial_campaigns    |o--o{ commercial_leads            : "campaign_id"
    commercial_leads        |o--o| commercial_customers        : "converted_customer_id"
    commercial_sales_orders ||--o{ commercial_events           : "entity_type = sales_order (polymorphic)"
    vat_income              |o--o| commercial_invoices         : "vat_income_id (VAT module)"
    erca_invoices           |o--o| commercial_invoices         : "erca_invoice_id (fiscal receipt)"
    payments                |o--o| commercial_receipts         : "payment_id (payments module)"
```

---

## 33 · 🛡️ Security Operations

> ⚠️ No RLS policies. All 15 tables carry `company_id TEXT NOT NULL DEFAULT 'default'` (PK on `secops_settings`, part of the composite PK on `secops_sequences`) and are isolated by application-level `WHERE company_id = %s` filters in `secops_data_store.py`. No `FOREIGN KEY` constraints. Guards are HR employees: `secops_guards(company_id, employee_id)` is unique and every guard query `LEFT JOIN employees`. Unique keys: `secops_payroll_feed(company_id, period, guard_id)`. Schema source: `web/secops_data_store.py` (`_SCHEMA`).

**33a · Clients, sites & workforce**

```mermaid
erDiagram
    secops_settings {
        TEXT      company_id                PK "one row per company"
        TIME      night_start                  "22:00"
        TIME      night_end                    "06:00"
        NUMERIC   night_allowance_per_hour
        NUMERIC   overtime_weekday             "1.5"
        NUMERIC   overtime_weekend             "2.0"
        NUMERIC   overtime_holiday             "2.5"
        TEXT      weekend_days                 "ISO weekday list, e.g. 6"
        INTEGER   late_grace_minutes           "15"
        NUMERIC   default_hours_per_day        "8"
        TEXT      billing_currency             "ETB"
        TIMESTAMP updated_at
    }

    secops_holidays {
        TEXT id            PK "🔑 UUID"
        TEXT company_id    FK "→ tenants (app filter)"
        DATE holiday_date
        TEXT name
    }

    secops_sequences {
        TEXT    company_id  PK "composite PK (company_id, kind, year)"
        TEXT    kind        PK "incident|…"
        INTEGER year        PK
        INTEGER last_no
    }

    secops_clients {
        TEXT      id                           PK "🔑 UUID"
        TEXT      company_id                   FK "→ tenants (app filter)"
        TEXT      name
        TEXT      contact
        TEXT      contract_id                  FK "→ contracts.id"
        TEXT      customer_id                  FK "→ commercial_customers.id (billing)"
        NUMERIC   billing_rate_per_guard_hour
        BOOLEAN   is_active
        ETC       more_columns                    "(+6 more columns)"
    }

    secops_sites {
        TEXT      id                      PK "🔑 UUID"
        TEXT      company_id              FK "→ tenants (app filter)"
        TEXT      client_id               FK "→ secops_clients.id"
        TEXT      code
        TEXT      name
        TEXT      region
        NUMERIC   gps_lat
        NUMERIC   gps_lng
        TEXT      site_type                  "office|…"
        TEXT      supervisor_employee_id  FK "→ employees.employee_id"
        DATE      start_date
        DATE      end_date
        TEXT      status                     "active|suspended|closed"
        TEXT      required_guard_grade       "guard|…"
        ETC       more_columns               "(+4 more columns)"
    }

    secops_posts {
        TEXT      id               PK "🔑 UUID"
        TEXT      company_id       FK "→ tenants (app filter)"
        TEXT      site_id          FK "→ secops_sites.id"
        TEXT      name
        TEXT      coverage            "24h|day|night|custom"
        NUMERIC   hours_per_day       "24"
        INTEGER   guards_required
        BOOLEAN   armed
        TEXT      grade_required      "guard|…"
        BOOLEAN   is_active
        TIMESTAMP created_at
    }

    secops_shift_templates {
        TEXT    id             PK "🔑 UUID"
        TEXT    company_id     FK "→ tenants (app filter)"
        TEXT    name              "Day 06-18 | Night 18-06 | …"
        TIME    start_time
        TIME    end_time
        BOOLEAN is_night
        INTEGER break_minutes
        BOOLEAN is_active
        INTEGER sort_order
    }

    secops_guards {
        TEXT      id                      PK "🔑 UUID"
        TEXT      company_id              FK "→ tenants (app filter)"
        TEXT      employee_id             FK "→ employees.employee_id (UNIQUE per company)"
        TEXT      guard_no
        TEXT      grade                      "guard|…"
        TEXT      licence_no
        DATE      licence_expiry
        TEXT      firearm_permit_no
        DATE      firearm_permit_expiry
        DATE      medical_fitness_expiry
        TEXT      training_level             "basic|intermediate|advanced|armed|firearms_certified"
        TEXT      home_site_id            FK "→ secops_sites.id"
        TEXT      status                     "active|on_leave|suspended|exited"
        ETC       more_columns               "(+3 more columns)"
    }

    secops_clients  ||--o{ secops_sites   : "one client — many sites"
    secops_sites    ||--o{ secops_posts   : "one site — many posts"
    secops_sites    |o--o{ secops_guards  : "home_site_id"
    employees       ||--o| secops_guards  : "employee_id (HR master)"
    employees       |o--o{ secops_sites   : "supervisor_employee_id"
    contracts       |o--o{ secops_clients : "contract_id"
    commercial_customers |o--o{ secops_clients : "customer_id (billing)"
```

**33b · Rostering, attendance, kit, incidents & payroll feed**

```mermaid
erDiagram
    secops_rosters {
        TEXT      id            PK "🔑 UUID"
        TEXT      company_id    FK "→ tenants (app filter)"
        TEXT      site_id       FK "→ secops_sites.id"
        DATE      period_start
        DATE      period_end
        TEXT      status           "draft|published|closed"
        TEXT      created_by
        TIMESTAMP published_at
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }

    secops_assignments {
        TEXT      id                 PK "🔑 UUID"
        TEXT      company_id         FK "→ tenants (app filter)"
        TEXT      roster_id          FK "→ secops_rosters.id"
        TEXT      post_id            FK "→ secops_posts.id"
        TEXT      guard_id           FK "→ secops_guards.id"
        TEXT      shift_template_id  FK "→ secops_shift_templates.id"
        DATE      duty_date
        TIMESTAMP start_at
        TIMESTAMP end_at
        BOOLEAN   is_relief
        TEXT      status                "scheduled|swapped|cancelled"
        TEXT      notes
        TIMESTAMP created_at
    }

    secops_attendance {
        TEXT      id              PK "🔑 UUID"
        TEXT      company_id      FK "→ tenants (app filter)"
        TEXT      assignment_id   FK "→ secops_assignments.id"
        TEXT      guard_id        FK "→ secops_guards.id"
        TEXT      site_id         FK "→ secops_sites.id"
        TEXT      post_id         FK "→ secops_posts.id"
        DATE      duty_date
        TIMESTAMP check_in_at
        TIMESTAMP check_out_at
        TEXT      status             "present|late|absent|relief|leave|off"
        NUMERIC   hours_worked
        NUMERIC   night_hours
        NUMERIC   overtime_hours
        INTEGER   late_minutes
        TEXT      source             "manual|self|supervisor|telegram|system"
        ETC       more_columns       "(+6 more columns)"
    }

    secops_kit_items {
        TEXT      id                 PK "🔑 UUID"
        TEXT      company_id         FK "→ tenants (app filter)"
        TEXT      name
        TEXT      kind                  "uniform|radio|torch|baton|firearm|vehicle|other"
        TEXT      inventory_item_id  FK "→ inventory_items.id"
        BOOLEAN   tracks_serial
        TEXT      sizes
        BOOLEAN   is_active
        TIMESTAMP created_at
    }

    secops_kit_issues {
        TEXT      id               PK "🔑 UUID"
        TEXT      company_id       FK "→ tenants (app filter)"
        TEXT      kit_item_id      FK "→ secops_kit_items.id"
        TEXT      guard_id         FK "→ secops_guards.id"
        TEXT      site_id          FK "→ secops_sites.id"
        TEXT      serial_no
        NUMERIC   qty
        TIMESTAMP issued_at
        DATE      expected_return
        TIMESTAMP returned_at
        TEXT      condition_out       "good|…"
        TEXT      condition_in
        TEXT      status              "issued|returned|lost|damaged"
        BOOLEAN   client_owned
        ETC       more_columns        "(+3 more columns)"
    }

    secops_incidents {
        TEXT      id                  PK "🔑 UUID"
        TEXT      company_id          FK "→ tenants (app filter)"
        TEXT      incident_no            "from secops_sequences"
        TEXT      site_id             FK "→ secops_sites.id"
        TEXT      post_id             FK "→ secops_posts.id"
        TEXT      guard_id            FK "→ secops_guards.id"
        TIMESTAMP occurred_at
        TEXT      category               "theft|intrusion|fire|medical|assault|property_damage|policy_breach|other"
        TEXT      severity               "low|medium|high|critical"
        BOOLEAN   reported_to_police
        TEXT      police_ref
        TIMESTAMP client_notified_at
        TEXT      status                 "open|investigating|closed"
        TIMESTAMP closed_at
        ETC       more_columns           "(+6 more columns)"
    }

    secops_payroll_feed {
        TEXT      id               PK "🔑 UUID"
        TEXT      company_id       FK "→ tenants (app filter)"
        TEXT      period              "YYYY-MM (UNIQUE with guard_id)"
        TEXT      guard_id         FK "→ secops_guards.id"
        TEXT      employee_id      FK "→ employees.employee_id (payroll_data)"
        INTEGER   days_present
        INTEGER   days_absent
        NUMERIC   hours_worked
        NUMERIC   night_hours
        NUMERIC   overtime_hours
        NUMERIC   night_allowance
        NUMERIC   overtime_pay
        NUMERIC   hourly_rate
        TIMESTAMP generated_at
        TEXT      status              "draft|exported"
    }

    secops_sites            ||--o{ secops_rosters       : "one site — many roster periods"
    secops_rosters          ||--o{ secops_assignments   : "one roster — many duty slots"
    secops_posts            ||--o{ secops_assignments   : "post_id"
    secops_guards           ||--o{ secops_assignments   : "guard_id"
    secops_shift_templates  |o--o{ secops_assignments   : "shift_template_id"
    secops_assignments      |o--o| secops_attendance    : "assignment_id"
    secops_guards           ||--o{ secops_attendance    : "guard_id"
    secops_sites            |o--o{ secops_attendance    : "site_id"
    secops_kit_items        ||--o{ secops_kit_issues    : "one item — many issues"
    secops_guards           |o--o{ secops_kit_issues    : "guard_id"
    secops_sites            |o--o{ secops_kit_issues    : "site_id (client-owned kit)"
    secops_sites            ||--o{ secops_incidents     : "site_id"
    secops_guards           |o--o{ secops_incidents     : "guard_id"
    secops_guards           ||--o{ secops_payroll_feed  : "monthly hours rollup"
    secops_attendance       }o--|| secops_payroll_feed  : "aggregated per period"
    employees               ||--o{ secops_payroll_feed  : "employee_id → payroll_data"
    inventory_items         |o--o{ secops_kit_items     : "inventory_item_id (movements posted)"
```

---

## 34 · 🏦 Bank Reconciliation

> ⚠️ No RLS policies. All 6 tables carry `company_id TEXT NOT NULL DEFAULT 'default'` and are isolated by application-level `WHERE company_id = %s` filters in `bank_recon_data_store.py`. No `FOREIGN KEY` constraints. Unique keys: `bank_statement_lines(bank_account_id, external_id)` where `external_id IS NOT NULL` (import de-dup; `row_hash` is the fallback), `bank_reconciliations(statement_id)` (one reconciliation per statement), `bank_reconciled_ledger_lines(line_id)` (a GL line can be reconciled once). Ledger side reads `journal_entries` / `journal_entry_lines` and `payments`; GL codes point at `chart_of_accounts`. Schema source: `web/bank_recon_data_store.py` (`_SCHEMA`).

```mermaid
erDiagram
    bank_accounts {
        TEXT      id               PK "🔑 UUID"
        TEXT      company_id       FK "→ tenants (app filter)"
        TEXT      name
        TEXT      bank_name
        TEXT      account_number
        TEXT      currency            "ETB"
        TEXT      gl_account_code  FK "→ chart_of_accounts.account_code"
        NUMERIC   opening_balance
        DATE      opening_date
        BOOLEAN   is_active
        TEXT      notes
        TEXT      created_by
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }

    bank_statements {
        TEXT      id               PK "🔑 UUID"
        TEXT      company_id       FK "→ tenants (app filter)"
        TEXT      bank_account_id  FK "→ bank_accounts.id"
        DATE      period_start
        DATE      period_end
        NUMERIC   opening_balance
        NUMERIC   closing_balance
        TEXT      filename            "imported CSV / Excel"
        TEXT      imported_by
        TIMESTAMP imported_at
        TEXT      status              "imported|in_progress|reconciled"
        INTEGER   line_count
        TEXT      notes
    }

    bank_statement_lines {
        TEXT      id               PK "🔑 UUID"
        TEXT      statement_id     FK "→ bank_statements.id"
        TEXT      bank_account_id  FK "→ bank_accounts.id"
        TEXT      company_id       FK "→ tenants (app filter)"
        DATE      txn_date
        DATE      value_date
        TEXT      description
        TEXT      reference
        NUMERIC   debit
        NUMERIC   credit
        NUMERIC   balance
        TEXT      external_id         "bank txn id — UNIQUE per account"
        TEXT      row_hash            "de-dup hash"
        TEXT      status              "unmatched|matched|excluded"
        TEXT      matched_kind        "journal|payment|adjustment"
        TEXT      matched_id       FK "→ journal_entry_lines.line_id | payments.id | bank_adjustments.id"
        TIMESTAMP matched_at
        TEXT      matched_by
        INTEGER   line_number
    }

    bank_reconciliations {
        TEXT      id                      PK "🔑 UUID"
        TEXT      company_id              FK "→ tenants (app filter)"
        TEXT      bank_account_id         FK "→ bank_accounts.id"
        TEXT      statement_id            FK "→ bank_statements.id (UNIQUE)"
        DATE      as_of
        NUMERIC   statement_balance
        NUMERIC   ledger_balance
        NUMERIC   outstanding_deposits
        NUMERIC   outstanding_payments
        NUMERIC   unexplained_difference
        TEXT      status                     "open|balanced|closed"
        TEXT      closed_by
        TIMESTAMP closed_at
        TEXT      notes
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }

    bank_adjustments {
        TEXT      id                 PK "🔑 UUID"
        TEXT      company_id         FK "→ tenants (app filter)"
        TEXT      reconciliation_id  FK "→ bank_reconciliations.id"
        TEXT      bank_account_id    FK "→ bank_accounts.id"
        TEXT      statement_line_id  FK "→ bank_statement_lines.id"
        TEXT      kind                  "bank_charge|interest|fx|correction|other"
        NUMERIC   amount                "signed: + raises bank balance"
        TEXT      gl_account_code    FK "→ chart_of_accounts.account_code (contra)"
        TEXT      description
        DATE      adj_date
        TEXT      journal_entry_id   FK "→ journal_entries.entry_id (auto-posted)"
        TEXT      created_by
        TIMESTAMP created_at
    }

    bank_reconciled_ledger_lines {
        TEXT      id                 PK "🔑 UUID"
        TEXT      company_id         FK "→ tenants (app filter)"
        TEXT      bank_account_id    FK "→ bank_accounts.id"
        TEXT      entry_id           FK "→ journal_entries.entry_id"
        TEXT      line_id            FK "→ journal_entry_lines.line_id (UNIQUE)"
        TEXT      statement_line_id  FK "→ bank_statement_lines.id"
        TIMESTAMP reconciled_at
        TEXT      reconciled_by
    }

    bank_accounts         ||--o{ bank_statements              : "one account — many statements"
    bank_accounts         ||--o{ bank_statement_lines         : "bank_account_id (denormalised)"
    bank_statements       ||--o{ bank_statement_lines         : "one statement — many lines"
    bank_statements       ||--o| bank_reconciliations         : "statement_id (one reconciliation per statement)"
    bank_accounts         ||--o{ bank_reconciliations         : "bank_account_id"
    bank_reconciliations  ||--o{ bank_adjustments             : "one reconciliation — many adjustments"
    bank_statement_lines  |o--o| bank_adjustments             : "statement_line_id"
    bank_statement_lines  |o--o| bank_reconciled_ledger_lines : "statement_line_id (match)"
    bank_accounts         ||--o{ bank_reconciled_ledger_lines : "bank_account_id"
    chart_of_accounts     ||--o{ bank_accounts                : "gl_account_code (bank GL account)"
    chart_of_accounts     |o--o{ bank_adjustments             : "gl_account_code (charge / interest account)"
    journal_entries       |o--o{ bank_reconciled_ledger_lines : "entry_id"
    journal_entry_lines   |o--o| bank_reconciled_ledger_lines : "line_id (UNIQUE)"
    journal_entries       |o--o| bank_adjustments             : "journal_entry_id (posted adjustment)"
    payments              |o--o| bank_statement_lines         : "matched_kind = payment, matched_id"
```

---

## 🔐 RLS Policy Summary


> Sections 18–34 (modules added in releases 2.0–2.4) have **no RLS policies**. Their parent tables carry `company_id TEXT NOT NULL DEFAULT 'default'` and every data-store query filters on it; line/log tables inherit tenancy through their parent. See `ARCHITECTURE.md` → Multi-Tenancy Isolation.
PostgreSQL Row-Level Security enforces `company_id` isolation at the engine level. The application sets `SET LOCAL app.current_company_id = '<id>'` via `get_tenant_cursor()` before any query.

```
┌──────────────────────────────────────────────────────────────┐
│ Policy template (all 15 tables use the same pattern):         │
│                                                               │
│  CREATE POLICY rls_<table>_tenant ON <table>                  │
│    FOR ALL USING (                                            │
│      company_id = NULLIF(                                     │
│        current_setting('app.current_company_id', TRUE), ''   │
│      )                                                        │
│      OR NULLIF(                                               │
│        current_setting('app.current_company_id', TRUE), ''   │
│      ) IS NULL   -- superuser / migration bypass              │
│    );                                                         │
└──────────────────────────────────────────────────────────────┘
```

| Table | RLS Policy name |
|---|---|
| `vat_income` | `rls_vat_income_tenant` |
| `vat_expenses` | `rls_vat_expenses_tenant` |
| `vat_capital` | `rls_vat_capital_tenant` |
| `income_records` | `rls_income_records_tenant` |
| `expense_records` | `rls_expense_records_tenant` |
| `chart_of_accounts` | `rls_chart_of_accounts_tenant` |
| `journal_entries` | `rls_journal_entries_tenant` |
| `transactions` | `rls_transactions_tenant` |
| `flagged_accounts` | `rls_flagged_accounts_tenant` |
| `bid_records` | `rls_bid_records_tenant` |
| `cpo_records` | `rls_cpo_records_tenant` |
| `inventory_items` | `rls_inventory_items_tenant` |
| `inventory_categories` | `rls_inventory_categories_tenant` |
| `inventory_movements` | `rls_inventory_movements_tenant` |
| `inventory_requisitions` | `rls_inventory_requisitions_tenant` |

---

## 🔗 Declared FK Constraints (DDL-level)

Only 5 FK constraints are declared in the DDL — the 3 below plus `approval_steps.workflow_id → approval_workflows(id)` and `approval_actions.request_id → approval_requests(id)` (both ON DELETE CASCADE). All others are enforced at the application layer.

```
users
  └── user_id ──────────────────────────────────── ON DELETE CASCADE
                    ├── api_tokens.user_id
                    └── refresh_tokens.user_id

users
  └── user_id ──────────────────────────────────── app-enforced only
                    ├── login_history.user_id
                    └── password_reset_tokens.user_id
```

> All `company_id`, `employee_id` (HRM), `item_id` (inventory), and parent/child (`bid_id`, `entry_id`, `asset_id`) references are enforced by application code — **no FK in the DB**. Deliberate design for flexible multi-tenant bulk imports without cascade failures.

---

## 📐 Index Summary

| Table | Indexed columns | Purpose |
|---|---|---|
| `login_history` | `user_id`, `timestamp` | Fast user history lookups |
| `licenses` | `company_id` | Module check per tenant |
| `vat_income` | `company_id`, `contract_date` | Date-range VAT queries |
| `vat_expenses` | `company_id` | |
| `vat_capital` | `company_id` | |
| `journal_entries` | `company_id`, `entry_date` | Date-filtered journal |
| `journal_entry_lines` | `entry_id` | Line lookup by entry |
| `chart_of_accounts` | `company_id` | |
| `transactions` | `company_id`, `date`, `is_flagged` | Flagged transaction filter |
| `income_records` | `company_id` | |
| `expense_records` | `company_id` | |
| `employees` | `company_id` | |
| `inventory_items` | `company_id` | |
| `inventory_movements` | `item_id` | Movement history |
| `bid_records` | `company_id` | |
| `bid_documents_meta` | `bid_id` | Document lookup |
| `cpo_records` | `company_id` | |
| `siem_events` | `timestamp`, `ip_address`, `module` | Security analysis |
| `siem_alerts` | `acknowledged` | Open alert dashboard |
| `api_tokens` | `user_id` | Token list per user |
| `refresh_tokens` | `user_id`, `expires_at` | Token cleanup |
| `machinery_assets` | `company_id`, `status`, `category`, `current_site_id` | |
| `machinery_transfers` | `status` | |
| `machinery_maintenance` | `status`, `asset_id` | |
| `lms_courses` | `company_id`, `status`, `category` | |
| `lms_enrollments` | `user_id`, `course_id`, `status` | |
| `fin_gl_entries` | `company_id`, `entry_date` | Forecast queries |
| `fin_ar_ap` | `company_id`, `txn_type`, `status` | |
| `fin_assets` | `company_id`, `status` | |
| `fin_budgets` | `company_id`, `fiscal_year` | |
| `hrm_payroll_runs` | `company_id`, `payroll_month` | |
| `hrm_leave_requests` | `company_id`, `employee_id` | |
| `hrm_training_records` | `company_id`, `employee_id` | |
| `hrm_performance_reviews` | `company_id`, `employee_id` | |
| `hrm_grievances` | `company_id`, `employee_id` | |
| `sales_contacts` | `email`, `submitted_at DESC` | Lead dedup and recency |
