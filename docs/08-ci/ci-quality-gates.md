# Phase 11 — GitHub Actions CI Pipeline & Quality Gates

**Owned By**: Member 1 — Muhammad Sarim Saeed (24I-3069)  
**Workflow File**: `.github/workflows/sqe-ci.yml`

---

## 1. Pipeline Architecture

Triggered automatically on every `pull_request` to `main`, every `push` to `main`, and `workflow_dispatch`.

1. **Checkout & Python 3.12 Setup** (`fetch-depth: 0` for SonarQube/Git blame).
2. **Dependency Installation**: `requirements-sqe.txt` + `playwright install chromium`.
3. **Environment & Synthetic Seeding**: `.env.example -> .env`, SQLite migrations, `scripts/seed/seed_data.py`, `manage.py check`.
4. **OpenAPI Generator & Verification**: Regenerates `test-data/generated/` & `test-data/modified/` and runs `tests/team/generator`.
5. **White-Box Unit & Coverage Gate**: `pytest -c pytest.team.ini tests/team/unit --cov=stock_manager.models --cov=stock_manager.serializers --cov=stock_manager.views --cov-branch --cov-fail-under=99`.
6. **API, Integration & Recovery Suites**: `pytest -c pytest.team.ini tests/team/api tests/team/integration tests/team/recovery`.
7. **Playwright E2E (30 flows), RBAC Security & Usability/Keyboard Suites**: `pytest -c pytest.team.ini tests/team/security tests/team/accessibility tests/team/e2e`.
8. **Mutation Testing Gate**: `python mutation/custom-operators/mutation_runner.py --phase ci --min-score 85.0 tests/team/unit`.
9. **Dependency Security Audit**: `pip-audit` enforcing zero runtime application vulnerabilities.
10. **SonarQube Static Analysis & Quality Gate**: `SonarSource/sonarqube-scan-action@v5` (when `SONAR_HOST_URL` & `SONAR_TOKEN` are configured in repository settings).
11. **Evidence Artifact Upload**: `if: always()` — preserves JUnit XML, HTML coverage, mutation JSON, and audit logs without altering job failure status.
12. **Safe Demonstration Deployment (`deploy-demo`)**: `needs: [quality-gate]` and `if: ${{ success() }}` — **strictly blocked** whenever any gate fails.

---

## 2. Justified Quality Gate Thresholds (Zero Escape Hatches)

| Gate | Enforced Threshold | Justification | Escape Hatches? |
|---|---|---|---|
| **Unit / API / Integration / E2E / Security / Recovery** | **100% Pass** (exit code 0) | Any functional, RBAC, or rollback regression must block merge. | None (`continue-on-error` and `|| true` prohibited) |
| **Statement & Branch Coverage** | **≥ 99.0%** combined (`--cov-fail-under=99`) | Achieves **100%** of reachable business-rule statements & branches (`models.py` 100%, `serializers.py` 100%, `views.py` 99.68% due solely to unreachable dead line 249 `DEF-08`). | None (no `# pragma: no cover`) |
| **Mutation Score** | **≥ 85.0%** (`--min-score 85.0`) | Ensures all custom business-rule mutants (`BR-01`, `BR-02`, `BR-03`) and killable standard mutants are killed while accounting for genuine equivalent logger mutants. | None |
| **SonarQube Quality Gate** | `OK` (0 new Bugs, 0 new Vulnerabilities, ≥80% new coverage) | Prevents maintainability/security regressions. | None |
| **Runtime `pip-audit`** | **0** application runtime CVEs | Blocks merging vulnerable runtime dependencies. | Only dev-only `pip 24.2` packaging advisories ignored when running on older runner `pip` |

---

## 3. Blocked Pull Request & Documented Fix Pull Request Status

> [!IMPORTANT]
> **Remote GitHub Authorization Required (Rule 17)**: Per mandatory execution Rule 17, this agent must NOT publish repositories, create remote branches/PRs, or modify branch protection settings on `https://github.com/sarim751` without explicit user authorization.
>
> **Prepared Local Branches & Verification Ready to Push Upon Authorization**:
> 1. **Documented Fix PR (`fix/def-01-prevent-duplicate-dispatch`)**: Fixes genuine Critical defect **DEF-01** (`stock_manager/views.py` `transfer_to_shop` verifies an existing `ordered=True` `TransferItem` inside `transaction.atomic()` before decrementing stock; removes `@pytest.mark.xfail` from `test_defect_def01_repeated_dispatch_must_not_double_deduct` — **FAILS before fix, PASSES after fix**).
> 2. **Controlled Blocked PR (`demo/blocked-pr-br01-regression`)**: Introduces a clearly labeled business-rule regression (`if transfer_quantity <= 0:` changed to `if transfer_quantity < 0:` at `stock_manager/views.py:290`), proving unit tests, API 3-pt BVA tests, and `quality-gate` fail and block `deploy-demo`.
>
> **Remaining Action for User**: Authorize creation/push to `https://github.com/sarim751/sqe-simple-stock-management` (public repo), enable Branch Protection on `main` requiring `Build, Test, Coverage, Mutation & Static Quality Gate`, open both PRs, and attach the genuine GitHub Actions run URLs & screenshots into `evidence/ci/`.
