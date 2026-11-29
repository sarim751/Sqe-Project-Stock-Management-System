# SE3002 — Software Quality Engineering Final Project (Fall 2026) — Quick Start

- **University / Section**: FAST (NUCES) Islamabad — Section **SE-5A**
- **Instructor**: Dr. Atif Jilani
- **Group Members**:
  - **Muhammad Sarim Saeed** (`24I-3069`, GitHub: `sarim751`) — Area 1 (Static Analysis, White-Box/MCC/MC/DC, Mutation, CI) + UC-01, UC-02
  - **Abdullah Mohzar** (`24I-3124`) — Area 2 (API & Integration, EP/3-pt BVA/DT/ST, OpenAPI Spec & Generator) + UC-03, UC-04
  - **Taaha Urfan** (`24I-3083`) — Area 3 (Use Cases, Playwright E2E, Usability & Accessibility, Security, k6 Performance, Recovery) + UC-05, UC-06
- **Upstream MIS**: [ConsciousUniverse/simple-stock-management](https://github.com/ConsciousUniverse/simple-stock-management) (`v5.3.1-beta`, **GPL-3.0**, Baseline Commit `f22cf6beccf46cc110cac33a2b59a595ec23f037`, Tag `sqe-upstream-baseline`)

## Reproducible Setup, Execution & Reset Commands (Windows PowerShell)

```powershell
# 1. Install dependencies, configure .env, migrate & seed synthetic records
powershell -ExecutionPolicy Bypass -File scripts\setup\setup.ps1

# 2. Start local application server & verify health
powershell -ExecutionPolicy Bypass -File scripts\setup\start_app.ps1
powershell -ExecutionPolicy Bypass -File scripts\setup\health_check.ps1

# 3. Run team-authored White-Box Unit Tests + Statement & Branch Coverage
.\.venv\Scripts\pytest.exe -c pytest.team.ini tests/team/unit --cov=stock_manager.models --cov=stock_manager.serializers --cov=stock_manager.views --cov-branch --cov-report=term-missing

# 4. Regenerate OpenAPI Test Data & run Generator + API + Integration + Recovery Tests
.\.venv\Scripts\python.exe generators\test_data_generator\generator.py --spec openapi\openapi.yaml --output test-data\generated\generated_test_cases.json
.\.venv\Scripts\pytest.exe -c pytest.team.ini tests/team/generator tests/team/api tests/team/integration tests/team/recovery

# 5. Run Playwright E2E (30 flows), RBAC Security (6 decisions), and Usability/Keyboard Tests
.\.venv\Scripts\pytest.exe -c pytest.team.ini tests/team/e2e tests/team/security tests/team/accessibility

# 6. Run Mutation Testing with Custom Business-Rule Operators (>=85% gate)
.\.venv\Scripts\python.exe mutation\custom-operators\mutation_runner.py --phase verify --output evidence\mutation\verify.json --min-score 85.0 tests/team/unit

# 7. Run Grafana k6 OSS (4 x 60s runs) & pip-audit
powershell -ExecutionPolicy Bypass -File scripts\testing\run_k6_suite.ps1
.\.venv\Scripts\pip-audit.exe

# 8. Reset database to clean deterministic synthetic state
powershell -ExecutionPolicy Bypass -File scripts\reset\reset_db.ps1
```

*(Linux/macOS Bash equivalents: `scripts/setup/setup.sh`, `scripts/reset/reset_db.sh`.)*  
See the [project status](PROJECT_STATUS.md), [rubric checklist](RUBRIC_CHECKLIST.md), [AI-use record](AI_USE_RECORD.md), [tool versions](TOOL_VERSIONS.md), and [documentation index](docs/README.md) for the project deliverables.
