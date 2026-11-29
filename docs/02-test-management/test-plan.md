# Phase 4 — Comprehensive Test Plan & Three-Point Estimation

**Project**: Automated Testing of an Open-Source Management Information System (SE3002, Fall 2026)  
**AUT**: Simpler Stock Management (`ConsciousUniverse/simple-stock-management`, v5.3.1-beta, commit `f22cf6beccf46cc110cac33a2b59a595ec23f037`)  
**Section**: SE-5A | **Instructor**: Dr. Atif Jilani  
**Authors**: Muhammad Sarim Saeed (24I-3069), Abdullah Mohzar (24I-3124), Taaha Urfan (24I-3083)  
**Version**: 1.0 (Living document — updated as execution completes)

---

## 1. Project Introduction and Objectives

This test plan governs the end-to-end automated quality engineering of the **Warehouse & Shop Stock Transfer** module (`stock_manager`) of **Simpler Stock Management**, an open-source Django + Django REST Framework MIS.

### Testing Objectives
1. Verify all 12 functional requirements (`FR-01`..`FR-12`) and 5 business rules (`BR-01`..`BR-05`) across `WF-01` (Request & Submit Stock Transfer) and `WF-02` (Dispatch or Cancel Stock Transfer).
2. Achieve **100% statement and branch coverage** on in-scope server-side business logic, with complete **MCC** truth tables and **MC/DC** independence pairs on critical compound Boolean decisions.
3. Validate every API input using **Equivalence Partitioning (EP)**, **3-point Boundary Value Analysis (BVA)**, **Decision Table testing**, **State Transition testing**, and **Cross-Workflow integration checks**, driven dynamically by an original **OpenAPI test data generator**.
4. Automate **6 end-to-end use cases** (≥30 distinct flows: main, ≥2 alternative, ≥2 exception per UC) using **Playwright (Chromium)** with persistent read-back assertions.
5. Evaluate test suite fault-detection strength using **mutation testing** (`mutmut` + ≥2 custom business-rule mutation operators + analysis of ≥15 surviving mutants) and enforce quality thresholds via **GitHub Actions CI**.
6. Assess non-functional quality: **usability & accessibility** (Playwright task + keyboard navigation + Lighthouse + axe-core before/after), **defensive security** (RBAC Playwright checks + OWASP ZAP passive scan + `pip-audit`), **performance** (Grafana k6 OSS, 4 runs × ≥60s), and **failure-and-recovery** (controlled dependency failure & rollback).

---

## 2. Test Basis

1. Upstream `README.md` (feature descriptions, roles `managers` and `shop_users`, maintenance mode, transfer request/dispatch/cancel lifecycle).
2. Upstream `RELEASE_NOTES.md` (security hardening and behavioral contracts).
3. Django REST Framework API contract (`openapi/openapi.yaml`, verified against `stock_manager/urls.py`, `views.py`, `serializers.py`, `models.py`).
4. Explicit engineering assumptions (`[ASSUMPTION-01]`..`[ASSUMPTION-04]`) documented in `docs/01-system-scope/system-scope.md`.

---

## 3. Scope

### In-Scope Functionality
- `WF-01`: Request/amend stock transfer (`POST /api/transfer/`), submit transfer request (`POST /api/submit-transfer-request/`), read warehouse items (`GET /api/items/`) and pending transfers (`GET /api/transfer_items/`).
- `WF-02`: Dispatch or cancel transfer (`POST /api/complete-transfer/`), read updated warehouse stock (`GET /api/items/`), shop stock (`GET /api/shop_items/`), and pending transfers (`GET /api/transfer_items/`).
- Supporting controls: Warehouse maintenance mode (`POST /api/set_edit_lock_status/`, `GET /api/get_edit_lock_status/`), manager item CRUD (`POST/PUT/DELETE /api/items/`), authentication (`/accounts/login/`, `/auth/user/`), and UI dashboard (`/`).

### Out-of-Scope Functionality
- Excel spreadsheet import/export custom converter plugins (`stock_manager/custom_funcs/`).
- Production SparkPost third-party SMTP delivery (tested via Django `locmem` email backend).
- Django Admin UI internals (`/admin/`).
- Active penetration testing, fuzzing, or scanning against any external/public host.

---

## 4. Test Levels and Techniques by Risk Level

| Risk Level (Score) | Testing Depth | Techniques Applied |
|---|---|---|
| **Critical (15–25)** | Exhaustive white-box + black-box + mutation + E2E + recovery | 100% statement/branch, MCC, MC/DC, custom mutation operators, EP, 3-pt BVA, Decision Table, State Transition, Cross-Workflow, Playwright E2E, RBAC security, Recovery rollback |
| **High (9–14)** | Deep functional + API + E2E + security/usability | Statement/branch coverage, EP, 3-pt BVA, State Transition, Playwright E2E, ZAP passive scan, axe-core |
| **Medium (4–8)** | Standard functional + non-functional verification | EP, Lighthouse/axe-core, k6 performance baseline, `pip-audit` |
| **Low (1–3)** | Smoke & sanity checks | Basic health checks and regression verification |

---

## 5. Test Environment & Test Data Strategy

- **Host OS**: Windows 11 (local execution) & Ubuntu Latest (GitHub Actions CI).
- **Runtime**: Python 3.12.6, Django 6.1.3, DRF 3.18.3, SQLite3 (`db.sqlite3` local; isolated temp SQLite for pytest).
- **Synthetic Data Strategy**: All accounts (`sqe_manager`, `sqe_shop1`, `sqe_shop2`) and items (`SKU-KB-001`..`SKU-INACT-006`) are 100% synthetic, seeded deterministically via `scripts/seed/seed_data.py` and resettable via `scripts/reset/reset_db.ps1` (or `.sh`).
- **Isolation**: Team tests reside exclusively under `tests/team/` and run via `pytest -c pytest.team.ini`. Upstream `tests/` are never executed or counted toward coverage.

---

## 6. Roles and Responsibilities

| Member | Roll Number | Primary Owned Area | Use Cases | Shared |
|---|---|---|---|---|
| **Muhammad Sarim Saeed** | 24I-3069 | Static analysis (SonarQube, CFG/V(G)), White-box unit testing (100% stmt/branch, MCC, MC/DC), Mutation testing & custom operators, GitHub Actions CI quality gates | UC-01, UC-02 | Test Management |
| **Abdullah Mohzar** | 24I-3124 | API & Integration testing (EP, 3-pt BVA, Decision tables, State transition, Cross-workflow), OpenAPI specification, Automated test data generator & spec-change demo | UC-03, UC-04 | Test Management |
| **Taaha Urfan** | 24I-3083 | Use case specification, Playwright E2E automation, Usability & Keyboard nav, Lighthouse & axe-core accessibility + fix, Defensive security (RBAC, ZAP passive, `pip-audit`), k6 performance, Failure & recovery | UC-05, UC-06 | Test Management |

---

## 7. Entry, Exit, Suspension, and Resumption Criteria

### Entry Criteria
- Baseline repository cloned, tagged `sqe-upstream-baseline`, and health check passes (`GET /accounts/login/` = 200).
- Synthetic database seeded cleanly with all 3 roles/accounts and 6 items.
- Test basis (`system-scope.md`) and risk register approved.

### Primary Measurable Release / Exit Criteria (Defined Pre-Execution)
1. **RC-01 (Functional & Critical Defect Gate — tied to R-01, R-03, R-05)**: 100% of designed team functional tests execute with **0 unresolved Critical/Blocker defects** in `WF-01` and `WF-02` stock conservation and state transitions.
2. **RC-02 (White-Box & Mutation Quality Gate — tied to R-01, R-02)**: **100% statement coverage**, **100% branch coverage** (or formally defended exceptions) on the critical business-rule module, and **≥ 85% mutation score** on killable mutants after test strengthening.
3. **RC-03 (Performance & Security Gate — tied to R-02, R-07)**: **0 unresolved High-severity authorization (RBAC/IDOR) failures**, AND k6 load tests meet **p95 ≤ 500 ms** and **unexpected failure rate < 1%** across all 4 measured runs (2×1 VU, 2×5 VUs, ≥60s each).

### Suspension Criteria
- Local application fails health check or database corruption prevents deterministic seeding.
- Unresolved environment crash affecting >25% of automated test suites.

### Resumption Criteria
- `scripts/reset/reset_db.ps1` restores deterministic synthetic state and `scripts/setup/health_check.ps1` exits 0.

---

## 8. Three-Point Effort Estimation (PERT)

Formula: $E = \frac{O + 4M + P}{6}$ (hours per testing area). Actual effort is recorded from genuine execution logs and updated upon completion; no actual hours are fabricated.

| Area | Optimistic (O, h) | Most Likely (M, h) | Pessimistic (P, h) | Expected Effort $E$ (h) | Actual Effort (h) | Variance (Actual − E) | Deviation (%) | Notes |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 1. Repo Research, Baseline & Scope | 2.0 | 3.5 | 6.0 | 3.67 | *In Progress* | TBD | TBD | Updated at completion |
| 2. Test Management (Plan, Risks, RTM) | 2.5 | 4.0 | 6.5 | 4.17 | *In Progress* | TBD | TBD | Updated at completion |
| 3. Static Analysis (SonarQube + CFG) | 2.0 | 3.5 | 6.0 | 3.67 | *Pending* | TBD | TBD | Updated at completion |
| 4. White-Box Unit, MCC & MC/DC | 4.0 | 6.5 | 10.0 | 6.67 | *Pending* | TBD | TBD | Updated at completion |
| 5. API & Integration Testing | 4.0 | 6.0 | 9.0 | 6.17 | *Pending* | TBD | TBD | Updated at completion |
| 6. OpenAPI Spec & Data Generator | 3.0 | 5.0 | 8.0 | 5.17 | *Pending* | TBD | TBD | Updated at completion |
| 7. Use Cases & Playwright E2E (≥30 flows) | 5.0 | 8.0 | 12.0 | 8.17 | *Pending* | TBD | TBD | Updated at completion |
| 8. Mutation Testing & Custom Operators | 3.5 | 5.5 | 9.0 | 5.75 | *Pending* | TBD | TBD | Updated at completion |
| 9. GitHub Actions CI & PR Gates | 2.5 | 4.5 | 8.0 | 4.75 | *Pending* | TBD | TBD | Updated at completion |
| 10. Usability & Accessibility (LH + axe) | 2.5 | 4.0 | 6.5 | 4.17 | *Pending* | TBD | TBD | Updated at completion |
| 11. Defensive Security (RBAC, ZAP, audit) | 2.5 | 4.0 | 7.0 | 4.25 | *Pending* | TBD | TBD | Updated at completion |
| 12. Performance (k6) & Recovery | 2.5 | 4.0 | 6.5 | 4.17 | *Pending* | TBD | TBD | Updated at completion |
| 13. Defect Mgmt, RCA, GQM, Report & Viva | 4.0 | 6.5 | 10.0 | 6.67 | *Pending* | TBD | TBD | Updated at completion |
| **Total** | **40.0** | **65.0** | **103.5** | **67.44** | **TBD** | **TBD** | **TBD** | |

---

## 9. Defect Management, Reporting & Configuration Management

- **Defect Lifecycle**: `Open` -> `Triaged` -> `Assigned` -> `Fixed` -> `Retest` -> `Closed` (or `Deferred` / `Reopened`).
- **Tracking**: Logged in `docs/12-defect-management/defect-register.md` and mirrored as GitHub Issues (with severity, priority, category, status labels) in the team repository once authorized.
- **Configuration Management**: Upstream baseline preserved via immutable tag `sqe-upstream-baseline`. All team tests, scripts, and docs are cleanly separated; `.env` and credentials are excluded via `.gitignore`.
