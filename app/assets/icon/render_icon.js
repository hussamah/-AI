const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const svg = fs.readFileSync(process.argv[2], 'utf8');
  const out = process.argv[3];
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1024, height: 1024 } });
  const variants = {
    'icon.png': svg,
    // Android adaptive foreground: artwork scaled into the 66% safe zone, transparent background.
    'icon_foreground.png': svg.replace('<g id="background">', '<g id="background" display="none">')
      .replace('<g id="foreground">', '<g id="foreground" transform="translate(512 512) scale(0.85) translate(-512 -512)">'),
    'icon_background.png': svg.replace('<g id="foreground">', '<g id="foreground" display="none">'),
  };
  for (const [name, s] of Object.entries(variants)) {
    await p.setContent(`<html><body style="margin:0;background:transparent">${s}</body></html>`);
    await p.locator('svg').screenshot({ path: `${out}/${name}`, omitBackground: true });
  }
  await b.close();
})();
