"""Baut aus quelle/herz.html + quelle/three.min.js EINE weitergebbare Datei herz.html.

Aufruf:  python baue.py
Die 3D-Bibliothek wird fest eingebettet, die fertige Datei lädt nichts aus dem Netz nach.
"""
from pathlib import Path

hier = Path(__file__).parent
seite = (hier / "quelle" / "herz.html").read_text(encoding="utf-8")
three = (hier / "quelle" / "three.min.js").read_text(encoding="utf-8").replace("</script", "<\\/script")

marke = '<script src="three.min.js"></script>'
if marke not in seite:
    raise SystemExit("Einbau-Stelle für three.min.js nicht gefunden - nichts geschrieben.")

fertig = seite.replace(marke, "<script>\n" + three + "\n</script>")
# 3D-Modelle aus Blender (quelle/modelle/*.py schreiben je eine .b64-Datei) mit einbetten
if fertig.count("MODELL_DATEN") != 1:
    raise SystemExit("Einbau-Stelle MODELL_DATEN nicht eindeutig gefunden - nichts geschrieben.")
namen = ["herz", "innen", "mensch", "wand", "zelle", "sarkomer"]
fertig = fertig.replace("MODELL_DATEN", "\n".join(f'<script type="text/plain" data-modell="{n}">{(hier / "quelle" / "modelle" / (n + ".b64")).read_text()}</script>' for n in namen))
ziel = hier / "herz.html"
ziel.write_text(fertig, encoding="utf-8")
print(f"geschrieben: {ziel}  ({ziel.stat().st_size // 1024} KB)")

# Dieselbe Seite noch einmal als web/index.html: Der Ordner "web" ist das, was zu Netlify hochgeladen wird.
web = hier / "web"
web.mkdir(exist_ok=True)
(web / "index.html").write_text(fertig, encoding="utf-8")
print(f"geschrieben: {web / 'index.html'}")
