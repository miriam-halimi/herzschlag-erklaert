# Herzschlag – Reise ins Innere des Herzens

**Live:** https://herzschlag-erklaert.netlify.app

![Vorschau](web/vorschau.jpg)

Interaktives 3D-Erklärstück im Browser: wie ein Herzschlag entsteht und was bei einem
Extraschlag passiert. Sechs Zoom-Ebenen vom Menschen bis zum Sarkomer, alle im selben
Herzschlag.

- **Ebenen:** Mensch → Herz von außen → Herz von innen (Kammern, Klappen, Blutfluss) →
  Herzwand → Muskelzelle → Sarkomer (Myosin, Aktin, Kalzium)
- Stromwelle, EKG- und Pulskurve, Zeitlupe, „Schritt für Schritt", Extraschlag,
  Belastungs-Regler (Puls 50–160)
- Läuft auf PC und Handy; eine einzige HTML-Datei, lädt nichts aus dem Netz nach

**Vereinfachte Darstellung zum Verstehen, medizinisch nicht gegengelesen.** Kein
medizinisches Hilfsmittel.

**Körpermodell der ersten Ebene:** BodyParts3D, © The Database Center for Life Science licensed under
CC Attribution 4.0 International, bearbeitet (Einzelheiten: `quelle/modelle/LIZENZ-ANATOMIE.txt`).

## English

Interactive 3D explainer of the human heartbeat (German UI), running in the browser:
six zoom levels from the whole body down to the sarcomere, ECG and pulse curves, slow
motion, an extrasystole walkthrough and an exercise slider. Plain HTML + three.js,
3D shapes generated with Blender scripts. Built by a non-programmer together with Claude Code. Simplified for
learning, not medically reviewed.

## Aufbau

- `quelle/herz.html`: die Seite (Ablauf, Texte, Licht, Material)
- `quelle/modelle/*.py`: die 3D-Formen, je Ebene ein Blender-Skript; das Ergebnis liegt als `.b64` daneben.
  Neu bauen: `blender -b --factory-startup --python-exit-code 1 --python <name>.py` (Blender 5.3)
- `quelle/modelle/mensch.py` braucht zusätzlich die Rohdaten von BodyParts3D (Quelle steht oben im Skript, nicht im Projekt)
- `quelle/three.min.js` – three.js r159 (MIT-Lizenz, © three.js authors)
- `python baue.py` – bettet three.js und die sechs Modelle ein und schreibt `herz.html` und `web/index.html`
- `pruefung/` – Playwright-Prüfskripte (Abläufe, Handy, Klappen, Belastung), laufen in Chrome mit Grafikkarte;
  `bilder.js <html> <ordner> <pc|handy> [Ebenen]` macht je Ebene ein Bild und misst die Bildrate
- `probe-muskelzelle/`: Vorstufe des Umbaus (hell und dunkel zum Vergleich), nicht mehr benötigt

Gebaut mit [Claude Code](https://claude.com/claude-code).
