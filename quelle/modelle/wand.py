"""Ebene Herzwand: Wandstück mit stufig freigelegten Faserlagen, Innenhaut, Fett und Kranzgefäßen. Aufruf siehe werkzeug.py."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from werkzeug import *

R, LAGEN, DZ, STUFE = .088, 5, .175, .55; ZI, ZA = -2 * DZ - R, 2 * DZ + R
h = .0205; lo = (-1.95, -1.12, -.62); X, Y, Z = gitter(lo, (2.05, 1.12, .82), h); f = np.full(X.shape, 9., np.float32); idx = np.zeros(X.shape, np.int32)
kante = .03 * rausch(X, Y, Z, 4)
for i in range(LAGEN):
    x1 = 1.15 - i * STUFE; w = math.radians(60 - i * 30); z0 = (i - 2) * DZ
    a = X * math.cos(w) + Y * math.sin(w) + .02 * rausch(X, Y, Z, 2); q = -X * math.sin(w) + Y * math.cos(w) + .035 * rausch(X * .6, Y * .6, Z, 1.8)
    n = np.floor(q / (2.06 * R)); d = q - (n + .5) * 2.06 * R; vers = np.sin(n * 12.9898) * 43758.5453; vers = vers - np.floor(vers)
    zel = np.abs(((a / .62 + vers) % 1) - .5) * 2                      # Fasern bestehen aus aneinandergereihten Zellen: feine Kerben an den Grenzen
    rad = R * (1 + .06 * np.sin(a * 5 + vers * 6) - .16 * np.exp(-((1 - zel) / .05) ** 2))
    rr = np.sqrt(d ** 2 + (Z - z0) ** 2); g = rr - rad + .004 * np.sin(np.arctan2(Z - z0, d) * 7 + a * 3)
    ende = x1 + (vers - .5) * .16                                      # ausgefranste, unregelmäßige Enden
    g = np.maximum(g, np.maximum(np.maximum(X - ende, -1.7 - X + kante), np.abs(Y) - .97 + kante)); f = np.minimum(f, g); idx = np.where(g <= f, i, idx)
p, t = netz(f, lo, h, .35); la = np.clip(np.round(p[:, 2] / DZ + 2), 0, 4)
objekt("fasern", p, t, misch(hexf("a5302c"), hexf("dd6c5c"), np.clip(.12 + la * .10 + farbrausch(p, 3) * .5, 0, 1)))
# Haargefäße zwischen den Fasern
g = np.full(X.shape, 9., np.float32); lin = []
for k in range(17):
    i = k % 4 + 1; w = math.radians(60 - i * 30); z0 = (i - 2) * DZ + R * 1.02; q = rng.uniform(-.8, .8); s = np.linspace(-2.2, 2.2, 160)
    q = (math.floor(q / (2.06 * R))) * 2.06 * R; pk = np.stack([s * math.cos(w) - q * math.sin(w), s * math.sin(w) + q * math.cos(w), z0 + .012 * np.sin(s * 9 + k)], 1)
    x1 = 1.15 - i * STUFE - .06; pk = pk[(pk[:, 0] > x1 - .60) & (pk[:, 0] < x1) & (np.abs(pk[:, 1]) < .93) & (pk[:, 0] > -1.0)]
    if len(pk) > 5: stempel(g, lo, h, pk, [.022] * len(pk))
p, t = netz(g, lo, h, .1); objekt("haargefaesse", p, t, hexf("e2574b"))
# Innenhaut mit den Leitungsfasern
wel = .018 * rausch(X, Y, Z * 0, 2.2); g = smax(np.abs(Z - (ZI - .055) - wel) - .045, np.maximum(np.abs(X - .1) - 1.8 + kante, np.abs(Y) - .97 + kante), .02)
p, t = netz(g, lo, h, .35); objekt("innenhaut", p, t, misch(hexf("e6a79c"), hexf("f6d0c0"), farbrausch(p, 3)))
g = np.full(X.shape, 9., np.float32); z = ZI + .02
for q, r in (([[1.45, .96, z], [1.55, .4, z], [1.45, -.2, z], [1.58, -.96, z]], .042), ([[1.55, .4, z], [1.72, .1, z], [1.75, -.55, z]], .029), ([[1.45, -.2, z], [1.32, -.55, z], [1.36, -.96, z]], .029),
             ([[1.50, .15, z], [1.36, 0, z], [1.26, -.25, z]], .02), ([[1.75, -.55, z], [1.82, -.75, z], [1.80, -.95, z]], .02), ([[1.72, .1, z], [1.83, .25, z]], .018)):
    k = kurve(q, 70); stempel(g, lo, h, k, r * (1 + .16 * np.sin(np.arange(71) * .9)))
p, t = netz(g, lo, h, .1); objekt("leitung", p, t, misch(hexf("e8cf86"), hexf("fbeebb"), farbrausch(p, 8)))
# Fettläppchen und Außenhaut
g = np.full(X.shape, 9., np.float32); n = 0
while n < 520:
    x, y, zz = rng.uniform(-1.70, -.98), rng.uniform(-.93, .93), ZA + rng.uniform(-.02, .07)
    r = rng.uniform(.045, .085); lokal(g, lo, h, (x, y, zz), (r + .05,) * 3, lambda a, b, c, r=r: np.sqrt(a * a + b * b + c * c) - r, .012); n += 1
g = np.maximum(g, np.maximum(-1.72 - X, np.abs(Y) - .97)); p, t = netz(g, lo, h, .12); objekt("fett", p, t, misch(hexf("e9bd6c"), hexf("fae3a6"), farbrausch(p, 7)))
# Kranzgefäße, oben und unten hohl angeschnitten
def rohr(name, zuege, wand, c1, c2):
    a = np.full(X.shape, 9., np.float32); kk = [(kurve(q, 80), r) for q, r in zuege]
    for k, r in kk: d, _ = kette(X.shape, lo, h, k, r + .1); a = smin(a, d - r, .02)
    p, t = netz(np.maximum(np.maximum(a, -(a + wand)), np.abs(Y) - 1.0), lo, h, .1); dd = np.min([naechste(p, k) - r for k, r in kk], 0); objekt(name, p, t, misch(c1, c2, glatt(-wand * .3, -wand * .8, dd)))
rohr("arterie", [([[-1.5, 1.1, ZA + .13], [-1.44, .3, ZA + .14], [-1.52, -.4, ZA + .13], [-1.46, -1.1, ZA + .13]], .092), ([[-1.44, .3, ZA + .13], [-1.24, .08, ZA + .10], [-1.06, -.1, ZA - .02], [-.98, -.22, ZA - .14]], .045)], .030, hexf("d8443a"), hexf("f0b09a"))
rohr("vene", [([[-1.22, 1.1, ZA + .11], [-1.26, .5, ZA + .13], [-1.18, -.3, ZA + .12], [-1.2, -1.1, ZA + .11]], .078)], .030, hexf("5a67b6"), hexf("98a2da"))
schreiben("wand", backen(.4))
