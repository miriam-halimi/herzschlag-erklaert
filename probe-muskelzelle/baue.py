"""Baut muskelzelle-probe.html (eine Datei, lädt nichts nach) aus seite.html + modell.b64 + ../quelle/three.min.js."""
from pathlib import Path
h = Path(__file__).parent
s = (h / "seite.html").read_text(encoding="utf-8")
three = (h.parent / "quelle" / "three.min.js").read_text(encoding="utf-8").replace("</script", "<\\/script")
for marke, neu in (('<script src="three.min.js"></script>', "<script>\n" + three + "\n</script>"), ("MODELL_DATEN", (h / "modell.b64").read_text())):
    if s.count(marke) != 1: raise SystemExit(f"Einbau-Stelle {marke!r} nicht eindeutig gefunden, nichts geschrieben.")
    s = s.replace(marke, neu)
z = h / "muskelzelle-probe.html"; z.write_text(s, encoding="utf-8"); print(z, z.stat().st_size // 1024, "KB")
