// node sitegen/film.mjs <page url> <out.mp4> : one headless Chrome steps window.seek(t); ffmpeg gets the frames. Idle priority, two threads.
import { spawn } from "node:child_process"; import fs from "node:fs"; import os from "node:os";
const [url, out] = process.argv.slice(2), FPS = 30, dir = fs.mkdtempSync(os.tmpdir() + "/tl-"), port = 9400 + process.pid % 500, low = os.constants.priority.PRIORITY_LOW;
const chrome = spawn(process.env.CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe", ["--headless=new", `--remote-debugging-port=${port}`, `--user-data-dir=${dir}`, "--no-first-run", "--hide-scrollbars", "about:blank"], { stdio: "ignore" }); os.setPriority(chrome.pid, low);
let t; for (let i = 0; i < 60 && !t; i++) { await new Promise((r) => setTimeout(r, 200)); try { t = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((x) => x.type === "page"); } catch {} }
const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
let id = 0; const wait = {}; ws.onmessage = (m) => { const d = JSON.parse(m.data); wait[d.id]?.(d.result); };
const send = (method, params = {}) => new Promise((r) => { wait[++id] = r; ws.send(JSON.stringify({ id, method, params })); }), run = async (e) => (await send("Runtime.evaluate", { expression: e, awaitPromise: true, returnByValue: true })).result.value;
await send("Emulation.setDeviceMetricsOverride", { width: 1080, height: 1350, deviceScaleFactor: 1, mobile: false }); await send("Page.navigate", { url });
while (!(await run("window.READY === true"))) await new Promise((r) => setTimeout(r, 100));
const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-r", FPS, "-i", "-", "-an", "-vf", "scale=in_range=pc:out_range=tv,format=yuv420p", "-threads", "2", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], { stdio: ["pipe", "inherit", "inherit"] }); os.setPriority(ff.pid, low);
const frames = Math.round((await run("LENGTH")) * FPS); let last = "", buf;
for (let n = 0; n < frames; n++) {
  // frames with nothing moving are sent again without another screenshot
  const key = await run(`seek(${n / FPS}); document.getElementById("stage").innerHTML + document.getElementById("flood").style.transform + (document.getElementById("heap").style.display === "" ? ${n} : "")`);
  if (key !== last) { buf = Buffer.from((await send("Page.captureScreenshot", { format: "jpeg", quality: 96 })).data, "base64"); last = key; }
  if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once("drain", r));
}
ff.stdin.end(); await new Promise((r) => ff.on("close", r)); send("Browser.close"); await new Promise((r) => setTimeout(r, 900)); fs.rmSync(dir, { recursive: true, force: true }); console.log(frames, "frames", out); process.exit(0);
