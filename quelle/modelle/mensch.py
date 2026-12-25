"""Ebene Mensch: echtes Skelett, Luftröhre und Körperform aus BodyParts3D, Lunge aus dem Innenraum des Brustkorbs abgeleitet.

Rohdaten (nicht im Projekt, 143 MB): isa_BP3D_4.0_obj_99.zip und isa_element_parts.txt von https://dbarchive.biosciencedbc.jp/data/bodyparts3d/LATEST/
Ordner mit den Dateien über die Umgebungsvariable BP3D angeben, sonst C:/tmp/bp3d-1224. Lizenz: siehe LIZENZ-ANATOMIE.txt.
Achsen der Rohdaten in mm: x = links der Person, y = nach hinten, z = nach oben. Der Maßstab ist so gewählt, dass die Herzkammern der Daten auf denen der Seite liegen.
"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from werkzeug import *
BP = Path(os.environ.get("BP3D", "C:/tmp/bp3d-1224")); ROH = BP / "roh" / "isa_BP3D_4.0_obj_99"
S = .00315; HERZ = (28., -130., 1220.); ZIEL = (.11, -.465, 0.)         # Mitte der Kammern in mm und in den Koordinaten der Gruppe "figur"
def ort(p): p = np.asarray(p, float); return np.stack([(p[:, 0] - HERZ[0]) * S + ZIEL[0], (p[:, 2] - HERZ[2]) * S + ZIEL[1], -(p[:, 1] - HERZ[1]) * S], 1)

NAME = {}
for z in open(BP / "isa_element_parts.txt", encoding="utf-8").read().splitlines()[1:]:
    _, n, d = z.split("\t"); NAME.setdefault(n, set()).add(d)
def lade(datei):
    bpy.ops.object.select_all(action="DESELECT"); bpy.ops.wm.obj_import(filepath=str(ROH / (datei + ".obj")), forward_axis="Y", up_axis="Z")
    o = bpy.context.selected_objects[0]; bpy.context.view_layer.objects.active = o; return o
def mod(o, art, **k):
    m = o.modifiers.new("m", art)
    for a, b in k.items(): setattr(m, a, b)
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier=m.name)
def daten(o, weg=True):
    m = o.data; m.calc_loop_triangles(); p = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", p)
    t = np.empty(len(m.loop_triangles) * 3, np.int32); m.loop_triangles.foreach_get("vertices", t)
    if weg: bpy.data.objects.remove(o)
    return p.reshape(-1, 3).astype(float), t.reshape(-1, 3)
def zusammen(teile):
    p, t, f, n = [], [], [], 0
    for a, b, c in teile: p.append(a); t.append(b + n); f.append(c if np.ndim(c) == 2 else np.tile(c, (len(a), 1))); n += len(a)
    return np.concatenate(p), np.concatenate(t), np.concatenate(f)

# ---------- Knochen, Zähne, Bandscheiben, Rippenknorpel ----------
liste = json.load(open(HIER / "mensch-teile.json", encoding="utf-8")); zahn = NAME["tooth"]
da = {e["datei"] for e in liste}; liste += [{"datei": d, "name": "tooth", "art": "knochen"} for d in sorted(zahn - da)]
KN, KH, KD, KS = hexf("cfb48a"), hexf("f0e2c6"), hexf("b08d62"), hexf("a9c3c9")
korb, rest, brust, roh = [], [], [], {}
for e in liste:
    o = lade(e["datei"]); mod(o, "WELD", merge_threshold=.02); n0 = len(o.data.polygons); name = e["name"]; kern = any(w in name for w in ("rib", "costal", "sternum", "manubrium", "xiphoid"))
    anteil = .34 if kern or "vertebra" in name else .26
    if n0 * anteil < 160: anteil = min(1, 160 / n0)
    if kern: roh[name] = daten(o, False)[0]
    mod(o, "DECIMATE", ratio=anteil); p, t = daten(o)
    if e["art"] == "scheibe" or "cartilage" in name: f = misch(KS, hexf("d6e2e0"), farbrausch(p, .09))
    elif e["datei"] in zahn: f = hexf("f7f1e2")
    else:                                                               # Schaft heller, Enden und Fugen wärmer, dazu weiche Flecken
        m = (p.min(0) + p.max(0)) / 2; r = np.linalg.norm(p - m, axis=1); r = r / r.max()
        f = misch(misch(KN, KH, .35 + .65 * farbrausch(p, .045)), KD, .30 * glatt(.72, 1, r) * farbrausch(p, .12))
    (korb if kern else rest).append((ort(p), t, f))
p, t, f = zusammen(rest); objekt("knochen", p, t, f)
p, t, f = zusammen(korb); objekt("brustkorb", p, t, f)

# ---------- Luftröhre mit Knorpelspangen, Hauptbronchien, Kehlkopf ----------
teile = []
for d in NAME["trachea"] | NAME["bronchus"]:
    o = lade(d); mod(o, "WELD", merge_threshold=.05); mod(o, "SUBSURF", levels=1, subdivision_type="SIMPLE"); mod(o, "SMOOTH", factor=.5, iterations=3)
    if d not in NAME["trachea"]: mod(o, "DECIMATE", ratio=.3)
    q = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertex_normals.foreach_get("vector", q); q = q.reshape(-1, 3); p, t = daten(o)
    t = t[(p[t][:, :, 2] > 1190).all(1)]; p[p[:, 2] < 1190] = p[0]         # einzelne verirrte Punkte der Rohdaten
    if d in NAME["trachea"]: lauf = p[:, 2]
    else: lauf = p[:, 2] * .55 - np.abs(p[:, 0]) * .83                  # Bronchien laufen schräg nach unten außen
    ring = glatt(-.25, .45, np.cos(lauf / 5.6 * 2 * math.pi)); hinten = glatt(.35, .75, q[:, 1]); ring = ring * (1 - hinten)
    p = p + q * (ring * 1.15)[:, None]; teile.append((ort(p), t, misch(hexf("b9544f"), hexf("f0c9bd"), ring)))
for n, c in (("thyroid cartilage", "e6bfb0"), ("cricoid cartilage", "e6bfb0")):
    for d in NAME[n]: o = lade(d); mod(o, "WELD", merge_threshold=.02); p, t = daten(o); teile.append((ort(p), t, misch(hexf(c), hexf("c98a7e"), farbrausch(p, .15))))
p, t, f = zusammen(teile); objekt("luftroehre", p, t, f)

# ---------- Lunge: Raum innerhalb der Rippen, über dem Zwerchfell, neben Herz und Wirbelsäule ----------
h = 2.6; lo = (-150., -225., 1080.); X, Y, Z = gitter(lo, (150., 20., 1362.), h); alle = np.concatenate(list(roh.values())); w = np.linspace(0, 2 * math.pi, 56, endpoint=False)
R = np.stack([np.cos(w), np.sin(w)], 1); zs = Z[0, 0]; St = np.full((len(zs), len(w)), np.nan)
for i, z in enumerate(zs):
    q = alle[np.abs(alle[:, 2] - z) < 13]
    if len(q) > 30: St[i] = (q[:, :2] @ R.T).max(0)
gut = ~np.isnan(St[:, 0]); St = np.stack([np.interp(zs, zs[gut], St[gut, k]) for k in range(len(w))], 1)
kern = np.exp(-.5 * (np.arange(-9, 10) / 4) ** 2); kern /= kern.sum(); St = np.stack([np.convolve(np.pad(St[:, k], 9, "edge"), kern, "valid") for k in range(len(w))], 1)
g = np.full(X.shape, -999., np.float32)
for k in range(len(w)): g = np.maximum(g, X * R[k, 0] + Y * R[k, 1] - St[:, k][None, None, :])
g = g + 11                                                             # Dicke der Rippen und Abstand
o = lade(next(iter(NAME["diaphragm"]))); dp, _ = daten(o); H = np.full(X.shape[:2], np.nan)
for x, y, z in dp[np.argsort(dp[:, 2])]:
    i, j = int(round((x - lo[0]) / h)), int(round((y - lo[1]) / h))
    if 0 <= i < H.shape[0] and 0 <= j < H.shape[1]: H[i, j] = z
for _ in range(120):                                                    # Lücken von den Nachbarn füllen
    if not np.isnan(H).any(): break
    P = np.pad(H, 1, constant_values=np.nan); N = np.stack([P[:-2, 1:-1], P[2:, 1:-1], P[1:-1, :-2], P[1:-1, 2:]]); a = ~np.isnan(N); s = a.sum(0); H = np.where(np.isnan(H) & (s > 0), np.where(a, N, 0).sum(0) / np.maximum(s, 1), H)
for _ in range(60): P = np.pad(H, 1, mode="edge"); H = (P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:] + H) / 5
sag("Zwerchfell", np.nanmin(H), np.nanmax(H))
g = smax(g, (np.maximum(H, 1100)[:, :, None] + 5 - Z) * .8, 9)
g = smax(g, (np.sqrt((np.maximum(np.abs(X) - 62, 0) / 1.) ** 2 + 0 * X) + (Z - 1343)) * .9, 5)     # Lungenspitze
g = smax(g, -(np.sqrt((X / 33) ** 2 + ((Y + 30) / 40) ** 2) - 1) * 33, 4)                         # Wirbelsäule
g = smax(g, 17 + 8 * glatt(1290, 1200, Z) - np.abs(X - 3), 4)                                      # Mittelfell
hz = (np.sqrt(((X - 28) / 66) ** 2 + ((Y + 132) / 66) ** 2 + ((Z - 1224) / 66) ** 2) - 1) * 62; g = smax(g, -hz, 5)   # Herz
g = smax(g, 9 - (np.sqrt((X - 60 * 0) ** 2 + ((Y + 135)) ** 2) - 26 * glatt(1350, 1270, Z)), 4)     # große Gefäße
sp = np.abs((Z - 1222) - (Y + 100) * 1.05) * .69 - 2.2; g = smax(g, -np.maximum(sp, -(g + 7)), 1.2)      # schräger Lappenspalt
sp = np.abs(Z - 1236 - .05 * Y - 6) - 2.2 + 40 * (X > 0) + 40 * ((Z - 1222) - (Y + 100) * 1.05 > 0) * 0 + 40 * (Y > -95); g = smax(g, -np.maximum(sp, -(g + 7)), 1.2)   # waagerechter Spalt, nur rechte Lunge
g = g + .5 * rausch(X, Y, Z, .07)
p, t = netz(g / 40, lo, h, .0)
m = bpy.data.meshes.new("l"); m.from_pydata(p.tolist(), [], t.tolist()); o = bpy.data.objects.new("l", m); bpy.context.collection.objects.link(o)
mod(o, "SMOOTH", factor=.5, iterations=4); mod(o, "DECIMATE", ratio=.45); p, t = daten(o)
fl = farbrausch(p, .055); fn = glatt(.62, .9, farbrausch(p, .42)); objekt("lunge", ort(p), t, misch(misch(hexf("c9707a"), hexf("eba9a4"), fl), hexf("96505f"), .30 * fn))

# ---------- Haut: nur die äußere Hülle, geglättet ----------
o = lade(next(iter(NAME["skin"]))); mod(o, "WELD", merge_threshold=.02); bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.separate(type="LOOSE"); bpy.ops.object.mode_set(mode="OBJECT")
st = list(bpy.context.selected_objects); sag("Hautteile", [(len(q.data.vertices), [round(v) for v in q.dimensions]) for q in sorted(st, key=lambda q: -len(q.data.vertices))[:6]])
o = max(st, key=lambda q: q.dimensions.x * q.dimensions.z * q.dimensions.y)
for q in st:
    if q != o: bpy.data.objects.remove(q)
mod(o, "REMESH", mode="VOXEL", voxel_size=5.0)
vg = o.vertex_groups.new(name="glatt")                                 # Schritt neutral: vor den Schenkeln nichts, dazwischen glatt geschlossen
for v in o.data.vertices:
    x, y, z = v.co
    if abs(x) < 62 and 700 < z < 900 and y < -60:
        tief = float(np.interp(z, [700, 770, 800, 850, 900], [-60, -80, -120, -165, -198])); v.co.y = max(y, tief)
    a = float(np.clip((85 - abs(x)) / 25, 0, 1) * np.clip((z - 690) / 25, 0, 1) * np.clip((925 - z) / 35, 0, 1) * (y < -20))
    if a > 0: vg.add([v.index], a, "REPLACE")
mod(o, "SMOOTH", factor=.5, iterations=220, vertex_group="glatt"); mod(o, "SMOOTH", factor=.5, iterations=5); mod(o, "DECIMATE", ratio=.22); p, t = daten(o)
objekt("haut", ort(p), t, hexf("9fe6f2"))
for n, o, _f in OBJ: q = np.array([v.co for v in o.data.vertices]); sag(n, q.min(0).round(2), q.max(0).round(2))
schreiben("mensch", backen(.16, einzeln=("haut",)))
