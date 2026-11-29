# Phase 1 — GitHub Repository Research and Selection

## 1. Selection Criteria and Eligibility Rules

In accordance with **SE3002 Software Quality Engineering Final Project (Fall 2026)**, the selected open-source Management Information System (MIS) must satisfy all mandatory criteria:

- Genuine open-source license (MIT, Apache-2.0, GPL/LGPL, BSD).
- Usable browser-based interface AND existing HTTP API endpoints for both selected workflows.
- Persistent database storage and accessible server-side business logic.
- At least two related workflows within one module sharing at least one persistent record.
- At least eight identifiable functional requirements, four meaningful business rules (including a numeric boundary, a decision with ≥ 2 Boolean conditions, a state-transition rule, and a validation/permission rule), and at least two user roles with distinct permissions.
- Reproducible local installation without mandatory paid external services.
- Suitable for white-box unit testing (100% statement/branch, MCC, MC/DC), mutation testing (≥ 15 surviving mutants + ≥ 2 custom operators), SonarQube, Playwright, Lighthouse, axe-core, OWASP ZAP passive scanning, k6 performance testing, and GitHub Actions CI.
- **ERPNext is explicitly prohibited** and was excluded from consideration.

---

## 2. Candidate Repository Comparison Matrix

All candidate metrics below were verified directly against the live GitHub API and actual repository source files on **2026-11-29**.

| Criterion | 1. Simpler Stock Management (`ConsciousUniverse/simple-stock-management`) | 2. Horilla HRMS (`horilla/horilla-hr`) | 3. Django Helpdesk (`django-helpdesk/django-helpdesk`) | 4. InvenTree (`inventree/InvenTree`) | 5. Sales & Inventory MS (`munuhee/sales-and-inventory-management`) | 6. TimeOff Management (`timeoff-management/timeoff-management-application`) |
|---|---|---|---|---|---|---|
| **GitHub URL** | https://github.com/ConsciousUniverse/simple-stock-management | https://github.com/horilla/horilla-hr | https://github.com/django-helpdesk/django-helpdesk | https://github.com/inventree/InvenTree | https://github.com/munuhee/sales-and-inventory-management | https://github.com/timeoff-management/timeoff-management-application |
| **License** | GPL-3.0 | LGPL-2.1 | BSD-3-Clause | MIT | MIT | MIT |
| **Stars / Repo Size** | 184 / 10.1 MB | 1,531 / 146.3 MB | 1,694 / 27.1 MB | 7,925 / 410.7 MB | 82 / 18.8 MB | 1,046 / 2.9 MB |
| **Technology Stack** | Python 3.12+, Django, Django REST Framework, Bootstrap 5 + jQuery | Python 3.12+, Django 5.2, DRF, SimpleJWT, Bootstrap/HTMX | Python 3.11+, Django, DRF, Bootstrap 5 + Yarn | Python, Django, DRF, React/Mantine | Python, Django 5.2, Crispy Forms | Node.js, Express, Sequelize, Handlebars |
| **Database** | SQLite3 (built-in) | SQLite3 / PostgreSQL | SQLite3 / PostgreSQL | SQLite3 / PostgreSQL | SQLite3 / PostgreSQL | SQLite3 / MySQL |
| **Installation Complexity** | **Low** (~11 Python deps, SQLite, zero external brokers) | **High** (61 deps incl. `spacy`, `psycopg2`, `django-redis`, `pdfkit`/wkhtmltopdf) | **Medium** (Django app + `demodesk` harness + Yarn assets) | **High** (410 MB repo, Node/React frontend build, heavy deps) | **Low** (18 deps, SQLite) | **Medium** (legacy Node `>=13`, older Express/Sequelize stack) |
| **Browser Interface** | Yes (`/` dashboard, Warehouse, Shop, Transfers Pending, Admin) | Yes (full HR web portal) | Yes (public + staff ticket portal) | Yes (React SPA) | Yes (Django templates) | Yes (Handlebars web UI) |
| **HTTP API Availability** | **Yes** — DRF `/api/items/`, `/api/shop_items/`, `/api/transfer_items/`, `/api/transfer/`, `/api/submit-transfer-request/`, `/api/complete-transfer/`, `/api/set_edit_lock_status/` | **Yes** — `horilla_api` DRF endpoints | **Yes** — DRF viewsets (`src/helpdesk/views/api.py`) | **Yes** — extensive DRF API | **No** — HTML view-only (`InventoryMS/urls.py` has no REST API) | **Partial** — limited `integration_api.js` |
| **Auth & Roles** | Built-in Django Auth + `django-axes` brute-force protection; **2 roles**: `managers` and `shop_users` | Django Auth + JWT; Admin, Manager, Employee | Django Auth; Staff/Technician vs Regular User | Django Auth + Token; granular role matrix | Django Auth; Staff vs Superuser | Session Auth; Admin, Supervisor, Employee |
| **Candidate Workflows** | **WF-01**: Request & Submit Stock Transfer (`shop_users`); **WF-02**: Dispatch or Cancel Transfer (`managers` / `shop_users`) | Submit Leave Request & Approve/Reject Leave | Create Ticket & Resolve/Reopen Ticket | Receive Stock & Dispatch/Transfer Stock | Purchase Stock & Record Sale (no REST API) | Request Absence & Approve/Reject Absence |
| **Business-Rule Complexity** | **High & Focused**: stock bounds (`0 < qty <= item.quantity`), maintenance `edit_lock` compound Boolean gate (`edit_lock and not manager`), transfer state transitions (`None -> Pending -> Ordered -> Dispatched/Cancelled`), role/IDOR checks, atomic conditional update, price decimal validation | High (spread across many large files) | Medium-High (email/queue coupling) | Very High (hard to achieve 100% branch + mutation in scope) | Medium (disqualified: no HTTP API) | Medium (legacy JS, weak REST API) |
| **Unit & Mutation Feasibility** | **Excellent** — `pytest` + `coverage.py` + `mutmut` on focused `stock_manager` business logic; fast SQLite execution | Moderate — slow startup & heavy imports (`spacy`) | Good — requires `demodesk` harness | Difficult — massive module graph, slow `mutmut` runs | N/A (disqualified) | Moderate — legacy Node 13 deps cause Stryker/ESM friction |
| **CI Feasibility** | **Excellent** — fast install & run on GitHub Actions `ubuntu-latest` | Poor — heavy deps, slow CI | Good | Poor — slow builds, large artifacts | N/A | Moderate |
| **Documentation Quality** | **High** — clear `README.md` documenting every workflow, role, state rule, maintenance mode, and security design | High | High | High | Moderate | Moderate |
| **Potential Blockers** | Upstream tests exist in `tests/` (must strictly separate team tests into `tests/team/`) | Heavy dependencies (`spacy`, `wkhtmltopdf`), large repo size | Demo project wrapper needed; email coupling | 410 MB repo, heavy Node/Python build, disk space pressure | Missing HTTP REST API | Outdated Node dependencies, incomplete REST API |
| **Overall Suitability Score** | **96 / 100 (Rank #1 — SELECTED)** | 72 / 100 (Rank #3) | 82 / 100 (Rank #2) | 70 / 100 (Rank #4) | 45 / 100 (Disqualified) | 58 / 100 (Rank #5) |

---

## 3. Justification for Selecting `ConsciousUniverse/simple-stock-management`

1. **Exact Architectural Fit**: Provides a real, actively maintained (v5.3.1-beta, updated November 2026) Inventory & Stock Transfer MIS in Python/Django/DRF with both a full browser UI and dedicated REST API endpoints for every step of the two workflows.
2. **Rich, Self-Contained Business Logic**: `stock_manager/views.py`, `stock_manager/models.py`, `stock_manager/serializers.py`, and `stock_manager/utils.py` contain clear numeric boundaries, multi-condition Boolean decisions (ideal for MCC and MC/DC), explicit state transitions (`TransferItem.ordered`), role-based access rules (`managers` vs `shop_users`), and atomic database updates.
3. **High-Value Genuine Defect Discovery**: Preliminary static code inspection already identified real upstream edge-case defects (e.g., `complete_transfer` allowing repeated dispatch when no `TransferItem` exists; `transfer_item` not blocking soft-deleted `is_active=False` items; `complete_transfer` cancellation not restricting shop users from cancelling already-ordered transfers), enabling authentic defect logging, root cause analysis, and a documented fix PR without fabricating defects.
4. **Reproducibility & CI Speed**: Pure Python + SQLite installs cleanly on both Windows and Linux GitHub Actions runners in under 60 seconds, making unit, coverage, mutation, API, Playwright, accessibility, ZAP passive scan, and k6 testing completely reproducible.
5. **Clear Test Basis**: `README.md` explicitly documents the expected workflows, roles, maintenance mode, and transfer lifecycle, serving as an independent test basis rather than deriving expectations solely from potentially buggy code.

---

## 4. Upstream Reference & Baseline Metadata

| Field | Value |
|---|---|
| **Repository Name** | Simpler Stock Management (`simple-stock-management`) |
| **Upstream URL** | `https://github.com/ConsciousUniverse/simple-stock-management` |
| **Open-Source License** | GNU General Public License v3.0 (`GPL-3.0`) |
| **Selected Branch / Version** | `main` (`v5.3.1-beta`) |
| **Exact Upstream Commit Hash** | `f22cf6beccf46cc110cac33a2b59a595ec23f037` |
| **Commit Date** | `2026-11-29 03:14:35 +0000` |
| **Immutable Baseline Git Tag** | `sqe-upstream-baseline` |
| **Date of Retrieval** | `2026-11-29` |

---

## 5. Registration-Ready Entry (Section SE-5A Shared Google Sheet)

> [!IMPORTANT]
> **Registration Requirement**: The assignment requires registering the chosen repository in section **SE-5A**'s tab of the shared Google Sheet within **5 days of the announcement** (first come, first served per section).
> **Current Registration Status**: `PENDING USER CONFIRMATION` — Do not mark as registered until the group verifies availability and submits the row below in the section sheet.

| Field | Registration Value |
|---|---|
| **Section** | SE-5A |
| **Group Members** | Muhammad Sarim Saeed (24I-3069), Abdullah Mohzar (24I-3124), Taaha Urfan (24I-3083) |
| **Repository Name** | Simpler Stock Management (`ConsciousUniverse/simple-stock-management`) |
| **Repository URL** | https://github.com/ConsciousUniverse/simple-stock-management |
| **License** | GPL-3.0 |
| **Baseline Commit** | `f22cf6beccf46cc110cac33a2b59a595ec23f037` |
| **Selected Module** | `stock_manager` (Warehouse & Shop Stock Transfer Management) |
| **Workflow 1** | Request and Submit Stock Transfer (`POST /api/transfer/`, `POST /api/submit-transfer-request/`) |
| **Workflow 2** | Dispatch or Cancel Pending Stock Transfer (`POST /api/complete-transfer/`) |
| **Shared Persistent Records** | `Item` (warehouse stock quantity), `TransferItem` (transfer state & quantity), `ShopItem` (shop stock quantity) |
