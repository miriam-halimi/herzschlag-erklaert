// Nahaufnahmen der Ebene Mensch (vorn, schräg, Seite, Rücken). Aufruf: node mensch-nah.js <html> <ordner>
const { chromium } = require("playwright"); const [datei, aus] = process.argv.slice(2);
(async () => {
  const b = await chromium.launch({ channel: "chrome", args: ["--use-angle=d3d11", "--ignore-gpu-blocklist"] }), p = await b.newPage({ viewport: { width: 1000, height: 1000 } });
  p.on("pageerror", e => console.log("FEHLER", e.message.slice(0, 300)));
  await p.goto("file:///" + datei.replace(/\\/g, "/")); await p.waitForFunction(() => window.bildrate, null, { timeout: 40000 });
  await p.addStyleTag({ content: "body > *:not(canvas):not(:has(canvas)) { visibility: hidden !important }" });
  await p.evaluate(() => { window.__r = renderer.render.bind(renderer); renderer.render = (s, c) => { if (c === camera && window.__k) { const [w, y, d, x] = window.__k; mensch.rotation.set(0, w, 0); herz.rotation.set(0, w, 0); c.position.set(x || 0, y, d); c.lookAt(x || 0, y, 0); c.updateMatrixWorld(); s.updateMatrixWorld(true); } window.__r(s, c); }; });
  for (const [n, k] of Object.entries({ vorn: [0, -0.35, 2.6], schraeg: [0.7, -0.35, 2.6], seite: [1.57, -0.3, 3.2], ruecken: [3.14, -0.5, 3.6], kopf: [0.45, 0.45, 2.2], becken: [0.3, -1.9, 3.2] })) {
    await p.evaluate(k => { window.__k = k; }, k); await p.waitForTimeout(400); await p.screenshot({ path: `${aus}/nah-${n}.png` });
  }
  await b.close();
})().catch(e => { console.log("ABBRUCH", e.message.slice(0, 500)); process.exit(1); });
