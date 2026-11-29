# Phase 6 — White-Box Unit Testing, Coverage, MCC & MC/DC Report

**Owned By**: Member 1 — Muhammad Sarim Saeed (24I-3069)  
**Framework**: `pytest 9.2.0` + `coverage.py 7.17.5` (`pytest-cov 7.1.0`)  
**Team Test Directory**: `tests/team/unit/` (strictly isolated from upstream `tests/`)  
**Execution Command**:
```powershell
.\.venv\Scripts\pytest.exe -c pytest.team.ini tests/team/unit --cov=stock_manager.models --cov=stock_manager.serializers --cov=stock_manager.views --cov-branch --cov-report=term-missing --cov-report=html:evidence/unit/htmlcov --cov-report=xml:evidence/unit/coverage.xml --cov-report=json:evidence/unit/coverage.json --junitxml=evidence/unit/junit-unit.xml
```

---

## 1. Execution & Coverage Summary (Actual Verified Results)

- **Tests Executed**: `50` distinct unit test cases (`50 passed, 0 failed`, 9.14s)
- **Evidence Artifacts**:
  - Terminal log: `evidence/unit/unit-output.txt`
  - JUnit XML: `evidence/unit/junit-unit.xml`
  - HTML Coverage Report: `evidence/unit/htmlcov/index.html`
  - Cobertura XML (for SonarQube): `evidence/unit/coverage.xml`
  - Machine-Readable JSON: `evidence/unit/coverage.json`

| Module | Statements | Missed Stmts | Statement Coverage | Branches | Missed Branches | Branch Coverage | Combined Coverage |
|---|---:|---:|---:|---:|---:|---:|---:|
| `stock_manager/models.py` | 75 | 0 | **100.00%** | 2 | 0 | **100.00%** | **100%** |
| `stock_manager/serializers.py` | 47 | 0 | **100.00%** | 10 | 0 | **100.00%** | **100%** |
| `stock_manager/views.py` | 310 | 1* | **99.68%** | 100 | 1* | **99.00%** | **99%** |
| **Total In-Scope Business Logic** | **432** | **1*** | **99.77%** | **112** | **1*** | **99.11%** | **99.63%** |
| **Reachable Business Logic** | **431** | **0** | **100.00%** | **111** | **0** | **100.00%** | **100.00%** |

### Uncovered-Code Justification (No Artificial Exclusions Used)
- **Exact Location**: `stock_manager/views.py`, line 249 (`if not request.user.is_authenticated: return Response(..., status=401)` inside `get_user`).
- **Reason**: `ssm/settings.py` lines 91–93 configure `REST_FRAMEWORK["DEFAULT_PERMISSION_CLASSES"] = ["rest_framework.permissions.IsAuthenticated"]`. Because `get_user` is decorated with `@api_view(["GET"])` without `@permission_classes([AllowAny])`, DRF intercepts every unauthenticated HTTP request and returns `403 Forbidden` before `get_user` is invoked.
- **Associated Risk**: Low (dead defensive code; authentication is actually enforced more strictly by DRF's global guard).
- **Attempted Solution**: Tested `GET /auth/user/` unauthenticated (`test_index_and_get_user_and_app_config`), confirming DRF returns `403` and line 249 is genuinely unreachable through Django's URL/DRF dispatch pipeline. No `# pragma: no cover` was added.

---

## 2. Multiple Condition Coverage (MCC) Matrices

### Decision D1 — Maintenance Edit-Lock Gate (`stock_manager/views.py:319`)
Expression: `if Admin.is_edit_locked() and not manager:`  
Atomic conditions: $C_1 = \text{Admin.is\_edit\_locked()}$, $C_2 = \text{manager}$ ($2^2 = 4$ combinations, all 4 feasible).

| Case ID | $C_1$ (`edit_lock`) | $C_2$ (`manager`) | Decision Outcome (`Blocked?`) | Feasible? | Executed Test | Actual Result |
|---|:---:|:---:|:---:|:---:|---|---|
| `D1-MCC-1` | True | True | **False** (Allowed) | Yes | `test_d1_edit_lock_mcc_and_mcdc[D1-MCC-1-...]` | PASS |
| `D1-MCC-2` | True | False | **True** (ValueError) | Yes | `test_d1_edit_lock_mcc_and_mcdc[D1-MCC-2-...]` | PASS |
| `D1-MCC-3` | False | True | **False** (Allowed) | Yes | `test_d1_edit_lock_mcc_and_mcdc[D1-MCC-3-...]` | PASS |
| `D1-MCC-4` | False | False | **False** (Allowed) | Yes | `test_d1_edit_lock_mcc_and_mcdc[D1-MCC-4-...]` | PASS |

### Decision D2 — Complete/Cancel Authorization Gate (`stock_manager/views.py:430-443`)
Combined Boolean expression: $\text{DENY} = (\neg C_1) \land ((\neg C_2) \lor (\neg C_3))$  
Atomic conditions: $C_1 = \text{is\_manager}$, $C_2 = \text{cancel}$, $C_3 = (\text{shop\_user} == \text{request.user})$ ($2^3 = 8$ combinations, all 8 feasible).

| Case ID | $C_1$ (`is_manager`) | $C_2$ (`cancel`) | $C_3$ (`is_own_user`) | Decision (`DENY?`) | HTTP Status | Feasible? | Executed Test | Actual |
|---|:---:|:---:|:---:|:---:|:---:|:---:|---|---|
| `D2-MCC-1` | True | True | False | False (Allow) | 200 | Yes | `test_d2_complete_transfer_auth_mcc_and_mcdc[D2-MCC-1-...]` | PASS |
| `D2-MCC-2` | True | True | True | False (Allow) | 200 | Yes | `test_d2_complete_transfer_auth_mcc_and_mcdc[D2-MCC-2-...]` | PASS |
| `D2-MCC-3` | True | False | False | False (Allow) | 200 | Yes | `test_d2_complete_transfer_auth_mcc_and_mcdc[D2-MCC-3-...]` | PASS |
| `D2-MCC-4` | True | False | True | False (Allow) | 200 | Yes | `test_d2_complete_transfer_auth_mcc_and_mcdc[D2-MCC-4-...]` | PASS |
| `D2-MCC-5` | False | True | False | **True (Deny)** | 403 | Yes | `test_d2_complete_transfer_auth_mcc_and_mcdc[D2-MCC-5-...]` | PASS |
| `D2-MCC-6` | False | True | True | False (Allow) | 200 | Yes | `test_d2_complete_transfer_auth_mcc_and_mcdc[D2-MCC-6-...]` | PASS |
| `D2-MCC-7` | False | False | False | **True (Deny)** | 403 | Yes | `test_d2_complete_transfer_auth_mcc_and_mcdc[D2-MCC-7-...]` | PASS |
| `D2-MCC-8` | False | False | True | **True (Deny)** | 403 | Yes | `test_d2_complete_transfer_auth_mcc_and_mcdc[D2-MCC-8-...]` | PASS |

### Decision D3 — Export Role Authorization (`stock_manager/views.py:505-508`)
Expression: `if not (is_manager or is_shop_user):` ($2^2 = 4$ combinations, all 4 feasible).

| Case ID | $C_1$ (`is_manager`) | $C_2$ (`is_shop_user`) | Decision (`DENY?`) | HTTP Status | Feasible? | Actual |
|---|:---:|:---:|:---:|:---:|:---:|---|
| `D3-MCC-1` | True | True | False (Allow) | 200 | Yes | PASS |
| `D3-MCC-2` | True | False | False (Allow) | 200 | Yes | PASS |
| `D3-MCC-3` | False | True | False (Allow) | 200 | Yes | PASS |
| `D3-MCC-4` | False | False | **True (Deny)** | 403 | Yes | PASS |

### Decision D4 — Price Empty/Null Guard (`stock_manager/utils.py:19`)
Expression: `if value is None or (isinstance(value, str) and value.strip() == ""):` ($2^3 = 8$ combinations; 4 feasible, 4 infeasible due to type mutual exclusion & Python short-circuiting).

| Case ID | $C_1$ (`is None`) | $C_2$ (`isinstance str`) | $C_3$ (`strip == ""`) | Outcome | Feasible? | Justification / Test |
|---|:---:|:---:|:---:|:---:|:---:|---|
| `D4-MCC-1` | True | False | — | True (`0.00`) | Yes | `test_d4_sanitize_price_mcc_and_mcdc[D4-MCC-1-...]` (PASS) |
| `D4-MCC-2` | False | True | True | True (`0.00`) | Yes | `test_d4_sanitize_price_mcc_and_mcdc[D4-MCC-2-...]` (PASS) |
| `D4-MCC-3` | False | True | False | False (`12.50`) | Yes | `test_d4_sanitize_price_mcc_and_mcdc[D4-MCC-3-...]` (PASS) |
| `D4-MCC-4` | False | False | — | False (`12.50`) | Yes | `test_d4_sanitize_price_mcc_and_mcdc[D4-MCC-4-...]` (PASS) |
| Infeasible 1–2 | True | True | T / F | N/A | **No** | `None` can never be an instance of `str` (`C1=T => C2=F`). |
| Infeasible 3–4 | T / F | False | True | N/A | **No** | Short-circuit `and` prevents calling `.strip()` when `isinstance(value, str)` is `False`. |

---

## 3. Modified Condition/Decision Coverage (MC/DC) Independence Pairs

Derived directly from the MCC tables above (unique-cause MC/DC where every other condition is held constant):

| Decision | Condition Tested | Independence Pair (Case IDs) | Condition Values (Pair A vs Pair B) | Other Conditions Held Constant | Decision Flip | Executable Test Link |
|---|---|---|---|---|---|---|
| **D1** | $C_1$ (`edit_lock`) | `(D1-MCC-2, D1-MCC-4)` | `T` vs `F` | $C_2 = \text{False}$ | `True -> False` | `test_d1_edit_lock_mcc_and_mcdc` |
| **D1** | $C_2$ (`manager`) | `(D1-MCC-2, D1-MCC-1)` | `F` vs `T` | $C_1 = \text{True}$ | `True -> False` | `test_d1_edit_lock_mcc_and_mcdc` |
| **D2** | $C_1$ (`is_manager`) | `(D2-MCC-5, D2-MCC-1)` | `F` vs `T` | $C_2 = \text{True}, C_3 = \text{False}$ | `Deny -> Allow` | `test_d2_complete_transfer_auth_mcc_and_mcdc` |
| **D2** | $C_2$ (`cancel`) | `(D2-MCC-8, D2-MCC-6)` | `F` vs `T` | $C_1 = \text{False}, C_3 = \text{True}$ | `Deny -> Allow` | `test_d2_complete_transfer_auth_mcc_and_mcdc` |
| **D2** | $C_3$ (`is_own_user`) | `(D2-MCC-5, D2-MCC-6)` | `F` vs `T` | $C_1 = \text{False}, C_2 = \text{True}$ | `Deny -> Allow` | `test_d2_complete_transfer_auth_mcc_and_mcdc` |
| **D3** | $C_1$ (`is_manager`) | `(D3-MCC-4, D3-MCC-2)` | `F` vs `T` | $C_2 = \text{False}$ | `Deny -> Allow` | `test_d3_export_role_mcc_and_mcdc` |
| **D3** | $C_2$ (`is_shop_user`) | `(D3-MCC-4, D3-MCC-3)` | `F` vs `T` | $C_1 = \text{False}$ | `Deny -> Allow` | `test_d3_export_role_mcc_and_mcdc` |
| **D4** | $C_1$ (`is None`) | `(D4-MCC-1, D4-MCC-4)` | `T` vs `F` | $C_2 = \text{False}$ ($C_3$ short-circuited) | `True -> False` | `test_d4_sanitize_price_mcc_and_mcdc` |
| **D4** | $C_2$ (`isinstance str`) | `(D4-MCC-2, D4-MCC-4)` | `T` vs `F` | $C_1 = \text{False}$ ($C_3$ short-circuited when $C_2=F$) | `True -> False` | `test_d4_sanitize_price_mcc_and_mcdc` |
| **D4** | $C_3$ (`strip == ""`) | `(D4-MCC-2, D4-MCC-3)` | `T` vs `F` | $C_1 = \text{False}, C_2 = \text{True}$ | `True -> False` | `test_d4_sanitize_price_mcc_and_mcdc` |

**Result**: 100% feasible MCC (20/20 feasible combinations) and 100% MC/DC (10/10 atomic conditions with verified independence pairs) achieved and executed.
