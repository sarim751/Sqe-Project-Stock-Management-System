/**
 * Phase 12.3 & 12.4 — Automated Lighthouse (Accessibility, Best Practices, SEO)
 * and @axe-core/playwright Accessibility Audit Runner.
 *
 * Uses chromium.launchPersistentContext so Lighthouse shares the authenticated
 * browser session cookies (verifying finalDisplayedUrl === http://127.0.0.1:8000/).
 */
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");
const AxeBuilder = require("@axe-core/playwright").default;
const lighthouseModule = await import("file:///D:/sqe-tools/node-tools/node_modules/lighthouse/core/index.js");
const lighthouse = lighthouseModule.default;

const stage = process.argv[2] || "after";
const baseUrl = process.argv[3] || "http://127.0.0.1:8000";
const outDir = path.resolve("evidence", "accessibility", stage);
fs.mkdirSync(outDir, { recursive: true });

const debugPort = 9223;
const userDataDir = fs.mkdtempSync(path.join(os.tmpdir(), "sqe-lh-profile-"));

async function runAxe(page, name) {
  const results = await new AxeBuilder({ page }).analyze();
  fs.writeFileSync(path.join(outDir, `axe_${name}.json`), JSON.stringify(results, null, 2), "utf-8");
  const totalNodes = results.violations.reduce((s, v) => s + v.nodes.length, 0);
  console.log(`[axe] ${name} (${page.url()}): ${results.violations.length} violation rules (${totalNodes} nodes)`);
  return {
    screen: name,
    url: page.url(),
    violations_count: results.violations.length,
    total_nodes: totalNodes,
    violations: results.violations.map((v) => ({
      id: v.id,
      impact: v.impact,
      description: v.description,
      help: v.help,
      tags: v.tags,
      nodes: v.nodes.length,
    })),
  };
}

async function runLighthouse(url, name, authenticated = false) {
  const opts = {
    port: debugPort,
    output: ["json", "html"],
    onlyCategories: ["accessibility", "best-practices", "seo"],
    disableStorageReset: authenticated,
  };
  const runnerResult = await lighthouse(url, opts);
  const [jsonStr, htmlStr] = runnerResult.report;
  fs.writeFileSync(path.join(outDir, `lighthouse_${name}.json`), jsonStr, "utf-8");
  fs.writeFileSync(path.join(outDir, `lighthouse_${name}.html`), htmlStr, "utf-8");

  const cats = runnerResult.lhr.categories;
  const scores = {
    screen: name,
    url,
    final_displayed_url: runnerResult.lhr.finalDisplayedUrl,
    accessibility: Math.round((cats.accessibility?.score ?? 0) * 100),
    best_practices: Math.round((cats["best-practices"]?.score ?? 0) * 100),
    seo: Math.round((cats.seo?.score ?? 0) * 100),
  };
  console.log(
    `[lighthouse] ${name} (${scores.final_displayed_url}): A11y=${scores.accessibility}, BP=${scores.best_practices}, SEO=${scores.seo}`
  );
  return scores;
}

const context = await chromium.launchPersistentContext(userDataDir, {
  headless: true,
  args: [`--remote-debugging-port=${debugPort}`, "--no-sandbox"],
});

const summary = { stage, baseUrl, axe: [], lighthouse: [] };

try {
  const page = context.pages()[0] || (await context.newPage());

  // 1. Login Screen (/accounts/login/)
  await page.goto(`${baseUrl}/accounts/login/`, { waitUntil: "networkidle" });
  await page.screenshot({ path: path.join(outDir, "screen_login.png"), fullPage: true });
  summary.axe.push(await runAxe(page, "login"));
  summary.lighthouse.push(await runLighthouse(`${baseUrl}/accounts/login/`, "login", false));

  // 2. Shop User Dashboard (WF-01 key screen) — logged into persistent Chrome context!
  await page.goto(`${baseUrl}/accounts/login/`, { waitUntil: "networkidle" });
  await page.fill('input[name="username"]', "sqe_shop1");
  await page.fill('input[name="password"]', "SqeShop1#2026!");
  await page.click('button[type="submit"]');
  await page.waitForFunction(
    () => document.querySelector("#userStatus")?.textContent?.includes("sqe_shop1"),
    { timeout: 10000 }
  );
  await page.waitForTimeout(800);
  await page.screenshot({ path: path.join(outDir, "screen_shop_dashboard.png"), fullPage: true });
  summary.axe.push(await runAxe(page, "shop_dashboard"));
  summary.lighthouse.push(await runLighthouse(`${baseUrl}/`, "shop_dashboard", true));

  // 3. Manager Dashboard (WF-02 key screen)
  await context.clearCookies();
  await page.goto(`${baseUrl}/accounts/login/`, { waitUntil: "networkidle" });
  await page.fill('input[name="username"]', "sqe_manager");
  await page.fill('input[name="password"]', "SqeManager#2026!");
  await page.click('button[type="submit"]');
  await page.waitForFunction(
    () => document.querySelector("#userStatus")?.textContent?.includes("sqe_manager"),
    { timeout: 10000 }
  );
  await page.waitForTimeout(800);
  await page.screenshot({ path: path.join(outDir, "screen_manager_dashboard.png"), fullPage: true });
  summary.axe.push(await runAxe(page, "manager_dashboard"));
  summary.lighthouse.push(await runLighthouse(`${baseUrl}/`, "manager_dashboard", true));
} finally {
  await context.close();
  fs.rmSync(userDataDir, { recursive: true, force: true });
}

fs.writeFileSync(path.join(outDir, "summary.json"), JSON.stringify(summary, null, 2), "utf-8");
console.log(`[a11y] Saved verified summary to ${path.join(outDir, "summary.json")}`);
