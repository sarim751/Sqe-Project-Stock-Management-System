# Phase 5 — SonarQube / SonarCloud Static Analysis Report

**Owned By**: Member 1 — Muhammad Sarim Saeed (24I-3069)  
**SonarCloud Project**: https://sonarcloud.io/project/overview?id=sarim751_Sqe-Project-Stock-Management-System  
**Configuration**: `sonar-project.properties` (imports team-only Cobertura coverage `evidence/unit/coverage.xml`)  
**Raw API Evidence**:
- `evidence/sonarqube/sonarcloud_measures.json` (project-wide metrics)
- `evidence/sonarqube/sonarcloud_views_measures.json` (`stock_manager/views.py` metrics)
- `evidence/sonarqube/sonarcloud_quality_gate.json`

---

## 1. Observed SonarCloud Metrics & Quality Interpretation

| Metric | What It Measures | Project-Wide (`1,692` NCLOC) | `stock_manager/views.py` (`465` NCLOC) | What the Value Indicates & Associated Quality Risk | Recommended Improvement |
|---|---|---:|---:|---|---|
| **Cyclomatic Complexity** | Total linearly independent paths across analyzed code | **240** | **73** (`transfer_to_shop` = 9, matching manual CFG) | Moderate-high branching density in `views.py` (search/sort/transfer logic); risk of missed edge-case branches (**R-01**, **R-03**). | Extract shared search/sort helper across `ItemViewSet`, `ShopItemViewSet`, `TransferItemViewSet`. |
| **Cognitive Complexity** | Human comprehension difficulty weighted by nesting | **406** | **129** | Nested conditionals in `complete_transfer` and viewset ordering increase maintenance risk (**R-09**). | Flatten guard clauses and separate service layer from DRF views. |
| **Code Duplication** | % of duplicated lines across analyzed files | **2.1%** | — | Low duplication overall; small repeated sort/filter blocks across the 3 ViewSets. | Factor common `SearchSortMixin`. |
| **Bugs (Reliability)** | Confirmed static reliability defects | **0** (Rating **A**) | **0** | Clean static reliability baseline (logic bugs like `DEF-01` required dynamic integration tests to uncover). | Maintain zero-bug gate in CI. |
| **Code Smells (Maintainability)** | Maintainability issues & remediation effort | **2** (`10 min` debt, Rating **A**) | **0** | Very clean maintainability rating (`A`, 10 min total technical debt). | Resolve the 2 minor smells in next maintenance pass. |
| **Vulnerabilities (Security)** | Static security vulnerability findings | **1** (Rating **B**) | **1** | 1 static security finding flagged in `views.py` (Rating B); requires review under **R-02** / **R-08**. | Inspect & remediate the flagged rule in SonarCloud Issues tab. |
| **Security Hotspots** | Security-sensitive code requiring manual review | **0** | — | Zero unreviewed hotspots flagged. | Continue passive security reviews. |
| **Line Coverage** | % of executable lines covered by team unit tests | **42.1%** (includes out-of-scope `email_service`, `utils.py`) | **99.7%** | Team tests cover **99.7%** of `views.py` (100% reachable; only dead line 249 uncovered) and **100%** of `models.py` & `serializers.py`. | Scope Sonar coverage focus to in-scope business-rule modules. |
| **Branch Coverage** | % of conditional branches covered by team unit tests | **99.1%** | **99.0%** | **99.1%** overall imported branch coverage (**100%** of reachable branches). | Maintain `--cov-fail-under=99` in CI. |
| **Quality Gate Status** | Automated SonarCloud gate evaluation | Computed on PRs (`NONE` on initial `main` prior to first main-branch scan completion) | — | PR #2 (`fix/def-01-prevent-duplicate-dispatch`, run `46289799006`) **PASSED** the SonarQube Static Analysis & Quality Gate step in GitHub Actions. | Keep SonarCloud scan required on all PRs. |

---

## 2. Comparison with Manual Cyclomatic Complexity

- Manual CFG calculation for `transfer_to_shop` (`stock_manager/views.py:316-362`): $V(G) = E - N + 2P = 25 - 18 + 2(1) = \mathbf{9}$ (7 `if` statements + 1 short-circuit `and` + 1 entry).
- SonarCloud's Python analyzer counts `+1` per function entry, `+1` per `if`, and `+1` per Boolean `and`/`or` operator, matching our manual result of **9** (contributing 9 of the 73 total cyclomatic complexity points reported for `stock_manager/views.py`).
