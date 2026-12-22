// Prüft die Handy-Bedienung in realistischer Bildhöhe (mit Browserleisten): Mensch antippen = zum Herzen fliegen,
// Zurück-Knopf, Einpassung jeder Ansicht in den freien Bereich, Kurven einklappen, Platz für das Netlify-Schild.
// Aufruf: node pruef7.js <pfad-zur-html> <ausgabe-ordner>
const { chromium } = require("playwright");
const [datei, aus] = process.argv.slice(2);
(async () => {
  const browser = await chromium.launch({ channel: "chrome", args: ["--use-angle=d3d11", "--ignore-gpu-blocklist"] });
  const page = await browser.newPage({ viewport: { width: 412, height: 745 }, hasTouch: true });
  const fehler = [], log = [];
  page.on("console", m => { if (m.type() === "error") fehler.push(m.text()); });
  page.on("pageerror", e => fehler.push("pageerror: " + e.message));
  await page.goto("file:///" + datei.replace(/\\/g, "/")); await page.waitForFunction(() => window.bildrate, null, { timeout: 60000 });   // Modelle ausgepackt, erstes Bild da
  await page.waitForTimeout(2500);
  const ruhig = z => page.waitForFunction(z => !flug && ebene === z, z, { polling: "raf", timeout: 180000 });
  const bild = async name => { await page.waitForTimeout(1500); await page.screenshot({ path: `${aus}/m-${name}.png` }); };
  log.push("Zurück beim Menschen gesperrt: " + await page.isDisabled("#zurueck"));
  await bild("1-mensch");
  await page.touchscreen.tap(206, 300);                       // irgendwo auf die Figur tippen
  await ruhig(0); log.push("Mensch angetippt → Herz von außen: ok");
  await bild("2-aussen");
  await page.tap("#hinein"); await ruhig(1);
  await bild("3-innen");
  await page.evaluate(() => document.body.classList.add("mit-schild"));   // so sieht es online mit dem Netlify-Schild aus
  await bild("4-innen-mit-schildplatz");
  await page.evaluate(() => document.body.classList.remove("mit-schild"));
  await page.tap("#klapp"); await bild("5-innen-eingeklappt"); await page.tap("#klapp");
  await page.tap("#tour");
  await page.waitForFunction(() => tour && tour.haelt, null, { polling: "raf", timeout: 180000 });
  await bild("6-schritt-karte");
  await page.tap("#k-zu");
  for (const z of [3, 4, 5]) { await page.tap("#hinein"); await ruhig(z); await bild(`7-ebene${z}`); }
  for (const z of [4, 3, 1, 0, 2]) { await page.tap("#zurueck"); await ruhig(z); }
  log.push("Zurück-Knopf vom Sarkomer bis zum Menschen: ok");
  console.log(log.join("\n"));
  console.log(fehler.length ? "FEHLER:\n" + fehler.join("\n") : "keine Konsolenfehler");
  await browser.close();
})();
