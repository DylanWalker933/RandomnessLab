import { spawn } from "node:child_process";
import { createInterface } from "node:readline";
import { mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import assert from "node:assert/strict";
const version = JSON.parse(readFileSync("src-tauri/tauri.conf.json")).version;
const dir = mkdtempSync(join(tmpdir(), "lab-smoke-"));
const child = spawn("src-tauri/target/release/engine/lab-engine.exe", [], {
  windowsHide: true,
  env: { ...process.env, LOCALAPPDATA: dir, RNGLAB_VERSION: version },
});
child.stderr.pipe(process.stderr);
const timer = setTimeout(() => {
  child.kill();
  process.exitCode = 1;
}, 45000);
child.on("exit", () => clearTimeout(timer));
const lines = createInterface({ input: child.stdout })[Symbol.asyncIterator]();
const next = async () => JSON.parse((await lines.next()).value);
let id = 0;
const send = (op, payload = {}) =>
  child.stdin.write(JSON.stringify({ op, id: ++id, ...payload }) + "\n");
try {
  send("hello");
  assert.equal((await next()).value.result.version, version);
  send("generators");
  const specs = (await next()).value.result;
  assert.equal(specs.length, 10);
  for (const { kind } of specs) {
    send("generate", { kind, bits: 1000000 });
    const { value } = await next();
    assert.equal(value.result?.size, 125000, value.error);
    assert.equal(value.result.generated.kind, kind);
  }
  console.log("Packaged sources OK", specs.length);
  send("start", {
    files: [{ path: "E:/BigCreate/测试样本集/01_random.bin", format: "auto" }],
    length: 1000000,
    tests: ["nist.frequency"],
    keep_tail: true,
    preview: false,
    alpha: 0.01,
    workers: 1,
  });
  for (;;) {
    const { event, value } = await next();
    if (event === "reply") assert(!value.error);
    if (event === "finish") {
      assert.equal(value[1], "finished", value[2].error);
      assert.equal(value[2].completed, 1);
      console.log(version, value[1], value[2].sources[0].bits);
      break;
    }
  }
} finally {
  child.stdin.end();
}
