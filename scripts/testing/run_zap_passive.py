"""
Phase 13.3 — Automated OWASP ZAP Passive Security Scan Runner.

Runs OWASP ZAP in strictly PASSIVE mode (zero active scanning, fuzzing, or brute force),
routes Playwright Chromium traffic through ZAP while executing WF-01 and WF-02 against
the local Simpler Stock Management server, waits for the passive scan queue to reach 0,
and exports genuine ZAP JSON, HTML, and Markdown reports to evidence/security/.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import requests
from playwright.sync_api import sync_playwright


REPO_ROOT = Path(__file__).resolve().parent.parent.parent
EVIDENCE_DIR = REPO_ROOT / "evidence" / "security"
ZAP_PORT = 8089
ZAP_URL = f"http://127.0.0.1:{ZAP_PORT}"
TARGET_URL = os.environ.get("SQE_TARGET_URL", "http://127.0.0.1:8000")


def _find_jdk_and_zap() -> tuple[Path, Path]:
    jdk_root = Path(r"D:\sqe-tools\jdk")
    zap_root = Path(r"D:\sqe-tools\zap")
    java_exe = next(jdk_root.rglob("bin/java.exe"))
    zap_jar = next(zap_root.rglob("zap-*.jar"))
    return java_exe, zap_jar


def _wait_for_zap(timeout_s: int = 90):
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            r = requests.get(f"{ZAP_URL}/JSON/core/view/version/", timeout=3)
            if r.status_code == 200:
                print(f"[zap] Ready: {r.json()}")
                return r.json().get("version", "unknown")
        except Exception:
            pass
        time.sleep(2)
    raise RuntimeError("OWASP ZAP daemon failed to start within timeout.")


def _drive_workflows_through_zap():
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            proxy={"server": f"http://127.0.0.1:{ZAP_PORT}"},
        )
        # WF-01: Shop User login -> view items -> request transfer -> submit
        ctx1 = browser.new_context(ignore_https_errors=True)
        page1 = ctx1.new_page()
        page1.goto(f"{TARGET_URL}/accounts/login/", wait_until="networkidle")
        page1.fill('input[name="username"]', "sqe_shop1")
        page1.fill('input[name="password"]', "SqeShop1#2026!")
        page1.click('button[type="submit"]')
        page1.wait_for_selector("#userStatus", timeout=15000)
        page1.wait_for_function(
            "() => document.querySelector('#userStatus')?.textContent?.includes('sqe_shop1')",
            timeout=15000,
        )
        inp = page1.locator('input.xferQntField[data-sku="SKU-KB-001"]')
        inp.wait_for(state="visible", timeout=15000)
        inp.fill("3")
        inp.blur()
        page1.locator('#itemTable3 tr[data-sku="SKU-KB-001"]').wait_for(state="visible", timeout=15000)
        page1.click("#submitTransferRequest")
        page1.locator('#itemTable3 tr[data-sku="SKU-KB-001"][data-ordered="true"]').wait_for(
            state="visible", timeout=15000
        )
        ctx1.close()

        # WF-02: Manager login -> view pending -> dispatch transfer
        ctx2 = browser.new_context(ignore_https_errors=True)
        page2 = ctx2.new_page()
        page2.goto(f"{TARGET_URL}/accounts/login/", wait_until="networkidle")
        page2.fill('input[name="username"]', "sqe_manager")
        page2.fill('input[name="password"]', "SqeManager#2026!")
        page2.click('button[type="submit"]')
        page2.wait_for_function(
            "() => document.querySelector('#userStatus')?.textContent?.includes('sqe_manager')",
            timeout=15000,
        )
        disp = page2.locator("#dispatchButton-SKU-KB-001")
        disp.wait_for(state="visible", timeout=15000)
        disp.click()
        page2.wait_for_timeout(1200)
        ctx2.close()
        browser.close()
    print("[zap] Completed WF-01 and WF-02 browser traffic through passive proxy.")


def main():
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    java_exe, zap_jar = _find_jdk_and_zap()
    zap_home = Path(r"D:\sqe-tools\zap-home")
    zap_home.mkdir(parents=True, exist_ok=True)

    cmd = [
        str(java_exe),
        "-Xmx512m",
        "-jar",
        str(zap_jar),
        "-daemon",
        "-dir",
        str(zap_home),
        "-host",
        "127.0.0.1",
        "-port",
        str(ZAP_PORT),
        "-config",
        "api.disablekey=true",
        "-config",
        "api.addrs.addr.name=.*",
        "-config",
        "api.addrs.addr.regex=true",
        "-config",
        "scanner.attackOnStart=false",
    ]
    print(f"[zap] Starting OWASP ZAP passive daemon on port {ZAP_PORT}...")
    proc = subprocess.Popen(
        cmd,
        cwd=str(zap_jar.parent),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        version = _wait_for_zap()
        # Reset synthetic seed data before running workflows
        subprocess.run(
            [str(REPO_ROOT / ".venv" / "Scripts" / "python.exe"), str(REPO_ROOT / "scripts" / "seed" / "seed_data.py")],
            cwd=str(REPO_ROOT),
            check=True,
        )
        _drive_workflows_through_zap()

        # Wait for passive scan queue to drain to 0
        for _ in range(60):
            rem = int(requests.get(f"{ZAP_URL}/JSON/pscan/view/recordsToScan/", timeout=5).json()["recordsToScan"])
            if rem == 0:
                break
            print(f"[zap] Waiting for passive scan queue ({rem} remaining)...")
            time.sleep(1)

        alerts = requests.get(
            f"{ZAP_URL}/JSON/core/view/alerts/", params={"baseurl": TARGET_URL}, timeout=15
        ).json()
        (EVIDENCE_DIR / "zap_passive_alerts.json").write_text(
            json.dumps({"zap_version": version, "target": TARGET_URL, "mode": "passive_only", **alerts}, indent=2),
            encoding="utf-8",
        )
        html_rep = requests.get(f"{ZAP_URL}/OTHER/core/other/htmlreport/", timeout=15).text
        (EVIDENCE_DIR / "zap_passive_report.html").write_text(html_rep, encoding="utf-8")

        md_rep = requests.get(f"{ZAP_URL}/OTHER/core/other/mdreport/", timeout=15).text
        (EVIDENCE_DIR / "zap_passive_report.md").write_text(md_rep, encoding="utf-8")

        alert_list = alerts.get("alerts", [])
        unique_names = sorted({(a.get("risk"), a.get("name")) for a in alert_list})
        print(f"[zap] Passive scan complete: {len(alert_list)} total alert instances, {len(unique_names)} unique rules:")
        for risk, name in unique_names:
            print(f"  - [{risk}] {name}")
    finally:
        try:
            requests.get(f"{ZAP_URL}/JSON/core/action/shutdown/", timeout=5)
        except Exception:
            pass
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    main()
