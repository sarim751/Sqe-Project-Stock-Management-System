"""
Phase 10 — Reproducible Source-Transformation Mutation Runner with Custom Business-Rule Operators.

Generates and executes:
  - Standard mutation operators (Relational, Arithmetic, Boolean, Constant/Literal, Return/Condition)
  - 3 Custom Business-Rule Mutation Operators derived from BR-01, BR-02, BR-03:
      1. CUSTOM_BR01_BoundaryFlip     (inclusive <-> exclusive stock/quantity bounds)
      2. CUSTOM_BR02_AuthGateInversion (edit_lock / role / IDOR authorization reversal)
      3. CUSTOM_BR03_StateGuardRemoval (TransferItem.ordered state-transition guard removal)

Each mutant is applied atomically to a target source file, tested against the specified
team pytest suite, and guaranteed to be restored in a finally block.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from dataclasses import dataclass, asdict
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent.parent


@dataclass
class Mutant:
    mutant_id: str
    operator: str
    is_custom: bool
    business_rule: str
    file_path: str
    line_number: int
    original_line: str
    mutated_line: str
    status: str = "PENDING"
    duration_s: float = 0.0


def _collect_mutants() -> list[Mutant]:
    """Scan target business-rule files and build a deterministic catalog of standard + custom mutants."""
    mutants: list[Mutant] = []
    idx = 1

    def add(op: str, is_custom: bool, br: str, rel_file: str, lineno: int, orig: str, mut: str):
        nonlocal idx
        mutants.append(
            Mutant(
                mutant_id=f"M-{idx:03d}",
                operator=op,
                is_custom=is_custom,
                business_rule=br,
                file_path=rel_file,
                line_number=lineno,
                original_line=orig.rstrip("\r\n"),
                mutated_line=mut.rstrip("\r\n"),
            )
        )
        idx += 1

    views_path = REPO_ROOT / "stock_manager" / "views.py"
    vlines = views_path.read_text(encoding="utf-8").splitlines(keepends=True)

    # --- CUSTOM BUSINESS-RULE OPERATORS ---
    custom_rules = [
        # CUSTOM_BR01_BoundaryFlip
        ("CUSTOM_BR01_BoundaryFlip", "BR-01", "if transfer_quantity <= 0:", "if transfer_quantity < 0:"),
        ("CUSTOM_BR01_BoundaryFlip", "BR-01", "if item.quantity < transfer_quantity:", "if item.quantity <= transfer_quantity:"),
        ("CUSTOM_BR01_BoundaryFlip", "BR-01", "if quantity <= 0:", "if quantity < 0:"),
        ("CUSTOM_BR01_BoundaryFlip", "BR-01", "pk=item.pk, quantity__gte=transfer_quantity", "pk=item.pk, quantity__gt=transfer_quantity"),
        # CUSTOM_BR02_AuthGateInversion
        ("CUSTOM_BR02_AuthGateInversion", "BR-02", "if Admin.is_edit_locked() and not manager:", "if Admin.is_edit_locked() and manager:"),
        ("CUSTOM_BR02_AuthGateInversion", "BR-02", "if not is_manager:", "if is_manager:"),
        ("CUSTOM_BR02_AuthGateInversion", "BR-02", "if shop_user != request.user:", "if shop_user == request.user:"),
        ("CUSTOM_BR02_AuthGateInversion", "BR-04", 'if not request.user.groups.filter(name="shop_users").exists():', 'if request.user.groups.filter(name="shop_users").exists():'),
        # CUSTOM_BR03_StateGuardRemoval
        ("CUSTOM_BR03_StateGuardRemoval", "BR-03", "if xfer_item.ordered:", "if False:"),
        ("CUSTOM_BR03_StateGuardRemoval", "BR-03", "queryset.update(ordered=True)", "queryset.update(ordered=False)"),
        ("CUSTOM_BR03_StateGuardRemoval", "BR-03", "shop_user=request.user.id, ordered=False", "shop_user=request.user.id, ordered=True"),
    ]

    for op, br, find_s, repl_s in custom_rules:
        for i, line in enumerate(vlines, start=1):
            if find_s in line:
                add(op, True, br, "stock_manager/views.py", i, line, line.replace(find_s, repl_s, 1))

    # --- STANDARD MUTATION OPERATORS across stock_manager/views.py ---
    standard_rules = [
        # Arithmetic / stock conservation mutations
        ("STD_AOR", "BR-05", 'quantity=F("quantity") - transfer_quantity', 'quantity=F("quantity") + transfer_quantity'),
        ("STD_AOR", "BR-05", 'quantity=F("quantity") + transfer_quantity', 'quantity=F("quantity") - transfer_quantity'),
        # Boolean & conditional mutations
        ("STD_LCR", "BR-02", "if Admin.is_edit_locked() and not manager:", "if Admin.is_edit_locked() or not manager:"),
        ("STD_LCR", "BR-04", "or request.user.groups.filter(name=\"shop_users\").exists()", "and request.user.groups.filter(name=\"shop_users\").exists()"),
        ("STD_COI", "BR-02", "if Admin.is_edit_locked():", "if not Admin.is_edit_locked():"),
        ("STD_COI", "BR-02", "if not Admin.is_edit_locked():", "if Admin.is_edit_locked():"),
        ("STD_COI", "BR-03", "if not complete:", "if complete:"),
        ("STD_COI", "BR-05", "if not rows:", "if rows:"),
        ("STD_COI", "BR-03", "if queryset.exists():", "if not queryset.exists():"),
        ("STD_COI", "BR-04", "if not cancel:", "if cancel:"),
        # ViewSet search/sort/filter & CRUD mutations (exposes weak assertions naturally!)
        ("STD_CONST", "FR-12", "queryset = Item.objects.filter(is_active=True)", "queryset = Item.objects.filter(is_active=False)"),
        ("STD_CONST", "FR-12", "if search_query:", "if False:"),
        ("STD_CONST", "FR-12", "if ordering:", "if False:"),
        ("STD_CONST", "FR-12", 'if ordering.lstrip(\'-\') == "sku":', 'if ordering.lstrip(\'-\') == "NONE":'),
        ("STD_CONST", "FR-12", 'if ordering.startswith("-"):', 'if not ordering.startswith("-"):'),
        ("STD_CONST", "FR-12", 'if field == "quantity":', 'if field == "NONE":'),
        ("STD_CONST", "FR-12", 'if ordering == "quantity":', 'if ordering == "NONE":'),
        ("STD_CONST", "FR-12", 'queryset = queryset.order_by("last_updated").reverse()', 'queryset = queryset.order_by("last_updated")'),
        ("STD_CONST", "FR-12", 'queryset = queryset.order_by("-last_updated")', 'queryset = queryset.order_by("last_updated")'),
        ("STD_CONST", "FR-12", "serializer.save(is_active=True)", "serializer.save(is_active=False)"),
        ("STD_CONST", "FR-12", "item.is_active = False", "item.is_active = True"),
        ("STD_CONST", "FR-07", "queryset = TransferItem.objects.filter(ordered=True)", "queryset = TransferItem.objects.filter(ordered=False)"),
        ("STD_CONST", "FR-01", 'edit_lock_status = request.data.get("edit_lock_status", False)', 'edit_lock_status = request.data.get("edit_lock_status", True)'),
        ("STD_CONST", "FR-12", '"records_per_page": config.records_per_page if config else 25,', '"records_per_page": config.records_per_page if config else 10,'),
        ("STD_CONST", "FR-12", '"allow_upload_deletions": config.allow_upload_deletions if config else False,', '"allow_upload_deletions": config.allow_upload_deletions if config else True,'),
        # String/message & logging mutations (includes genuine equivalent mutants!)
        ("STD_STR", "BR-01", '{"detail": "Transfer successful."}', '{"detail": "MUTATED_MSG"}'),
        ("STD_STR", "BR-03", '{"detail": "Transfer successfully submitted."}', '{"detail": "MUTATED_MSG"}'),
        ("STD_STR", "BR-05", '{"detail": "Transfer action successful."}', '{"detail": "MUTATED_MSG"}'),
        ("STD_STR", "BR-04", '{"detail": "Permission denied."}', '{"detail": "MUTATED_MSG"}'),
        ("STD_STR", "FR-02", '{"detail": "Item not found."}', '{"detail": "MUTATED_MSG"}'),
        ("STD_LOG", "N/A", 'logger.debug("Transfer attempt while update mode is enabled.")', 'logger.debug("MUTATED_LOG")'),
        ("STD_LOG", "N/A", 'logger.debug("Permission denied: user is not in shop_users group.")', 'logger.debug("MUTATED_LOG")'),
        ("STD_LOG", "N/A", 'logger.debug("User does not exist!")', 'logger.debug("MUTATED_LOG")'),
    ]

    seen_sites: set[tuple[str, int, str]] = set()
    for op, br, find_s, repl_s in standard_rules:
        for i, line in enumerate(vlines, start=1):
            if find_s in line:
                key = ("stock_manager/views.py", i, repl_s)
                if key in seen_sites:
                    continue
                seen_sites.add(key)
                add(op, False, br, "stock_manager/views.py", i, line, line.replace(find_s, repl_s, 1))
                # Limit duplicate matches across identical viewset boilerplate to 1 per ViewSet (max 2)
                if sum(1 for k in seen_sites if k[2] == repl_s) >= 2:
                    break

    # --- STANDARD MUTATIONS on stock_manager/models.py ---
    models_path = REPO_ROOT / "stock_manager" / "models.py"
    mlines = models_path.read_text(encoding="utf-8").splitlines(keepends=True)
    model_rules = [
        ("STD_CONST", "BR-01", "return config.edit_lock if config else False", "return config.edit_lock if config else True"),
        ("STD_CONST", "BR-01", "return config.records_per_page if config else 25", "return config.records_per_page if config else 10"),
        ("STD_CONST", "BR-01", 'dec = dec.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)', 'dec = dec.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)'),
        ("STD_COI", "BR-01", 'if not re.match(r"^\\d+(\\.\\d{1,2})?$", dec_str):', 'if re.match(r"^\\d+(\\.\\d{1,2})?$", dec_str):'),
    ]
    for op, br, find_s, repl_s in model_rules:
        for i, line in enumerate(mlines, start=1):
            if find_s in line:
                add(op, False, br, "stock_manager/models.py", i, line, line.replace(find_s, repl_s, 1))

    return mutants


def run_mutation_campaign(test_targets: list[str], output_path: Path, phase_name: str):
    mutants = _collect_mutants()
    pytest_exe = str(REPO_ROOT / ".venv" / "Scripts" / "pytest.exe")
    if not Path(pytest_exe).exists():
        pytest_exe = "pytest"

    # Cache original contents for guaranteed restoration
    originals: dict[Path, str] = {}
    for m in mutants:
        p = REPO_ROOT / m.file_path
        if p not in originals:
            originals[p] = p.read_text(encoding="utf-8")

    killed = survived = timeout = 0
    print(f"[mutation:{phase_name}] Running {len(mutants)} mutants against {test_targets}...")

    try:
        for m in mutants:
            target_file = REPO_ROOT / m.file_path
            lines = originals[target_file].splitlines(keepends=True)
            eol = "\r\n" if lines[m.line_number - 1].endswith("\r\n") else "\n"
            lines[m.line_number - 1] = m.mutated_line + eol
            target_file.write_text("".join(lines), encoding="utf-8")

            t0 = time.perf_counter()
            try:
                proc = subprocess.run(
                    [pytest_exe, "-c", "pytest.team.ini", "-q", "-x", "--no-cov", *test_targets],
                    cwd=str(REPO_ROOT),
                    capture_output=True,
                    text=True,
                    timeout=35,
                )
                m.duration_s = round(time.perf_counter() - t0, 2)
                if proc.returncode != 0:
                    m.status = "KILLED"
                    killed += 1
                else:
                    m.status = "SURVIVED"
                    survived += 1
            except subprocess.TimeoutExpired:
                m.duration_s = round(time.perf_counter() - t0, 2)
                m.status = "TIMEOUT"
                timeout += 1
            finally:
                target_file.write_text(originals[target_file], encoding="utf-8")

            print(f"  {m.mutant_id} [{m.operator}] {m.file_path}:{m.line_number} -> {m.status} ({m.duration_s}s)")
    finally:
        for p, content in originals.items():
            p.write_text(content, encoding="utf-8")

    total = len(mutants)
    effective_killed = killed + timeout
    score_pct = round((effective_killed / total) * 100.0, 2) if total else 0.0

    report = {
        "phase": phase_name,
        "test_targets": test_targets,
        "formula": "(killed + timeout) / total_mutants * 100",
        "summary": {
            "total": total,
            "killed": killed,
            "survived": survived,
            "timeout": timeout,
            "custom_total": sum(1 for m in mutants if m.is_custom),
            "custom_killed": sum(1 for m in mutants if m.is_custom and m.status in ("KILLED", "TIMEOUT")),
            "mutation_score_pct": score_pct,
        },
        "mutants": [asdict(m) for m in mutants],
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(
        f"[mutation:{phase_name}] DONE: Total={total}, Killed={killed}, Timeout={timeout}, "
        f"Survived={survived}, Score={score_pct}% -> {output_path}"
    )
    return report


def main():
    parser = argparse.ArgumentParser(description="Run SQE mutation testing with custom business-rule operators.")
    parser.add_argument("--phase", default="initial", help="Phase label (initial or final)")
    parser.add_argument("--output", required=True, help="Output JSON report path")
    parser.add_argument("--min-score", type=float, default=0.0, help="Fail with exit 1 if score < min-score")
    parser.add_argument("tests", nargs="*", default=["tests/team/unit"], help="Pytest test paths")
    args = parser.parse_args()

    rep = run_mutation_campaign(args.tests, Path(args.output), args.phase)
    if rep["summary"]["mutation_score_pct"] < args.min_score:
        print(
            f"MUTATION GATE FAILED: {rep['summary']['mutation_score_pct']}% < {args.min_score}%",
            file=sys.stderr,
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
