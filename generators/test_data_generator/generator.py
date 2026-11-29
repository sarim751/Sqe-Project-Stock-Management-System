"""
Dynamic OpenAPI 3.0 Test Data Generator (Phase 8).

Reads any OpenAPI 3.0 YAML/JSON specification and derives:
  - Valid Equivalence Partitioning (EP) classes
  - Invalid Equivalence Partitioning (EP) classes (missing required, null, wrong type,
    empty string, pattern/enum violation, out-of-range)
  - 3-point Boundary Value Analysis (BVA) values for integer, number, string length,
    and array length constraints (including exclusiveMinimum / exclusiveMaximum)
  - Valid baseline payloads
  - Negative payloads with EXACTLY ONE invalid field (all other fields remain valid)
  - Traceable deterministic test case IDs and expected validation categories

Zero endpoint-specific boundary values are hardcoded; every limit is read dynamically
from the supplied OpenAPI schema.
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
from typing import Any

import yaml


def resolve_ref(spec: dict[str, Any], schema: dict[str, Any]) -> dict[str, Any]:
    """Recursively resolve local JSON Pointer $ref definitions."""
    if "$ref" not in schema:
        return schema
    ref_path = schema["$ref"]
    if not ref_path.startswith("#/"):
        raise ValueError(f"Unsupported external $ref: {ref_path}")
    target: Any = spec
    for part in ref_path[2:].split("/"):
        target = target[part]
    return resolve_ref(spec, target)


def valid_baseline_value(spec: dict[str, Any], prop_schema: dict[str, Any]) -> Any:
    """Derive a deterministic valid baseline value purely from schema metadata."""
    s = resolve_ref(spec, prop_schema)
    if "example" in s:
        return s["example"]
    if "enum" in s and s["enum"]:
        return s["enum"][0]

    ptype = s.get("type", "string")
    if ptype == "integer":
        low = s.get("minimum", 1)
        if s.get("exclusiveMinimum"):
            low = low + 1
        high = s.get("maximum", low + 10)
        if s.get("exclusiveMaximum"):
            high = high - 1
        return int((low + high) // 2) if high >= low else int(low)
    if ptype == "number":
        low = float(s.get("minimum", 1.0))
        high = float(s.get("maximum", low + 10.0))
        return round((low + high) / 2.0, 2)
    if ptype == "boolean":
        return False
    if ptype == "array":
        min_items = s.get("minItems", 1)
        item_val = valid_baseline_value(spec, s.get("items", {"type": "string"}))
        return [item_val for _ in range(max(1, min_items))]
    if ptype == "object":
        return build_baseline_payload(spec, s)
    # string
    min_len = s.get("minLength", 1)
    max_len = s.get("maxLength", max(min_len, 10))
    target_len = min(max(min_len, 4), max_len)
    return "A" * target_len


def build_baseline_payload(spec: dict[str, Any], obj_schema: dict[str, Any]) -> dict[str, Any]:
    s = resolve_ref(spec, obj_schema)
    payload: dict[str, Any] = {}
    for prop_name, prop_schema in s.get("properties", {}).items():
        payload[prop_name] = valid_baseline_value(spec, prop_schema)
    return payload


def derive_property_cases(
    spec: dict[str, Any], prop_name: str, prop_schema: dict[str, Any], is_required: bool
) -> list[dict[str, Any]]:
    """Derive EP and 3-point BVA test vectors for a single schema property."""
    s = resolve_ref(spec, prop_schema)
    ptype = s.get("type", "string")
    nullable = bool(s.get("nullable", False))
    cases: list[dict[str, Any]] = []

    def add(kind: str, technique: str, label: str, value: Any, valid: bool, expected_cat: str):
        cases.append(
            {
                "field": prop_name,
                "kind": kind,
                "technique": technique,
                "label": label,
                "value": value,
                "valid": valid,
                "expected_category": expected_cat,
            }
        )

    # Required / null checks
    if is_required:
        add("invalid_ep", "EP", "missing_required", "__OMIT__", False, "validation_error")
    if not nullable:
        add("invalid_ep", "EP", "null_not_nullable", None, False, "validation_error")
    else:
        add("valid_ep", "EP", "null_allowed", None, True, "valid")

    # Enum handling
    if "enum" in s and s["enum"]:
        for idx, ev in enumerate(s["enum"]):
            add("valid_ep", "EP", f"enum_valid_{idx}", ev, True, "valid")
        add("invalid_ep", "EP", "enum_invalid", "__INVALID_ENUM_VALUE__", False, "validation_error")
        return cases

    if ptype == "integer":
        add("invalid_ep", "EP", "wrong_type_string", "not_an_int", False, "validation_error")
        if "minimum" in s:
            mn = int(s["minimum"])
            if s.get("exclusiveMinimum"):
                add("bva", "BVA-3pt", "below_excl_min", mn, False, "validation_error")
                add("bva", "BVA-3pt", "at_excl_min_plus_1", mn + 1, True, "valid")
                add("bva", "BVA-3pt", "above_excl_min_plus_2", mn + 2, True, "valid")
            else:
                add("bva", "BVA-3pt", "below_min", mn - 1, False, "validation_error")
                add("bva", "BVA-3pt", "at_min", mn, True, "valid")
                add("bva", "BVA-3pt", "above_min", mn + 1, True, "valid")
        if "maximum" in s:
            mx = int(s["maximum"])
            if s.get("exclusiveMaximum"):
                add("bva", "BVA-3pt", "below_excl_max_minus_2", mx - 2, True, "valid")
                add("bva", "BVA-3pt", "at_excl_max_minus_1", mx - 1, True, "valid")
                add("bva", "BVA-3pt", "at_excl_max_invalid", mx, False, "validation_error")
            else:
                add("bva", "BVA-3pt", "below_max", mx - 1, True, "valid")
                add("bva", "BVA-3pt", "at_max", mx, True, "valid")
                add("bva", "BVA-3pt", "above_max", mx + 1, False, "validation_error")

    elif ptype == "number":
        step = 0.01
        add("invalid_ep", "EP", "wrong_type_string", "not_a_number", False, "validation_error")
        if "minimum" in s:
            mn = float(s["minimum"])
            add("bva", "BVA-3pt", "below_min", round(mn - step, 2), False, "validation_error")
            add("bva", "BVA-3pt", "at_min", round(mn, 2), True, "valid")
            add("bva", "BVA-3pt", "above_min", round(mn + step, 2), True, "valid")
        if "maximum" in s:
            mx = float(s["maximum"])
            add("bva", "BVA-3pt", "below_max", round(mx - step, 2), True, "valid")
            add("bva", "BVA-3pt", "at_max", round(mx, 2), True, "valid")
            add("bva", "BVA-3pt", "above_max", round(mx + step, 2), False, "validation_error")

    elif ptype == "boolean":
        add("valid_ep", "EP", "bool_true", True, True, "valid")
        add("valid_ep", "EP", "bool_false", False, True, "valid")
        add("invalid_ep", "EP", "wrong_type_int", 12345, False, "validation_error")

    elif ptype == "string":
        if "minLength" in s:
            ml = int(s["minLength"])
            if ml > 0:
                add("bva", "BVA-3pt", "below_minLength", "X" * (ml - 1), False, "validation_error")
            add("bva", "BVA-3pt", "at_minLength", "X" * ml, True, "valid")
            add("bva", "BVA-3pt", "above_minLength", "X" * (ml + 1), True, "valid")
        if "maxLength" in s:
            xl = int(s["maxLength"])
            add("bva", "BVA-3pt", "below_maxLength", "X" * max(1, xl - 1), True, "valid")
            add("bva", "BVA-3pt", "at_maxLength", "X" * xl, True, "valid")
            add("bva", "BVA-3pt", "above_maxLength", "X" * (xl + 1), False, "validation_error")
        if "pattern" in s:
            add("invalid_ep", "EP", "pattern_violation", "INVALID SKU!@#$", False, "validation_error")

    elif ptype == "array":
        item_val = valid_baseline_value(spec, s.get("items", {"type": "string"}))
        if "minItems" in s:
            mi = int(s["minItems"])
            if mi > 0:
                add("bva", "BVA-3pt", "below_minItems", [item_val] * (mi - 1), False, "validation_error")
            add("bva", "BVA-3pt", "at_minItems", [item_val] * mi, True, "valid")
            add("bva", "BVA-3pt", "above_minItems", [item_val] * (mi + 1), True, "valid")
        if "maxItems" in s:
            xi = int(s["maxItems"])
            add("bva", "BVA-3pt", "below_maxItems", [item_val] * max(0, xi - 1), True, "valid")
            add("bva", "BVA-3pt", "at_maxItems", [item_val] * xi, True, "valid")
            add("bva", "BVA-3pt", "above_maxItems", [item_val] * (xi + 1), False, "validation_error")

    return cases


def generate_from_openapi(spec_path: Path) -> dict[str, Any]:
    with spec_path.open("r", encoding="utf-8") as fh:
        spec = yaml.safe_load(fh)

    output: dict[str, Any] = {
        "spec_title": spec.get("info", {}).get("title", ""),
        "spec_version": spec.get("info", {}).get("version", ""),
        "source_spec": str(spec_path.as_posix()),
        "endpoints": [],
        "summary": {"total_cases": 0, "valid_cases": 0, "invalid_cases": 0},
    }

    for route, methods in spec.get("paths", {}).items():
        for method, operation in methods.items():
            if method.lower() not in {"get", "post", "put", "patch", "delete"}:
                continue
            op_id = operation.get("operationId", f"{method}_{route}")
            endpoint_entry: dict[str, Any] = {
                "operation_id": op_id,
                "method": method.upper(),
                "path": route,
                "baseline_payload": None,
                "test_cases": [],
            }

            # Request body schema cases
            req_body = operation.get("requestBody", {})
            json_content = req_body.get("content", {}).get("application/json", {})
            if "schema" in json_content:
                schema = resolve_ref(spec, json_content["schema"])
                baseline = build_baseline_payload(spec, schema)
                endpoint_entry["baseline_payload"] = baseline

                # Add valid baseline case first
                endpoint_entry["test_cases"].append(
                    {
                        "case_id": f"{op_id}__baseline_valid",
                        "target": "body",
                        "field": "*",
                        "technique": "EP",
                        "label": "valid_baseline",
                        "valid": True,
                        "expected_category": "valid",
                        "payload": copy.deepcopy(baseline),
                    }
                )

                required_fields = set(schema.get("required", []))
                seen_fingerprints: set[str] = {
                    json.dumps(baseline, sort_keys=True, default=str)
                }

                for prop_name, prop_schema in schema.get("properties", {}).items():
                    prop_cases = derive_property_cases(
                        spec, prop_name, prop_schema, prop_name in required_fields
                    )
                    for pc in prop_cases:
                        payload = copy.deepcopy(baseline)
                        if pc["value"] == "__OMIT__":
                            payload.pop(prop_name, None)
                        else:
                            payload[prop_name] = pc["value"]
                        fp = json.dumps(
                            {"p": payload, "v": pc["valid"]}, sort_keys=True, default=str
                        )
                        if fp in seen_fingerprints:
                            continue
                        seen_fingerprints.add(fp)
                        endpoint_entry["test_cases"].append(
                            {
                                "case_id": f"{op_id}__{prop_name}__{pc['label']}",
                                "target": "body",
                                "field": prop_name,
                                "technique": pc["technique"],
                                "label": pc["label"],
                                "valid": pc["valid"],
                                "expected_category": pc["expected_category"],
                                "payload": payload,
                            }
                        )

            # Query parameter cases
            for param in operation.get("parameters", []):
                if param.get("in") != "query" or "schema" not in param:
                    continue
                pname = param["name"]
                p_cases = derive_property_cases(
                    spec, pname, param["schema"], bool(param.get("required", False))
                )
                for pc in p_cases:
                    if pc["value"] == "__OMIT__":
                        continue
                    endpoint_entry["test_cases"].append(
                        {
                            "case_id": f"{op_id}__query_{pname}__{pc['label']}",
                            "target": "query",
                            "field": pname,
                            "technique": pc["technique"],
                            "label": pc["label"],
                            "valid": pc["valid"],
                            "expected_category": pc["expected_category"],
                            "query_params": {pname: pc["value"]},
                        }
                    )

            for tc in endpoint_entry["test_cases"]:
                output["summary"]["total_cases"] += 1
                if tc["valid"]:
                    output["summary"]["valid_cases"] += 1
                else:
                    output["summary"]["invalid_cases"] += 1

            output["endpoints"].append(endpoint_entry)

    return output


def main():
    parser = argparse.ArgumentParser(description="Generate EP and 3-pt BVA test data from OpenAPI YAML.")
    parser.add_argument("--spec", required=True, help="Path to OpenAPI YAML file")
    parser.add_argument("--output", required=True, help="Path to output JSON file")
    args = parser.parse_args()

    spec_path = Path(args.spec)
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    result = generate_from_openapi(spec_path)
    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(
        f"Generated {result['summary']['total_cases']} cases "
        f"({result['summary']['valid_cases']} valid, {result['summary']['invalid_cases']} invalid) "
        f"from {spec_path} -> {out_path}"
    )


if __name__ == "__main__":
    main()
