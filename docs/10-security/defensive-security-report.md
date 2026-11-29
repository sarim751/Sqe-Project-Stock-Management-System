# Phase 13 — Defensive Security Assessment Report

**Owned By**: Member 3 — Taaha Urfan (24I-3083)  
**Scope**: Strictly local authorized instance (`http://127.0.0.1:8000`) with 100% synthetic data and test accounts (`sqe_manager`, `sqe_shop1`, `sqe_shop2`). Zero active penetration testing, fuzzing, brute-forcing, or scanning against public hosts.

---

## 1. Attack Surface & Trust Boundaries (Phase 13.1)

| Component | Details | Trust Boundary |
|---|---|---|
| **Routes & Endpoints** | `/accounts/login/`, `/accounts/logout/`, `/`, `/auth/user/`, `/api/items/`, `/api/shop_items/`, `/api/transfer_items/`, `/api/transfer/`, `/api/submit-transfer-request/`, `/api/complete-transfer/`, `/api/set_edit_lock_status/`, `/api/get_edit_lock_status/`, `/api/export_data/`, `/api/import_data/` | Browser (untrusted client) ↔ Django WSGI / DRF Views ↔ SQLite3 |
| **Authentication** | Django Session Authentication (`sessionid` cookie) + `django-axes` brute-force lockout (`AXES_FAILURE_LIMIT=3`, `AXES_COOLOFF_TIME=1h`, username-scoped) | Login form `/accounts/login/` |
| **Authorization** | Django Groups (`managers`, `shop_users`, `receive_mail`) checked per view/viewset method; DRF `DEFAULT_PERMISSION_CLASSES = [IsAuthenticated]` | Server-side view guards (`stock_manager/views.py`) |
| **Session & CSRF Handling** | `CsrfViewMiddleware` + `X-CSRFToken` header on AJAX mutations; `SESSION_COOKIE_HTTPONLY = True`; `SESSION_COOKIE_SECURE = not DEBUG`; `CSRF_COOKIE_SECURE = not DEBUG` | HTTP Cookie & Header layer (`ssm/settings.py`) |
| **Sensitive Data Categories** | Synthetic credentials (hashed via PBKDF2 in production / MD5 in test settings), session cookies, warehouse inventory & pricing records | SQLite `db.sqlite3` |
| **Input Validation** | `ItemSerializer` regex validation, integer/positive guards on `transfer_quantity`/`quantity`, `escapeHtml()` in `templates/index.html`, `escape_formula()` in `stock_manager/utils.py` | Serializer & View boundaries |

### Access-Control Matrix
See `docs/01-system-scope/system-scope.md` Section 4 for the complete 13-operation role matrix (`Unauthenticated`, `shop_users`, `managers`).

---

## 2. Automated Authorization Verification via Playwright (Phase 13.2)

**Test File**: `tests/team/security/test_rbac_playwright.py` (`4/4 tests PASSED`, verifying **6 distinct access decisions** across both roles, plus persistent DB read-back confirming zero unauthorized mutations).

| Test ID | Role | Action Attempted | Expected Result | Observed Result | DB Read-Back Verified? | Status | Assoc. Risk |
|---|---|---|---|---|---|---|---|
| **SEC-01** | `shop_users` (`sqe_shop1`) | `POST /api/transfer/` (qty=4, `SKU-KB-001`) | Allowed (`200 OK`) | `200 OK` | `TransferItem` persisted | **PASS** | R-02 |
| **SEC-02** | `shop_users` (`sqe_shop1`) | `POST /api/complete-transfer/` (`cancel=false`, dispatch) | Denied (`403 Forbidden`) | `403 Forbidden` | `Item.qty == 50`, no `ShopItem` | **PASS** | R-02 |
| **SEC-03** | `shop_users` (`sqe_shop1`) | `POST /api/items/` (create catalog item) | Denied (`403 Forbidden`) | `403 Forbidden` + `#addItemSection` hidden | `HACK-999` not created | **PASS** | R-02 |
| **SEC-04** | `shop_users` (`sqe_shop1`) | `POST /api/set_edit_lock_status/` (`true`) | Denied (`403 Forbidden`) | `403 Forbidden` + `#updateModeSwitch` hidden | `Admin.edit_lock == False` | **PASS** | R-02 |
| **SEC-05** | `shop_users` (`sqe_shop2`) | `POST /api/complete-transfer/` (`cancel=true`, targeting `sqe_shop1` — IDOR) | Denied (`403 Forbidden`) | `403 Forbidden` | `sqe_shop1`'s `TransferItem` intact | **PASS** | R-02 |
| **SEC-06** | `managers` (`sqe_manager`) | `POST /api/transfer/` (denied) & `POST /api/complete-transfer/` (`cancel=false`, allowed) | `403` (transfer) / `200` (dispatch) | `403` & `200` | `Item.qty == 44`, `ShopItem.qty == 6` | **PASS** | R-02 |

---

## 3. Corroborated Security Controls (Source Code & Passive Inspection — Phase 13.3)

| Control | Source / Configuration Corroboration | Local Dev Observation (`DEBUG=True`) | Production Behavior (`DEBUG=False`) | Risk / Recommendation |
|---|---|---|---|---|
| **Session & CSRF Cookie Hardening** | `ssm/settings.py:26-28` (`SESSION_COOKIE_HTTPONLY = True`, `SESSION_COOKIE_SECURE = not DEBUG`, `CSRF_COOKIE_SECURE = not DEBUG`) | `HttpOnly` set on `sessionid`; `Secure` disabled on local HTTP (`DEBUG=True`) | `Secure`, `HttpOnly`, `HSTS (1 yr)`, `SSL Redirect` auto-enabled | Deploy exclusively with `DEBUG=False` behind TLS reverse proxy. |
| **Content-Security-Policy & Clickjacking** | `ssm/settings.py:40-51`, `ssm/middleware.py`, `XFrameOptionsMiddleware` | Sends strict CSP (`object-src 'none'`, `frame-ancestors 'none'`, `form-action 'self'`) and `X-Frame-Options: DENY` | Identical (`unsafe-inline` noted due to inline jQuery handlers) | Consider moving inline script/style blocks to static files to remove `'unsafe-inline'`. |
| **CSRF Protection** | `django.middleware.csrf.CsrfViewMiddleware` + `X-CSRFToken` header (`templates/index.html:628-632`) | All mutating `POST/PUT/DELETE` endpoints require valid CSRF token | Enforced | Verified effective. |
| **Role & IDOR Authorization** | `stock_manager/views.py:429-443` (`if not is_manager:` + `if shop_user != request.user:`) | Blocks cross-shop cancellation and non-manager dispatch | Enforced | Close `DEF-03` (block non-manager cancel when `ordered=True`). |
| **Brute-Force Protection** | `django-axes` (`AXES_FAILURE_LIMIT=3`, `AXES_COOLOFF_TIME=1`, `AXES_LOCKOUT_PARAMETERS=["username"]`) | Active in `settings.py` | Active | Verified configured cleanly. |

*(OWASP ZAP Passive Scan results appended below after passive proxy run completes.)*

---

## 4. Open-Source Dependency Audit (`pip-audit` — Phase 13.4)

- **Tool**: `pip-audit 2.10.1`
- **Command**: `.\.venv\Scripts\pip-audit.exe --format json --output evidence\security\pip-audit.json`
- **Raw Evidence**: `evidence/security/pip-audit.json` and `evidence/security/pip-audit.txt`

| Package | Installed Version | Vulnerability IDs | Fix Version | Application Runtime Impact | Severity | Recommended Action | Assoc. Risk |
|---|---|---|---|---|---|---|---|
| `Django` | `6.1.3` | None | — | Clean — 0 known CVEs | None | Maintain security patches | R-08 |
| `djangorestframework` | `3.18.3` | None | — | Clean — 0 known CVEs | None | Maintain | R-08 |
| `django-axes` | `9.1.0` | None | — | Clean — 0 known CVEs | None | Maintain | R-08 |
| `django-anymail` | `15.3` | None | — | Clean — 0 known CVEs | None | Maintain | R-08 |
| `openpyxl`, `natsort`, `pytz`, `python-dotenv`, `requests`, `PyYAML` | Current pinned | None | — | Clean — 0 known CVEs | None | Maintain | R-08 |
| `pip` *(build/packaging tool only)* | `24.2` | `PYSEC-2026-1795`, `1796`, `2875`, `2876`, `196`, `3721` | `>= 26.2.0` | **No runtime app impact** (`pip` is never imported or exposed by Django at runtime; dev/packaging utility only) | Low (local dev env) | Upgrade `.venv` `pip` to `>=26.2` (`python -m pip install --upgrade pip`) | R-08 |
