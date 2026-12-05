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
const clickText = (text) => async (page) => {
  await Promise.all([page.waitForLoadState(), page.click(`text=${text}`)]);
  await page.waitForLoadState("networkidle");
};
const scrollTo = (selector) => async (page) => { await page.locator(selector).first().scrollIntoViewIfNeeded(); };

const SHOTS = [
  // 1. Getting started
  { name: "signin", path: "/accounts/login/", signedOut: true },
  { name: "home", path: "/" },
  // 2. Customers and sales
  { name: "customers", path: "/customers/" },
  { name: "customer", open: ["/customers/", "/customers/1"] },
  { name: "quick-customer", path: "/sales/invoices/new/", steps: async (page) => {
    await page.click("text=+ New customer");
    await page.waitForSelector("dialog[open] form");
  } },
  { name: "sales-order-new", path: "/sales/orders/new/" },
  { name: "sales-order", open: ["/sales/orders/", "/sales/orders/SO"] },
  { name: "invoice-shipment", open: ["/sales/orders/", "/sales/orders/SO"], steps: clickText("Invoice a shipment") },
  { name: "invoice-new", path: "/sales/invoices/new/" },
  { name: "invoice", open: ["/sales/invoices/", "/sales/invoices/INV"] },
  { name: "payment", path: "/sales/payments/new/?customer=1" },
  { name: "deposit-new", path: "/sales/deposits/new/" },
  { name: "credit-new", path: "/sales/credits/new/" },
  { name: "return-adjustment", path: "/items/adjust/", steps: async (page) => {
    await page.fill("input[name=lines-0-sku]", "BOLT-14");
    await page.fill("input[name=lines-0-quantity]", "2");
    await page.selectOption("select[name=lines-0-reason]", "Other");
    await page.fill("input[name=lines-0-note]", "Customer return on CN-00002");
    const value = await page.$eval("select[name=lines-0-account]", (s) =>
      [...s.options].find((o) => o.text.includes("Cost of Goods Sold")).value);
    await page.selectOption("select[name=lines-0-account]", value);
  } },
  { name: "statement", path: "/sales/customers/1/statement/" },
  // 3. Vendors and purchases
  { name: "vendors", path: "/vendors/" },
  { name: "po-new", path: "/purchasing/orders/new/" },
  { name: "po", open: ["/purchasing/orders/", "/purchasing/orders/PO"] },
  { name: "po-bill", open: ["/purchasing/orders/", "/purchasing/orders/PO"], steps: clickText("Bill this order") },
  { name: "bill-new", path: "/purchasing/bills/new/" },
  { name: "pay-bills", path: "/purchasing/pay/" },
  { name: "checks", path: "/banking/checks/" },
  { name: "vendor-return", path: "/purchasing/credits/new/" },
  { name: "recurring-bills", path: "/purchasing/recurring/" },
  // 4. Items and stock
  { name: "items", path: "/items/" },
  { name: "item", path: "/items/BOLT-14/" },
  { name: "count-new", path: "/items/counts/new/" },
  // 5. Banking
  { name: "bank-accounts", path: "/banking/" },
  { name: "bank-account", path: "/banking/1/" },
  { name: "inbox", path: "/banking/inbox/" },
  { name: "transfer-new", path: "/banking/transfers/new/" },
  { name: "reconcile-start", path: "/banking/reconcile/1/" },
  // 6. Reports
  { name: "reports", path: "/reports/" },
  { name: "profit-and-loss", path: "/reports/profit-and-loss/" },
  { name: "ar-aging", path: "/reports/ar-aging/" },
  // 7. Month end
  { name: "handling", path: "/handling/" },
  { name: "month-close", path: "/books/month-close/" },
  { name: "journal", path: "/books/journal/" },
  // 8. Attachments
  { name: "attachments", open: ["/sales/invoices/", "/sales/invoices/INV"], steps: scrollTo("text=Attachments >> nth=-1") },
  // 9. Admin
  { name: "users", path: "/settings/users/" },
  { name: "audit-log", path: "/settings/audit-log/" },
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
