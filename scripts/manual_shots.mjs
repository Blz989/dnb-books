// Usage: node scripts/manual_shots.mjs <base_url> <out_dir>
// Signs in as the seed_demo user and saves each screen the staff manual shows as <out_dir>/<name>.jpg.
// Run it against a demo database only (scripts/build_manual.sh does). Dev tool; uses the container's Playwright.
import { createRequire } from "node:module";
import { mkdirSync } from "node:fs";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");

const [baseUrl, outDir] = process.argv.slice(2);
if (!baseUrl || !outDir) {
  console.error("usage: node scripts/manual_shots.mjs <base_url> <out_dir>");
  process.exit(2);
}
mkdirSync(outDir, { recursive: true });

// Each screen: name (the manual's {% shot "name" %}), path, or open: [list path, link prefix] to open the first
// matching document, then optional steps run before the picture. full: true captures the whole page.
const SHOTS = [
  { name: "signin", path: "/accounts/login/", signedOut: true },
  { name: "home", path: "/" },
];

async function openFirst(page, listPath, prefix) {
  await page.goto(baseUrl + listPath);
  const href = await page.$$eval(`a[href^="${prefix}"]`, (as, p) => {
    const a = as.find((x) => x.getAttribute("href") !== p && !x.getAttribute("href").endsWith("/new/"));
    return a ? a.getAttribute("href") : null;
  }, prefix);
  if (!href) throw new Error(`no link starting ${prefix} on ${listPath}`);
  await page.goto(baseUrl + href);
}

const browser = await chromium.launch();
let failed = 0;
try {
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 }, colorScheme: "light" });
  const page = await context.newPage();
  for (const s of SHOTS.filter((x) => x.signedOut)) {
    await page.goto(baseUrl + s.path);
    await page.screenshot({ path: `${outDir}/${s.name}.jpg`, type: "jpeg", quality: 82, fullPage: !!s.full });
  }
  await page.goto(baseUrl + "/accounts/login/");
  await page.fill("#id_username", "demo");
  await page.fill("#id_password", "demo-pass-123");
  await Promise.all([page.waitForNavigation(), page.click("button[type=submit]")]);
  for (const s of SHOTS.filter((x) => !x.signedOut)) {
    try {
      if (s.open) await openFirst(page, ...s.open);
      else await page.goto(baseUrl + s.path);
      if (s.steps) await s.steps(page);
      await page.screenshot({ path: `${outDir}/${s.name}.jpg`, type: "jpeg", quality: 82, fullPage: !!s.full });
    } catch (e) {
      failed += 1;
      console.error(`${s.name}: ${e.message}`);
    }
  }
  await context.close();
} finally {
  await browser.close();
}
if (failed) process.exit(1);
