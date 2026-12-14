// Stage 2 baseline helper: set geminiApiKey to '' in the given JSON config
// files (in place, working copies only). Never prints any value.
const fs = require('fs');
for (const p of process.argv.slice(2)) {
  if (!fs.existsSync(p)) { console.log('missing (skipped):', p); continue; }
  const c = JSON.parse(fs.readFileSync(p, 'utf8'));
  if (Object.prototype.hasOwnProperty.call(c, 'geminiApiKey')) {
    c.geminiApiKey = '';
    fs.writeFileSync(p, JSON.stringify(c, null, 2), 'utf8');
    console.log('geminiApiKey blanked in', p);
  } else {
    console.log('no geminiApiKey key in', p);
  }
}
