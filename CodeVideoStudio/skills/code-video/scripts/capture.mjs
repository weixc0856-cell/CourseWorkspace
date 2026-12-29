// Capture a deterministic web page to MP4, frame by frame.
// The page must set window.READY = true when loaded and expose window.seek(t) (may return a Promise).
// usage: node capture.mjs PROJECT_DIR [--page index.html] [--fps 30] [--dur 12] [--size 1920x1080]
//                         [--out out/video.mp4] [--start 0] [--frames N] [--selector canvas] [--jpeg] [--gpu]
// Uses Playwright if installed, otherwise Puppeteer. Needs ffmpeg on PATH.
// Rasterisation defaults to SwiftShader (portable, machine-independent).
// --gpu opts into the host GPU; only use it when the capture is re-verified on
// that machine (see each shot's VERIFY.md determinism row).
import {browserOptions} from '../../../../scripts/shared-browser.mjs';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn, spawnSync } from 'node:child_process';

const argv = process.argv.slice(2);
const dir = path.resolve(argv[0] || '.');
const opt = (k, d) => { const i = argv.indexOf('--' + k); return i < 0 ? d : (argv[i + 1] && !argv[i + 1].startsWith('--') ? argv[i + 1] : true); };
const page_ = opt('page', 'index.html'), fps = +opt('fps', 30), [W, H] = String(opt('size', '1920x1080')).split('x').map(Number);
const out = path.resolve(dir, opt('out', 'out/video.mp4')), sel = opt('selector', null), jpeg = !!opt('jpeg', false);

// Long shots can be captured in deterministic chunks.  Each chunk is a plain
// invocation of this script with --start/--frames; the parts are concatenated.
const durArg = +opt('dur', 0);
const chunkSeconds = +opt('chunk-seconds', 0);
if (chunkSeconds > 0) {
  if (!durArg) throw new Error('--chunk-seconds requires --dur');
  const total = Math.round(durArg * fps);
  const chunkFrames = Math.max(1, Math.round(chunkSeconds * fps));
  const base = path.basename(out, path.extname(out));
  const parts = [];
  for (let start = 0; start < total; start += chunkFrames) {
    const frames = Math.min(chunkFrames, total - start);
    const part = path.join(path.dirname(out), `${base}.part${String(parts.length).padStart(3, '0')}.mp4`);
    const args = [process.argv[1], dir, '--page', String(page_), '--fps', String(fps), '--size', `${W}x${H}`,
      '--out', part, '--start', String(start), '--frames', String(frames)];
    if (sel) args.push('--selector', String(sel));
    if (jpeg) args.push('--jpeg');
    if (argv.includes('--gpu')) args.push('--gpu');
    const res = spawnSync(process.execPath, args, { stdio: 'inherit' });
    if (res.status !== 0) throw new Error(`chunk ${parts.length} failed (exit ${res.status})`);
    parts.push(part);
  }
  const list = path.join(path.dirname(out), `${base}.concat.txt`);
  fs.writeFileSync(list, parts.map(p => "file '" + p.split(String.fromCharCode(92)).join('/') + "'").join(String.fromCharCode(10)) + String.fromCharCode(10));
  let res = spawnSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-f', 'concat',
    '-safe', '0', '-i', list, '-c', 'copy', out], { stdio: 'inherit' });
  if (res.status !== 0) {
    res = spawnSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-f', 'concat',
      '-safe', '0', '-i', list, '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18',
      '-preset', 'medium', out], { stdio: 'inherit' });
  }
  if (res.status !== 0) throw new Error(`chunk concat failed (exit ${res.status})`);
  for (const part of parts) fs.rmSync(part, { force: true });
  fs.rmSync(list, { force: true });
  console.log(`wrote ${out} (${parts.length} chunks)`);
  process.exit(0);
}

const types = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.svg': 'image/svg+xml',
  '.ttf': 'font/ttf', '.otf': 'font/otf', '.woff': 'font/woff', '.woff2': 'font/woff2', '.wasm': 'application/wasm' };
const server = http.createServer((req, res) => {
  const cleanUrl = decodeURIComponent((req.url || '/').split('?')[0]);
  const p = path.resolve(dir, '.' + cleanUrl);
  const dirPrefix = dir.endsWith(path.sep) ? dir : dir + path.sep;
  if ((p !== dir && !p.startsWith(dirPrefix)) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': types[path.extname(p).toLowerCase()] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const url = `http://127.0.0.1:${server.address().port}/${page_}`;

// Import from the project folder first, so a local node_modules is found.
const { createRequire } = await import('node:module');
const req = createRequire(path.join(dir, 'package.json'));
const load = async name => { try { return req(name); } catch { return import(name); } };
const gpu = argv.includes('--gpu');
const glArgs = gpu
  ? ['--ignore-gpu-blocklist', '--enable-gpu']
  : ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'];
let browser = null;
let page = null;
let lib = null;
const errors = [];
let ffCode = 0;
try {
  try { lib = await load('playwright'); } catch { lib = null; }
  if (lib) {
    browser = await lib.chromium.launch({ ...browserOptions(), args: glArgs });   // launch errors (missing system libs) surface here
    page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
  } else {
    const puppeteer = (await load('puppeteer')).default;      // throws if neither is installed
    browser = await puppeteer.launch({ args: glArgs });
    page = await browser.newPage(); await page.setViewport({ width: W, height: H, deviceScaleFactor: 1 });
  }
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto(url);
  await page.waitForFunction(() => window.READY === true && typeof window.seek === 'function', null, { timeout: 120000 });
  const start = +opt('start', 0);
  const explicitFrames = +opt('frames', 0);
  const dur = +opt('dur', 0) || await page.evaluate(() => window.DUR || 0);
  if (!explicitFrames && !dur) throw new Error('give --dur, --frames, or set window.DUR');
  const total = explicitFrames || Math.round(dur * fps) - start;

  const target = sel ? await page.$(sel) : page;
  if (!target) throw new Error(`selector did not match any element: ${sel}`);

  fs.mkdirSync(path.dirname(out), { recursive: true });
  // JPEG frames arrive as full-range yuvj420p; convert to limited range so the
  // encode stays plain yuv420p (QC and downstream burns expect tv range).
  const ffIn = ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps), '-i', '-'];
  const ffRange = jpeg ? ['-vf', 'scale=in_range=pc:out_range=tv', '-color_range', 'tv'] : [];
  const ff = spawn('ffmpeg', [...ffIn, ...ffRange,
    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-preset', 'medium', '-movflags', '+faststart', '-an', out],
    { stdio: ['pipe', 'inherit', 'inherit'] });
  const ffClosed = new Promise((resolve, reject) => {
    ff.on('error', reject);
    ff.on('close', resolve);
  });
  const t0 = Date.now();
  try {
    for (let i = start; i < start + total; i++) {
      await page.evaluate(async t => { await window.seek(t); }, i / fps);
      const buf = await target.screenshot(jpeg ? { type: 'jpeg', quality: 95 } : { type: 'png' });
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
      if (errors.length) { console.error('page error at frame', i, errors); break; }
      if ((i - start) % fps === 0) process.stdout.write(`\rframe ${i - start + 1}/${total}  ${((Date.now() - t0) / (i - start + 1)).toFixed(0)} ms/frame`);
    }
  } finally {
    ff.stdin.end();
  }
  ffCode = await ffClosed;
} finally {
  if (browser) await browser.close().catch(() => {});
  server.close();
}
if (ffCode !== 0) {
  console.error(`\nffmpeg failed with exit code ${ffCode}`);
  process.exit(ffCode || 1);
}
console.log(`\nwrote ${out}`);
if (errors.length) process.exit(1);
