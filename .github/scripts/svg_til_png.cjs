#!/usr/bin/env node
// Gjør SVG-filer om til PNG (1200 px bredde) med Inter-fontene i .github/fonts.
// Bruk:  node .github/scripts/svg_til_png.cjs liste.json
// der liste.json er [{"svg": "inn.svg", "png": "ut.png"}, ...]
// Krever:  npm install @resvg/resvg-js   (finnes ikke i repoet, installeres i jobben)
const fs = require('fs');
const path = require('path');
const { Resvg } = require('@resvg/resvg-js');

const fontMappe = path.join(__dirname, '..', 'fonts');
const fontFiler = fs.readdirSync(fontMappe)
  .filter((f) => f.toLowerCase().endsWith('.otf') || f.toLowerCase().endsWith('.ttf'))
  .map((f) => path.join(fontMappe, f));

const listeFil = process.argv[2];
if (!listeFil) {
  console.error('Mangler liste.json som argument');
  process.exit(2);
}
const liste = JSON.parse(fs.readFileSync(listeFil, 'utf-8'));
let ok = 0;
for (const { svg, png } of liste) {
  const kilde = fs.readFileSync(svg, 'utf-8');
  const r = new Resvg(kilde, {
    fitTo: { mode: 'width', value: 1200 },
    font: { fontFiles: fontFiler, loadSystemFonts: false, defaultFontFamily: 'Inter' },
  });
  fs.mkdirSync(path.dirname(png), { recursive: true });
  fs.writeFileSync(png, r.render().asPng());
  ok += 1;
}
console.log(`PNG laget: ${ok}`);
