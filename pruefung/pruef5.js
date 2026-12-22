// Handy-Prüfung mit Touch: Seite lädt, Zwei-Finger-Zoom ändert den Abstand, Antippen wählt ein Teil.
const { chromium, devices } = require("playwright");
const [datei, aus] = process.argv.slice(2);
(async () => {
  const browser = await chromium.launch({ channel: "chrome", args: ["--use-angle=d3d11", "--ignore-gpu-blocklist"] });
  const ctx = await browser.newContext({ ...devices["Pixel 7"] });
  const page = await ctx.newPage();
  const fehler = [];
  page.on("console", m => { if (m.type() === "error") fehler.push(m.text()); });
  page.on("pageerror", e => fehler.push("pageerror: " + e.message));
  await page.goto("file:///" + datei.replace(/\\/g, "/")); await page.waitForFunction(() => window.bildrate, null, { timeout: 60000 });   // Modelle ausgepackt, erstes Bild da
  await page.waitForTimeout(2500);
  const vorher = await page.evaluate(() => kameraAbstand);
  // zwei Finger auseinanderziehen (als echte Pointer-Ereignisse auf der Zeichenfläche)
  await page.evaluate(() => {
    const w = document.getElementById("welt"), ev = (t, id, x, y) => w.dispatchEvent(new PointerEvent(t, { pointerId: id, pointerType: "touch", clientX: x, clientY: y, bubbles: true }));
    ev("pointerdown", 11, 150, 300); ev("pointerdown", 12, 250, 300);
    for (let i = 1; i <= 8; i++) { ev("pointermove", 11, 150 - i * 8, 300); ev("pointermove", 12, 250 + i * 8, 300); }
    ev("pointerup", 11, 86, 300); ev("pointerup", 12, 314, 300);
  });
  console.log("Zwei-Finger-Zoom: Abstand " + vorher.toFixed(1) + " → " + (await page.evaluate(() => kameraAbstand)).toFixed(1));
  await page.tap("#hinein");
  await page.waitForFunction(() => !flug && ebene === 0, null, { polling: "raf", timeout: 120000 });
  await page.tap("#hinein");
  await page.waitForFunction(() => !flug && ebene === 1, null, { polling: "raf", timeout: 120000 });
  await page.waitForTimeout(800);
  const [px, py] = await page.evaluate(() => { const v = new THREE.Vector3(0.5, -0.2, 0.05); herz.localToWorld(v); v.project(camera);
    return [(v.x * 0.5 + 0.5) * innerWidth, (-v.y * 0.5 + 0.5) * innerHeight]; });
  await page.touchscreen.tap(px, py);
  await page.waitForTimeout(1500);
  console.log("Antippen linke Kammer → " + await page.evaluate(() => teilOffen));
  await page.screenshot({ path: `${aus}/p1-handy.png` });
  console.log(fehler.length ? "FEHLER:\n" + fehler.join("\n") : "keine Konsolenfehler");
  await browser.close();
})();
