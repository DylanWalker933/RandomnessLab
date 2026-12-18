import { chromium } from "playwright-core";
import { execFileSync, spawn } from "node:child_process";
import { mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { setTimeout as delay } from "node:timers/promises";
import assert from "node:assert/strict";
const dir = mkdtempSync(join(tmpdir(), "lab-ui-"));
const version =
  process.argv[4] ||
  JSON.parse(readFileSync("src-tauri/tauri.conf.json")).version;
const historyDb = process.argv[3];
if (historyDb) {
  execFileSync("python", [
    "-c",
    `
import sqlite3, sys
from pathlib import Path
source, dest = map(Path, sys.argv[1:])
dest.parent.mkdir(parents=True)
with sqlite3.connect(source.resolve().as_uri()+'?mode=ro',uri=True) as old, sqlite3.connect(dest) as new:
    old.backup(new)
`,
    historyDb,
    join(dir, "RandomnessLab", "v2.1.0", "results.sqlite3"),
  ]);
  console.log("PDF UI test", dir);
}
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
  if (historyDb) {
    await nav(5);
    for (const name of ["English", "Français", "报告封面"])
      await page.getByRole("checkbox", { name, exact: true }).check();
    for (const [name, file] of [
      ["PDF", "三语报告.pdf"],
      ["HTML + PDF", "联合报告.html"],
    ]) {
      const target = join(dir, file);
      await page.getByRole("button", { name, exact: true }).click();
      await page.getByRole("button", { name: "导出报告", exact: true }).click();
      execFileSync(
        "powershell.exe",
        [
          "-NoProfile",
          "-File",
          "tools/save-test-report.ps1",
          String(app.pid),
          target,
        ],
        { windowsHide: true, timeout: 20000 },
      );
      const start = Date.now();
      const bar = page.locator(".export-progress");
      await bar.waitFor();
      if (process.env.LAB_STRESS) {
        await page.waitForFunction(() => document.querySelector(".export-progress")?.textContent.includes("渲染 PDF"), undefined, {timeout:60000});
        await page.screenshot({path:"artifacts/export.png"});
        await nav(0);
        await nav(5);
        await bar.waitFor();
      }
      await page
        .locator(".alert")
        .or(page.getByText(target, { exact: false }))
        .first()
        .waitFor({ timeout: 600000 });
      console.log(name, Date.now() - start, "ms");
      if (await page.locator(".alert").count())
        throw Error(await page.locator(".alert").innerText());
      const bytes = readFileSync(target.replace(/\.html$/, ".pdf"));
      assert.equal(bytes.subarray(0, 5).toString(), "%PDF-");
      assert(bytes.subarray(-32).toString().trim().endsWith("%%EOF"));
      assert.equal(await bar.locator("progress").getAttribute("value"),"100");
      console.log("Saved", bytes.length, "bytes");
    }
  } else {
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
    await page.locator(".hero .row b").first().waitFor();
    await page.screenshot({ path: "artifacts/dashboard.png" });
    await page.getByRole("button", { name: "生成实验室" }).click();
    const lab = page.locator(".generator");
    await lab.locator("select").selectOption("sha256");
    await lab.locator("#file-count").fill("3");
    await lab.locator("#lab-seed").fill("lab-demo");
    await lab.getByRole("button", { name: /T0/ }).click();
    for (const lang of [1, 2, 0]) {
      await page.locator("header select").selectOption({ index: lang });
      assert(
        await page
          .locator("main")
          .evaluate((el) => el.scrollWidth <= el.clientWidth + 1),
      );
    }
    await lab.locator(".primary").click();
    await page
      .locator(".source-kind")
      .getByText(/lab-demo/).first()
      .waitFor();
    assert.equal(await page.locator(".source-kind").count(), 3);
    await page.screenshot({ path: "artifacts/generator.png" });
    await lab.getByRole("button", { name: "NIST 参考样本" }).click();
    await lab.locator("select").selectOption("reference:data.sha1");
    await lab.locator(".primary").click();
    await page
      .locator(".source-kind")
      .filter({ hasText: "data.sha1" })
      .waitFor();
    await nav(2);
    await page.getByRole("button", { name: "仅选 T0", exact: true }).click();
    await page.locator(".dock button").click();
    await page.locator(".screening tbody tr").first().waitFor();
    assert.equal(await page.locator(".screening td.pass").count(), 3);
    assert.equal(await page.locator(".screening td.na").count(), 3);
    await page.screenshot({ path: "artifacts/screening.png" });
    await nav(5);
    await page.getByText("预览 HTML 摘要", { exact: true }).click();
    await page.frameLocator("iframe").locator(".screen-table").waitFor();
    assert(
      (await page.locator("iframe").getAttribute("srcdoc")).includes(
        "lab-demo",
      ),
    );
    await nav(4);
    await page.locator("main .source button").first().click();
    await page.locator(".dock button").waitFor();
    assert(
      await page.getByRole("checkbox", { name: /BSI AIS 31 T0/ }).isChecked(),
    );
    assert.equal(await page.locator(".source-kind").count(), 4);
    assert.equal(await page.locator(".alert").count(), 0);
  }
  console.log("Desktop UI OK", version);
} catch (e) {
  console.error(e);
  if (page) console.log((await page.locator("body").innerText()).slice(0, 650));
  process.exitCode = 1;
} finally {
  await browser?.close();
  app.kill();
}
