# 🇪🇹 EBMS — Ethiopian Business Management System
## Accounting, Tax, People, Operations and Industry Suites in One Platform

**SALES DECK v2.1 — aligned with product release 2.4.0**
**Developed by DevOpsRain Technologies**

> **Note**: v2 is the active sales version. For the original baseline see v1/.
> **Last Modified**: November 2, 2026
> **Pricing**: all tier prices are *to be determined* and must be confirmed by management before quoting.

---

## 📋 Executive Summary

EBMS is a web-based business management system built for Ethiopian companies. It started as an
accounting and VAT system and has grown into a full ERP: 38 integrated modules covering accounting and
ERCA tax reporting, payroll and HR, procurement and inventory, projects, manufacturing with quality
management, commercial sales, security-services operations and bank reconciliation. It runs in Amharic or
English, shows Ethiopian-calendar dates next to Gregorian ones, and records mobile-money payments from
Telebirr, CBE Birr and M-Pesa.

### 🎯 Key Value Proposition
- **Built for Ethiopia** — 15 % VAT, withholding, ERCA monthly returns, gapless invoice numbering, Ethiopian payroll tax and pension, Ethiopian calendar, Amharic interface
- **One system instead of many** — finance, people, operations and industry workflows share one database, one login and one approval engine
- **Open platform** — REST API, API keys, signed webhooks, Telegram bot, customer and supplier portal, Nextcloud document storage
- **Runs where you want it** — on your own server (on-premise) or in the cloud; secure remote access through a private VPN
- **Industry depth** — manufacturing (cable and process plants), quality management, commercial sales, and manned-guarding operations out of the box

---

## 🏢 Target Market

### Primary Markets
- **SMEs (2–50 employees)** — structured accounting, VAT and payroll without an accounting department
- **Medium enterprises (50–200 employees)** — compliance, approvals, multi-branch and multi-company control
- **Large organisations (200+ employees)** — manufacturing, quality, commercial and operations suites with full audit trail

### Industry Verticals
- Manufacturing and process industries (cable, wire, plastics, food)
- Security-services and facility-management companies
- Trading, import/export and distribution
- Construction, real estate and project-based businesses
- Service providers, consultancies and training organisations

---

## 🚀 Modules

### A. Accounting & Tax
1. **Chart of Accounts** — Ethiopian account structures, multi-level categories
2. **Journal Entries** — double-entry bookkeeping, automated postings from payroll, manufacturing, sales, bank adjustments and depreciation
3. **VAT Portal** — 15 % VAT on income, expenses and capital, supplier TIN management
4. **ERCA Tax Outputs** *(2.2)* — monthly VAT return, withholding register and return, gapless tamper-evident invoice and receipt numbering, PDF/Excel exports, audit export
5. **Income & Expense Tracking** — categories, period filters, salary integration
6. **Transactions** — Excel import, flagging rules, import history
7. **Finance Management** — general ledger, receivables and payables, budgets, cost centres, shareholders and dividends
8. **Fixed Assets** *(2.2)* — Ethiopian tax classes, straight-line / declining / sum-of-years / units-of-production schedules, automatic monthly depreciation, disposals
9. **Bank Reconciliation** *(2.4)* — statement import from CBE, Awash and other bank exports, automatic matching, bank charges and interest posting, reconciliation statement and cash position
10. **Mobile Money Payments** *(2.2)* — Telebirr, CBE Birr, M-Pesa, bank and cash accounts; statement import; provider notifications; reconciliation against VAT records
11. **Forecasting** — cash-flow and revenue projections from live data

### B. People
12. **Payroll** — Ethiopian tax brackets, pension 7 % / 11 %, allowances and deductions, payslips, bank file, Excel import
13. **HRM** — leave, performance reviews, KPIs, training, promotions, grievances, disciplinary records
14. **Learning Management** — courses, learning paths, quizzes, certificates, skill matrix
15. **Communication** — internal channels, threads, files, presence
16. **Letters & E-Signatures** — templates and signed official letters

### C. Operations & Assets
17. **Inventory** — items, categories, movements, allocations, maintenance, requisitions, Excel import
18. **Procurement** — vendors, purchase requisitions, purchase orders, goods receipt, invoices, tenders
19. **Bid Tracker** — tender pipeline, deadlines, bid results with bidder and price, admin-only confidential supplier documents
20. **Contracts** — contract register, events and reminders, upload and preview of the signed contract
21. **CPO Management** — cash payment orders and returns
22. **Machinery & Equipment** — fleet, sites, transfers, maintenance, fuel, shift logs, certifications
23. **Project Management** — work breakdown structure, tasks, contractors, payments, daily site reports
24. **Event Management** — venues, bookings, services, visitors
25. **Stakeholder Management** — share register, transactions, dividends

### D. Industry Suites
26. **Manufacturing** *(2.3)* — plants, work centres, machines, product master, technical data sheets, bills of material, routings with process parameters, production plans and capacity, raw-material plans, production orders with the full plan → release → confirm → close cycle, hourly shop-floor logging, scrap and downtime, costing, 10 production reports and a live process map
27. **Quality Management** *(2.3)* — inspection plans and specifications (IEC / Ethiopian Standard / ISO), raw-material, in-process and final inspections, certificates of analysis, calibration, complaints, CAPA, non-conformance reports, audits, SPC charts
28. **Commercial — Sales & Marketing** *(2.3)* — customers and credit limits, price lists, proforma → sales order (three approvers) → manufacturing request → delivery → dispatch → invoice → receipts, returns and credit notes, forecasts, territories, commissions, campaigns and leads
29. **Security Operations** *(2.4)* — clients, sites and posts, guard profiles with licence and firearm-permit expiry, weekly rosters, attendance with GPS check-in, kit register, incidents, coverage reports and a monthly attendance-to-payroll feed

### E. Platform
30. **Approval Engine** *(2.2)* — amount-banded workflows, sequential or require-all steps, delegation, inbox, escalation reminders
31. **Report Builder** *(2.2)* — pick a data source, filter, group, chart; output to HTML, Excel, CSV or PDF; schedule by e-mail
32. **Customer & Supplier Portal** *(2.2)* — invite-based access; customers see invoices, CPOs, projects and tickets; suppliers see POs, payments, RFQs and upload documents
33. **Webhooks & API Keys** *(2.2)* — signed outbound events with retries, scoped API keys per company, inbound receiver
34. **Telegram Bot** *(2.2)* — today's figures, monthly summary, bids, approvals, stock, payments, guard check-in; daily digest
35. **Documents on Nextcloud** *(2.2)* — browse, search, share links, versioning; local storage fallback
36. **Multi-Company** — consolidated view, per-company data isolation, central user management
37. **Security & Audit (SIEM)** — login history, security events, alerts, audit trail
38. **Backup, Versioning & Monitoring** — scheduled backups to S3-compatible storage, release registry, uptime monitoring

---

## 🇪🇹 Ethiopian-Native by Design *(2.2)*
- **Amharic interface** — every screen, menu and report label; switch per user
- **Ethiopian calendar** — E.C. date next to every Gregorian date, E.C. date picker, fiscal year Hamle 1 – Sene 30
- **Ethiopian Birr** and TIN handling throughout
- **ERCA-ready outputs** — VAT return, withholding return and receipts in the required layouts
- **Mobile money** — the payment channels your customers actually use

---

## 💡 Competitive Advantages

### ✅ Breadth without integration projects
Finance, HR, operations and industry suites are one application. A sales order approved in Commercial
creates the production order in Manufacturing, posts the invoice to VAT and ERCA, and feeds the ledger. A
guard's attendance in Security Operations becomes overtime and night allowance in Payroll.

### ✅ Modern, open technology
- Web-based (FastAPI, PostgreSQL); works on any device, mobile-responsive
- REST API, API keys and webhooks for integration with banks, e-commerce and government systems
- Containerised deployment: cloud or your own server

### ✅ Control and compliance
- Approval workflows with amount bands and delegation
- Role-based access, account lockout, audit trail, security event monitoring
- Per-company data isolation enforced in the database

### ✅ Ease of use
- Excel import and export everywhere
- One-click reports, report builder for the rest
- Telegram bot and portal for people who should not need a login to the back office

---

## 💰 Pricing Tiers

Tier names match the product licence model. **All prices are to be determined.**

### 🌟 STARTER
**Small businesses · up to 3 users · up to 25 employees**
**Price: To be determined**
- Chart of Accounts, Journal Entries, VAT Portal
- Amharic interface and Ethiopian calendar
- Excel import/export, e-mail support

### 🚀 PROFESSIONAL
**Growing companies · up to 15 users · up to 200 employees**
**Price: To be determined**
- Everything in Starter plus Income & Expense, Transactions, CPO, Payroll, Letters
- Mobile Money, ERCA tax outputs, Report Builder
- Priority e-mail and phone support

### 🏆 ENTERPRISE
**Large organisations · unlimited users and employees**
**Price: To be determined**
- Everything in Professional plus Inventory, Procurement, Bid Tracker, Contracts, Projects, Machinery, HRM, LMS, Communication
- Fixed Assets, Approval Engine, Portal, Webhooks & API Keys, Telegram, Documents
- Manufacturing, Quality, Commercial, Security Operations, Bank Reconciliation
- Multi-company, SIEM, Backup, on-premise deployment option, dedicated account manager, SLA

---

## 🎁 Commercial Offers *(to be confirmed with final pricing)*
- Early-adopter discount for the first customers on each industry suite
- Free data migration from Excel or a previous system
- Annual payment discount
- Complimentary training sessions for the core team

---

## 🛠️ Implementation & Support

### 📋 Implementation Process
1. **Discovery** — processes, chart of accounts, tax set-up, modules and tiers (week 1)
2. **Set-up & configuration** — companies, users, roles, approval workflows, numbering (week 2)
3. **Data migration** — Excel import of accounts, employees, items, vendors, opening balances (week 3)
4. **Training & go-live** — role-based training, parallel run, go-live (week 4)
Industry suites (manufacturing, quality, security operations) add 2–4 weeks for master data (BOMs, routings, sites, rosters).

### 🎓 Training & Support
- Role-based training in English or Amharic
- Documentation per module with Ethiopian examples
- E-mail, phone and remote support; on-site support available
- Monitoring of the installation with uptime alerts (on-premise and cloud)

---

## 📊 Business Benefits
- **Compliance** — ERCA returns, gapless numbering and audit trail reduce the risk of penalties
- **Speed** — payroll, VAT returns and bank reconciliation in minutes rather than days
- **Visibility** — one dashboard across companies, branches, plants and sites
- **Control** — approvals, credit limits, stock reservations and coverage checks enforce policy automatically
- **Lower total cost** — one system, one support contract, no integration projects

---

## 🏆 Customer References
*[To be added — reference customers and quotes to be confirmed with the customers before use.]*

---

## 🔒 Security & Compliance

### 🛡️ Data Security
- TLS encryption with automatically renewed certificates
- Role-based access control and privilege levels
- Account lockout, password policy and history
- Audit trail, security event monitoring and alerts
- Per-company data isolation at database level
- Signed API and webhook traffic
- Encrypted off-site backups

### 📋 Compliance
- Ethiopian VAT and withholding regulations
- ERCA invoice and receipt numbering rules
- Ethiopian labour-proclamation overtime multipliers in payroll
- IEC / Ethiopian Standard / ISO specifications in quality management

---

## 📞 Next Steps

#### Option 1: Schedule a Demo
Free demonstration of the modules relevant to your business.

#### Option 2: Pilot
Run one module (for example VAT and ERCA outputs, or Security Operations) with your own data.

#### Option 3: Custom Consultation
Process analysis, module selection, implementation plan and tier recommendation.

---

## 📧 Contact DevOpsRain Technologies

**Email**: info@devopsrain.com · **Sales**: sales@devopsrain.com · **Support**: support@devopsrain.com
**Website**: www.devopsrain.com
**Address / Phone**: [to be completed]

---

**© 2026 DevOpsRain Technologies. All rights reserved.**
