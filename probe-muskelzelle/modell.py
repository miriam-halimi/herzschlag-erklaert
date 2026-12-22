"""Baut die aufgeschnittene Herzmuskelzelle in Blender und schreibt modell.b64 (gepackte 3D-Daten für seite.html).

Aufruf:  "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup --python-exit-code 1 --python modell.py
Achsen wie im Browser: x = Längsachse der Zelle, y = oben, z = zum Betrachter.
"""
import base64, json, math, random, time, zlib
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector, Matrix
try: import openvdb as vdb
except ImportError: import pyopenvdb as vdb

HIER = Path(__file__).parent
random.seed(7); rng = np.random.default_rng(7)
T0 = time.time()
sag = lambda *a: print("[modell %5.1fs]" % (time.time() - T0), *a, flush=True)

LEN, RY, RZ = 2.6, 1.02, 0.92                  # halbe Länge und Radien der Zelle
N = np.array([math.sin(0.55), math.cos(0.55)])  # Blickrichtung des Schnitts (y, z)
R_F, ABST = 0.155, 0.415                        # Muskelfaden: Radius, Abstand
SARKO = 0.26                                    # Länge eines Streifens

# ---------- Werkzeuge ----------
_w = [(rng.normal(size=3), rng.uniform(0, 6.28)) for _ in range(14)]
def rausch(x, y, z, f):
    s = 0
    for v, p in _w: s = s + np.sin((x * v[0] + y * v[1] + z * v[2]) * f + p)
    return s / 5.0
smax = lambda a, b, k: np.log(np.exp(np.clip(a / k, -60, 60)) + np.exp(np.clip(b / k, -60, 60))) * k
smin = lambda a, b, k: -smax(-a, -b, k)
glatt = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))

def gitter(lo, hi, h):
    ax = [np.arange(l, o + h, h, dtype=np.float32) for l, o in zip(lo, hi)]
    return np.meshgrid(*ax, indexing="ij")

def netz(feld, lo, h, adapt=0.0):
    g = vdb.FloatGrid(background=1.0); g.copyFromArray(np.clip(feld, -1, 1).astype(np.float32))
    p, t, q = g.convertToPolygons(isovalue=0.0, adaptivity=adapt)
    p = p * h + np.array(lo)
    tri = np.concatenate([np.asarray(t).reshape(-1, 3), np.asarray(q).reshape(-1, 4)[:, [0, 1, 2]], np.asarray(q).reshape(-1, 4)[:, [0, 2, 3]]]).astype(np.int64)
    a, b, c = p[tri[:, 0]], p[tri[:, 1]], p[tri[:, 2]]
    if np.einsum("ij,ij->i", a, np.cross(b, c)).sum() < 0: tri = tri[:, ::-1]
    return p, tri

def stempel(feld, lo, h, pkt, rad):
    """Vereinigt eine Kette von Kugeln (Schlauch) in das Abstandsfeld."""
    for (px, py, pz), r in zip(pkt, rad):
        k = int((r + 0.05) / h) + 2
        i = [int(round((c - l) / h)) for c, l in zip((px, py, pz), lo)]
        s = tuple(slice(max(0, a - k), max(0, a + k + 1)) for a in i)
        t = feld[s]
        if t.size == 0: continue
        gx, gy, gz = np.ogrid[tuple(slice(b.start, b.start + n) for b, n in zip(s, t.shape))]
        d = np.sqrt((gx * h + lo[0] - px) ** 2 + (gy * h + lo[1] - py) ** 2 + (gz * h + lo[2] - pz) ** 2) - r
        np.minimum(t, d, out=t)

OBJ = []
def objekt(name, p, tri, farbe):
    m = bpy.data.meshes.new(name); m.from_pydata(p.tolist(), [], tri.tolist()); m.update()
    m.polygons.foreach_set("use_smooth", [True] * len(m.polygons))
    o = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(o)
    f = np.asarray(farbe, dtype=np.float32)
    if f.ndim == 1: f = np.tile(f, (len(p), 1))
    OBJ.append((name, o, f)); sag(name, len(p), "Punkte", len(tri), "Dreiecke"); return o

misch = lambda a, b, t: np.asarray(a) * (1 - np.asarray(t)[:, None]) + np.asarray(b) * np.asarray(t)[:, None]
hexf = lambda s: np.array([int(s[i:i + 2], 16) / 255 for i in (0, 2, 4)])

# ---------- Anordnung ----------
def schnitt_x(d):          # wie weit die vorderen Fäden weggenommen sind: treppenförmig zum Kern hinunter
    return 0.0 if d < 0.0 else float(np.interp(d, [0.0, 0.28, 0.75], [0.78, 1.2, 1.72]))

def ausweichen(x, y, z):   # Fäden weichen dem Zellkern aus
    r2 = y * y + z * z; g = np.exp(-(x / 0.72) ** 4)
    f = np.sqrt((r2 + 0.30 * g * np.clip(1 - r2 / 0.75, 0, 1)) / np.maximum(r2, 1e-6))
    return y * f, z * f

faeden, luecken = [], []
for i in range(-5, 6):
    for j in range(-5, 6):
        for art, (oy, oz) in (("f", (0.5, 0.2887)), ("l", (0, 0)), ("l", (1.0, 0.5774))):
            y, z = (i + j / 2 + oy) * ABST, (j * 0.866 + oz) * ABST
            rand = (y / RY) ** 2 + (z / RZ) ** 2
            if art == "f" and rand < 0.66: faeden.append((y, z))
            if art == "l" and rand < 0.80: luecken.append((y, z))
sag(len(faeden), "Fäden", len(luecken), "Lücken")

# ---------- Zellhülle ----------
def huelle_innen(x, y, z):
    w = 1 + 0.035 * rausch(x, y, z, 1.6)
    return (np.sqrt((y / RY) ** 2 + (z / RZ) ** 2) / w - 1) * 0.95
def fenster(x, y, z):      # < 0 = weggeschnitten
    d = y * N[0] + z * N[1]
    a = (0.16 + 0.07 * np.sin(x * 2.3 + 0.6) + 0.045 * np.sin(x * 5.1)) - d
    b = np.abs(x + 0.05 + 0.10 * np.sin(y * 3.1 + z * 2)) - 2.12
    return smax(a, b, 0.07)
h = 0.034; lo = (-LEN - 0.12, -1.25, -1.15)
X, Y, Z = gitter(lo, (LEN + 0.12, 1.25, 1.15), h)
r = huelle_innen(X, Y, Z)
korn = 0.010 * rausch(X, Y, Z, 11)
schale = np.maximum(np.abs(r + 0.0) - 0.042 + korn, np.abs(X) - LEN)
f = smax(schale, -fenster(X, Y, Z), 0.018)
# T-Tubuli: Einstülpungen der Hülle auf Höhe der Endscheiben
zl = [k * SARKO for k in range(-9, 10)]
for k, x0 in enumerate(zl):
    for w in np.linspace(0, 2 * math.pi, 7, endpoint=False) + k * 0.37:
        cy, cz = math.cos(w), math.sin(w)
        s = np.linspace(1.0, 0.60 + 0.1 * math.sin(k * 3 + w), 14)
        pkt = [(x0 + 0.02 * math.sin(9 * a + w), cy * RY * a, cz * RZ * a) for a in s]
        d = pkt[0][1] * N[0] + pkt[0][2] * N[1]
        if d > 0.0 and abs(x0) < 2.15: continue
        stempel(f, lo, h, pkt, [0.030] * len(pkt))
p, t = netz(f, lo, h, 0.15)
ri = huelle_innen(p[:, 0], p[:, 1], p[:, 2])
fl = rausch(p[:, 0], p[:, 1], p[:, 2], 5) * 0.5 + 0.5
fb = misch(hexf("e79aa3"), hexf("f6c3bd"), np.clip(fl, 0, 1))
fb = misch(fb, hexf("f7dcc6"), glatt(0.022, -0.02, np.abs(ri)) * (fenster(p[:, 0], p[:, 1], p[:, 2]) < 0.03))   # Schnittkante heller
fb = misch(fb, hexf("c9708c"), glatt(-0.02, -0.12, ri))
objekt("huelle", p, t, fb)

# Punkte auf der Außenhaut (Eiweiße)
eiweiss = []
while len(eiweiss) < 2300:
    x, w = rng.uniform(-LEN, LEN), rng.uniform(0, 6.283)
    y, z = math.cos(w) * RY, math.sin(w) * RZ
    k = 1 + 0.035 * rausch(x, y, z, 1.6); y, z = y * k * 1.045, z * k * 1.045
    if fenster(np.float64(x), y, z) < 0.03: continue
    eiweiss.append((x, y, z, rng.uniform(0.016, 0.040), int(rng.integers(0, 4))))

# ---------- Muskelfäden ----------
P, T, F, basis = [], [], [], 0
def schlauch(xs, y0, z0, saat):
    global basis
    nr = 16; w = np.linspace(0, 2 * math.pi, nr, endpoint=False)
    yy, zz = ausweichen(xs, y0 + 0.018 * np.sin(xs * 2.1 + saat), z0 + 0.018 * np.cos(xs * 1.7 + saat))
    g = np.exp(-(xs / 0.72) ** 4)
    ph = np.abs(((xs / SARKO) % 1) - 0.5) * 2                         # 1 = Endscheibe, 0 = Mitte
    rad = R_F * (1 - 0.26 * g) * (1 - 0.085 * np.exp(-((1 - ph) / 0.16) ** 2) + 0.035 * np.exp(-(ph / 0.3) ** 2))
    A = np.zeros((len(xs), nr, 3)); A[:, :, 0] = xs[:, None]
    rr = rad[:, None] * (1 + 0.045 * np.sin(5 * w[None] + saat) + 0.02 * np.sin(9 * w[None] + xs[:, None] * 3))
    A[:, :, 1] = yy[:, None] + np.cos(w)[None] * rr; A[:, :, 2] = zz[:, None] + np.sin(w)[None] * rr
    n = len(xs); i, j = np.meshgrid(np.arange(n - 1), np.arange(nr), indexing="ij"); j2 = (j + 1) % nr
    a, b, c, d = i * nr + j, (i + 1) * nr + j, (i + 1) * nr + j2, i * nr + j2
    tri = np.concatenate([np.stack([a, c, b], -1).reshape(-1, 3), np.stack([a, d, c], -1).reshape(-1, 3)])
    pts = [A.reshape(-1, 3)]; tr = [tri]; m = n * nr
    for e, s in ((0, 1), (n - 1, -1)):                                 # Stirnflächen mit eigenem Rand, damit die Kante scharf bleibt
        ring = A[e]; mitte = ring.mean(0) - np.array([s * 0.02, 0, 0])
        pts += [ring, mitte[None]]; k = np.arange(nr); k2 = (k + 1) % nr
        q = np.stack([np.full(nr, m + nr), m + k2, m + k] if s < 0 else [np.full(nr, m + nr), m + k, m + k2], -1)
        tr.append(q[:, ::-1]); m += nr + 1
    pp = np.concatenate(pts)
    mark = np.zeros(len(pp)); mark[n * nr:] = 1                        # 1 = Schnittfläche
    P.append(pp); T.append(np.concatenate(tr) + basis); F.append(mark); basis += len(pp)
stuecke = []
for s, (y, z) in enumerate(faeden):
    d = y * N[0] + z * N[1]; xs = schnitt_x(d)
    xs += rng.uniform(-0.05, 0.10) if xs else 0
    teile = [(-LEN + 0.03, LEN - 0.03)] if not xs else [(-LEN + 0.03, -xs), (xs * rng.uniform(0.95, 1.08), LEN - 0.03)]
    for a, b in teile:
        schlauch(np.linspace(a, b, max(8, int((b - a) / 0.026))), y, z, s * 1.7); stuecke.append((y, z, a, b, d))
p, t = np.concatenate(P), np.concatenate(T); mk = np.concatenate(F)
fb = misch(hexf("d4574f"), hexf("f0a58f"), mk)                          # Streifen malt der Browser
a, b, c = p[t[:, 0]], p[t[:, 1]], p[t[:, 2]]
if np.einsum("ij,ij->i", a, np.cross(b, c)).sum() < 0: t = t[:, ::-1]
objekt("faeden", p, t, fb)

# ---------- Kalziumspeicher (sarkoplasmatisches Retikulum): Geflecht um die sichtbaren Fäden ----------
P, T, basis = [], [], 0
sicht = sorted([s for s in stuecke if s[3] - s[2] > 0.6], key=lambda s: -(s[4] + (0.25 if s[2] > -1 or s[3] < 1 else 0)))
for nr, (y, z, a, b, d) in enumerate(sicht[:11]):
    a2, b2 = a + 0.25 + 0.25 * rng.random(), b - 0.2
    if b - a > 4: a2, b2 = [(-0.45, 2.2), (-2.2, -0.3), (0.3, 2.2)][nr % 3]   # halb umhüllt, halb frei: so sieht man Geflecht und Streifen
    h = 0.0165; lo = (a2 - 0.08, -0.27, -0.27)
    f = np.full(gitter(lo, (b2 + 0.08, 0.27, 0.27), h)[0].shape, 1.0, np.float32); R = R_F + 0.022
    k0, k1 = math.ceil(a2 / SARKO - 0.5), math.floor(b2 / SARKO - 0.5)
    for k in range(k0, k1 + 1):
        x0 = (k + 0.5) * SARKO; ws = np.linspace(0, 6.283, 40, endpoint=False)
        stempel(f, lo, h, [(x0 + 0.012 * math.sin(3 * w + k), R * math.cos(w), R * math.sin(w)) for w in ws], [0.026 + 0.006 * math.sin(4 * w + k) for w in ws])
        if k == k1: continue
        for m in range(7):
            w0 = m / 7 * 6.283 + k * 0.45; s = np.linspace(0, 1, 16)
            for ri in (1, -1):
                stempel(f, lo, h, [(x0 + SARKO * u, (R + 0.006) * math.cos(w0 + ri * 0.42 * math.sin(u * 3.14)), (R + 0.006) * math.sin(w0 + ri * 0.42 * math.sin(u * 3.14))) for u in s], [0.0165] * 16)
    p, t = netz(f, lo, h, 0.35)
    yy, zz = ausweichen(p[:, 0], y + 0.0 * p[:, 0], z + 0.0 * p[:, 0])
    p[:, 1] += yy; p[:, 2] += zz
    P.append(p); T.append(t + basis); basis += len(p)
p = np.concatenate(P)
objekt("speicher", p, np.concatenate(T), misch(hexf("6fcfb4"), hexf("b5ecd2"), np.clip(rausch(p[:, 0], p[:, 1], p[:, 2], 7) * .5 + .5, 0, 1)))

# ---------- Zellkern ----------
KR = (0.68, 0.37, 0.37); h = 0.021; lo = (-0.8, -0.5, -0.5)
X, Y, Z = gitter(lo, (0.8, 0.5, 0.5), h)
e = lambda s: (np.sqrt((X / KR[0]) ** 2 + (Y / KR[1]) ** 2 + (Z / KR[2]) ** 2) - s) * 0.37
f = np.abs(e(1.0) + 0.012 * rausch(X, Y, Z, 4)) - 0.024
gold = [(1 - 2 * (i + .5) / 150, i * 2.39996) for i in range(150)]
poren = [np.array([KR[0] * c, KR[1] * math.sqrt(1 - c * c) * math.cos(w), KR[2] * math.sqrt(1 - c * c) * math.sin(w)]) for c, w in gold]
for q in poren: f = np.maximum(f, 0.021 - np.sqrt((X - q[0]) ** 2 + (Y - q[1]) ** 2 + (Z - q[2]) ** 2))
KN = np.array([0.30, 0.42, 0.86]); KN /= np.linalg.norm(KN)             # Öffnung des Kerns, zeigt zum Betrachter
of = (X * KN[0] + Y * KN[1] + Z * KN[2]) - 0.13 - 0.03 * np.sin(X * 9) - 0.02 * np.sin(Y * 14)
f = smax(f, of, 0.012)
p, t = netz(f, lo, h, 0.1)
inn = (np.sqrt((p[:, 0] / KR[0]) ** 2 + (p[:, 1] / KR[1]) ** 2 + (p[:, 2] / KR[2]) ** 2) < 0.985)
objekt("kern", p, t, misch(hexf("8d7bd6"), hexf("b9a2ee"), inn * 1.0))
ch = np.abs(rausch(X, Y, Z, 13)) - 0.27                                 # Chromatin: verschlungene Stränge
f = smax(ch * 0.055, e(0.88), 0.010); f = smax(f, of + 0.02 + 0.03 * rausch(X, Y, Z, 9), 0.015)
nk = np.sqrt((X - 0.13) ** 2 + (Y - 0.02) ** 2 + (Z - 0.05) ** 2) - 0.125 + 0.012 * rausch(X, Y, Z, 14)
f = np.maximum(f, 0.02 - nk)
p, t = netz(f, lo, h, 0.1)
objekt("chromatin", p, t, misch(hexf("c05fae"), hexf("e79ad0"), np.clip(rausch(p[:, 0], p[:, 1], p[:, 2], 6) * .6 + .5, 0, 1)))
p, t = netz(nk, lo, h, 0.1); objekt("kernkoerper", p, t, hexf("f2b264"))

# ---------- Mitochondrien (Vorlagen, Länge 2 entlang x) ----------
h = 0.075; lo = (-1.2, -.7, -.7); X, Y, Z = gitter(lo, (1.2, .7, .7), h)
VOR = {}
for v in range(3):
    b = 0.10 * np.sin(X * (1.7 + v * .5) + v * 2)
    f = np.sqrt(np.maximum(np.abs(X) - 0.62, 0) ** 2 + (Y - b) ** 2 + (Z + b * .5) ** 2) - 0.36 - 0.05 * np.sin(X * 6 + v) - 0.02 * rausch(X, Y, Z, 6)
    p, t = netz(f, lo, h, 0.1)
    VOR["mito%d" % v] = objekt("mito%d" % v, p, t, misch(hexf("ee8a3c"), hexf("f7b35e"), np.clip(rausch(p[:, 0], p[:, 1], p[:, 2], 3) * .5 + .5, 0, 1)))
h = 0.036; X, Y, Z = gitter(lo, (1.2, .7, .7), h)
kap = np.sqrt(np.maximum(np.abs(X) - 0.62, 0) ** 2 + Y ** 2 + Z ** 2) - 0.40 - 0.02 * np.sin(X * 6)
f = np.abs(kap) - 0.036
for k in range(-6, 7):
    s = 1 if k % 2 else -1
    f = smin(f, np.maximum(np.maximum(np.abs(X - k * 0.145 - 0.045 * np.sin(Y * 8 + k)) - 0.030, kap), -(s * Y + 0.22)), 0.016)
f = smax(f, Z - 0.06, 0.014)
p, t = netz(f, lo, h, 0.12)
rk = np.sqrt(np.maximum(np.abs(p[:, 0]) - 0.62, 0) ** 2 + p[:, 1] ** 2 + p[:, 2] ** 2) - 0.40 - 0.02 * np.sin(p[:, 0] * 6)
VOR["mitoauf"] = objekt("mitoauf", p, t, misch(hexf("fbdc9a"), hexf("ec7f33"), glatt(-0.075, -0.03, rk)))

inst = {k: [] for k in VOR}
ziel = Vector((0, N[0], N[1]))
def setze(art, x, y, z, gr, kipp=0.22):
    if art == "mitoauf":                                                # Öffnung (lokal +z) zum Betrachter drehen
        q = Vector((0, 0, 1)).rotation_difference(ziel) @ Matrix.Rotation(rng.uniform(-.25, .25), 3, "Z").to_quaternion()
    else: q = Matrix.Rotation(rng.uniform(0, 6.28), 3, "X").to_quaternion(); q = Matrix.Rotation(rng.uniform(-kipp, kipp), 3, "Z").to_quaternion() @ q
    inst[art].append([x, y, z, q, gr])
kandidat = []
for (y, z) in luecken:
    d = y * N[0] + z * N[1]; xs = schnitt_x(d + 0.03)
    if xs: xs += 0.10
    for x in np.arange(-LEN + 0.25, LEN - 0.2, 0.40) + rng.uniform(-.08, .08):
        x += rng.uniform(-.05, .05)
        if abs(x) < xs: continue
        if y * y + z * z < 0.05 and abs(x) < 0.85: continue             # Platz für den Kern
        yy, zz = ausweichen(np.float64(x), y, z)
        if yy * yy / 0.19 + zz * zz / 0.19 + x * x / 0.6 < 1: continue
        kandidat.append((float(x), float(yy), float(zz), d, abs(x) - xs))
offen = sorted([k for k in kandidat if k[3] > 0.0], key=lambda k: k[4] - 0.35 * k[3])
gew = []
for k in offen:                                                        # 9 aufgeschnittene, gut verteilt und vorn sichtbar
    if len(gew) < 9 and all(math.dist(k[:3], g[:3]) > 0.5 for g in gew): gew.append(k)
for k in kandidat:
    auf = k in gew
    if not auf and k[3] > -0.35 and rng.random() < 0.36: continue           # vorn ausdünnen, sonst verdecken sie Fäden und Speicher
    n = N * (0.05 if auf else 0)
    setze("mitoauf" if auf else "mito%d" % rng.integers(0, 3), k[0], k[1] + n[0], k[2] + n[1], 0.255 if auf else rng.uniform(0.185, 0.225))
for s in (-1, 1):                                                      # Nest an den beiden Polen des Kerns
    for _ in range(9): setze("mito%d" % rng.integers(0, 3), s * rng.uniform(0.78, 1.05), rng.uniform(-.22, .16), rng.uniform(-.2, .16), rng.uniform(.14, .19), 0.8)

# ---------- Glanzstreifen und Nachbarzellen ----------
h = 0.036
for name, s in (("glanzL", -1), ("glanzR", 1)):
    lo = (min(s * 2.35, s * 2.95), -1.25, -1.15); X, Y, Z = gitter(lo, (lo[0] + 0.6, 1.25, 1.15), h)
    wel = 0.05 * np.sin(Y * 15) * np.cos(Z * 13) + 0.05 * np.sign(np.sin(Y * 4.2 + 1)) * 1.0
    f = np.maximum(np.abs(X - s * (LEN + 0.03) - wel) - 0.05, huelle_innen(X, Y, Z) - 0.075 + 0.012 * np.sin(np.arctan2(Y, Z) * 30))
    p, t = netz(f * 0.7, lo, h, 0.15); objekt(name, p, t, misch(hexf("f3d2b0"), hexf("e8a98f"), np.clip(rausch(p[:, 0], p[:, 1], p[:, 2], 12) * .5 + .5, 0, 1)))
h = 0.07
def ast(X, Y, Z, x0, y0, z0, dy, dz, r):                                # leicht gebogener Schlauch ab x0
    u = np.maximum(X - x0, 0)
    return (np.sqrt(((Y - y0 - dy * u) / RY) ** 2 + ((Z - z0 - dz * u) / RZ) ** 2) - r)
lo = (-7.6, -1.5, -1.6); X, Y, Z = gitter(lo, (-LEN - 0.02, 1.5, 1.6), h)
f = np.maximum(ast(-X, Y, Z, LEN, 0, 0, -0.03, -0.08, 1.0) + 0.05 * rausch(X, Y, Z, 1.9), X + LEN + 0.07)
p, t = netz(f, lo, h, 0.1); objekt("nachbarL", p, t, misch(hexf("e79aa3"), hexf("f3b9b4"), np.clip(rausch(p[:, 0], p[:, 1], p[:, 2], 3) * .5 + .5, 0, 1)))
lo = (LEN + 0.02, -2.6, -2.4); X, Y, Z = gitter(lo, (7.6, 2.8, 1.6), h)
A = ast(X, Y, Z, LEN, 0.0, 0, 0.34, -0.05, 1.0 - 0.28 * glatt(LEN, 4.2, X)); B = ast(X, Y, Z, LEN, 0.0, 0, -0.36, -0.10, 1.0 - 0.34 * glatt(LEN, 4.2, X))
f = np.maximum(smin(A, B, 0.10) + 0.05 * rausch(X, Y, Z, 1.9), LEN + 0.09 - X)
p, t = netz(f, lo, h, 0.1); objekt("nachbarR", p, t, misch(hexf("e79aa3"), hexf("f3b9b4"), np.clip(rausch(p[:, 0], p[:, 1], p[:, 2], 3) * .5 + .5, 0, 1)))

# ---------- Haargefäß (Kapillare), vorn aufgeschnitten ----------
h = 0.045; lo = (-7, -3.1, -0.9); X, Y, Z = gitter(lo, (7, -0.95, 1.7), h)
my, mz = -1.78 + 0.16 * np.sin(X * 0.55 + 0.6), 0.42 + 0.15 * np.sin(X * 0.4)
rr = np.sqrt((Y - my) ** 2 + (Z - mz) ** 2) - 0.50 - 0.03 * rausch(X, Y, Z, 1.7)
fen = smax(-((Z - mz) * 0.75 + (Y - my) * 0.66 - 0.10 - 0.05 * np.sin(X * 3)), np.abs(X - 0.35) - 2.1 - 0.15 * np.sin(Y * 5), 0.08)
f = smax(np.abs(rr) - 0.045, -fen, 0.02)
p, t = netz(f, lo, h, 0.15)
ri = np.hypot(p[:, 1] - (-1.78 + 0.16 * np.sin(p[:, 0] * 0.55 + 0.6)), p[:, 2] - (0.42 + 0.15 * np.sin(p[:, 0] * 0.4))) < 0.49
objekt("gefaess", p, t, misch(hexf("dba0b4"), hexf("f2c0b8"), ri * 1.0))

# ---------- Schattentiefe einbacken ----------
sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 48
if sc.world is None: sc.world = bpy.data.worlds.new("w")
sc.world.light_settings.distance = 0.55
mat = bpy.data.materials.new("m")
for _, o, _f in OBJ: o.data.materials.append(mat)
vor = {o.name for o in VOR.values()}
for art, o in VOR.items():                                              # Kopien an Ort und Stelle, damit sie Schatten werfen
    for x, y, z, q, gr in inst[art]:
        k = bpy.data.objects.new("i", o.data); bpy.context.collection.objects.link(k); k.matrix_world = Matrix.LocRotScale(Vector((x, y, z)), q, Vector((gr,) * 3))
    o.location = (0, 40 + 5 * len(o.name) + 3 * ord(o.name[-1]), 0)
bpy.context.view_layer.update()
AO = {}
for name, o, _f in OBJ:
    at = o.data.color_attributes.new("ao", "FLOAT_COLOR", "POINT"); o.data.color_attributes.active_color = at
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type="AO", target="VERTEX_COLORS")
    a = np.empty(len(o.data.vertices) * 4, np.float32); o.data.color_attributes["ao"].data.foreach_get("color", a); AO[name] = a[::4].copy()
    sag("AO", name, "Mittel %.2f" % AO[name].mean())
dg = bpy.context.evaluated_depsgraph_get()
def frei(x, y, z, r):                                                   # Anteil freier Richtungen für einzelne Mitochondrien
    n = 0
    for i in range(40):
        c = 1 - 2 * (i + .5) / 40; w = i * 2.39996; v = Vector((c, math.sqrt(1 - c * c) * math.cos(w), math.sqrt(1 - c * c) * math.sin(w)))
        n += not sc.ray_cast(dg, Vector((x, y, z)) + v * r, v, distance=0.6)[0]
    return n / 40

# ---------- Schreiben ----------
kopf, blob = {"netze": {}, "inst": {}, "eiweiss": [[round(float(v), 3) for v in e] for e in eiweiss], "poren": [[round(float(v), 3) for v in q] for q in poren if q @ KN < 0.10],
              "N": N.tolist(), "sarko": SARKO, "len": LEN}, bytearray()
SK = 8.0
def haenge(a):
    while len(blob) % 4: blob.append(0)
    s = len(blob); blob.extend(a.tobytes()); return s
tris = 0
for name, o, f in OBJ:
    m = o.data; n = len(m.vertices); p = np.empty(n * 3, np.float32); m.vertices.foreach_get("co", p)
    nn = np.empty(n * 3, np.float32); m.vertex_normals.foreach_get("vector", nn)
    t = np.empty(len(m.polygons) * 3, np.int32); m.polygons.foreach_get("vertices", t)
    ao = np.clip(AO[name], 0, 1)
    c = np.concatenate([np.clip(f, 0, 1), ao[:, None]], 1)
    klein = n < 65536
    kopf["netze"][name] = {"n": n, "i": len(t), "p": haenge(np.round(p / SK * 32767).astype("<i2")), "nn": haenge(np.round(nn * 127).astype("i1")),
                           "c": haenge(np.round(c * 255).astype("u1")), "t": haenge(t.astype("<u2" if klein else "<u4")), "k": klein}
    tris += len(t) // 3 * (len(inst[name]) if name in inst else 1)
for art in inst:
    kopf["inst"][art] = [[round(float(v), 4) for v in (x, y, z, q.x, q.y, q.z, q.w, gr, frei(x, y, z, gr * .5))] for x, y, z, q, gr in inst[art]]
j = json.dumps(kopf, separators=(",", ":")).encode()
while len(j) % 4: j += b" "
roh = len(j).to_bytes(4, "little") + j + bytes(blob)
b64 = base64.b64encode(zlib.compress(roh, 9)); (HIER / "modell.b64").write_bytes(b64)
sag("fertig:", tris, "Dreiecke im Bild,", len(b64) // 1024, "KB", {k: len(v) for k, v in inst.items()})
