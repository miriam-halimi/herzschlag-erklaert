// Prüft die Probe. Aufruf: node pruef.js <html> <ausgabe-ordner> <hell|tiefsee> <pc|handy>
const { chromium } = require("playwright"); const [datei, aus, welt, ger] = process.argv.slice(2);
(async () => {
  const b = await chromium.launch({ channel: "chrome", args: ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"] }), h = ger === "handy", f = [];
  const p = await b.newPage({ viewport: h ? { width: 390, height: 844 } : { width: 1440, height: 900 }, hasTouch: h, isMobile: h, deviceScaleFactor: h ? 2 : 1 });
  p.on("console", m => { if (["error", "warning"].includes(m.type())) f.push(m.text().slice(0, 900)); }); p.on("pageerror", e => f.push("pageerror " + e.message));
  await p.goto("file:///" + datei.replace(/\\/g, "/") + "#" + welt); await p.waitForFunction(() => window.bereit, null, { timeout: 40000 }); await p.waitForTimeout(3500);
  const n = `${aus}/${welt}-${ger}`, wann = (a, z) => p.waitForFunction(([a, z]) => { const s = probe.stand(); return s.seit > a && s.seit < z; }, [a, z], { polling: "raf", timeout: 15000 });
  await wann(0.7, 0.95); await p.screenshot({ path: n + "-ruhe.png" });
  await p.click("#lupe"); await wann(0.045, 0.06); await p.screenshot({ path: n + "-strom.png" }); await wann(0.2, 0.26); await p.screenshot({ path: n + "-zug.png" }); await p.click("#lupe");
  await p.click("#extra"); await p.waitForFunction(() => probe.stand().kraft < 0.5, null, { polling: "raf", timeout: 15000 });
  const mess = async () => p.evaluate(async () => { let m = 1; const t = probe.stand().sim; while (probe.stand().sim < t + 0.4) { m = Math.min(m, probe.stand().skala); await new Promise(requestAnimationFrame); } return m; });
  const schwach = await mess(); await p.waitForFunction(() => probe.stand().kraft > 1.2, null, { polling: "raf", timeout: 15000 }); const stark = await mess();
  await p.waitForFunction(() => !document.getElementById("extra").disabled, null, { timeout: 15000 });
  let karten = 0; for (const m of await p.$$(".marke")) { await m.dispatchEvent("click"); if ((await p.textContent("#karte p")).length > 40) karten++; } await p.screenshot({ path: n + "-karte.png" }); await p.click("#zu");
  console.log(welt, ger, JSON.stringify(await p.evaluate(() => ({ ...probe.stand(), bildrate: window.bildrate, gpu: (() => { const g = document.createElement("canvas").getContext("webgl"), e = g.getExtension("WEBGL_debug_renderer_info"); return g.getParameter(e.UNMASKED_RENDERER_WEBGL); })() }))),
    `| Extraschlag kürzt ${((1 - schwach) * 100).toFixed(1)} %, der danach ${((1 - stark) * 100).toFixed(1)} % | Karten ${karten}/7 |`, f.length ? "FEHLER: " + [...new Set(f)].join("\n").slice(0, 2500) : "keine Fehler"); await b.close();
})().catch(e => { console.log("ABBRUCH", welt, ger, e.message.slice(0, 600)); process.exit(1); });
