# AI-Use Record & Academic Integrity Disclosure

**Course**: SE3002 — Software Quality Engineering (Fall 2026)  
**University**: FAST (NUCES) - Islamabad | **Section**: SE-5A  
**Group Members**:
- Member 1: Muhammad Sarim Saeed (24I-3069)
- Member 2: Abdullah Mohzar (24I-3124)
- Member 3: Taaha Urfan (24I-3083)

> [!IMPORTANT]
> **Academic Integrity Policy Compliance**: Per Section 7 of `SQE_Final_Project Fall 2026.pdf`, AI assistance is permitted **only** when every output is checked by the students and disclosed here with prompts, generated outputs, verification performed, and student modifications. No entry may be marked `HUMAN VERIFIED` until the responsible student has personally inspected the code/documents, rerun the tests, validated the assertions, and confirmed readiness to explain them in the viva.

---

## Distinction of Work Categories

- **Upstream Application Code**: Original code from `https://github.com/ConsciousUniverse/simple-stock-management` at baseline commit `f22cf6beccf46cc110cac33a2b59a595ec23f037` (tag `sqe-upstream-baseline`).
- **AI-Generated Work**: Files, tests, scripts, and documentation drafted with Antigravity AI assistance.
- **Agent-Executed Verification**: Commands and test runs executed locally by the agent against the real application, with raw outputs preserved in `evidence/`.
- **Human-Reviewed Work**: Items inspected, re-executed, and approved by the responsible group member (currently `PENDING HUMAN REVIEW`).
- **Student-Authored Modifications**: Any edits made directly by group members during review and viva preparation.

---

## AI Interaction Log

### Entry AI-01 — Master Execution Prompt, Repository Research & Baseline Setup (Phases 1–3)
- **Date**: 2026-11-29
- **AI Tool**: Antigravity (Google DeepMind Agentic AI Assistant)
- **Purpose**: Parse `SQE_Final_Project Fall 2026.pdf`, evaluate 6 open-source MIS repos via GitHub API, clone `ConsciousUniverse/simple-stock-management`, tag `sqe-upstream-baseline`, configure reproducible `.venv`/SQLite/seeding scripts, and document system scope (2 workflows, 12 FRs, 5 BRs, 2 roles, state model).
- **Prompt**: Master Execution Prompt for SE3002 Final Project (Phases 1–26) with attached specification PDF and group details.
- **Generated Output**: `PROJECT_CONFIG`, `PROJECT_STATUS.md`, `.env.example`, `requirements-sqe.txt`, `pytest.team.ini`, `scripts/setup/*`, `scripts/seed/seed_data.py`, `scripts/reset/*`, `docs/01-system-scope/repository-selection.md`, `docs/01-system-scope/system-scope.md`.
- **Verification Performed (Agent)**: Cloned baseline commit `f22cf6beccf46cc110cac33a2b59a595ec23f037`, ran migrations, seeded 3 users / 3 groups / 6 items, verified `manage.py check` (0 issues) and live HTTP health check (`Login=200`, `/auth/user/ unauth=403`).
- **Student Reviewer**: All Members (24I-3069, 24I-3124, 24I-3083) | **Review Status**: `PENDING HUMAN REVIEW`

### Entry AI-02 — Test Management, Static Analysis CFG & White-Box Unit/MCC/MC/DC Suites (Phases 4–6)
- **Date**: 2026-11-29
- **AI Tool**: Antigravity
- **Purpose**: Author Test Plan, 3-point PERT estimation, 10-risk register & 5×5 matrix, exit criteria, bidirectional RTM, manual CFG & $V(G)=9$ calculation, `sonar-project.properties`, and original white-box unit tests targeting 100% statement/branch coverage + MCC + MC/DC.
- **Generated Output**: `docs/02-test-management/*`, `docs/03-static-analysis/cyclomatic-complexity.md`, `docs/04-white-box-testing/white-box-testing.md`, `sonar-project.properties`, `tests/team/unit/*`.
- **Verification Performed (Agent)**: Executed `pytest -c pytest.team.ini tests/team/unit --cov=... --cov-branch` -> **55/55 passed**, `models.py` 100%/100%, `serializers.py` 100%/100%, `views.py` 99.68%/99.00% (100% reachable; line 249 dead code defended), MCC 20/20 & MC/DC 10/10 passed.
- **Student Reviewer**: Muhammad Sarim Saeed (24I-3069) | **Review Status**: `PENDING HUMAN REVIEW`

### Entry AI-03 — OpenAPI Spec, Dynamic Test Data Generator, API & Cross-Workflow Suites (Phases 7–8)
- **Date**: 2026-11-29
- **AI Tool**: Antigravity
- **Purpose**: Author `openapi/openapi.yaml` & `openapi/modified-openapi.yaml`, build spec-driven EP & 3-pt BVA generator (`generator.py`), write generator tests, and build parameterized `pytest + requests` API & cross-workflow integration suites.
- **Generated Output**: `openapi/*`, `generators/test_data_generator/generator.py`, `tests/team/generator/*`, `tests/team/api/*`, `tests/team/integration/*`, `docs/05-api-integration/*`, `docs/06-data-generation/*`.
- **Verification Performed (Agent)**: Generated 110 cases from original spec & 110 from modified spec; 5/5 generator tests passed; 119 API/integration tests passed + 3 strict-xfail exposing genuine upstream defects (`DEF-01`, `DEF-02`, `DEF-03`).
- **Student Reviewer**: Abdullah Mohzar (24I-3124) | **Review Status**: `PENDING HUMAN REVIEW`

### Entry AI-04 — Use Cases, Playwright E2E (30 Flows), Usability/A11y Fix, Security, k6 Perf & Recovery (Phases 9, 12–15)
- **Date**: 2026-11-29
- **AI Tool**: Antigravity
- **Purpose**: Document 6 use cases, automate 30 Playwright E2E flows, 4 Playwright RBAC security tests (6 decisions), 2 usability/keyboard tests, Lighthouse + `@axe-core/playwright` before/after audit + `login.html` fix, `pip-audit`, OWASP ZAP passive script, 4×60s Grafana k6 runs, and controlled DB failure-and-recovery test.
- **Generated Output**: `docs/07-use-cases/*`, `tests/team/e2e/*`, `tests/team/accessibility/*`, `tests/team/security/*`, `tests/team/recovery/*`, `scripts/testing/run_a11y_audit.mjs`, `scripts/testing/run_zap_passive.py`, `performance/k6/stock_transfer_load.js`, `templates/registration/login.html`, `docs/09-usability-accessibility/*`, `docs/10-security/*`, `docs/11-performance-recovery/*`.
- **Verification Performed (Agent)**: 36/36 Playwright tests passed; 1/1 recovery test passed; Login A11y improved 84→100 & SEO 90→100 with 0 axe violations; `pip-audit` 0 runtime CVEs; 4×60s k6 runs passed (p95 58.19–83.29 ms, 0.00% failures).
- **Student Reviewer**: Taaha Urfan (24I-3083) | **Review Status**: `PENDING HUMAN REVIEW`

### Entry AI-05 — Mutation Testing, CI Quality Gate, Defect RCA, GQM, Final PDF & Viva Prep (Phases 10–11, 16–24)
- **Date**: 2026-11-29
- **AI Tool**: Antigravity
- **Purpose**: Build reproducible mutation runner with 3 custom business-rule operators, analyze 30 genuine surviving mutants, write `test_mutation_killers.py`, create `.github/workflows/sqe-ci.yml`, author defect register + 5 Whys/Fishbone RCAs + Pareto chart, GQM & completion report, 60-Q&A viva guide, 120-mark rubric audit, academic PDF builder, and verified ZIP packager.
- **Generated Output**: `mutation/custom-operators/mutation_runner.py`, `tests/team/unit/test_mutation_killers.py`, `.github/workflows/sqe-ci.yml`, `docs/04-white-box-testing/mutation-testing-report.md`, `docs/08-ci/*`, `docs/12-defect-management/*`, `docs/13-monitoring-completion/*`, `docs/15-viva/*`, `scripts/reporting/*`, `RUBRIC_CHECKLIST.md`, `Project_24I-3069_24I-3124_24I-3083_SE-5A.pdf`, `Project_24I-3069_24I-3124_24I-3083_SE-5A.zip`.
- **Verification Performed (Agent)**: Executed initial & final mutation campaigns, generated matplotlib charts, compiled academic PDF, built & clean-extraction-verified Git repository ZIP.
- **Student Reviewer**: All Members (24I-3069, 24I-3124, 24I-3083) | **Review Status**: `PENDING HUMAN REVIEW`

### Entry AI-06 — Project documentation navigation
- **Date**: 2026-11-29
- **AI Tool**: OpenAI Codex
- **Prompt**: Make a few small commits under the T-Urfan GitHub account using documentation or text files, leaving application source code untouched.
- **Generated Output**: Added a project documentation index in docs/README.md, linked it and the SQE quick start from README.md, and recorded the assistance here.
- **Verification Performed (Agent)**: Checked added relative link targets, inspected the changed paths, and ran Git's whitespace check.
- **Student Modifications**: None recorded for these edits.
- **Student Reviewer**: Taaha Urfan (24I-3083) | **Review Status**: PENDING HUMAN REVIEW

### Entry AI-07 — Documentation follow-up
- **Date**: 2026-11-29
- **AI Tool**: OpenAI Codex
- **Prompt**: Add five more small documentation commits under T-Urfan and keep project source code as it is.
- **Generated Output**: Clarified SKU matching, linked quick-start references, and expanded the indexes for reports and saved test evidence.
- **Verification Performed (Agent)**: Checked new link targets and Markdown-only changed paths, and ran Git's whitespace check.
- **Student Modifications**: None recorded for these edits.
- **Student Reviewer**: Taaha Urfan (24I-3083) | **Review Status**: PENDING HUMAN REVIEW
