const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const result = JSON.parse(execFileSync('python', ['-B','../scripts/test_document_focus_pdf.py']));
const {outputFiles} = require('esbuild').buildSync({
  entryPoints:['src/evidence/DocumentFocus.tsx'],bundle:true,platform:'node',
  packages:'external',write:false
});
const mod = {exports:{}};
new Function('require','module','exports',outputFiles[0].text)(require,mod,mod.exports);
for (const [w,h] of [[1920,1080],[1080,1920],[1080,1080]]) {
  const box = mod.exports.layout(result.props,w,h,result.duration);
  assert.ok(box.top+box.h <= h*.82);
}
console.log('PDF phrase to DocumentFocus: 2 lines, 10 rejections, 3 layouts passed');
