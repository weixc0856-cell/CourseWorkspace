import {existsSync, statSync} from 'node:fs';
import {join, parse} from 'node:path';
import {fileURLToPath} from 'node:url';

export function aiRoot(env = process.env) {
  return env.AI_ROOT || join(parse(fileURLToPath(import.meta.url)).root, 'AI');
}

export function browserOptions(env = process.env) {
  const override = env.COURSE_CHROME_EXECUTABLE;
  if (override && (!existsSync(override) || !statSync(override).isFile())) throw Error('Missing COURSE_CHROME_EXECUTABLE: ' + override);
  const shell = override || join(aiRoot(env), 'cache/browsers/chrome-headless-shell/win64/chrome-headless-shell-win64/chrome-headless-shell.exe');
  return existsSync(shell) && statSync(shell).isFile() ? {executablePath: shell} : {};
}
