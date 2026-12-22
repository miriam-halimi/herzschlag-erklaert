"""Ebene Herz von innen: aufgeschnittenes Herz. Die Lage der Hohlräume (BAU) ist dieselbe wie in quelle/herz.html, dort hängen Klick, Klappen und Blut daran."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from werkzeug import *

def kap(ax, ay, bx, by, r):
    dx, dy = bx - ax, by - ay; l = dx * dx + dy * dy or 1
    def f(x, y): t = np.clip(((x - ax) * dx + (y - ay) * dy) / l, 0, 1); return np.hypot(x - ax - dx * t, y - ay - dy * t) - r
    return f
ell = lambda cx, cy, rx, ry: lambda x, y: (np.hypot((x - cx) / rx, (y - cy) / ry) - 1) * min(rx, ry)
MU, VO, BL, RO = hexf("c9594e"), hexf("c76a62"), hexf("6f7ccb"), hexf("dd7568")
# Form, Wandstärke, Teil (0 Vorhof, 1 Kammer, 2 Gefäß), Blut (1 blau, 2 rot, 0 nur Muskel), Farbe: Zeile für Zeile wie BAU in herz.html
BAU = [(ell(-.9, 1.15, .42, .38), .09, 0, 1, VO), (ell(.95, 1.2, .42, .36), .09, 0, 2, VO), (kap(-.62, .42, -.22, -.6, .24), .12, 1, 1, MU), (kap(.62, .42, .42, -.85, .30), .24, 1, 2, MU),
    (kap(-.82, .85, -.66, .5, .16), .09, 1, 1, MU), (kap(.75, .9, .62, .5, .16), .09, 1, 2, MU), (kap(-.45, .35, -.24, .95, .13), .08, 1, 1, MU), (kap(-.24, .95, -.3, 2.7, .14), .07, 2, 1, BL),
    (kap(.4, .4, .2, .95, .14), .08, 1, 2, MU), (kap(.2, .95, .3, 2.7, .14), .07, 2, 2, RO), (kap(-1, 2.7, -.9, 1.5, .13), .06, 2, 1, BL), (kap(-1.7, -.15, -1.15, .95, .11), .06, 2, 1, BL),
    (kap(2.1, 1.55, 1.25, 1.27, .10), .06, 2, 2, RO), (kap(2.1, .87, 1.3, 1.08, .09), .06, 2, 2, RO), (kap(-.15, .35, .38, -.85, .62), 0, 1, 0, MU), (kap(.5, .4, .42, -.85, .56), 0, 1, 0, MU), (ell(0, .9, .8, .42), 0, 0, 0, VO)]
V0 = .12                                                              # Höhe der Schnittfläche
def felder(x, y):
    B = np.full(x.shape, 9.); S = np.full(x.shape, 9.); blut = np.zeros(x.shape, int); teil = np.zeros(x.shape, int); ws = 0; fw = 0
    for d, t, te, bl, c in BAU:
        v = d(x, y); s = v - t
        if bl: w = v < B; B = np.where(w, v, B); blut = np.where(w, bl, blut)
        w = s < S; S = np.where(w, s, S); teil = np.where(w, te, teil)
        g = np.exp(-np.maximum(s, -.5) * 40); ws = ws + g; fw = fw + g[..., None] * c
    return B, S, blut, teil, fw / ws[..., None]
kl = kap(-.62, .42, -.22, -.6, .24), kap(.62, .42, .42, -.85, .30)
h = .0175; lo = (-1.6, -1.55, -.72); X, Y, Z = gitter(lo, (1.95, 2.15, .2), h)
B, S, _, teil, _ = felder(X[:, :, 0], Y[:, :, 0]); B, S = B[:, :, None], S[:, :, None]
tief = np.maximum(V0 - Z, 0)
aussen = S + .30 * (tief / .80) ** 2.2 + .012 * rausch(X, Y, Z, 3)
kam = np.maximum(np.exp(-np.maximum(kl[0](X, Y), 0) * 30), np.exp(-np.maximum(kl[1](X, Y), 0) * 30))
lauf = (X * .9 + Y * .35) * 17 + 2.2 * rausch(X, Y, Z, 2.2)              # Muskelbälkchen: Leisten längs der Kammer
balken = kam * (.020 * np.sin(lauf) + .012 * np.sin(lauf * 1.9 + Y * 9)) * glatt(.05, .18, tief)
hohl = B + .14 * (tief / .43) ** 2 + balken + .006 * rausch(X, Y, Z, 6)
f = np.maximum(smax(aussen, -hohl, .012), Z - V0 - .006 * rausch(X, Y, Z * 0, 9))
# Warzenmuskeln (Papillarmuskeln): Zapfen aus der Kammerwand, an ihren Spitzen enden die Sehnenfäden der Klappen
PAP = [((-.62, -.30, -.18), (-.60, .10, -.12)), ((-.20, -.62, -.2), (-.42, .04, -.14)), ((.82, -.52, -.18), (.76, -.02, -.12)), ((.30, -.80, -.2), (.42, -.08, -.14))]
for a, b in PAP:
    s = np.linspace(0, 1, 30)[:, None]; pk = np.array(a) * (1 - s) + np.array(b) * s; pf = np.full(f.shape, 9., np.float32); stempel(pf, lo, h, pk, .085 - .045 * s[:, 0]); f = smin(f, pf, .025)
f = np.maximum(f, np.maximum(np.maximum(Y - 2.05, X - 1.85), -1.5 - X))
p, t = netz(f, lo, h, .10)
B, S, blut, teil, fw = felder(p[:, 0], p[:, 1]); q = np.maximum(V0 - p[:, 2], 0)
innen = B + .14 * (q / .43) ** 2 < .035; schnitt = p[:, 2] > V0 - .022
fb = misch(np.zeros(3), np.ones(3), np.ones(len(p))) * fw * (.88 + .24 * farbrausch(p, 6))[:, None]
fett = glatt(-.045, -.012, S) * (teil < 2) * (p[:, 1] < 1.0)
fb = misch(fb, np.ones(3), 0 * S) * (1 - .85 * fett[:, None]) + .85 * fett[:, None] * hexf("eecb8a")
bod = np.where((blut == 1)[:, None], hexf("7d6fb4"), hexf("cf5a55")); bod2 = np.where((blut == 1)[:, None], hexf("4d4a92"), hexf("93262b"))
tt = glatt(.10, .45, q)[:, None]; fb = np.where((innen & ~schnitt)[:, None], bod * (1 - tt) + bod2 * tt, fb)
pd = np.min([naechste(p, np.linspace(a, b, 20)) for a, b in PAP], 0); fb = misch(fb, hexf("dd7c6c"), glatt(.095, .06, pd) * innen)
objekt("schnitt", p, t, fb)
schreiben("innen", backen(.45), {"pap": [list(b) for a, b in PAP]})
