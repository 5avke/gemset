// Copies the website game into the iOS app, bundles the font so the app works offline,
// and adds the native bridge. The website's index.html (repo root) stays the single source of the game.
const fs = require('fs');
const path = require('path');
const root = path.join(__dirname, '..');
const www = path.join(__dirname, 'www');
const fontDir = path.join(__dirname, 'node_modules', '@fontsource', 'baloo-2', 'files');
fs.mkdirSync(path.join(www, 'fonts'), { recursive: true });

let html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
if (!html.includes('</body>') || !html.includes('<style>')) throw new Error('index.html is missing <style> or </body>');

const faces = [600, 700, 800].map(w => {
  const f = `baloo-2-latin-${w}-normal.woff2`;
  fs.copyFileSync(path.join(fontDir, f), path.join(www, 'fonts', f));
  return `@font-face{font-family:'Baloo 2';font-style:normal;font-weight:${w};font-display:block;src:url(fonts/${f}) format('woff2')}`;
}).join('\n');

html = html.replace('<style>', '<style>\n' + faces + '\n');
html = html.replace('</body>', '<script src="native.js"></script>\n</body>');
fs.writeFileSync(path.join(www, 'index.html'), html);
fs.copyFileSync(path.join(__dirname, 'native.js'), path.join(www, 'native.js'));
fs.copyFileSync(path.join(root, 'music.mp4'), path.join(www, 'music.mp4'));
console.log('www ready');
