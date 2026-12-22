"""Ebene Sarkomer: Bausteine (dicker Faden, Köpfchen, dünner Faden, Endscheibe). Lage und Bewegung macht der Browser. Aufruf siehe werkzeug.py."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from werkzeug import *

h = .0085; lo = (-.80, -.075, -.075); X, Y, Z = gitter(lo, (.80, .075, .075), h); r, w = np.hypot(Y, Z), np.arctan2(Z, Y)
rad = .050 * np.sqrt(np.clip(1 - (np.abs(X) / .765) ** 10, 0, 1)); f = np.maximum(r - rad - .0075 * np.cos(5 * w - X * 26), np.abs(X) - .75)
p, t = netz(f, lo, h, .25); wv = np.arctan2(p[:, 2], p[:, 1]); objekt("myosin", p, t, misch(hexf("a92f33"), hexf("e2705f"), glatt(-.6, .8, np.cos(5 * wv - p[:, 0] * 26))))
# Köpfchen: Hals und zwei Lappen, zeigt nach +y
h = .07; lo = (-.9, -1.3, -.8); X, Y, Z = gitter(lo, (.9, 1.2, .8), h); f = np.full(X.shape, 9., np.float32)
s = np.linspace(0, 1, 14); stempel(f, lo, h, np.stack([.1 * np.sin(s * 3), -1.15 + 1.1 * s, 0 * s], 1), [.17] * 14)
for m, q in (((.20, .25, .16), (.38, .52, .34)), ((-.22, .10, -.18), (.34, .46, .32))): lokal(f, lo, h, m, (.9, .9, .8), ellip(*q), .08)
p, t = netz(f + .02 * rausch(X, Y, Z, 5), lo, h, .1); objekt("kopf", p, t, misch(hexf("e0762c"), hexf("ffb95a"), glatt(-.7, .4, p[:, 1])))
# Dünner Faden: zwei verdrillte Perlenketten, dazu der Schutzfaden mit den Schaltern
def aktin(name, l):
    h = .0072; lo = (-l / 2 - .02, -.048, -.048); X, Y, Z = gitter(lo, (l / 2 + .02, .048, .048), h); f = np.full(X.shape, 9., np.float32); g = f.copy(); s = f.copy()
    for i, x in enumerate(np.arange(-l / 2 + .015, l / 2 - .01, .0215)):
        for k in (0, math.pi):
            a = x * 17 + k + (.18 if k else 0); lokal(f, lo, h, (x + (.0107 if k else 0), .0135 * math.cos(a), .0135 * math.sin(a)), (.03,) * 3, lambda u, v, q: np.sqrt(u * u + v * v + q * q) - .0165)
    x = np.arange(-l / 2 + .01, l / 2 - .01, .006); a = x * 17 + 1.45; stempel(g, lo, h, np.stack([x, .027 * np.cos(a), .027 * np.sin(a)], 1), [.0058] * len(x))
    for x0 in np.arange(-l / 2 + .10, l / 2 - .04, .19): a = x0 * 17 + 1.45; lokal(s, lo, h, (x0, .029 * math.cos(a), .029 * math.sin(a)), (.04,) * 3, ellip(.022, .0125, .0125))
    p, t = netz(np.minimum(np.minimum(f, g), s), lo, h, .3); pp = p.astype(np.float32); a = pp[:, 0] * 17 + 1.45; dg = np.hypot(pp[:, 1] - .027 * np.cos(a), pp[:, 2] - .027 * np.sin(a))
    ds = np.abs(((pp[:, 0] + l / 2 - .10 + .095) % .19) - .095); fb = misch(hexf("efd59a"), hexf("fff0c8"), farbrausch(p, 40)); fb = misch(fb, hexf("7fd0c0"), glatt(.0125, .008, dg)); fb = misch(fb, hexf("e58fb8"), (ds < .024) * glatt(.019, .013, dg)); objekt(name, p, t, fb)
aktin("aktin", 1.15); aktin("ansatz", .22)
# Endscheibe: verwobenes Netz statt glatter Platte
h = .0145; lo = (-.10, -.95, -.95); X, Y, Z = gitter(lo, (.10, .95, .95), h); rr = np.hypot(Y, Z)
sch = np.full(X.shape, 9., np.float32); m = 9.
for k in range(3):
    a = k * math.pi / 3; q = Y * math.cos(a) + Z * math.sin(a); l = -Y * math.sin(a) + Z * math.cos(a); d = ((q / .105 + .5) % 1 - .5) * .105; m = smin(m, np.hypot(d, X - .022 * np.sin(l * 30 + k * 2)) - .0175, .012)
f = np.maximum(m, rr - .86); f = smin(f, np.hypot(rr - .86, X) - .034, .015); p, t = netz(f, lo, h, .15)
objekt("scheibe", p, t, misch(hexf("8a6aa6"), hexf("cbb2dc"), farbrausch(p, 6)))
schreiben("sarkomer", backen(.12, einzeln=("myosin", "kopf", "aktin", "ansatz", "scheibe")))
