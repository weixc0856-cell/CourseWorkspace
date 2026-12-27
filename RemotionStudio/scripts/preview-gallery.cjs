// One index for the standalone preview roots. Keep legacy commands working.
const fs = require('node:fs');
const path = require('node:path');
const {spawnSync} = require('node:child_process');
const root = path.resolve(__dirname, '..');
const probes = path.join(root, 'src/probes');
const entries = fs.readdirSync(probes).filter(name => /^preview-.*\.tsx$/.test(name))
  .map(name => 'src/probes/' + name).concat('src/preview/b123.tsx');
const catalog = new Map();
for (const entry of entries) {
  const source = fs.readFileSync(path.join(root, entry), 'utf8');
  const ids = [...source.matchAll(/<Composition\s+id="([^"]+)"/g)].map(match => match[1]);
  if (!ids.length) throw Error('Missing composition ID: ' + entry);
  for (const id of ids) {
    if (catalog.has(id)) throw Error('Duplicate composition: ' + id);
    catalog.set(id, entry);
  }
}
const id = process.argv[2];
if (!id || id === '--check') {
  for (const [key, file] of catalog) console.log(key, file);
  if (id === '--check') {
    require('esbuild').buildSync({absWorkingDir:root, entryPoints:entries,
      outdir:'runtime/gallery-check', bundle:true, write:false, platform:'browser', loader:{'.woff':'file','.woff2':'file','.ttf':'file'},
      define:{'process.env.NODE_ENV':'"production"'}});
    console.log('Bundled in memory:', entries.length, 'roots,', catalog.size, 'compositions');
  }
} else {
  if (!catalog.has(id)) throw Error('Unknown preview: ' + id);
  const cli = path.join(root, 'node_modules/@remotion/cli/remotion-cli.js');
  const result = spawnSync(process.execPath, [cli, 'studio', catalog.get(id)],
    {cwd:root, stdio:'inherit'});
  if (result.error) throw result.error;
  process.exitCode = result.status ?? 1;
}
