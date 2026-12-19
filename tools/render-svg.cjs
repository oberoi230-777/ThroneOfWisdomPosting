const fs = require('node:fs');
const { Resvg } = require('@resvg/resvg-js');
const [input, output, width, height] = process.argv.slice(2);
if (!input || !output) throw new Error('Usage: render-svg.cjs input.svg output.png [width height]');
const svg = fs.readFileSync(input);
const resvg = new Resvg(svg, {
  fitTo: { mode: 'width', value: Number(width || 1080) },
  font: { loadSystemFonts: true, defaultFontFamily: 'DejaVu Serif' },
});
fs.writeFileSync(output, resvg.render().asPng());
