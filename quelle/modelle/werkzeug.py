"""Gemeinsame Werkzeuge der Modell-Skripte: Formen als Abstandsfelder, Schattentiefe einbacken, gepackt schreiben.

Aufruf eines Modells: "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup --python-exit-code 1 --python <name>.py
Danach im Projektordner: python baue.py. Achsen wie im Browser: x = rechts, y = oben, z = zum Betrachter.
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


def lokal(feld, lo, h, mitte, reich, fn, k=0.0):
    """Vereinigt eine Form fn(x, y, z) (Koordinaten relativ zur Mitte) nur in ihrer Umgebung; k = weicher Übergang."""
    i = [int(round((c - l) / h)) for c, l in zip(mitte, lo)]; n = [int(r / h) + 2 for r in reich]
    s = tuple(slice(max(0, a - m), max(0, a + m + 1)) for a, m in zip(i, n)); t = feld[s]
    if t.size == 0: return
    g = np.ogrid[tuple(slice(b.start, b.start + m) for b, m in zip(s, t.shape))]
    d = fn(*[a * h + l - c for a, l, c in zip(g, lo, mitte)])
    t[...] = smin(t, d, k) if k else np.minimum(t, d)
ellip = lambda rx, ry, rz: lambda x, y, z: (np.sqrt((x / rx) ** 2 + (y / ry) ** 2 + (z / rz) ** 2) - 1) * min(rx, ry, rz)

def kette(form, lo, h, pkt, reich):
    """Abstand zu einer Punktfolge und Nummer des nächsten Punkts, bis zur Entfernung reich."""
    d = np.full(form, 9.0, np.float32); nr = np.zeros(form, np.int32); k = int(reich / h) + 2
    for m, p in enumerate(pkt):
        i = [int(round((c - l) / h)) for c, l in zip(p, lo)]
        s = tuple(slice(max(0, a - k), max(0, a + k + 1)) for a in i); t = d[s]
        if t.size == 0: continue
        g = np.ogrid[tuple(slice(b.start, b.start + n) for b, n in zip(s, t.shape))]
        e = np.sqrt(sum((a * h + l - c) ** 2 for a, l, c in zip(g, lo, p))); w = e < t
        t[w] = e[w]; nr[s][w] = m
    return d, nr

def kurve(pkt, n):
    """Dieselbe Kurve wie THREE.CatmullRomCurve3 (centripetal), n+1 gleichmäßig verteilte Punkte."""
    p = [np.array(q, float) for q in pkt]; p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]; aus = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]; t0, t1, t2 = (max(1e-4, np.linalg.norm(v - u) ** 0.5) for u, v in ((a, b), (b, c), (c, d)))
        m1 = ((b - a) / t0 - (c - a) / (t0 + t1) + (c - b) / t1) * t1; m2 = ((c - b) / t1 - (d - b) / (t1 + t2) + (d - c) / t2) * t1
        for t in np.linspace(0, 1, 60, endpoint=False): aus.append(b + m1 * t + (-3 * b + 3 * c - 2 * m1 - m2) * t ** 2 + (2 * b - 2 * c + m1 + m2) * t ** 3)
    aus.append(p[-2]); aus = np.array(aus); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(aus, axis=0), axis=1))]
    return np.stack([np.interp(np.linspace(0, s[-1], n + 1), s, aus[:, k]) for k in range(3)], 1)

def naechste(p, pkt):
    """Abstand jedes Punkts p zur Punktfolge pkt."""
    pkt = np.asarray(pkt, np.float32); return np.concatenate([np.sqrt(((q[:, None] - pkt[None]) ** 2).sum(-1).min(1)) for q in np.array_split(p.astype(np.float32), max(1, len(p) // 4000))])
farbrausch = lambda p, f: np.clip(rausch(p[:, 0], p[:, 1], p[:, 2], f) * .5 + .5, 0, 1)

# ---------- Schattentiefe einbacken und schreiben ----------
def backen(weite, inst=None, einzeln=()):
    """inst = {Name: [[x, y, z, Drehung, Größe], ...]}: Vorlagen, die viele Male vorkommen. einzeln = Teile, die für sich allein gebacken werden."""
    inst = inst or {}; sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 48
    if sc.world is None: sc.world = bpy.data.worlds.new("w")
    sc.world.light_settings.distance = weite
    mat = bpy.data.materials.new("m")
    for n, (name, o, _f) in enumerate(OBJ):
        o.data.materials.append(mat)
        for x, y, z, q, gr in inst.get(name, []):
            k = bpy.data.objects.new("i", o.data); bpy.context.collection.objects.link(k); k.matrix_world = Matrix.LocRotScale(Vector((x, y, z)), q, Vector((gr,) * 3))
        if name in inst or name in einzeln: o.location = (0, 60 + 20 * n, 0)
    bpy.context.view_layer.update(); ao = {}
    for name, o, _f in OBJ:
        at = o.data.color_attributes.new("ao", "FLOAT_COLOR", "POINT"); o.data.color_attributes.active_color = at
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.bake(type="AO", target="VERTEX_COLORS")
        a = np.empty(len(o.data.vertices) * 4, np.float32); o.data.color_attributes["ao"].data.foreach_get("color", a); ao[name] = np.clip(a[::4], 0, 1)
    return ao

def frei(x, y, z, r, weite=0.6):       # Anteil freier Richtungen für einzelne Kopien
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); n = 0
    for i in range(40):
        c = 1 - 2 * (i + .5) / 40; w = i * 2.39996; v = Vector((c, math.sqrt(1 - c * c) * math.cos(w), math.sqrt(1 - c * c) * math.sin(w)))
        n += not sc.ray_cast(dg, Vector((x, y, z)) + v * r, v, distance=weite)[0]
    return n / 40

SK = 8.0
def schreiben(datei, ao, extra=None):
    kopf, blob = {"netze": {}, **(extra or {})}, bytearray()
    def haenge(a):
        while len(blob) % 4: blob.append(0)
        s = len(blob); blob.extend(a.tobytes()); return s
    tris = 0
    for name, o, f in OBJ:
        m = o.data; n = len(m.vertices); p = np.empty(n * 3, np.float32); m.vertices.foreach_get("co", p)
        nn = np.empty(n * 3, np.float32); m.vertex_normals.foreach_get("vector", nn)
        t = np.empty(len(m.polygons) * 3, np.int32); m.polygons.foreach_get("vertices", t); klein = n < 65536
        c = np.concatenate([np.clip(f, 0, 1), ao[name][:, None]], 1); tris += len(t) // 3
        kopf["netze"][name] = {"n": n, "i": len(t), "p": haenge(np.round(p / SK * 32767).astype("<i2")), "nn": haenge(np.round(nn * 127).astype("i1")),
                               "c": haenge(np.round(c * 255).astype("u1")), "t": haenge(t.astype("<u2" if klein else "<u4")), "k": klein}
    j = json.dumps(kopf, separators=(",", ":")).encode()
    while len(j) % 4: j += b" "
    b64 = base64.b64encode(zlib.compress(len(j).to_bytes(4, "little") + j + bytes(blob), 9)); (HIER / (datei + ".b64")).write_bytes(b64)
    sag("fertig:", datei, tris, "Dreiecke,", len(b64) // 1024, "KB")
