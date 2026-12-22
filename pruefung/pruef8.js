// Prüft die Außenansicht im Moment des Auswurfs: rote Körperchen aus der Aorta, blaue aus der Lungenschlagader.
// Aufruf: node pruef8.js <pfad-zur-html> <ausgabe-ordner>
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
  await page.click("nav button >> text=Herz von außen");
  await page.waitForFunction(() => !flug && ebene === 0, null, { polling: "raf", timeout: 180000 });
  await page.waitForTimeout(2500);                           // rote Überblendung vom Flug abklingen lassen
  await page.waitForFunction(() => sim - letzteKammer > 0.55 && sim - letzteKammer < 0.7, null, { polling: "raf", timeout: 180000 });
  await page.screenshot({ path: `${aus}/aussen-auswurf.png` });
  console.log(fehler.length ? "FEHLER:\n" + fehler.join("\n") : "keine Konsolenfehler");
  await browser.close();
})();
