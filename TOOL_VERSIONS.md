# Tool Versions & Environment Manifest

**Captured On**: 2026-11-29  
**Host OS**: Microsoft Windows 11 (x64)

This manifest records the tools used for the environment captured above. See the [SQE quick start](SQE_QUICKSTART.md) for setup and execution commands and the [SQE requirements file](requirements-sqe.txt) for Python dependency declarations.

| Tool / Library | Exact Verified Version | Role in Project |
|---|---|---|
| Python | `3.12.6` | Primary runtime & test language |
| Django | `6.1.3` | Web MIS framework (Simpler Stock Management) |
| Django REST Framework | `3.18.3` | REST API layer |
| `django-axes` | `9.1.0` | Brute-force login protection |
| `django-anymail` | `15.3` | Email notification backend |
| `openpyxl` / `natsort` | `3.1.5` / `8.4.0` | Excel export/import & natural SKU sorting |
| `pytest` | `9.2.0` | Unit, API, integration, generator, recovery, Playwright runner |
| `pytest-django` | `4.14.0` | Django test DB & `live_server` integration |
| `coverage.py` / `pytest-cov` | `7.17.5` / `7.1.0` | Statement & branch coverage measurement |
| `requests` | `2.34.2` | Real HTTP client for API & integration tests |
| `PyYAML` | `6.0.4` | OpenAPI 3.0 YAML parsing in dynamic generator |
| `playwright` / `pytest-playwright` | `1.65.2` / `0.10.0` | Chromium E2E, usability, keyboard nav, RBAC security |
| `mutmut` | `3.9.0` | Python mutation tool (configured for Linux CI; paired with reproducible AST/source custom-operator runner on Windows/Linux) |
| `pip-audit` | `2.10.1` | Open-source Python dependency vulnerability audit |
| Node.js / npm | `v24.13.0` / `11.6.2` | Lighthouse & `@axe-core/playwright` runtime |
| `@axe-core/playwright` | Installed (`D:\sqe-tools\node-tools`) | Automated WCAG 2.1 accessibility scanning |
| Google `lighthouse` | Installed (`D:\sqe-tools\node-tools`) | Accessibility, Best Practices, SEO audits |
| Grafana `k6` OSS | `v0.54.0` (`windows/amd64`) | Load & performance testing (4 runs × 60s) |
| OWASP ZAP | `2.15.0` (Passive Mode only) | Passive HTTP security proxy scanning |
| Eclipse Temurin OpenJDK JRE | `21.0.5+11` | Java runtime for OWASP ZAP & SonarScanner |
| Git | `2.52.0.windows.1` | Baseline tag `sqe-upstream-baseline` & version control |
| Docker Desktop | `29.9.2` | Container runtime (optional local services) |
| `reportlab` / `matplotlib` | `5.1.2` / `3.11.2` | Reproducible academic PDF report & evidence charts |
