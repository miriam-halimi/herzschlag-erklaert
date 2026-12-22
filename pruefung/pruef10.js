// Prüft den Belastungs-Regler: Puls 50 / 60 / 100 / 160 einstellen, je Stufe Schläge zählen, Füllung und gepumpte Menge ablesen,
// kein Blut durch geschlossene Klappen, danach Extraschlag aus voller Belastung (muss erst zur Ruhe zurückkehren). PC + Handy-Bild.
// Aufruf: node pruef10.js <pfad-zur-html> <ausgabe-ordner>
const { chromium } = require("playwright");
const [datei, aus] = process.argv.slice(2);
(async () => {
  const browser = await chromium.launch({ channel: "chrome", args: ["--use-angle=d3d11", "--ignore-gpu-blocklist"] });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const fehler = [];
  page.on("console", m => { if (m.type() === "error") fehler.push(m.text()); });
  page.on("pageerror", e => fehler.push("pageerror: " + e.message));
  await page.goto("file:///" + datei.replace(/\\/g, "/")); await page.waitForFunction(() => window.bildrate, null, { timeout: 60000 });   // Modelle ausgepackt, erstes Bild da
  await page.waitForTimeout(2000);
  await page.click("nav button >> text=Herz von innen");
  await page.waitForFunction(() => !flug && ebene === 1, null, { polling: "raf", timeout: 180000 });
  for (const soll of [60, 50, 100, 160]) {
    await page.fill("#puls", String(soll));
    // in der Seite mitmessen: 5 s einschwingen, dann 6 s zählen
    const m = await page.evaluate(() => new Promise(fertig => {
      const start = sim, vorher = new Map(); let schlaege = 0, letzter = letzteKammer, fMin = 9, fMax = 0, durchZu = 0, kMin = 999, kMax = 0;
      const mess = () => {
        if (sim - start > 5) {
          if (letzteKammer !== letzter) { schlaege++; letzter = letzteKammer; }
          fMin = Math.min(fMin, F); fMax = Math.max(fMax, F);
          let nK = 0;
          for (const c of blut) {
            if (c.zone === "kammer") nK++;
            const davor = c.bahn && c.tor !== null && c.bs < c.tor, v = vorher.get(c);
            if (v && v.davor && c.bahn === v.bahn && !davor && (v.av ? avK : slK) < 0.5) durchZu++;
            vorher.set(c, { davor, bahn: c.bahn, av: c.torAv });
          }
          kMin = Math.min(kMin, nK); kMax = Math.max(kMax, nK);
        } else letzter = letzteKammer;
        if (sim - start < 11) requestAnimationFrame(mess);
        else fertig({ puls: puls.toFixed(0), schlaege, fMin: fMin.toFixed(2), fMax: fMax.toFixed(2), durchZu, kMin, kMax, anzeige: document.getElementById("pulsWert").textContent });
      };
      requestAnimationFrame(mess);
    }));
    console.log(`Soll ${soll}: Puls ${m.puls}, ${m.schlaege} Schläge in 6 s (erwartet ${(soll / 10).toFixed(1)}), Füllung ${m.fMin}–${m.fMax}, Körperchen in Kammern ${m.kMin}–${m.kMax}, durch geschlossene Klappen ${m.durchZu} · Anzeige: ${m.anzeige}`);
    if (soll === 160) await page.screenshot({ path: `${aus}/last-pc-160.png` });
  }
  await page.click("#extra");
  await page.waitForFunction(() => tour && tour.haelt, null, { polling: "raf", timeout: 180000 });
  console.log("Extraschlag aus Puls 160: Puls beim Auslösen " + await page.evaluate(() => puls.toFixed(0)) + ", Karte: " + await page.textContent("#karte h2") + ", Regler gesperrt: " + await page.isDisabled("#puls"));
  await page.click("#k-zu");
  console.log("nach Beenden: Regler wieder frei: " + !(await page.isDisabled("#puls")));
  await page.setViewportSize({ width: 412, height: 745 });
  await page.fill("#puls", "130"); await page.waitForTimeout(4000);
  await page.screenshot({ path: `${aus}/last-handy-130.png` });
  console.log(fehler.length ? "FEHLER:\n" + fehler.join("\n") : "keine Konsolenfehler");
  await browser.close();
})();
