"""
Capture genuine visual evidence screenshots from:
  - Public SonarCloud project overview & measures pages
  - Public GitHub repository Actions, PR #2 (merged fix), PR #3 (blocked), and Issues pages
  - Local generated HTML Coverage report (evidence/unit/htmlcov/index.html)
  - Local generated Lighthouse HTML reports (before & after login fix)

All screenshots are genuine browser captures of real live/local artifacts.
"""
from pathlib import Path
from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def capture_all():
    (REPO_ROOT / "evidence" / "sonarqube").mkdir(parents=True, exist_ok=True)
    (REPO_ROOT / "evidence" / "ci").mkdir(parents=True, exist_ok=True)

    targets = [
        # Public SonarCloud
        (
            "https://sonarcloud.io/project/overview?id=sarim751_Sqe-Project-Stock-Management-System",
            REPO_ROOT / "evidence" / "sonarqube" / "sonarcloud_overview.png",
            4000,
        ),
        (
            "https://sonarcloud.io/component_measures?id=sarim751_Sqe-Project-Stock-Management-System",
            REPO_ROOT / "evidence" / "sonarqube" / "sonarcloud_measures.png",
            4000,
        ),
        # Public GitHub Repo, Actions, PR #2 (Fix Merged), PR #3 (Blocked), Issues
        (
            "https://github.com/sarim751/Sqe-Project-Stock-Management-System/actions",
            REPO_ROOT / "evidence" / "ci" / "github_actions_runs.png",
            2500,
        ),
        (
            "https://github.com/sarim751/Sqe-Project-Stock-Management-System/pull/2",
            REPO_ROOT / "evidence" / "ci" / "github_pr2_fix_merged.png",
            2500,
        ),
        (
            "https://github.com/sarim751/Sqe-Project-Stock-Management-System/pull/3",
            REPO_ROOT / "evidence" / "ci" / "github_pr3_blocked.png",
            2500,
        ),
        (
            "https://github.com/sarim751/Sqe-Project-Stock-Management-System/issues",
            REPO_ROOT / "evidence" / "ci" / "github_issues.png",
            2000,
        ),
        # Local HTML Coverage & Lighthouse Before/After Reports
        (
            (REPO_ROOT / "evidence" / "unit" / "htmlcov" / "index.html").as_uri(),
            REPO_ROOT / "evidence" / "unit" / "coverage_html_report.png",
            1000,
        ),
        (
            (REPO_ROOT / "evidence" / "accessibility" / "before" / "lighthouse_login.html").as_uri(),
            REPO_ROOT / "evidence" / "accessibility" / "lighthouse_login_before.png",
            1500,
        ),
        (
            (REPO_ROOT / "evidence" / "accessibility" / "after" / "lighthouse_login.html").as_uri(),
            REPO_ROOT / "evidence" / "accessibility" / "lighthouse_login_after.png",
            1500,
        ),
    ]

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1366, "height": 900})
        page = context.new_page()
        for url, out_path, wait_ms in targets:
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=30000)
                page.wait_for_timeout(wait_ms)
                page.screenshot(path=str(out_path), full_page=False)
                print(f"[shot] OK: {out_path.relative_to(REPO_ROOT)}")
            except Exception as e:
                print(f"[shot] WARN {url}: {e}")
        browser.close()


if __name__ == "__main__":
    capture_all()
