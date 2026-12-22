// Prüft die Innenansicht über mehrere Herzschläge: Kein Blutkörperchen darf eine geschlossene Klappe passieren,
// und das Blut muss weiter im Kreis laufen (Kammern füllen und leeren sich, nichts staut sich dauerhaft).
// Aufruf: node pruef9.js <pfad-zur-html> <ausgabe-ordner>
const { chromium } = require("playwright");
const [datei] = process.argv.slice(2);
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
  // Messung läuft in der Seite mit: je Bild Lage jedes Körperchens zur Klappe vorher/nachher vergleichen
  const ergebnis = await page.evaluate(() => new Promise(fertig => {
    const start = sim, vorher = new Map(); let durchZu = 0, durchOffen = 0, kMin = 999, kMax = 0, extra = false;
    const mess = () => {
      let nK = 0;
      for (const c of blut) {
        if (c.zone === "kammer") nK++;
        const davor = c.bahn && c.tor !== null && c.bs < c.tor, v = vorher.get(c);
        if (v && v.davor && c.bahn === v.bahn && !davor) { if ((v.av ? avK : slK) < 0.5) durchZu++; else durchOffen++; }
        vorher.set(c, { davor, bahn: c.bahn, av: c.torAv });
      }
      kMin = Math.min(kMin, nK); kMax = Math.max(kMax, nK);
      if (!extra && sim - start > 4) { extra = true; document.getElementById("extra").click(); }   // ein Extraschlag mitten in der Messung
      if (sim - start < 6 || tour) { if (tour && tour.haelt) document.getElementById("k-weiter").click(); requestAnimationFrame(mess); }
      else fertig({ durchZu, durchOffen, kMin, kMax });
    };
    requestAnimationFrame(mess);
  }));
  console.log(`Durch offene Klappen: ${ergebnis.durchOffen} · durch geschlossene Klappen: ${ergebnis.durchZu} · Körperchen in den Kammern zwischen ${ergebnis.kMin} und ${ergebnis.kMax}`);
  console.log(fehler.length ? "FEHLER:\n" + fehler.join("\n") : "keine Konsolenfehler");
  await browser.close();
})();
