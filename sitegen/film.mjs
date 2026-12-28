// node sitegen/film.mjs <page url> <out.mp4> : headless Chrome steps window.seek(t), each distinct frame is captured once, ffmpeg joins them.
// Idle priority, two threads. CDP=<port> uses a headless Chrome that is already running.
import { spawn } from "node:child_process"; import { once } from "node:events"; import fs from "node:fs"; import os from "node:os";
const [url, out] = process.argv.slice(2), FPS = 30, dir = fs.mkdtempSync(os.tmpdir() + "/tl-"), port = process.env.CDP || 9400 + process.pid % 500, low = os.constants.priority.PRIORITY_LOW, sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const chrome = process.env.CDP ? null : spawn(process.env.CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe", ["--headless=new", `--remote-debugging-port=${port}`, `--user-data-dir=${dir}/profile`, "--no-first-run", "--hide-scrollbars", "about:blank"], { stdio: "ignore" });
if (chrome) os.setPriority(chrome.pid, low);
let t; for (let i = 0; i < 200 && !t; i++) { try { t = await (await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, { method: "PUT" })).json(); } catch { await sleep(200); } }
const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
let id = 0; const wait = {}; ws.onmessage = (m) => { const d = JSON.parse(m.data); wait[d.id]?.(d.result); };
const send = (method, params = {}) => new Promise((r) => { wait[++id] = r; ws.send(JSON.stringify({ id, method, params })); }), run = async (e) => (await send("Runtime.evaluate", { expression: e, awaitPromise: true, returnByValue: true })).result.value;
await send("Emulation.setDeviceMetricsOverride", { width: 1080, height: 1350, deviceScaleFactor: 1, mobile: false }); await send("Page.navigate", { url });
while (!(await run("window.READY === true"))) await sleep(100);
const frames = Math.round((await run("LENGTH")) * FPS), list = []; let last = "";
for (let n = 0; n < frames; n++) {
  const key = await run(`seek(${n / FPS}); document.getElementById("stage").innerHTML`);
  if (key !== last) { const f = `${String(n).padStart(5, "0")}.jpg`; fs.writeFileSync(`${dir}/${f}`, Buffer.from((await send("Page.captureScreenshot", { format: "jpeg", quality: 96 })).data, "base64")); list.push([f, 0]); last = key; }
  list.at(-1)[1]++;
}
fs.writeFileSync(`${dir}/list.txt`, "ffconcat version 1.0\n" + list.map(([f, k]) => `file ${f}\nduration ${(k / FPS).toFixed(6)}\n`).join("") + `file ${list.at(-1)[0]}\n`);
if (chrome) { send("Browser.close"); await sleep(900); } else await fetch(`http://127.0.0.1:${port}/json/close/${t.id}`);
const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "concat", "-i", `${dir}/list.txt`, "-an", "-vf", `fps=${FPS},scale=in_range=pc:out_range=tv,format=yuv420p`, "-frames:v", frames, "-threads", "2", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-movflags", "+faststart", out], { stdio: "inherit" }); os.setPriority(ff.pid, low);
const [code] = await once(ff, "close"); fs.rmSync(dir, { recursive: true, force: true }); console.log(frames, "frames,", list.length, "distinct", out); process.exit(code ?? 1);
