# Phase 4 — Risk Register, 5 × 5 Risk Matrix & Exit Criteria

**AUT**: Simpler Stock Management (`stock_manager` module)  
**Risk Score Formula**: $\text{Risk Score} = \text{Likelihood (1–5)} \times \text{Impact (1–5)}$

---

## 1. Risk Classification Thresholds (Justified)

| Score Range | Risk Level | Justification & Mandatory Testing Response |
|---:|---|---|
| **15 – 25** | **Critical** | Direct financial/inventory corruption, stock overselling, or privilege escalation. Requires 100% statement/branch, MCC, MC/DC, custom mutation operators, exhaustive API BVA/State tests, E2E, and recovery tests. |
| **9 – 14** | **High** | Major workflow disruption, state corruption, or access-control weakness. Requires deep EP/BVA, State Transition, Playwright E2E, and passive security inspection. |
| **4 – 8** | **Medium** | Usability/accessibility barriers, moderate latency, or dependency hygiene issues. Requires automated Lighthouse/axe-core, k6 baseline, and `pip-audit`. |
| **1 – 3** | **Low** | Minor visual or documentation discrepancies. Verified via standard regression checks. |

---

## 2. Risk Register (8 Product Risks + 2 Project Risks)

| Risk ID | Category | Description | Cause | Potential Consequence | L (1–5) | I (1–5) | Score | Level | Mitigation Strategy | Testing Technique & Depth | Owner | Assoc. FRs | Residual Risk | Status |
|---|---|---|---|---|---:|---:|---:|---|---|---|---|---|---|---|
| **R-01** | Product (Integrity) | **Stock overselling or negative warehouse inventory** on transfer/dispatch or repeated dispatch requests. | Missing existence check on dispatch or weak boundary validation (`<= 0`, `> item.quantity`). | Corrupted warehouse & shop stock counts; financial discrepancies. | 4 | 5 | **20** | **Critical** | Enforce strict bounds, conditional atomic update, and existence guard on `TransferItem`. | White-box 100% stmt/branch, MCC/MC/DC, 3-pt BVA, Mutation (custom boundary operator), Cross-workflow & Duplicate request API tests. | Member 1 & 2 | FR-01, FR-02, FR-07, FR-08, FR-11 | TBD (after exec) | Open |
| **R-02** | Product (Security) | **Broken access control / IDOR** allowing shop users to dispatch transfers, modify warehouse items, toggle maintenance lock, or cancel another shop's transfer. | Missing group check or unvalidated `shop_user_id` parameter. | Unauthorized stock manipulation or cross-tenant disruption. | 3 | 5 | **15** | **Critical** | Verify group membership and ownership on every mutating endpoint. | White-box MCC/MC/DC on role checks, Custom auth mutation operator, Playwright RBAC suite (≥4 decisions), ZAP passive scan. | Member 1 & 3 | FR-05, FR-09, FR-10, FR-12 | TBD | Open |
| **R-03** | Product (State) | **Invalid transfer state transitions** (amending submitted order, submitting empty cart, cancelling submitted order as shop user, or re-dispatching). | Incomplete server-side state machine enforcement on `TransferItem.ordered`. | Race conditions, ghost orders, broken audit trail between shop and warehouse. | 4 | 4 | **16** | **Critical** | Enforce strict state transition guards on `TransferItem`. | State transition testing (all allowed + ≥1 disallowed per state), Decision tables, Playwright E2E exception flows. | Member 2 & 3 | FR-03, FR-04, FR-09, FR-11 | TBD | Open |
| **R-04** | Product (Validation) | **Invalid input acceptance** (malformed `retail_price`, non-integer quantities, soft-deleted `is_active=False` SKUs transferred). | Loose serializer/view parsing or missing `is_active` filter in `transfer_item`. | Corrupted catalog data or transfers of discontinued goods. | 4 | 3 | **12** | **High** | Enforce OpenAPI schema validation and `is_active=True` checks. | OpenAPI-driven EP & 3-pt BVA on all inputs, Unit tests on `Item.save()` & `ItemSerializer`. | Member 2 | FR-02, FR-06, FR-12 | TBD | Open |
| **R-05** | Product (Reliability) | **Partial database writes during mid-dispatch failure** (warehouse decremented without shop incremented or vice versa). | Unhandled DB/dependency error during multi-table stock movement. | Permanent loss of stock conservation (`warehouse + shop != total`). | 3 | 5 | **15** | **Critical** | Wrap dispatch in `transaction.atomic()` and verify rollback behavior. | Controlled failure-and-recovery test injecting DB failure mid-dispatch + retry idempotency check. | Member 3 | FR-07, FR-08, FR-11 | TBD | Open |
| **R-06** | Product (Usability/A11y) | **Poor accessibility or keyboard traps** on login/dashboard forms (missing labels, low contrast, broken CSS tokens, unclear error feedback). | Inline jQuery/Bootstrap markup lacking ARIA labels and keyboard focus cues. | Keyboard-only and assistive-tech users cannot complete transfers. | 4 | 3 | **12** | **High** | Audit key screens with Lighthouse + axe-core; fix at least one screen and verify improvement. | Automated Playwright usability + keyboard-nav tests, Lighthouse (A11y/BP/SEO), `@axe-core/playwright` before/after. | Member 3 | FR-01, FR-04, FR-07 | TBD | Open |
| **R-07** | Product (Performance) | **Latency degradation or SQLite write-lock failures** under concurrent users accessing stock/transfer operations. | SQLite single-writer contention or unindexed sorting/pagination. | Slow dashboard loads (`p95 > 500 ms`) or HTTP 500 errors under load. | 3 | 3 | **9** | **High** | Benchmark under 1 VU and 5 concurrent VUs with repeatable runs. | Grafana k6 OSS (4 runs × ≥60s steady-state, reset between runs). | Member 3 | FR-01, FR-07 | TBD | Open |
| **R-08** | Product (Security/Deps) | **Vulnerable third-party Python/JS dependencies or weak HTTP security headers/cookies** in local deployment. | Outdated packages or `DEBUG=True` disabling cookie flags. | Exposure to known CVEs or session hijacking. | 2 | 4 | **8** | **Medium** | Audit installed packages and inspect headers/cookies passively. | `pip-audit` dependency scan + OWASP ZAP passive proxy scan + source corroboration of `ssm/settings.py`. | Member 3 | FR-01..FR-12 | TBD | Open |
| **R-09** | Project (Schedule/CI) | **Tooling or CI environment incompatibility** (SonarQube connectivity from GitHub runners, mutmut Windows/Linux differences, disk constraints). | Local Windows vs Linux CI differences and external runner limits. | Delayed CI quality gate verification or blocked PR demonstration. | 3 | 4 | **12** | **High** | Pin tool versions, validate locally early, use reproducible scripts and clean CI workflow. | CI dry-run verification, strict exit codes (no `continue-on-error` or `|| true`). | Member 1 | All | TBD | Open |
| **R-10** | Project (Academic/Scope) | **Insufficient team familiarity with generated artifacts or unconfirmed repo registration** ahead of viva/deadline. | Heavy automation without individual student review and section registration check. | Viva mark deductions or repository conflict in SE-5A. | 3 | 5 | **15** | **Critical** | Maintain strict `AI_USE_RECORD.md`, `docs/15-viva/` Q&A bank, and require student verification & registration confirmation. | Peer code review, individual viva rehearsal, `RUBRIC_CHECKLIST.md` audit. | All Members | All | TBD | Open |

---

## 3. Complete 5 × 5 Risk Matrix

| Likelihood \ Impact | 1 (Negligible) | 2 (Minor) | 3 (Moderate) | 4 (Major) | 5 (Catastrophic) |
|---|---|---|---|---|---|
| **5 (Almost Certain)** | 5 (Med) | 10 (High) | 15 (Crit) | 20 (Crit) | 25 (Crit) |
| **4 (Likely)** | 4 (Med) | 8 (Med) | **12 (High): R-04, R-06** | **16 (Crit): R-03** | **20 (Crit): R-01** |
| **3 (Possible)** | 3 (Low) | 6 (Med) | **9 (High): R-07** | **12 (High): R-09** | **15 (Crit): R-02, R-05, R-10** |
| **2 (Unlikely)** | 2 (Low) | 4 (Med) | 6 (Med) | **8 (Med): R-08** | 10 (High) |
| **1 (Rare)** | 1 (Low) | 2 (Low) | 3 (Low) | 4 (Med) | 5 (Med) |

---

## 4. Measurable Release / Exit Criteria (Tied to Top Risks)

| Criterion ID | Linked Risks | Metric | Target Threshold (Set Pre-Execution) | Measurement Source |
|---|---|---|---|---|
| **RC-01** | R-01, R-03, R-05 | Functional & Critical Defect Gate | 100% of team functional tests executed; **0 unresolved Critical defects** in stock conservation or transfer state integrity | `evidence/unit/`, `evidence/api/`, `docs/12-defect-management/` |
| **RC-02** | R-01, R-02 | White-Box & Mutation Quality Gate | **100% statement & 100% branch coverage** on critical business-rule module + **≥ 85% mutation score** on killable mutants | `evidence/unit/`, `evidence/mutation/` |
| **RC-03** | R-02, R-07 | Security & Performance Gate | **0 High-severity RBAC/IDOR failures** AND k6 **p95 ≤ 500 ms** with **< 1% unexpected failures** across all 4 measured runs | `evidence/security/`, `evidence/performance/` |
