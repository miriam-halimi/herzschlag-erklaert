// Lädt die Live-Adresse im simulierten Handy und prüft: Seite da, Herz schlägt, keine Fehler, Suchmaschinen-Sperre gesetzt.
const { chromium, devices } = require("playwright");
const [url, aus] = process.argv.slice(2);
(async () => {
  const browser = await chromium.launch({ channel: "chrome", args: ["--use-angle=d3d11", "--ignore-gpu-blocklist"] });
  const page = await (await browser.newContext({ ...devices["Pixel 7"] })).newPage();
  const fehler = [];
  page.on("console", m => { if (m.type() === "error") fehler.push(m.text()); });
  page.on("pageerror", e => fehler.push("pageerror: " + e.message));
  const antwort = await page.goto(url); await page.waitForFunction(() => window.bildrate, null, { timeout: 60000 });   // Modelle ausgepackt, erstes Bild da
  await page.waitForTimeout(4000);
  console.log("Status " + antwort.status() + " · Titel: " + await page.title());
  console.log("Herz läuft (Simulationszeit > 0): " + await page.evaluate(() => sim > 0));
  console.log("robots: " + await page.evaluate(() => document.querySelector('meta[name="robots"]')?.content || "kein Eintrag (Suchmaschinen erlaubt)"));
  await page.screenshot({ path: aus + "/live-handy.png" });
  console.log(fehler.length ? "FEHLER:\n" + fehler.join("\n") : "keine Konsolenfehler");
  await browser.close();
})();
