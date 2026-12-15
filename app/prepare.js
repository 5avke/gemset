// Copies the website game into the iOS app and adds the native bridge.
// The website's index.html (repo root) stays the single source of the game.
const fs = require('fs');
const path = require('path');
const root = path.join(__dirname, '..');
const www = path.join(__dirname, 'www');
fs.mkdirSync(www, { recursive: true });
let html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
if (!html.includes('</body>')) throw new Error('index.html has no </body>');
html = html.replace('</body>', '<script src="native.js"></script>\n</body>');
fs.writeFileSync(path.join(www, 'index.html'), html);
fs.copyFileSync(path.join(__dirname, 'native.js'), path.join(www, 'native.js'));
console.log('www ready');
