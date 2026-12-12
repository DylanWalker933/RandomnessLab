import { chromium } from "playwright-core";
import { spawn } from "node:child_process";
import { mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { setTimeout as delay } from "node:timers/promises";
import assert from "node:assert/strict";
const dir = mkdtempSync(join(tmpdir(), "lab-ui-"));
const version = JSON.parse(readFileSync("src-tauri/tauri.conf.json")).version;
const app = spawn(
  process.argv[2] || "src-tauri/target/release/RandomnessLab.exe",
  [],
  {
    windowsHide: true,
    env: {
      ...process.env,
      LOCALAPPDATA: dir,
      WEBVIEW2_USER_DATA_FOLDER: dir,
      WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS: "--remote-debugging-port=0",
    },
  },
);
let browser, page;
try {
  let port;
  for (let i = 0; i < 100 && !port; i++) {
    await delay(100);
    for (const f of ["DevToolsActivePort", "EBWebView/DevToolsActivePort"])
      try {
        port = Number(readFileSync(join(dir, f), "utf8").split("\n")[0]);
      } catch {}
  }
  assert(port, dir);
  browser = await chromium.connectOverCDP(`http://127.0.0.1:${port}`);
  for (let i = 0; i < 50 && !page; i++) {
    page = browser.contexts()[0].pages()[0];
    await delay(100);
  }
  page.setDefaultTimeout(15000);
  page.on("pageerror", (e) => console.error(e.message));
  page.on("console", (msg) => {
    if (msg.type() === "error") console.error(msg.text().slice(0, 300));
  });
  await page.waitForSelector("button.family");
  assert.equal(await page.locator("header code").innerText(), "v" + version);
  await page.screenshot({ path: "artifacts/home.png" });
  const nav = (i) => page.locator("aside button").nth(i).click();
  for (const lang of [1, 2, 0]) {
    await page.locator("header select").selectOption({ index: lang });
    for (const i of [0, 1, 2, 3, 4, 5, 6, 7]) {
      await nav(i);
      assert(
        await page
          .locator("main")
          .evaluate((el) => el.scrollWidth <= el.clientWidth + 1),
        `overflow ${lang}/${i}`,
      );
    }
  }
  await page.evaluate(() =>
    window.__TAURI_INTERNALS__.invoke("plugin:event|emit", {
      event: "tauri://drag-drop",
      payload: {
        paths: [
          "E:/BigCreate/测试样本集/01_random.bin",
          "E:/BigCreate/测试样本集/04_all_zero.bin",
        ],
        position: { x: 50, y: 50 },
      },
    }),
  );
  await page.locator(".source").first().waitFor();
  await nav(2);
  await page.locator(".source button").first().click();
  await page.locator(".info").waitFor();
  await page.screenshot({ path: "artifacts/testing.png" });
  await page.locator(".dock button").click();
  await page.locator(".stats").waitFor({ timeout: 90000 });
  await page.waitForSelector("tbody tr");
  assert.equal(await page.locator("canvas").count(), 4);
  await page.locator(".heat button").first().click();
  await page
    .locator("main")
    .getByText(/SHA-256/)
    .waitFor();
  await page.locator("main").evaluate((el) => el.scrollTo(0, 0));
  await page.screenshot({ path: "artifacts/analysis.png" });
  await nav(5);
  await page.getByText("预览 HTML 摘要", { exact: true }).click();
  await page.waitForSelector("iframe");
  assert(
    (await page.locator("iframe").getAttribute("srcdoc")).includes(
      "01_random.bin",
    ),
  );
  await page.frameLocator("iframe").locator(".report-hero").first().waitFor();
  await nav(4);
  await page.locator("main .source button").first().click();
  await page.locator(".dock button").waitFor();
  await nav(0);
  await page.locator(".hero .row").waitFor();
  await page.screenshot({ path: "artifacts/dashboard.png" });
  assert.equal(await page.locator(".alert").count(), 0);
  console.log("Desktop UI OK", version);
} catch (e) {
  console.error(e);
  if (page) console.log((await page.locator("body").innerText()).slice(0, 650));
  process.exitCode = 1;
} finally {
  await browser?.close();
  app.kill();
}
