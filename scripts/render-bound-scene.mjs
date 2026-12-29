// Only called with a project HTML path checked by scene_binding.py.
import {existsSync} from 'node:fs';
import {join, isAbsolute} from 'node:path';
import {pathToFileURL} from 'node:url';
import {chromium} from '../RemotionStudio/node_modules/playwright/index.mjs';
import {aiRoot, browserOptions} from './shared-browser.mjs';

const [tools, target, aspect, scale, rawFacts, fps, outMp4, seconds] = process.argv.slice(2);
if (!isAbsolute(target) || !target.endsWith('index.html')) throw Error('Local index.html required');
const imaging = join(aiRoot(), 'tools/ComfyUI/.venv/Scripts/python.exe');
if (existsSync(imaging)) process.env.EXPLAINER_PYTHON ||= imaging;
const load = name => import(pathToFileURL(join(tools, name)).href);
const {runReadcheck} = await load('readcheck.mjs');
const {renderExplainer} = await load('render-video.mjs');
const browser = await chromium.launch({...browserOptions(), headless:true});
const seen = new Set();
try {
  // Collect text from the exact layout snapshots that readcheck examines.
  const probe = {
    async newContext(options) {
      const context = await browser.newContext(options);
      return {
        close: () => context.close(),
        async newPage() {
          const page = await context.newPage();
          const evaluate = page.evaluate.bind(page);
          page.evaluate = async (...args) => {
            const result = await evaluate(...args);
            for (const box of result?.texts ?? []) {
              if ((box.alpha ?? 1) >= 0.45) seen.add(String(box.text));
            }
            return result;
          };
          return page;
        }
      };
    }
  };
  const report = await runReadcheck({target, aspects:[aspect], browserInstance:probe});
  console.log(JSON.stringify(report));
  const row = report.aspects[aspect];
  if (!report.passed || !row?.passed || row.issues.length) throw Error('readcheck failed');
  if (+seconds && Math.abs(+seconds - row.duration) > 1 / +fps) throw Error('Scene duration mismatch');
  const missing = JSON.parse(rawFacts).filter(f => ![...seen].some(text => {
    let i = text.indexOf(f);
    while (i >= 0) {
      const before = text[i - 1] ?? '';
      const after = text[i + f.length] ?? '';
      if (!( /^\d/.test(f) && /[.\d]/.test(before)) &&
          !( /\d$/.test(f) && /\d/.test(after))) return true;
      i = text.indexOf(f, i + 1);
    }
    return false;
  }));
  if (missing.length) throw Error('Missing sampled scene facts: ' + JSON.stringify(missing));
  await renderExplainer({target, aspect, fps:+fps, scale:+scale, outMp4,
    duration:+seconds || null, browserInstance:browser});
} finally {
  await browser.close();
}
