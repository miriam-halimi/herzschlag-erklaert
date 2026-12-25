// Erzeugt das Vorschaubild (1200x630) für Link-Vorschauen: Oberkörper des Menschen in Ruhe, Skelett und Herz.
const { chromium } = require("playwright");
const [datei, ziel] = process.argv.slice(2);
(async () => {
  const browser = await chromium.launch({ channel: "chrome", args: ["--use-angle=d3d11", "--ignore-gpu-blocklist"] });
  const page = await browser.newPage({ viewport: { width: 1200, height: 630 } });
  await page.goto("file:///" + datei.replace(/\\/g, "/")); await page.waitForFunction(() => window.bildrate, null, { timeout: 60000 });   // Modelle ausgepackt, erstes Bild da
  await page.addStyleTag({ content: ".unten, nav, .hinweis, .marke, #linien { display:none !important; } header { left:56px; top:48px; } header h1 { font-size:54px; } header .unter { font-size:20px; } header .ueber { font-size:14px; }" });
  await page.waitForTimeout(2000);
  await page.evaluate(() => { kameraAbstand = 3.9; sicht.cy = -0.35; sicht.ly = -0.38; });   // näher heran: Kopf bis Rippenbogen
  await page.waitForTimeout(600);
  await page.screenshot({ path: ziel, type: "jpeg", quality: 84 });
  await browser.close();
})();
