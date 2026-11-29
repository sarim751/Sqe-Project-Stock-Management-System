# Phase 22 — Viva Preparation Guide (60+ Q&As & Live Demo Reference)

**Course**: SE3002 — Software Quality Engineering (Fall 2026) | **Section**: SE-5A  
**AUT**: Simpler Stock Management (`ConsciousUniverse/simple-stock-management`, GPL-3.0, commit `f22cf6beccf46cc110cac33a2b59a595ec23f037`)

---

Before the demo, use the [SQE quick start](../../SQE_QUICKSTART.md) to set up the local environment and the [team ownership notes](../14-ai-use/team-ownership.md) to find each member's assigned material.

## 1. Quick-Reference Live Demonstration Commands (Phase 22.1)

```powershell
# 1. Reset & Seed synthetic SQLite database
powershell -ExecutionPolicy Bypass -File scripts\reset\reset_db.ps1

# 2. Start local application server & verify health
powershell -ExecutionPolicy Bypass -File scripts\setup\start_app.ps1
powershell -ExecutionPolicy Bypass -File scripts\setup\health_check.ps1

# 3. Run a single selected unit test (e.g., MCC/MC/DC Decision D1)
.\.venv\Scripts\pytest.exe -c pytest.team.ini tests/team/unit/test_mcc_mcdc.py -k test_d1

# 4. Run full white-box unit suite + statement & branch coverage
.\.venv\Scripts\pytest.exe -c pytest.team.ini tests/team/unit --cov=stock_manager.models --cov=stock_manager.serializers --cov=stock_manager.views --cov-branch --cov-report=term-missing

# 5. Regenerate OpenAPI test data (Original or Examiner's Modified Spec)
.\.venv\Scripts\python.exe generators\test_data_generator\generator.py --spec openapi\openapi.yaml --output test-data\generated\generated_test_cases.json
.\.venv\Scripts\python.exe generators\test_data_generator\generator.py --spec openapi\modified-openapi.yaml --output test-data\modified\generated_test_cases.json
.\.venv\Scripts\pytest.exe -c pytest.team.ini tests/team/generator

# 6. Run API & cross-workflow integration tests
.\.venv\Scripts\pytest.exe -c pytest.team.ini tests/team/api tests/team/integration

# 7. Run Playwright E2E (30 flows), RBAC security, and usability/keyboard tests
.\.venv\Scripts\pytest.exe -c pytest.team.ini tests/team/e2e tests/team/security tests/team/accessibility

# 8. Run mutation testing with custom business-rule operators & 85% gate
.\.venv\Scripts\python.exe mutation\custom-operators\mutation_runner.py --phase viva --output evidence/mutation/viva_mutation.json --min-score 85.0 tests/team/unit

# 9. Run Lighthouse + axe-core accessibility audit
$env:NODE_PATH="D:\sqe-tools\node-tools\node_modules"; node scripts\testing\run_a11y_audit.mjs after http://127.0.0.1:8000

# 10. Run defensive security audits (pip-audit + OWASP ZAP passive scan)
.\.venv\Scripts\pip-audit.exe
.\.venv\Scripts\python.exe scripts\testing\run_zap_passive.py

# 11. Run Grafana k6 OSS workload & recovery test
D:\sqe-tools\k6\k6-v0.54.0-windows-amd64\k6.exe run -e VUS=5 -e DURATION=60s performance\k6\stock_transfer_load.js
.\.venv\Scripts\pytest.exe -c pytest.team.ini tests/team/recovery
```

---

## 2. Live Viva Task Demonstrations (Phase 22.2 & 22.3)

### A. Business-Rule Change Demo (BR-01: Change `transfer_quantity <= 0` to `transfer_quantity < 0`)
- **Original Rule**: `stock_manager/views.py:290` & `329` reject `transfer_quantity <= 0` (so `0` is invalid).
- **Modified Rule**: Change `<= 0` to `< 0` (erroneously allowing `0`-unit transfers).
- **Predicted Failing Tests**:
  1. Unit: `test_non_positive_quantity_raises[0]` and `test_transfer_item_all_branches`.
  2. API (OpenAPI 3-pt BVA): `createOrAmendTransfer__transfer_quantity__below_min` (`transfer_quantity=0`).
  3. Mutation: `CUSTOM_BR01_BoundaryFlip` mutant `M-001` already models this exact regression!
- **Predicted Failing CI Gate**: `quality-gate` job fails at the white-box unit test step (exit code 1), preventing `deploy-demo` from running.
- **Restoration**: `git checkout -- stock_manager/views.py`.

### B. Updated OpenAPI Specification Demo (Examiner supplies modified YAML)
- **Command**: `python generators/test_data_generator/generator.py --spec <examiner.yaml> --output test-data/generated/generated_test_cases.json` followed by `pytest -c pytest.team.ini tests/team/api/test_openapi_generated_api.py`.
- **Example (`openapi/modified-openapi.yaml`)**: Changing `transfer_quantity.minimum` from `1` -> `2` shifts 3-pt BVA from `(0, 1, 2)` to `(1, 2, 3)` automatically with zero code edits. Because the unmodified Django app still accepts `1`, `createOrAmendTransfer__transfer_quantity__below_min` fails (`200 != 400`), catching contract drift in CI.

---

## 3. 60 Project-Specific Viva Questions & Answers

### Area 1 — Member 1: Muhammad Sarim Saeed (24I-3069)
*(Static Analysis, SonarQube, White-Box Unit Testing, MCC, MC/DC, Mutation Testing, CI Quality Gates, UC-01 & UC-02)*

1. **Q: Why did your group select `ConsciousUniverse/simple-stock-management` over the other 5 candidates?**  
   A: It scored 96/100: GPL-3.0 license, Python/Django/DRF/SQLite stack, both browser UI and REST API for WF-01 & WF-02, built-in `managers` & `shop_users` roles, rich server-side business rules, fast local/CI execution, and real upstream defects.
2. **Q: What is the exact upstream baseline commit and how did you preserve it?**  
   A: Commit `f22cf6beccf46cc110cac33a2b59a595ec23f037` on branch `main`, preserved with immutable Git tag `sqe-upstream-baseline` and remote `upstream`.
3. **Q: How did you keep team tests separate from upstream tests?**  
   A: All team tests live under `tests/team/` and run via `pytest -c pytest.team.ini`, which sets `testpaths = tests/team`; upstream `tests/` are never executed or counted.
4. **Q: What is the cyclomatic complexity of `transfer_to_shop` and how did you calculate it?**  
   A: $V(G) = E - N + 2P = 25 - 18 + 2(1) = 9$ (equivalently $\pi + 1 = 8 + 1 = 9$, counting 7 `if` decisions + 1 short-circuit `and` on line 319).
5. **Q: Why can `V(G)` differ between un-decomposed CFG (8) and SonarQube/decomposed CFG (9)?**  
   A: Short-circuit Boolean operators (`and`/`or`) add an extra execution path in Python; SonarQube counts each `if` plus each `and`/`or` operator.
6. **Q: What statement and branch coverage did your unit suite achieve?**  
   A: 100% on `models.py` (75/75 stmts, 2/2 branches) and `serializers.py` (47/47 stmts, 10/10 branches), and 99.68% stmts / 99.00% branches on `views.py` (309/310 stmts, 99/100 branches; 100% of reachable code).
7. **Q: Why is line 249 of `stock_manager/views.py` uncovered, and why didn't you add `# pragma: no cover`?**  
   A: `ssm/settings.py` sets `DEFAULT_PERMISSION_CLASSES = [IsAuthenticated]`, so DRF returns 403 before `get_user`'s `if not request.user.is_authenticated:` can execute. Adding `# pragma: no cover` is prohibited as an artificial exclusion, so we defended it transparently as dead code (`DEF-08`).
8. **Q: Explain MCC vs. MC/DC using Decision D1 (`Admin.is_edit_locked() and not manager`).**  
   A: MCC tests all $2^2 = 4$ truth combinations (`TT, TF, FT, FF`). MC/DC requires showing each condition independently flips the outcome while others stay fixed: `C1` pair `(TF, FF)` and `C2` pair `(TF, TT)`.
9. **Q: Explain your 3-condition MCC & MC/DC on Decision D2 (`complete_transfer` authorization).**  
   A: $C_1 = \text{is\_manager}, C_2 = \text{cancel}, C_3 = \text{is\_own\_user}$ has $2^3 = 8$ feasible combinations; unique-cause MC/DC pairs are `C1: (FTF, TTF)`, `C2: (FFT, FTT)`, `C3: (FTF, FTT)`.
10. **Q: Why are 4 combinations of Decision D4 (`sanitize_price`) infeasible?**  
    A: `None` cannot satisfy `isinstance(value, str)`, and Python's short-circuit `and` never evaluates `value.strip() == ""` when `isinstance(value, str)` is `False`.
11. **Q: Why is 100% branch coverage NOT sufficient for MC/DC?**  
    A: For `A and B`, just two tests (`TT` and `FF`) give 100% branch coverage without proving `A` or `B` independently affects the outcome.
12. **Q: What is your mutation score formula?**  
    A: $\text{Mutation Score} = \frac{\text{Killed} + \text{Timeout}}{\text{Total Non-Equivalent Mutants}} \times 100\%$ (we also report raw score over all mutants transparently).
13. **Q: Describe your 3 custom business-rule mutation operators.**  
    A: `CUSTOM_BR01_BoundaryFlip` (flips `<= 0` / `< qty` / `gte`), `CUSTOM_BR02_AuthGateInversion` (inverts `edit_lock and not manager`, `not is_manager`, `shop_user != request.user`), and `CUSTOM_BR03_StateGuardRemoval` (disables `if xfer_item.ordered:` or flips `ordered=True/False`).
14. **Q: What is an equivalent mutant? Give an example from this project.**  
    A: A syntactic mutation that preserves identical observable program behavior (e.g., changing `logger.debug("...")` message text when debug logs are not part of the API contract).
15. **Q: How did surviving mutants improve your unit test suite?**  
    A: Initial survivors revealed weak assertions (e.g., checking only `status_code == 200` on search/sort/app_config/success detail messages without asserting response payload ordering or exact fields). Adding targeted assertions in `test_mutation_killers.py` killed all killable survivors.
16. **Q: Why are `continue-on-error` and `|| true` forbidden in `.github/workflows/sqe-ci.yml`?**  
    A: They mask failures and allow broken code to bypass quality gates. Only artifact upload uses `if: always()`, which never alters the job's failed exit code.
17. **Q: How does your CI pipeline block deployment when a quality gate fails?**  
    A: `deploy-demo` declares `needs: [quality-gate]` and `if: ${{ success() }}`, so any unit, coverage (`--cov-fail-under=99`), API, Playwright, or mutation (`--min-score 85.0`) failure blocks it.
18. **Q: Explain the difference between a blocked demonstration PR and a documented fix PR.**  
    A: The blocked PR intentionally introduces a clearly labeled business-rule regression to prove CI rejects it; the documented fix PR resolves a genuine upstream defect (`DEF-01`), failing before the fix and passing after.
19. **Q: What does SonarQube's Cognitive Complexity measure vs. Cyclomatic Complexity?**  
    A: Cyclomatic Complexity counts linearly independent paths; Cognitive Complexity penalizes nested control structures and readability breaks to reflect human comprehension effort.
20. **Q: Walk through UC-01 and UC-02 main, alternative, and exception flows.**  
    A: UC-01 covers requesting/amending a pending transfer (main), amending qty (alt1), searching SKU first (alt2), over-stock rejection (exc1), and maintenance lock disablement (exc2). UC-02 covers submitting single (main), batch (alt1), refresh persistence (alt2), empty submit alert (exc1), and post-submit amend rejection (exc2).

### Area 2 — Member 2: Abdullah Mohzar (24I-3124)
*(API & Integration Testing, EP, 3-pt BVA, Decision Tables, State Transitions, OpenAPI Spec, Automated Generator, UC-03 & UC-04)*

21. **Q: What persistent records link WF-01 and WF-02?**  
    A: `Item` (warehouse stock), `TransferItem` (transfer state & quantity), and `ShopItem` (shop stock). WF-01 creates/submits `TransferItem` validated against `Item.quantity`; WF-02 dispatches/cancels `TransferItem` and atomically updates `Item.quantity` and `ShopItem.quantity`.
22. **Q: Why did you use `pytest + requests` against `live_server` instead of mocking HTTP?**  
    A: Real HTTP requests over TCP verify Django routing, CSRF middleware, session cookies, DRF authentication, serialization, and SQLite persistence end-to-end.
23. **Q: Explain Equivalence Partitioning and your single-fault negative rule.**  
    A: Inputs are partitioned into valid and invalid classes; each negative test mutates exactly ONE field to an invalid class while keeping all other fields at valid baseline values so failures unambiguously pinpoint the tested class.
24. **Q: What are the 3-point BVA values for `transfer_quantity` (`minimum: 1, maximum: 50`)?**  
    A: Lower boundary: `0` (invalid), `1` (valid), `2` (valid). Upper boundary: `49` (valid), `50` (valid), `51` (invalid).
25. **Q: How does your OpenAPI generator avoid hardcoding endpoint values?**  
    A: `generator.py` resolves `$ref` schemas dynamically, reads `type`, `required`, `nullable`, `minimum`, `maximum`, `minLength`, `maxLength`, `enum`, and `pattern` directly from any OpenAPI 3.0 YAML file.
26. **Q: How do your API tests consume the generator's output?**  
    A: `tests/team/api/test_openapi_generated_api.py` loads `test-data/generated/generated_test_cases.json` and passes every generated case into `@pytest.mark.parametrize`.
27. **Q: What happened when you changed two constraints in `openapi/modified-openapi.yaml`?**  
    A: `transfer_quantity.minimum` (`1->2`) shifted 3-pt BVA to `(1, 2, 3)` and `sku.maxLength` (`100->20`) generated a 21-char invalid SKU. Against unmodified Django code, those contract tests fail — proving drift detection without claiming spec edits modify app code.
28. **Q: Which constraints cannot be derived from OpenAPI alone?**  
    A: Stateful database/business-rule constraints such as dynamic `Item.quantity` sufficiency, `Admin.edit_lock`, `TransferItem.ordered` state, and group permissions — handled by stateful fixtures.
29. **Q: Walk through your `TransferItem` state model.**  
    A: `NoTransfer -> Pending (ordered=False) -> Submitted (ordered=True) -> Dispatched` or `Cancelled` (terminal). Every allowed transition and ≥1 disallowed transition per state (e.g., `Submitted -> Amend`, `NoTransfer -> Submit`, `Cancelled -> Cancel`) are tested with DB read-back.
30. **Q: Explain `DEF-01` (Critical) and its root cause.**  
    A: `POST /api/complete-transfer/` (`cancel=false`) calls `TransferItem.objects.filter(...).delete()` after decrementing `Item.quantity` without checking if an `ordered=True` row existed, allowing repeated dispatch to double-deduct stock.
31. **Q: Explain `DEF-02` (High) and why UI-only testing missed it.**  
    A: `POST /api/transfer/` uses `Item.objects.get(sku=sku)` without `is_active=True`, allowing transfers of soft-deleted SKUs. The UI hides inactive items via `GET /api/items/`, so only direct API testing exposed it.
32. **Q: Explain `DEF-03` (High).**  
    A: `POST /api/complete-transfer/` (`cancel=true`) checks `shop_user == request.user` for non-managers, but never checks `ordered=False`, allowing API cancellation of submitted transfers despite `README.md` and the disabled UI button.
33. **Q: Explain `DEF-04` (Medium) found by your OpenAPI enum test.**  
    A: Passing an invalid `ordering` value to `GET /api/items/?ordering=...` reaches `Lower(ordering)` and raises an unhandled Django `FieldError` (HTTP 500) instead of `400 Bad Request`.
34. **Q: How do you verify no duplicate records or corruption occur on rejected operations?**  
    A: Every negative API and integration test reads back `Item.quantity`, `ShopItem`, and `TransferItem` from SQLite/API after rejection and asserts exact equality with pre-test values.
35. **Q: How do you avoid double-counting test cases across techniques?**  
    A: Each executable pytest item is counted exactly once within its test level (`50` unit + `5` generator + `117` API + `5` integration + `30` E2E + `4` security + `2` usability/keyboard + `1` recovery), even when one test validates multiple techniques.
36. **Q: What is your API coverage across endpoints, methods, parameters, and status codes?**  
    A: 11/11 endpoints (100%), 4/4 HTTP methods (100%), 13/13 inputs (100%), 6/6 status codes (100%), 110/110 generated EP/BVA cases (100%).
37. **Q: How does `test_generator.py` verify the generator itself?**  
    A: Five dedicated tests assert determinism, exact 3-pt BVA derivation, single-field mutation in negative payloads, query enum/string handling, and dynamic adaptation to `modified-openapi.yaml`.
38. **Q: Why did you use `@pytest.mark.xfail(strict=True)` for open upstream defects?**  
    A: `strict=True` ensures the test actually fails against the buggy baseline (proving the defect exists without weakening assertions) and immediately alerts us if the bug gets fixed.
39. **Q: Walk through UC-03 and UC-04 flows.**  
    A: UC-03 tests manager dispatch (main), adjusting qty before dispatch (alt1), dispatch under maintenance mode (alt2), over-stock rejection (exc1), and zero-qty rejection (exc2). UC-04 tests shop self-cancel (main), manager cancel (alt1), re-request after cancel (alt2), disabled Cancel button after submit (exc1), and cross-shop isolation (exc2).
40. **Q: How does your RTM prove bidirectional traceability?**  
    A: Forward: every `FR-01`..`FR-12` maps to business rules, risks, executable test IDs, defects, and evidence. Backward: every test case and defect traces back to its originating FR and risk.

### Area 3 — Member 3: Taaha Urfan (24I-3083)
*(Use Cases, Playwright E2E, Usability & Keyboard Nav, Lighthouse & axe-core, Defensive Security, k6 Performance, Failure & Recovery, UC-05 & UC-06)*

41. **Q: How many Playwright E2E use-case flows did you automate and what does each assert?**  
    A: 30 distinct flows across 6 use cases (5 per UC: 1 main, 2 alt, 2 exc). Each logs in with synthetic accounts, interacts via stable selectors, asserts visible UI changes/alerts, and reads back persisted SQLite records.
42. **Q: Explain your WF-01 automated usability error-recovery test.**  
    A: `test_usability_wf01_error_recovery_and_submission` enters `999` (>50 stock), verifies the alert explains `"Not enough stock to transfer"`, corrects the input to `5`, submits the request, and verifies `ordered=True` in DB and UI.
43. **Q: Explain your WF-02 keyboard-only navigation test.**  
    A: `test_usability_wf02_keyboard_only_login_and_dispatch` navigates `/accounts/login/` using only `Tab`, `Shift+Tab`, and `Enter`, asserting `document.activeElement` reaches `username -> password -> submit` in exact order, logs in, focuses `#dispatchButton-SKU-KB-001`, presses `Enter`, and verifies stock deduction.
44. **Q: What genuine accessibility issues did Lighthouse and axe-core find on `/accounts/login/`?**  
    A: 4 axe-core violations (7 nodes) including **critical** WCAG 4.1.2 `label` (inputs lacked `id="username"` / `id="password"` for `<label for>`), missing `<main>`, missing `<h1>`, and content outside landmarks; Lighthouse A11y=84, SEO=90 (missing `<meta name="description">`).
45. **Q: What were the before-and-after accessibility results after fixing `login.html`?**  
    A: axe-core violations dropped from **4 rules (7 nodes) -> 0 rules (0 nodes)**; Lighthouse Accessibility rose **84 -> 100 (+16)** and SEO rose **90 -> 100 (+10)**, with Best Practices at **100**.
46. **Q: How did you avoid double-counting issues found by both Lighthouse and axe-core?**  
    A: Lighthouse internally uses axe-core rules; we deduplicated overlapping findings (e.g., `label`, `landmark-one-main`) into a single consolidated issue table with element, WCAG impact, and root cause.
47. **Q: Describe the 6 RBAC security decisions verified via Playwright.**  
    A: 1) Shop1 transfer allowed (200); 2) Shop1 dispatch denied (403, stock unchanged); 3) Shop1 item creation denied (403); 4) Shop1 maintenance lock toggle denied (403); 5) Shop2 IDOR cancel of Shop1's transfer denied (403, transfer intact); 6) Manager dispatch allowed (200) & manager shop-transfer denied (403).
48. **Q: How did you ensure OWASP ZAP ran strictly in passive mode?**  
    A: Launched ZAP daemon with `-config scanner.attackOnStart=false`, routed normal Playwright WF-01 & WF-02 traffic through `127.0.0.1:8089`, waited for `pscan/view/recordsToScan == 0`, and never invoked active scan, spider attack, or fuzzing.
49. **Q: Which security controls did you corroborate in source code?**  
    A: 1) Session/CSRF cookie flags & HTTPS/HSTS hardening in `ssm/settings.py:25-33` (`SESSION_COOKIE_HTTPONLY=True`, `SECURE_CONTENT_TYPE_NOSNIFF=True`, `SESSION_COOKIE_SECURE = not DEBUG`); 2) Content-Security-Policy header (`ssm/middleware.py` & `settings.py:40-51`); 3) Role/IDOR guards in `stock_manager/views.py:429-443`; 4) Brute-force lockout via `django-axes`.
50. **Q: What did `pip-audit` find and how do you distinguish app impact from build-tool warnings?**  
    A: Zero vulnerabilities in Django 6.1.3, DRF 3.18.3, or any runtime app dependency; 6 advisories only in `pip 24.2` (build tool, fixed in `pip >= 26.2`), which is not imported or exposed at runtime.
51. **Q: What operation and targets did you set BEFORE running Grafana k6 OSS?**  
    A: Authenticated `GET /api/items/?page=1&page_size=25` (used by both WF-01 and WF-02). Targets set pre-execution: **p95 ≤ 500 ms** and **unexpected failure rate < 1%** across 4 runs (2×1 VU, 2×5 VUs, 60s steady-state each, DB reset between runs).
52. **Q: Why did you choose `p95 ≤ 500 ms` instead of average response time?**  
    A: Averages hide tail latency spikes; `p95 ≤ 500 ms` guarantees 95% of stock queries feel responsive (<0.5s) while tolerating occasional SQLite read jitter under local development `runserver`.
53. **Q: Explain your controlled failure-and-recovery test (`test_failure_recovery.py`).**  
    A: Injects `django.db.utils.OperationalError` on `ShopItem.objects.get_or_create` inside `transaction.atomic()` AFTER `Item.quantity` has been decremented. Verifies HTTP 400 failure, verifies SQLite rolled back `Item.quantity` to 50 with zero partial writes, restores DB, retries dispatch, and verifies exact final state (Item=40, ShopItem=10, 0 duplicates).
54. **Q: Walk through your 5×5 Risk Register and how risk scores drove testing depth.**  
    A: Critical risks (15–25: R-01 Stock Oversell=20, R-03 State Machine=16, R-02 RBAC/IDOR=15, R-05 Partial Writes=15) received 100% branch, MCC/MC/DC, custom mutation operators, state tests, RBAC, and recovery tests. Medium risks (R-08=8) received `pip-audit` + passive scan.
55. **Q: What are your three primary measurable release criteria?**  
    A: RC-01: 100% functional tests executed & 0 unresolved Critical defects; RC-02: 100% reachable stmt/branch coverage & ≥85% mutation score; RC-03: 0 High RBAC/IDOR failures & k6 p95 ≤ 500 ms with <1% failures.
56. **Q: Explain your GQM metrics (Defect Density, Requirements Coverage, Defect Reopen Rate).**  
    A: Defect Density = Confirmed Defects / KLOC of `stock_manager`; Requirements Coverage = Tested FRs / Total FRs × 100 (12/12 = 100%); Defect Reopen Rate = Reopened / Resolved × 100 (0% on resolved defects DEF-01 & DEF-06, or N/A if 0 resolved).
57. **Q: Why is a HOLD recommendation sometimes better than forcing RELEASE?**  
    A: Release decisions must be strictly evidence-based against pre-execution exit criteria. On the unmodified upstream baseline, DEF-01 (Critical) violates RC-01 -> **HOLD**; only after DEF-01 is fixed and verified (with open High defects DEF-02/DEF-03 assessed for residual risk) can a conditional release be considered.
58. **Q: Explain your PERT three-point estimation formula.**  
    A: $E = (O + 4M + P) / 6$, weighting the most likely estimate 4× to account for uncertainty, then comparing actual recorded effort against $E$ to compute variance and % deviation.
59. **Q: Walk through UC-05 and UC-06 flows.**  
    A: UC-05 tests manager Add Item (main), inline qty edit (alt1), soft-delete (alt2), invalid 3-dp price alert (exc1), and duplicate active SKU alert (exc2). UC-06 tests toggling maintenance mode ON/OFF (main), shop user seeing maintenance banner (alt1), logout/role switch (alt2), invalid login rejection (exc1), and unauthenticated redirect (exc2).
60. **Q: How did your team ensure academic integrity and transparent AI disclosure?**  
    A: Every AI-assisted step, prompt, generated artifact, and agent verification is logged in `AI_USE_RECORD.md`, upstream code is tagged `sqe-upstream-baseline`, no results were fabricated, and every member reviews, reruns, and commits their own owned area.
