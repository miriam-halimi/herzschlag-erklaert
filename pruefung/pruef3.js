// Prüft den Einstieg über den Menschen: Startbild, Flug zum Herzen, zurück, Schritt-für-Schritt direkt vom Menschen aus, Handy.
const { chromium } = require("playwright");
const [datei, aus] = process.argv.slice(2);
(async () => {
  const browser = await chromium.launch({ channel: "chrome", args: ["--use-angle=d3d11", "--ignore-gpu-blocklist"] });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const fehler = [], log = [];
  page.on("console", m => { if (m.type() === "error") fehler.push(m.text()); });
  page.on("pageerror", e => fehler.push("pageerror: " + e.message));
  await page.goto("file:///" + datei.replace(/\\/g, "/")); await page.waitForFunction(() => window.bildrate, null, { timeout: 60000 });   // Modelle ausgepackt, erstes Bild da
  await page.waitForTimeout(2500);
  const ruhig = z => page.waitForFunction(z => !flug && ebene === z, z, { polling: "raf", timeout: 120000 });
  log.push("Start-Ebene (2 = Mensch): " + await page.evaluate(() => ebene));
  await page.screenshot({ path: `${aus}/h1-mensch.png` });

  await page.click("#hinein");
  await page.waitForFunction(() => flug && flug.t > 1.5, null, { polling: "raf", timeout: 120000 });
  await page.screenshot({ path: `${aus}/h2-flug.png` });
  await ruhig(0); await page.waitForTimeout(1200);
  await page.screenshot({ path: `${aus}/h3-aussen.png` });
  log.push("nach Flug: Ebene " + await page.evaluate(() => ebene + ", Herzgröße " + herz.scale.x + ", Abstand " + kameraAbstand.toFixed(1)));

  await page.click("nav button >> text=Mensch");
  await ruhig(2);
  log.push("zurück beim Menschen: Abstand " + await page.evaluate(() => kameraAbstand.toFixed(1) + ", Herzgröße " + herz.scale.x));

  await page.click("#tour");
  await page.waitForFunction(() => tour && tour.haelt, null, { polling: "raf", timeout: 180000 });
  log.push("Schritt für Schritt vom Menschen aus: Ebene " + await page.evaluate(() => ebene) + ", Karte: " + await page.textContent("#karte h2"));
  await page.click("#k-zu");

  await page.click("nav button >> text=Mensch");
  await ruhig(2);
  log.push("von innen zurück zum Menschen: ok");
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(1500);
  await page.screenshot({ path: `${aus}/h4-mobil.png` });
  console.log(log.join("\n"));
  console.log(fehler.length ? "FEHLER:\n" + fehler.join("\n") : "keine Konsolenfehler");
  await browser.close();
})();
