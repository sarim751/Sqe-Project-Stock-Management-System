"""
Verification tests for the original OpenAPI 3.0 Test Data Generator (Phase 8.3).
"""
from pathlib import Path
import json
import pytest

from generators.test_data_generator.generator import generate_from_openapi


pytestmark = [pytest.mark.generator]

REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
ORIG_SPEC = REPO_ROOT / "openapi" / "openapi.yaml"
MOD_SPEC = REPO_ROOT / "openapi" / "modified-openapi.yaml"


def _find_endpoint(data: dict, op_id: str) -> dict:
    for ep in data["endpoints"]:
        if ep["operation_id"] == op_id:
            return ep
    raise AssertionError(f"Operation {op_id} not found")


def test_generator_parses_openapi_spec_and_is_deterministic():
    run1 = generate_from_openapi(ORIG_SPEC)
    run2 = generate_from_openapi(ORIG_SPEC)
    assert run1 == run2
    assert run1["summary"]["total_cases"] > 50
    assert run1["summary"]["valid_cases"] > 0
    assert run1["summary"]["invalid_cases"] > 0


def test_generator_derives_three_point_bva_for_transfer_quantity():
    data = generate_from_openapi(ORIG_SPEC)
    ep = _find_endpoint(data, "createOrAmendTransfer")
    qty_cases = {
        tc["label"]: (tc["payload"]["transfer_quantity"], tc["valid"])
        for tc in ep["test_cases"]
        if tc["field"] == "transfer_quantity" and tc["technique"] == "BVA-3pt"
    }
    # From openapi.yaml: minimum=1, maximum=50
    assert qty_cases["below_min"] == (0, False)
    assert qty_cases["at_min"] == (1, True)
    assert qty_cases["above_min"] == (2, True)
    assert qty_cases["below_max"] == (49, True)
    assert qty_cases["at_max"] == (50, True)
    assert qty_cases["above_max"] == (51, False)


def test_negative_payloads_mutate_only_one_field():
    data = generate_from_openapi(ORIG_SPEC)
    for ep in data["endpoints"]:
        baseline = ep["baseline_payload"]
        if not baseline:
            continue
        for tc in ep["test_cases"]:
            if tc["target"] != "body" or tc["valid"]:
                continue
            payload = tc["payload"]
            target_field = tc["field"]
            for key, val in baseline.items():
                if key == target_field:
                    continue
                assert payload.get(key) == val, (
                    f"Negative case {tc['case_id']} altered unrelated field {key}"
                )


def test_generator_derives_query_enum_and_string_ep_cases():
    data = generate_from_openapi(ORIG_SPEC)
    ep = _find_endpoint(data, "listItems")
    labels = {tc["label"] for tc in ep["test_cases"]}
    assert "enum_invalid" in labels
    assert "enum_valid_0" in labels
    assert "below_minLength" in labels


def test_generator_adapts_dynamically_to_modified_spec():
    orig = generate_from_openapi(ORIG_SPEC)
    mod = generate_from_openapi(MOD_SPEC)

    orig_xfer = _find_endpoint(orig, "createOrAmendTransfer")
    mod_xfer = _find_endpoint(mod, "createOrAmendTransfer")

    orig_min = {
        tc["label"]: tc["payload"]["transfer_quantity"]
        for tc in orig_xfer["test_cases"]
        if tc["field"] == "transfer_quantity" and tc["label"] in {"below_min", "at_min", "above_min"}
    }
    mod_min = {
        tc["label"]: tc["payload"]["transfer_quantity"]
        for tc in mod_xfer["test_cases"]
        if tc["field"] == "transfer_quantity" and tc["label"] in {"below_min", "at_min", "above_min"}
    }
    assert orig_min == {"below_min": 0, "at_min": 1, "above_min": 2}
    assert mod_min == {"below_min": 1, "at_min": 2, "above_min": 3}

    mod_item = _find_endpoint(mod, "createItem")
    sku_max = next(
        tc for tc in mod_item["test_cases"]
        if tc["field"] == "sku" and tc["label"] == "above_maxLength"
    )
    assert len(sku_max["payload"]["sku"]) == 21  # maxLength changed 100 -> 20
    qty_max = next(
        tc for tc in mod_item["test_cases"]
        if tc["field"] == "quantity" and tc["label"] == "above_max"
    )
    assert qty_max["payload"]["quantity"] == 501  # maximum changed 10000 -> 500
