import { execFileSync } from 'node:child_process';
import {browserOptions} from './shared-browser.mjs';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { chromium } from '../RemotionStudio/node_modules/playwright/index.mjs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const contentRoot = execFileSync(
  'python',
  [path.join(__dirname, 'resolve_paths.py'), '--content-root'],
  { encoding: 'utf8', env: { ...process.env, PYTHONUTF8: '1' } },
).trim();
const lessonSlug = process.argv[2] || 't1-01-why-aerodynamics';
const buildDir = path.join(contentRoot, 'build', lessonSlug);
const shotsOutDir = path.join(buildDir, 'shots');
const htmlFile = path.join(buildDir, 'index.html');

if (!fs.existsSync(shotsOutDir)) {
  fs.mkdirSync(shotsOutDir, { recursive: true });
}

async function capture() {
  const fileUrl = pathToFileURL(htmlFile).href;
  console.log(`[Playwright] Opening local file from Content Root: ${fileUrl}`);

  const browser = await chromium.launch({ ...browserOptions(),
    headless: true,
    args: ['--allow-file-access-from-files', '--disable-web-security']
  });
  
  const page = await browser.newPage({
    viewport: { width: 1920, height: 1080 },
    deviceScaleFactor: 1
  });

  await page.goto(fileUrl, { waitUntil: 'load' });
  await page.waitForFunction(() => window.Reveal && window.Reveal.isReady());
  const totalSlides = await page.evaluate(() => window.Reveal.getTotalSlides());
  console.log(`[Playwright] Total slides discovered: ${totalSlides}`);

  let count = 0;
  for (let i = 0; i < totalSlides; i++) {
    await page.evaluate((idx) => window.Reveal.slide(idx), i);
    await page.waitForTimeout(300);

    const slideNum = String(i + 1).padStart(2, '0');
    const maxStep = await page.evaluate(() => {
      const currentSlide = window.Reveal.getCurrentSlide();
      const stepEls = currentSlide ? currentSlide.querySelectorAll('[data-step]') : [];
      let max = 1;
      stepEls.forEach(el => {
        const s = parseInt(el.getAttribute('data-step') || '1', 10);
        if (s > max) max = s;
      });
      return max;
    });

    for (let step = 1; step <= maxStep; step++) {
      await page.evaluate((s) => window.setSlideStep(s), step);
      await page.waitForTimeout(200);

      const shotName = `shot-${slideNum}-step-${step}.png`;
      const outPath = path.join(shotsOutDir, shotName);
      await page.screenshot({ path: outPath });
      count++;
      console.log(`[Captured ${count}] ${shotName}`);
    }
  }

  await browser.close();
  console.log(`[Playwright] Done capturing ${count} shots to ${shotsOutDir}`);
}

capture().catch((err) => {
  console.error('[Error during capture]', err);
  process.exit(1);
});
