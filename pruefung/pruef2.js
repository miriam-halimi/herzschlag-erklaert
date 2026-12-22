// Prüft: geführter Herzschlag (5 Schritte), Teil per Beschriftung und per Klick ins Herz, Extraschlag (4 Schritte), Handy.
const { chromium } = require("playwright");
const [datei, aus] = process.argv.slice(2);
(async () => {
  const browser = await chromium.launch({ channel: "chrome", args: ["--use-angle=d3d11", "--ignore-gpu-blocklist"] });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const fehler = [], log = [];
  page.on("console", m => { if (m.type() === "error") fehler.push(m.text()); });
  page.on("pageerror", e => fehler.push("pageerror: " + e.message));
  await page.goto("file:///" + datei.replace(/\\/g, "/")); await page.waitForFunction(() => window.bildrate, null, { timeout: 60000 });   // Modelle ausgepackt, erstes Bild da
  await page.waitForTimeout(2000);
  const halt = () => page.waitForFunction(() => tour && tour.haelt, null, { polling: "raf", timeout: 120000 });

  await page.click("#tour");
  for (let i = 1; i <= 5; i++) {
    await halt();
    log.push(`Herzschlag ${i}: ` + await page.textContent("#karte h2"));
    await page.screenshot({ path: `${aus}/t${i}.png` });
    await page.click("#k-weiter");
  }
  log.push("Tour beendet: " + await page.evaluate(() => tour === null && ebene === 1));

  await page.waitForTimeout(1500);
  await page.click(".marke:not(.aus) >> text=Linke Kammer");
  await page.waitForTimeout(2500);
  log.push("Beschriftung → " + await page.evaluate(() => teilOffen));
  await page.screenshot({ path: `${aus}/k1-linke-kammer.png` });
  await page.click("#k-zu");
  await page.waitForTimeout(2500);
  for (const [name, x, y] of [["rechter Vorhof", -0.9, 1.15], ["Klappe rechts", -0.74, 0.68], ["Aorta", 0.24, 1.6], ["Sinusknoten", -1.12, 1.48]]) {
    const [px, py] = await page.evaluate(([x, y]) => { const v = new THREE.Vector3(x, y, 0.05); herz.localToWorld(v); v.project(camera);
      return [(v.x * 0.5 + 0.5) * innerWidth, (-v.y * 0.5 + 0.5) * innerHeight]; }, [x, y]);
    await page.mouse.click(px, py);
    log.push(`Klick ${name} → ` + await page.evaluate(() => teilOffen));
    await page.click("#k-zu");
    await page.waitForTimeout(1800);
  }
  await page.mouse.click(720, 300); await page.waitForTimeout(1500);
  await page.screenshot({ path: `${aus}/k2-klappe.png` });
  log.push("Klick Mitte → " + await page.evaluate(() => teilOffen));
  await page.evaluate(() => teilZu());

  await page.click("#extra");
  for (let i = 1; i <= 4; i++) {
    await halt();
    log.push(`Extraschlag ${i}: ` + await page.textContent("#karte h2") + "  Füllung " + await page.evaluate(() => F.toFixed(2)));
    await page.screenshot({ path: `${aus}/e${i}.png` });
    await page.click("#k-weiter");
  }
  log.push("Extra beendet: " + await page.evaluate(() => tour === null && !document.getElementById("extra").disabled));

  await page.setViewportSize({ width: 390, height: 844 });
  await page.evaluate(() => teilWaehlen("lv"));
  await page.waitForTimeout(3000);
  await page.screenshot({ path: `${aus}/m1-mobil.png` });
  console.log(log.join("\n"));
  console.log(fehler.length ? "FEHLER:\n" + fehler.join("\n") : "keine Konsolenfehler");
  await browser.close();
})();
