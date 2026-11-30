// Writes the Lucide icons used in the final slides and in report Figure 1 to slides/figures/icons/, as SVG and as
// 192 px PNG (black strokes on a transparent background; report/final_figures.py recolors them).
// The files are committed, so the Python builders do not need Node. Run this only to add or change an icon:
//   npm install react react-dom react-icons sharp
//   node slides/src/export_icons.js
// Lucide is ISC licensed (https://lucide.dev). The same set is used in slides/src/final_presentation.js.
const fs = require("fs");
const path = require("path");
const React = require("react");
const { renderToStaticMarkup } = require("react-dom/server");
const sharp = require("sharp");
const Lu = require("react-icons/lu");

const ICONS = { key: "LuKeyRound", model: "LuBrain", window: "LuScanSearch", position: "LuMapPin", tree: "LuNetwork",
  learned: "LuChartLine", memory: "LuMemoryStick", data: "LuDatabase", hardware: "LuLaptop", search: "LuSearch" };
const out = path.join(__dirname, "..", "figures", "icons");

(async () => {
  fs.mkdirSync(out, { recursive: true });
  for (const [name, icon] of Object.entries(ICONS)) {
    if (!Lu[icon]) throw new Error("no such icon: " + icon);
    const svg = renderToStaticMarkup(React.createElement(Lu[icon], { size: 24, color: "#000000" }));
    fs.writeFileSync(path.join(out, name + ".svg"), svg);
    await sharp(Buffer.from(svg), { density: 576 }).resize(192, 192).png().toFile(path.join(out, name + ".png"));
  }
  console.log("wrote", Object.keys(ICONS).length, "icons to", out);
})();
