/** Exercise the offline catalog in an existing Chrome or Edge installation. */
import { spawn } from "node:child_process";
import { once } from "node:events";
import assert from "node:assert/strict";
import { mkdir, mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { setTimeout as delay } from "node:timers/promises";

const [chrome, html, screenshot] = process.argv.slice(2);
assert(chrome && html, "usage: node check_full_catalog_browser.mjs CHROME CATALOG [SCREENSHOT.png]");
const profile = await mkdtemp(join(tmpdir(), "cer-catalog-chrome-"));
const child = spawn(chrome, [
  "--headless=new", "--disable-background-networking", "--no-first-run",
  "--remote-debugging-port=0", "--user-data-dir=" + profile, "about:blank"
], { stdio: "ignore", windowsHide: true });
let socket;

async function until(fn, label) {
  for (let attempts = 0; attempts < 100; attempts++) {
    try {
      const value = await fn();
      if (value) return value;
    } catch (error) {
      if (attempts === 99) throw error;
    }
    await delay(100);
  }
  throw new Error("Timed out: " + label);
}

try {
  const port = await until(async () => (await readFile(join(profile, "DevToolsActivePort"), "utf8"))
    .split(/\r?\n/)[0], "DevToolsActivePort");
  const targets = await (await fetch("http://127.0.0.1:" + port + "/json/list")).json();
  socket = new WebSocket(targets.find(target => target.type === "page").webSocketDebuggerUrl);
  await once(socket, "open");
  let serial = 0;
  const pending = new Map();
  const errors = [];
  socket.addEventListener("message", event => {
    const data = JSON.parse(event.data);
    if (data.method === "Runtime.exceptionThrown") errors.push(data.params.exceptionDetails.text);
    if (!pending.has(data.id)) return;
    const callbacks = pending.get(data.id);
    pending.delete(data.id);
    if (data.error) callbacks.reject(new Error(data.error.message));
    else callbacks.resolve(data.result);
  });
  function request(method, params = {}) {
    return new Promise((resolve, reject) => {
      const id = ++serial;
      pending.set(id, { resolve, reject });
      socket.send(JSON.stringify({ id, method, params }));
    });
  }
  async function evaluate(expression) {
    const result = await request("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
    assert(!result.exceptionDetails, JSON.stringify(result.exceptionDetails));
    return result.result.value;
  }
  await request("Runtime.enable");
  await request("Emulation.setDeviceMetricsOverride", { width: 1440, height: 1080, deviceScaleFactor: 1, mobile: false });
  await request("Page.navigate", { url: pathToFileURL(resolve(html)).href });
  await until(() => evaluate('document.querySelectorAll("#tasks > li").length'), "catalog rendered");
  assert.equal(await evaluate('document.querySelectorAll("#tasks > li").length'), 13);
  assert.equal(await evaluate('document.querySelectorAll("#results > li").length'), 24);
  assert.equal(await evaluate("JSON.parse(document.getElementById('catalog-data').textContent).skills.length"), 1053);
  if (screenshot) {
    await evaluate("document.fonts.ready");
    await evaluate("document.getElementById('finder-title').scrollIntoView({block:'start'}); window.scrollBy(0,-28)");
    const capture = await request("Page.captureScreenshot", { format: "png" });
    await mkdir(dirname(resolve(screenshot)), { recursive: true });
    await writeFile(resolve(screenshot), Buffer.from(capture.data, "base64"));
    await evaluate("window.scrollTo(0,0)");
  }
  await evaluate('document.getElementById("more").click()');
  assert.equal(await evaluate('document.querySelectorAll("#results > li").length'), 48);
  await evaluate('document.getElementById("search").value="sua loi co kiem thu"; document.getElementById("search").dispatchEvent(new Event("input"))');
  assert.equal(await evaluate('document.querySelectorAll("#results > li").length'), 1);
  assert.equal(await evaluate('document.querySelector("#results code").textContent'),
    "$codex-engineering-research:superpowers-test-driven-development");
  await evaluate('document.getElementById("group").value="research";document.getElementById("group").dispatchEvent(new Event("change"))');
  assert.match(await evaluate('document.getElementById("matches").textContent'), /Không tìm thấy/);
  await evaluate('document.getElementById("search").value="";document.getElementById("source").value="ars";document.getElementById("source").dispatchEvent(new Event("change"))');
  assert.equal(await evaluate('document.querySelector("#results code").textContent'),
    "$codex-engineering-research:ars-academic-research-suite");
  await evaluate('Object.defineProperty(navigator,"clipboard",{configurable:true,value:{writeText:async value=>{window.lastCopied=value}}});document.querySelector("#results button").click()');
  assert.equal(await evaluate("window.lastCopied"), "$codex-engineering-research:ars-academic-research-suite");
  await evaluate('Object.defineProperty(navigator,"clipboard",{configurable:true,value:{writeText:async ()=>{throw Error("denied")}}});document.querySelector("#results button").click()');
  assert.equal(await evaluate('document.getElementById("fallback").open'), true);
  assert.equal(await evaluate('document.getElementById("manual-copy").value'),
    "$codex-engineering-research:ars-academic-research-suite");
  await evaluate(`document.querySelector('#fallback').close()`);

  assert(await evaluate(`(() => {
    const fields = ['search', 'group', 'source'];
    return document.documentElement.lang === 'vi' &&
      fields.every(id => document.getElementById(id).labels.length === 1);
  })()`));

  assert(await evaluate(`(() => {
    const link = document.querySelector('header a');
    return link.hash === '#finder-title' && document.querySelector(link.hash).tagName === 'H2';
  })()`));

  assert.deepEqual(await evaluate(`Array.from(document.querySelector('#group').options, option => option.value)`),
    ["", "engineering", "research", "ml", "tools"]);

  assert(await evaluate(`(() => {
    const select = document.querySelector('#source');
    return Array.from(select.options).some(option => option.value === 'openai' && option.text === 'openai/plugins') &&
      Array.from(select.options).some(option => option.value === 'ponytail' && option.text === 'DietrichGebert/ponytail');
  })()`));

  assert(await evaluate(`(() => {
    const card = Array.from(document.querySelectorAll('#tasks > li')).find(
      row => row.querySelector('code').textContent.endsWith(':matt-domain-modeling'));
    const button = card.querySelector('button');
    return button.type === 'button' && button.getAttribute('aria-label').includes(card.querySelector('h3').textContent);
  })()`));

  async function field(id, value) {
    await evaluate(`(() => {
      const control = document.getElementById(${JSON.stringify(id)});
      control.value = ${JSON.stringify(value)};
      control.dispatchEvent(new Event(control.tagName === "INPUT" ? "input" : "change"));
    })()`);
  }

  await field("search", "");
  await field("source", "");
  await field("group", "");
  await evaluate(`document.querySelector('#more').click()`);
  assert(await evaluate(`document.activeElement === document.querySelectorAll('#results > li')[24].querySelector('button')`));

  await field("search", "");
  await field("source", "");
  await field("group", "");
  await evaluate(`document.querySelector('#more').click()`);
  await field("group", "engineering");
  assert.equal(await evaluate(`document.querySelector('#results').childElementCount`), 24);

  function visibleCommands() {
    return evaluate(`Array.from(document.querySelectorAll('#results code'), code => code.textContent)`);
  }

  await field("group", "");
  await field("source", "");
  await field("search", "sửa lỗi có kiểm thử");
  const normal = await visibleCommands();
  await field("search", "  kiểm    thử   lỗi  sửa có  ");
  assert.deepEqual(await visibleCommands(), normal);
  assert.equal(normal[0], "$codex-engineering-research:superpowers-test-driven-development");

  await field("group", "");
  await field("source", "");
  await field("search", "đọc kiến trúc codebase");
  const accented = await visibleCommands();
  await field("search", "doc kien truc codebase");
  assert.deepEqual(await visibleCommands(), accented);
  assert.deepEqual(accented, ["$codex-engineering-research:graphify-graphify"]);

  await field("search", "");
  await field("group", "engineering");
  await field("source", "ars");
  assert.deepEqual(await visibleCommands(), []);
  assert(await evaluate(`document.querySelector('#more').hidden`));
  await field("group", "");
  await field("source", "");
  assert.equal((await visibleCommands()).length, 24);
  assert(await evaluate(`!document.querySelector('#more').hidden`));

  await field("source", "ars");
  await evaluate(`Object.defineProperty(navigator, 'clipboard', {
    configurable: true, value: {writeText: async () => {}}});
    document.querySelector('#results button').click()`);
  assert(await evaluate(`document.querySelector('#feedback').getAttribute('role') === 'status' &&
    document.querySelector('#feedback').textContent.includes('ars-academic-research-suite')`));

  await field("source", "ars");
  await evaluate(`Object.defineProperty(navigator, 'clipboard', {
    configurable: true, value: {writeText: async () => { throw Error('denied'); }}});
    document.querySelector('#results button').click()`);
  assert(await evaluate(`(() => {
    const input = document.querySelector('#manual-copy');
    return input.readOnly && document.activeElement === input && input.selectionStart === 0 &&
      input.selectionEnd === input.value.length && input.getAttribute('aria-describedby') === 'fallback-help';
  })()`));
  await evaluate(`document.querySelector('#fallback').close()`);

  await field("source", "ars");
  await evaluate(`Object.defineProperty(navigator, 'clipboard', {
    configurable: true, value: {writeText: async () => { throw Error('denied'); }}});
    const trigger = document.querySelector('#results button');
    trigger.focus();
    trigger.click()`);
  await request("Input.dispatchKeyEvent", { type: "rawKeyDown", key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 });
  await request("Input.dispatchKeyEvent", { type: "keyUp", key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 });
  await until(() => evaluate(`!document.querySelector('#fallback').open`), "Escape closes manual copy");
  assert(await evaluate(`document.activeElement === document.querySelector('#results button')`));

  await request("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await evaluate('document.getElementById("fallback").close()');
  assert(await evaluate("document.documentElement.scrollWidth <= window.innerWidth"));
  assert.deepEqual(errors, []);
  console.log("Browser check passed: starter tasks, 1,053 indexed skills, paging, accent-insensitive search, group and source filters, copy, manual fallback and mobile width.");
} finally {
  socket?.close();
  if (child.exitCode == null) {
    child.kill();
    await Promise.race([once(child, "exit"), delay(2000)]).catch(() => {});
  }
  await rm(profile, { recursive: true, force: true, maxRetries: 6, retryDelay: 200 });
}
