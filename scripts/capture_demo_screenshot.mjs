import { mkdir, writeFile } from "node:fs/promises";
import { spawn } from "node:child_process";
import { setTimeout as delay } from "node:timers/promises";
import { fileURLToPath } from "node:url";

const ROOT = new URL("../", import.meta.url);
const OUT_DIR = new URL("docs/assets/", ROOT);
const OUT_FILE = new URL("docs/assets/demo-chat.png", ROOT);
const CHROME_PROFILE = new URL("tmp/chrome-demo-profile/", ROOT);
const APP_URL = "http://127.0.0.1:5174/";
const DEBUG_URL = "http://127.0.0.1:9222";
const QUESTION = "校外使用 VPN 访问校园网资源需要什么账号？";

const chromePath =
  process.env.CHROME_PATH ||
  "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";

async function main() {
  await mkdir(OUT_DIR, { recursive: true });

  const chrome = spawn(
    chromePath,
    [
      "--headless=new",
      "--disable-gpu",
      "--hide-scrollbars",
      "--remote-debugging-port=9222",
      "--window-size=1440,1000",
      "--user-data-dir=" + fileURLToPath(CHROME_PROFILE),
      "about:blank",
    ],
    { stdio: "ignore", windowsHide: true },
  );

  try {
    const webSocketDebuggerUrl = await waitForDebuggerUrl();
    const cdp = await connectCdp(webSocketDebuggerUrl);
    await cdp.send("Page.enable");
    await cdp.send("Runtime.enable");
    await cdp.send("Emulation.setDeviceMetricsOverride", {
      width: 1440,
      height: 1000,
      deviceScaleFactor: 1,
      mobile: false,
    });
    await cdp.send("Page.navigate", { url: APP_URL });
    await waitForLoad(cdp);
    await delay(1200);

    await cdp.send("Runtime.evaluate", {
      expression: `
        (() => {
          const textarea = document.querySelector('textarea');
          textarea.value = ${JSON.stringify(QUESTION)};
          textarea.dispatchEvent(new Event('input', { bubbles: true }));
          const button = document.querySelector('.send-button');
          button.click();
        })();
      `,
    });

    await delay(14000);
    await cdp.send("Runtime.evaluate", {
      expression: "document.querySelector('.sources')?.scrollTo(0, 0)",
    });
    const screenshot = await cdp.send("Page.captureScreenshot", {
      format: "png",
      captureBeyondViewport: false,
    });
    await writeFile(OUT_FILE, Buffer.from(screenshot.data, "base64"));
    await cdp.close();
    console.log(`saved: ${decodeURIComponent(OUT_FILE.pathname)}`);
  } finally {
    chrome.kill();
  }
}

async function waitForDebuggerUrl() {
  for (let i = 0; i < 50; i += 1) {
    try {
      const response = await fetch(`${DEBUG_URL}/json/new?${encodeURIComponent(APP_URL)}`, {
        method: "PUT",
      });
      if (response.ok) {
        const tab = await response.json();
        if (tab.webSocketDebuggerUrl) return tab.webSocketDebuggerUrl;
      }
    } catch {
      await delay(200);
    }
  }
  throw new Error("Chrome remote debugging endpoint did not become available.");
}

async function connectCdp(url) {
  const ws = new WebSocket(url);
  const callbacks = new Map();
  let nextId = 1;

  ws.addEventListener("message", (event) => {
    const message = JSON.parse(event.data);
    if (!message.id) return;
    const callback = callbacks.get(message.id);
    if (!callback) return;
    callbacks.delete(message.id);
    if (message.error) {
      callback.reject(new Error(message.error.message));
    } else {
      callback.resolve(message.result || {});
    }
  });

  await new Promise((resolve, reject) => {
    ws.addEventListener("open", resolve, { once: true });
    ws.addEventListener("error", reject, { once: true });
  });

  return {
    send(method, params = {}) {
      const id = nextId;
      nextId += 1;
      ws.send(JSON.stringify({ id, method, params }));
      return new Promise((resolve, reject) => callbacks.set(id, { resolve, reject }));
    },
    close() {
      ws.close();
    },
  };
}

async function waitForLoad(cdp) {
  for (let i = 0; i < 80; i += 1) {
    const result = await cdp.send("Runtime.evaluate", {
      expression: "document.readyState",
      returnByValue: true,
    });
    if (result.result?.value === "complete") return;
    await delay(250);
  }
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
