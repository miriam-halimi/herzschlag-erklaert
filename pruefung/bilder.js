// Macht von jeder Ebene ein Bild in Ruhe, meldet Fehler und Bildrate (nutzt die echte Grafikkarte).
// Aufruf: node bilder.js <pfad-zur-html> <ausgabe-ordner> <pc|handy> [Ebenen, z. B. 2,0,1,3,4,5]
const { chromium } = require("playwright"); const [datei, aus, ger, eb] = process.argv.slice(2);
(async () => {
  const b = await chromium.launch({ channel: "chrome", args: ["--use-angle=d3d11", "--ignore-gpu-blocklist"] }), h = ger === "handy", f = new Set(), raten = [];
  const p = await b.newPage({ viewport: h ? { width: 390, height: 844 } : { width: 1440, height: 900 }, hasTouch: h, isMobile: h, deviceScaleFactor: h ? 2 : 1 });
  p.on("console", m => { if (["error", "warning"].includes(m.type()) && !m.text().includes("deprecated with r150")) f.add(m.text().slice(0, 1200)); }); p.on("pageerror", e => f.add("pageerror " + e.message + (e.stack || "").slice(0, 300)));
  await p.goto("file:///" + datei.replace(/\\/g, "/")); await p.waitForFunction(() => window.bildrate, null, { timeout: 40000 }).catch(() => {});
  if (!f.size || [...f].every(t => !t.startsWith("pageerror"))) for (const z of (eb || "2,0,1,3,4,5").split(",").map(Number)) {
    await p.evaluate(z => { if (z !== ebene) wechsel(z); }, z); await p.waitForFunction(z => !flug && danach === null && ebene === z, z, { polling: "raf", timeout: 30000 });
    await p.waitForTimeout(1500); await p.waitForFunction(() => sim - letzteKammer > 0.7, null, { polling: "raf" }); await p.screenshot({ path: `${aus}/${ger}-${z}.png` });
    raten.push(await p.evaluate(async z => { let n = 0; const t = performance.now(); while (performance.now() - t < 1500) { await new Promise(requestAnimationFrame); n++; } return `Ebene ${z}: ${Math.round(n / 1.5)}/s`; }, z));
  }
  console.log(ger, raten.join(" · "), "|", f.size ? "FEHLER:\n" + [...f].join("\n").slice(0, 3500) : "keine Fehler"); await b.close();
})().catch(e => { console.log("ABBRUCH", e.message.slice(0, 500)); process.exit(1); });
