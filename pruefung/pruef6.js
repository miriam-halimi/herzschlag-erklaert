// Prüft die drei tieferen Ebenen (Herzwand, Muskelzelle, Sarkomer): Wechsel über die Liste, Bild in Ruhe und im Schlag,
// Erklärkarte über eine Beschriftung, Knopf "Tiefer", danach dasselbe in Handy-Größe.
// Aufruf: node pruef6.js <pfad-zur-html> <ausgabe-ordner>
const { chromium } = require("playwright");
const [datei, aus] = process.argv.slice(2);
(async () => {
  const browser = await chromium.launch({ channel: "chrome", args: ["--use-angle=d3d11", "--ignore-gpu-blocklist"] });
  const fehler = [], log = [];
  const NAMEN = { 3: "Herzwand", 4: "Muskelzelle", 5: "Sarkomer" };
  const lauf = async (kuerzel, viewport, handy) => {
    const page = await browser.newPage({ viewport, hasTouch: handy });
    page.on("console", m => { if (m.type() === "error") fehler.push(kuerzel + ": " + m.text()); });
    page.on("pageerror", e => fehler.push(kuerzel + " pageerror: " + e.message));
    await page.goto("file:///" + datei.replace(/\\/g, "/")); await page.waitForFunction(() => window.bildrate, null, { timeout: 60000 });   // Modelle ausgepackt, erstes Bild da
    await page.waitForTimeout(2000);
    if (handy) await page.screenshot({ path: `${aus}/${kuerzel}-2-mensch.png` });
    const ruhig = z => page.waitForFunction(z => !flug && ebene === z, z, { polling: "raf", timeout: 180000 });
    for (const z of [1, 3, 4, 5]) {
      await page.click("nav button >> text=" + (z === 1 ? "Herz von innen" : NAMEN[z]));
      await ruhig(z);
      if (z === 1) { if (handy) await page.screenshot({ path: `${aus}/${kuerzel}-1-innen.png` }); continue; }
      await page.waitForFunction(() => sim - letzteKammer > 0.7, null, { polling: "raf", timeout: 180000 });
      await page.screenshot({ path: `${aus}/${kuerzel}-${z}-ruhe.png` });
      await page.waitForFunction(() => sim - letzteKammer > 0.16 && sim - letzteKammer < 0.24, null, { polling: "raf", timeout: 180000 });
      await page.screenshot({ path: `${aus}/${kuerzel}-${z}-schlag.png` });
      const marken = await page.$$eval(".marke.klick:not(.aus)", e => e.length);
      // Klick direkt am Element auslösen (Playwright-Funktion, kein eval von Text): die Schriften wandern mit der Drehung und können sich kurz überdecken
      await page.locator(".marke.klick:not(.aus)").first().dispatchEvent("click");
      const titel = await page.textContent("#karte h2");
      await page.waitForTimeout(400);
      if (z === 5 || handy) await page.screenshot({ path: `${aus}/${kuerzel}-${z}-karte.png` });
      await page.click("#k-zu");
      log.push(`${kuerzel} ${NAMEN[z]}: ${marken} Beschriftungen, Karte "${titel}", Knopf "${await page.textContent("#hinein")}"`);
    }
    await page.click("#hinein"); await ruhig(0);
    log.push(`${kuerzel}: vom Sarkomer zurück zum ganzen Herzen ok`);
    await page.click("nav button >> text=Sarkomer"); await ruhig(5);
    await page.click("nav button >> text=Mensch"); await ruhig(2);
    log.push(`${kuerzel}: vom Sarkomer zurück zum Menschen ok`);
    await page.close();
  };
  await lauf("pc", { width: 1440, height: 900 }, false);
  await lauf("handy", { width: 390, height: 844 }, true);
  console.log(log.join("\n"));
  console.log(fehler.length ? "FEHLER:\n" + fehler.join("\n") : "keine Konsolenfehler");
  await browser.close();
})();
