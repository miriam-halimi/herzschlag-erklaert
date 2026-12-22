"""Ebene Herz von außen: Kammern mit Fett und Kranzgefäßen, Vorhöfe, große Gefäße mit Fenster. Aufruf siehe werkzeug.py."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from werkzeug import *

MUSK_A, MUSK_B, FETT, ART, VEN = hexf("a83a34"), hexf("d2675a"), hexf("efcd8c"), hexf("d8342e"), hexf("5560b4")
sm = glatt

# ---------- Kammern: dieselbe Grundform wie im ersten Entwurf (dort eine verzogene Kugel) ----------
def quer(y):
    yy = y / 1.3; Y = np.where(yy <= .55, yy, .55 + (yy - .55) * 1.35); t = np.clip((Y + 1) / 2, 0, 1)
    return Y, t, (.50 + .50 * sm(0, .66, t)) * (1 - .17 * sm(.35, .85, Y)), (1 - t) ** 2 * .42
def auf_haut(x, y, seite=1):                                         # z der Oberfläche an der Stelle (x, y)
    Y, t, w, ax = quer(np.asarray(y, float)); return seite * .9 * w * np.sqrt(np.clip(1 - Y ** 2 - ((x - ax) / (1.05 * w)) ** 2, 0.0, 1))
h = 0.022; lo = (-1.35, -1.5, -1.12); X, Y, Z = gitter(lo, (1.35, 1.2, 1.12), h)
YY, t, w, ax = quer(Y)
e = np.sqrt(((X - ax) / (1.05 * w)) ** 2 + (Z / (.9 * w)) ** 2 + YY ** 2) - 1
furche = np.exp(-((X - (-.22 + .62 * (1 - t))) / .10) ** 2) * sm(.03, .3, t)
wink = np.arctan2(Z, X - ax)
f = e * .58 * np.clip(w, .45, 1) + .055 * furche + .014 * rausch(X, Y, Z, 2.4) + .0045 * np.sin(wink * 26 + Y * 17 + 2 * rausch(X, Y, Z, 1.5))
def linie(xy, seite=1, hoch=0.0):
    p = kurve([(x, y, 0) for x, y in xy], 70); p[:, 0] += .018 * np.sin(np.arange(71) * .33 + xy[0][0] * 9) + .008 * np.sin(np.arange(71) * .9); p[:, 2] = auf_haut(p[:, 0], p[:, 1], seite) + seite * hoch * .6; return p
gf = lambda t: (-.22 + .62 * (1 - t), 1.3 * (2 * t - 1) if (2 * t - 1) <= .55 else 1.3 * (.55 + (2 * t - 1.55) * .74))
lad = [gf(t) for t in (.84, .7, .55, .4, .25, .12)]
art = [linie(lad)] + [linie(q) for q in ([gf(.72), (.18, .30), (.46, .02), (.66, -.32)], [gf(.52), (.22, -.12), (.42, -.45), (.52, -.78)],
    [(-.78, .60), (-.74, .25), (-.52, -.12), (-.30, -.42)], [(-.55, .62), (-.48, .3), (-.3, .05)], [gf(.62), (-.18, .02), (-.34, -.12)], [gf(.35), (.05, -.62), (-.05, -.72)], [(.46, .02), (.62, .02), (.76, -.10)], [(-.74, .25), (-.60, .08), (-.52, .0)])]
rueck = [linie([(.05, .62), (.12, .1), (.25, -.45), (.38, -.95)], -1), linie([(.6, .55), (.62, .1), (.55, -.5)], -1)]
eng = lambda Y: 1 - .17 * float(sm(.35, .85, Y))
ringp = lambda Yr, dz: np.array([1, 1, 1]) * np.array([(1.05 * eng(Yr) * math.sqrt(1 - Yr ** 2) * math.cos(a) * (1 + dz), 1.3 * (.55 + (Yr - .55) * .74) + .03 * math.sin(3 * a), .9 * eng(Yr) * math.sqrt(1 - Yr ** 2) * math.sin(a) * (1 + dz)) for a in np.linspace(0, 6.283, 150)])
ring = ringp(.64, .02); art.append(ring[[i for i in range(150) if not 45 < i < 62]])
ven = [linie([(x + .085, y) for x, y in lad]), linie([(.86, .5), (.84, .1), (.72, -.3)])] + [linie([(.13, .6), (.2, .1), (.33, -.45)], -1)]
fettp = np.concatenate([art[0], rueck[0], ringp(.60, .0), ringp(.70, -.02), linie([(x + .05, y) for x, y in lad])])
fd, _ = kette(f.shape, lo, h, fettp, .2)
f = smin(f, fd - .040 - .030 * rausch(X, Y, Z, 13), .035)
for p in art + rueck: stempel(f, lo, h, p + np.stack([0 * p[:, 0], 0 * p[:, 0], np.sign(p[:, 2]) * .045], 1), np.linspace(.031, .012, len(p)))
for p in ven: stempel(f, lo, h, p + np.stack([0 * p[:, 0], 0 * p[:, 0], np.sign(p[:, 2]) * .038], 1), np.linspace(.026, .012, len(p)))
p, tri = netz(f, lo, h, .03)
fb = misch(MUSK_A, MUSK_B, farbrausch(p, 3.5))
fb = misch(fb, misch(FETT, hexf("f8e2ae"), farbrausch(p, 9)), glatt(.10, .055, naechste(p, fettp) - .02 * rausch(p[:, 0], p[:, 1], p[:, 2], 11)))
heb = lambda q, k: q + np.stack([0 * q[:, 0], 0 * q[:, 0], np.sign(q[:, 2]) * k], 1)
fb = misch(fb, VEN, glatt(.036, .025, naechste(p, np.concatenate([heb(q, .05) for q in ven]))))
fb = misch(fb, ART, glatt(.042, .030, naechste(p, np.concatenate([heb(q, .055) for q in art + rueck]))))
objekt("kammern", p, tri, fb)

# ---------- Vorhöfe mit gelapptem Herzohr (Koordinaten relativ zu ihrer Mitte, sie ziehen sich um diese Mitte zusammen) ----------
def vorhof(name, mass, ohr):
    h = .024; lo = (-.95, -.85, -.9); X, Y, Z = gitter(lo, (.95, .85, .95), h); ohr = np.array(ohr) / np.linalg.norm(ohr)
    a, b, c = X / mass[0], Y / mass[1], Z / mass[2]; r = np.sqrt(a * a + b * b + c * c) + 1e-6
    n = np.exp(-((a / r - ohr[0]) ** 2 + (b / r - ohr[1]) ** 2 + (c / r - ohr[2]) ** 2) / .35)
    kamm = np.sin((X * ohr[2] - Z * ohr[0]) * 26 + 3 * rausch(X, Y, Z, 1.8))
    f = (r - 1 - .30 * n - .03 * rausch(X, Y, Z, 3) - .045 * n * kamm - .012 * kamm) * .5
    p, t = netz(f, lo, h, 0.0); objekt(name, p, t, misch(hexf("a4424a"), hexf("d57a70"), farbrausch(p, 4)))
vorhof("vorhofR", (.56, .5, .52), (.5, .2, .84)); vorhof("vorhofL", (.56, .48, .5), (.6, .1, .8))

# ---------- Große Gefäße: hohle Röhren mit offenen Enden, Aorta und Lungenschlagader mit Fenster nach vorn ----------
def gefaess(name, zuege, wand, farbe, innen, h=.021):
    """zuege = [(Punkte, Radius, Fenster von/bis oder None, vorn offen, hinten offen)]"""
    kk = [(kurve(q, 90), r, *rest) for q, r, *rest in zuege]; al = np.concatenate([k[0] for k in kk]); rm = max(k[1] for k in kk) + .1
    lo = al.min(0) - rm; hi = al.max(0) + rm; X, Y, Z = gitter(lo, hi, h); aus = np.full(X.shape, 9., np.float32); schnitt = np.full(X.shape, -9., np.float32)
    for k, r, fen, a, b in kk:
        d, nr = kette(X.shape, lo, h, k, r + .16); aus = smin(aus, d - r - .008 * rausch(X, Y, Z, 4), .03)
        for offen, i, j in ((a, 0, 1), (b, -1, -2)):
            if offen: tg = (k[i] - k[j]) / np.linalg.norm(k[i] - k[j]); e = (X - k[i][0]) * tg[0] + (Y - k[i][1]) * tg[1] + (Z - k[i][2]) * tg[2]; schnitt = np.where(d < r + .1, np.maximum(schnitt, np.where(nr == (0 if i == 0 else 90), e, -9)), schnitt)
        if fen: schnitt = np.where(d < r + .1, np.maximum(schnitt, np.minimum((Z - k[nr, 2]) - .38 * r - .02 * np.sin(nr * .5), (.5 * (fen[1] - fen[0]) - np.abs(nr / 90 - .5 * (fen[0] + fen[1]))) * 1.5)), schnitt)
    f = smax(np.maximum(aus, -(aus + wand)), schnitt, .010); p, t = netz(np.clip(f, -1, 1), lo, h, .12)
    dd = np.min([naechste(p, k[0]) - k[1] for k in kk], 0); objekt(name, p, t, misch(misch(farbe, farbe * .8 + .2, farbrausch(p, 5)), innen, glatt(-wand * .35, -wand * .8, dd)))
gefaess("aorta", [([[.05, .9, .12], [0, 1.75, .1], [.3, 2.3, -.05], [.8, 2.25, -.35], [1, 1.7, -.55], [1, 1, -.6]], .225, (.17, .60), 0, 1),
    ([[.22, 2.2, 0], [.2, 2.85, .02]], .085, None, 0, 1), ([[.48, 2.3, -.15], [.52, 2.9, -.15]], .08, None, 0, 1), ([[.72, 2.25, -.3], [.85, 2.8, -.32]], .085, None, 0, 1)], .042, hexf("dd7266"), hexf("f3bfa6"))
gefaess("lungenader", [([[-.2, .9, .42], [0, 1.45, .42], [.45, 1.8, .22], [1.05, 1.85, -.05]], .20, (.30, .86), 0, 1),
    ([[.32, 1.72, .28], [.0, 1.72, -.22], [-.75, 1.66, -.42]], .13, None, 0, 1)], .038, hexf("6d7bd0"), hexf("b9bfe8"))
gefaess("hohlvenen", [([[-.66, 2.75, .02], [-.64, 2, .04], [-.6, 1.35, .06]], .18, None, 1, 0), ([[-.6, 1.0, -.2], [-.72, .3, -.62], [-.74, -.35, -.78]], .17, None, 0, 1)], .034, hexf("5866ae"), hexf("8d97cf"))
gefaess("lungenvenen", [([[.7, 1.32, -.5], [1.1, 1.5, -.72], [1.5, 1.58, -.8]], .09, None, 0, 1), ([[.72, 1.1, -.52], [1.12, 1.05, -.76], [1.5, 1.0, -.84]], .09, None, 0, 1),
    ([[.2, 1.35, -.6], [-.4, 1.45, -.86], [-1.2, 1.5, -.9]], .085, None, 0, 1), ([[.2, 1.15, -.6], [-.4, 1.1, -.88], [-1.2, 1.05, -.92]], .085, None, 0, 1)], .028, hexf("cf6a62"), hexf("efb2a2"))
# für die Schattentiefe sitzen die Vorhöfe an ihrem Platz
for n, m in (("vorhofR", (-.58, 1.2, .08)), ("vorhofL", (.42, 1.22, -.32))):
    for q in OBJ:
        if q[0] == n: q[1].location = m
schreiben("herz", backen(.5))
