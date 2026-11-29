# Phase 12 — Usability & Accessibility Evaluation Report

**Owned By**: Member 3 — Taaha Urfan (24I-3083)  
**Tools**: Playwright Chromium `1.65.2`, `@axe-core/playwright`, Google Lighthouse (`lighthouse` Node CLI via persistent authenticated Chrome session)

---

## 1. Automated Usability & Keyboard-Only Navigation Tests (Phase 12.1 & 12.2)

- **Test File**: `tests/team/accessibility/test_usability_keyboard.py` (`2/2 PASSED`)
- **Task 1 (WF-01 + Error Recovery)**: `test_usability_wf01_error_recovery_and_submission` — Logs in as `sqe_shop1`, enters `999` (>50 available stock) on `SKU-KB-001`, verifies the error alert explains what to correct (`"Not enough stock to transfer"`), corrects the quantity to `5`, submits the transfer request, and verifies `ordered=True` in both UI and SQLite (`evidence/accessibility/usability_wf01_submitted.png`).
- **Task 2 (WF-02 + Keyboard-Only Navigation)**: `test_usability_wf02_keyboard_only_login_and_dispatch` — Navigates `/accounts/login/` using **only** `Tab`, `Shift+Tab`, and `Enter`, asserts exact focus order (`username -> password -> submit`), logs in as `sqe_manager`, focuses `#dispatchButton-SKU-KB-001`, submits via `Enter`, and verifies `Item.quantity == 43` and `ShopItem.quantity == 7` (`evidence/accessibility/usability_wf02_keyboard_dispatched.png`).

---

## 2. Deduplicated Lighthouse + axe-core Findings (All Key Screens)

Overlapping issues detected by both Lighthouse and `@axe-core/playwright` are counted **once** below.

| Issue ID | Screen(s) | Rule / WCAG Standard | Severity | Affected Elements | User Impact | Root Cause | Proposed Fix | Risk ID |
|---|---|---|---|---|---|---|---|---|
| **A11Y-01** (`DEF-06`) | `/accounts/login/` | `label` (WCAG 2.1 A `4.1.2`) | **Critical** | `<input name="username">`, `<input name="password">` (2 nodes) | Screen readers cannot associate labels with inputs; clicking label does not focus field. | `<label for="username">` lacked matching `id="username"` on `<input>`. | Add `id="username"` and `id="password"` + `autocomplete` attributes. (**FIXED**) | R-06 |
| **A11Y-02** (`DEF-06`) | `/accounts/login/` | `landmark-one-main`, `page-has-heading-one`, `region`, SEO meta description | **Moderate** | Document body, `<h2>Login</h2>`, `<head>` (5 nodes) | Screen-reader landmark and heading navigation fail; poor search metadata. | Content unwrapped in `<main>`, heading started at `<h2>`, missing `<meta name="description">`. | Wrap form in `<main>`, use `<h1>Login</h1>`, add `<meta name="description">`. (**FIXED**) | R-06 |
| **A11Y-03** (`DEF-07`) | `/` (Manager Dashboard) | `label` (WCAG 2.1 A `4.1.2`) | **Critical** | `#sku`, `#description`, `#retail_price`, `#quantity`, inline table inputs | Screen-reader users cannot identify add/edit input fields. | `<input>` elements rely solely on `placeholder` without `<label>` or `aria-label`. | Add explicit `<label>` or `aria-label` attributes to all dashboard inputs. | R-06 |
| **A11Y-04** (`DEF-07`) | `/` (Shop & Manager Dashboards) | `landmark-one-main`, `landmark-unique`, `page-has-heading-one`, `region` | **Moderate** | `<nav>`, dashboard containers, `<span class="h1">` | Keyboard/AT users cannot jump directly to main content or distinguish pagination `<nav>` landmarks. | Missing `<main>`, duplicate `<nav>` without unique `aria-label`, title rendered as `<span>` instead of `<h1>`. | Add `<main>`, unique `aria-label` per `<nav>`, and semantic `<h1>`. | R-06 |

---

## 3. Before-and-After Accessibility Fix Comparison (`/accounts/login/`)

**Modified File**: `templates/registration/login.html` (preserved original BEFORE evidence in `evidence/accessibility/before/` and AFTER evidence in `evidence/accessibility/after/`).

| Screen (Verified `finalDisplayedUrl`) | Metric | Before Fix | After Fix | Delta | Status |
|---|---|---:|---:|---:|---|
| **Login** (`/accounts/login/`) | Lighthouse Accessibility | **84** | **100** | **+16** | **Resolved** |
| **Login** (`/accounts/login/`) | Lighthouse Best Practices | **100** | **100** | 0 | Maintained |
| **Login** (`/accounts/login/`) | Lighthouse SEO | **90** | **100** | **+10** | **Resolved** |
| **Login** (`/accounts/login/`) | axe-core Violation Rules | **4** | **0** | **−4** | **All Resolved** |
| **Login** (`/accounts/login/`) | axe-core Violating Nodes | **7** | **0** | **−7** | **All Resolved** |
| **Shop Dashboard** (`/`, authenticated) | Lighthouse A11y / BP / SEO | — | **98 / 100 / 91** | — | 4 axe rules (20 nodes) logged (`DEF-07`) |
| **Manager Dashboard** (`/`, authenticated) | Lighthouse A11y / BP / SEO | — | **92 / 100 / 91** | — | 5 axe rules (57 nodes) logged (`DEF-07`) |

*Evidence*: `evidence/accessibility/before/` (`summary.json`, `axe_*.json`, `lighthouse_*.html/.json`, `screen_*.png`) and `evidence/accessibility/after/` (`summary.json`, `axe_*.json`, `lighthouse_*.html/.json`, `screen_*.png`).
