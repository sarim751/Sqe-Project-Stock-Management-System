# Phase 8 — Automated OpenAPI Test Data Generation & Spec-Change Demonstration

**Owned By**: Member 2 — Abdullah Mohzar (24I-3124)  
**OpenAPI Spec**: `openapi/openapi.yaml` (3.0.3) | **Modified Demo Spec**: `openapi/modified-openapi.yaml`  
**Generator Source**: `generators/test_data_generator/generator.py`  
**Generator Verification Tests**: `tests/team/generator/test_generator.py` (`5/5 PASSED`)

---

## 1. Generator Architecture

`generators/test_data_generator/generator.py` parses any valid OpenAPI 3.0 YAML specification dynamically (zero hardcoded endpoint bounds) and derives:
- **Valid Baseline Payloads** from schema `example`, `enum`, or constraint midpoints.
- **Valid & Invalid Equivalence Classes (EP)**: missing required fields (`__OMIT__`), `null` on non-nullable fields, wrong data types, invalid enums, pattern violations.
- **3-Point Boundary Value Analysis (BVA)**:
  - Integers: `min-1, min, min+1` and `max-1, max, max+1` (plus `exclusiveMinimum` / `exclusiveMaximum`).
  - Numbers: `min-0.01, min, min+0.01` and `max-0.01, max, max+0.01`.
  - Strings: `minLength-1, minLength, minLength+1` and `maxLength-1, maxLength, maxLength+1`.
  - Arrays: `minItems-1..minItems+1` and `maxItems-1..maxItems+1`.
- **Single-Fault Negative Payloads**: Every invalid payload mutates **exactly one field** while preserving valid baseline values for all other fields (verified by `test_negative_payloads_mutate_only_one_field`).
- **Direct API Consumption**: `tests/team/api/test_openapi_generated_api.py` loads `test-data/generated/generated_test_cases.json` directly via `@pytest.mark.parametrize`.

*(Note: Database-aware business rules such as dynamic warehouse `Item.quantity` sufficiency, `Admin.edit_lock` state, and `TransferItem.ordered` transitions require stateful test fixtures and are tested alongside generated schema payloads.)*

---

## 2. Specification Change Demonstration (Phase 8.4)

Two real constraints were modified in `openapi/modified-openapi.yaml` relative to `openapi/openapi.yaml`:

| Constraint | Original (`openapi/openapi.yaml`) | Modified (`openapi/modified-openapi.yaml`) | Original Generated 3-pt BVA | Updated Generated 3-pt BVA | Expected Behavior Change & CI Impact |
|---|---|---|---|---|---|
| `TransferRequest.transfer_quantity.minimum` | `minimum: 1` | `minimum: 2` | `0` (invalid), `1` (valid), `2` (valid) | `1` (**invalid**), `2` (valid), `3` (valid) | `transfer_quantity = 1` shifts from **valid -> invalid**. Against unmodified upstream app (`views.py` still accepts `1`), API test `createOrAmendTransfer__transfer_quantity__below_min` will **FAIL** (`200 != 400/404`), blocking CI until either code or contract is aligned. |
| `ItemCreateRequest.sku.maxLength` & `quantity.maximum` | `maxLength: 100`, `maximum: 10000` | `maxLength: 20`, `maximum: 500` | SKU len `99/100/101`; Qty `9999/10000/10001` | SKU len `19/20/21`; Qty `499/500/501` | 21-char SKU becomes **invalid** (`above_maxLength`). Because `Item.sku` DB column allows `max_length=100`, upstream returns `201` instead of `400`, failing contract test `createItem__sku__above_maxLength` in CI. |

> [!NOTE]
> **Contract vs. Implementation Distinction**: Modifying `openapi/openapi.yaml` updates the **API contract and generated test cases**, NOT the upstream Django application. When contract tests fail after a spec change, that proves the automated generator and CI pipeline immediately detect contract-vs-implementation drift.

---

## 3. Viva Live Regeneration Command

An examiner can supply any modified OpenAPI YAML file and immediately regenerate test data without editing a single line of code:

```powershell
.\.venv\Scripts\python.exe generators\test_data_generator\generator.py --spec openapi\modified-openapi.yaml --output test-data\modified\generated_test_cases.json
.\.venv\Scripts\pytest.exe -c pytest.team.ini tests/team/generator
```
