"""Ebene Mensch: Skelett mit Fenster über dem Herzen, Lunge, gläserne Haut. Koordinaten wie die Gruppe "figur" in quelle/herz.html."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from werkzeug import *

HERZ = (.115, -.35)                                                     # Mitte des Herzens in diesen Koordinaten
h = .0135; lo = (-1.02, -4.22, -.42); X, Y, Z = gitter(lo, (1.02, 1.18, .42), h); f = np.full(X.shape, 9., np.float32)
sag("Gitter", X.shape)
def st(pkt, r, n=60, feld=None):                                        # Schlauch entlang einer Kurve, r = Zahl oder Verlauf
    k = kurve(pkt, n); r = np.interp(np.linspace(0, 1, n + 1), np.linspace(0, 1, len(r)), r) if hasattr(r, "__len__") else [r] * (n + 1); stempel(f if feld is None else feld, lo, h, k, r)
def lk(m, reich, fn, k=.012): lokal(f, lo, h, m, (reich,) * 3 if not hasattr(reich, "__len__") else reich, fn, k)
wz = lambda y: -.17 + .05 * math.sin((.5 - y) / 2.1 * math.pi * 2)
# Wirbelsäule
for i in range(25):
    y = .5 - i * .084; g = .78 + .5 * i / 24; z = wz(y)
    lk((0, y, z), (.09, .06, .09), lambda a, b, c, g=g: smax(np.sqrt(a * a + (c * 1.15) ** 2) - .046 * g * (1 + .10 * (b / .03) ** 2), np.abs(b) - .029, .008), 0)
    st([[0, y, z - .03], [0, y - .02, z - .085], [0, y - .045, z - .115]], [.016, .012, .015], 10)
    for s in (-1, 1): st([[s * .02, y, z - .04], [s * .07 * g, y + .008, z - .06]], [.013, .014], 8)
# Rippen: vom Wirbel nach außen, abwärts und nach vorn
BR = [.22, .32, .385, .43, .455, .47, .475, .465, .44, .41, .36, .29]; knorpel = []
for i in range(12):
    y0 = .12 - i * .086; ende = 84 if i < 7 else (62 if i < 10 else 8)
    for s in (-1, 1):
        ph = np.radians(np.linspace(-80, ende, 60)); B = BR[i]; u = (np.degrees(ph) + 90) / 180
        x = s * B * np.cos(ph) ** .85; z = .03 + np.where(ph < 0, .235, .26 if i < 7 else .23) * np.sin(ph) * (.75 if i == 0 else 1); y = y0 - (.11 + .02 * min(i, 6)) * np.sin(u * math.pi * .62) - (.05 * u if i < 7 else .03 * u)
        pk = np.stack([x, y, z], 1)
        if 7 <= i < 10: pk = np.concatenate([pk, kurve([pk[-1], [s * (.17 - .01 * (i - 7)), y[-1] + .05, .27], [s * .07, -.60, .285]], 20)[1:]]); 
        knorpel.append(pk[52:] if i < 10 else pk[59:])
        r = np.full(len(pk), .0185); stempel(f, lo, h, pk, r); stempel(f, lo, h, pk + [0, .011, 0], r * .85)
# Brustbein
lk((0, -.02, .285), (.13, .12, .06), ellip(.095, .075, .024)); lk((0, -.27, .30), (.10, .26, .06), ellip(.05, .235, .02)); lk((0, -.53, .292), (.06, .09, .05), ellip(.024, .07, .014))
# Fenster im Brustkorb: gibt den Blick auf das Herz frei
f = smax(f, -(np.sqrt(((X - HERZ[0]) / .30) ** 2 + ((Y - HERZ[1]) / .355) ** 2 + ((Z - .30) / .26) ** 2) - 1) * .27, .008)
# Schädel
SCH = lambda a, b, c: smin(ellip(.198, .215, .235)(a, b - .10, c + .035), ellip(.135, .165, .125)(a, b + .09, c - .095), .07)
lk((0, .82, 0), (.30, .42, .32), SCH, 0)
def weg(m, r, fn, k=.012):
    global f
    g = np.full(f.shape, 9., np.float32); lokal(g, lo, h, m, (r,) * 3, fn); f = smax(f, -g, k)
for s in (-1, 1):
    weg((s * .070, .795, .235), .11, ellip(.049, .042, .10)); weg((s * .195, .74, .07), .09, ellip(.045, .055, .07)); weg((s * .115, .63, .20), .08, ellip(.045, .04, .055))
    st([[s * .115, .735, .195], [s * .160, .735, .13], [s * .168, .755, .02]], [.021, .014, .014], 14)
    st([[s * .025, .845, .222], [s * .075, .858, .212], [s * .125, .835, .165]], [.013, .015, .014], 14)
weg((0, .705, .235), .08, lambda a, b, c: np.sqrt((a / (1 - b * 9).clip(.35, 1.5)) ** 2 + (b * .62) ** 2 + (c * .35) ** 2) - .021)
st([[0, .81, .222], [0, .765, .242]], [.013, .010], 8)
lk((0, .640, .165), (.12, .07, .10), ellip(.068, .040, .062), .02)                                                   # Oberkiefer
st([[-.150, .705, .02], [-.142, .585, .05], [-.085, .520, .165], [0, .505, .212], [.085, .520, .165], [.142, .585, .05], [.150, .705, .02]], [.016, .024, .028, .032, .028, .024, .016], 80)
for k in range(9):
    for yy in (.603, .566): x = (k - 4) * .0205; lk((x, yy, .222 - 4.2 * x * x), .03, ellip(.0098, .0185, .011), 0)
for s in (-1, 1):
    # Schultergürtel
    st([[s * .05, .055, .275], [s * .2, .10, .27], [s * .36, .15, .14], [s * .52, .15, .04]], [.028, .019, .02, .025], 40)
    lk((s * .34, -.14, -.23), (.24, .28, .10), lambda a, b, c, s=s: np.maximum(np.abs(c - .25 * (a * s) ** 2 - .12 * a * s) - .011, np.maximum(np.maximum((s * a - .30 * b) * .95 - .115, -(s * a) * .94 - .30 * b * -.1 - .10), np.maximum(b - .16, -b * .55 - s * a * -.8 - .15))), .01)
    st([[s * .24, .0, -.24], [s * .40, .08, -.22], [s * .52, .14, -.06]], [.014, .016, .026], 24)
    # Arm
    lk((s * .555, .06, -.01), .09, ellip(.058, .058, .055)); st([[s * .565, .05, 0], [s * .60, -.08, 0], [s * .66, -.45, 0], [s * .72, -.82, 0]], [.05, .031, .027, .034], 50)
    lk((s * .705, -.86, 0), .08, ellip(.040, .032, .034)); lk((s * .755, -.86, 0), .07, ellip(.030, .030, .030))
    st([[s * .705, -.86, -.035], [s * .715, -.98, -.02], [s * .745, -1.4, -.02], [s * .78, -1.77, -.02]], [.034, .024, .017, .018], 50)
    st([[s * .76, -.91, .015], [s * .775, -1.0, .02], [s * .81, -1.4, .025], [s * .825, -1.77, .015]], [.027, .018, .018, .028], 50)
    for a in range(3): lk((s * (.785 + .022 * a), -1.825 - .008 * (a % 2), 0), .04, ellip(.018, .022, .018), .004)
    for a in range(5):                                                  # Finger: Glieder mit verdickten Gelenken
        q = np.array([s * (.775 + .021 * a), -1.85, .005]); w = (a - 2) * .10 - (.35 if a == 0 else 0); teile = [.13, .068, .045, .032] if a else [.07, .05, .035]
        L = [1, 1.03, 1.05, 1.0, .88][4 - a] if a else 1
        for ln in teile:
            e = q + np.array([s * math.sin(w), -math.cos(w), .06]) * ln * L; st([q, (q + e) / 2, e], [.0145, .0105, .0135], 8); q = e
    # Becken
    lk((s * .20, -1.50, -.05), (.23, .24, .20), lambda a, b, c, s=s: np.maximum(np.abs(c - .9 * (a * s) ** 2 + .45 * a * s + .25 * b) - .017, (np.sqrt((a / .175) ** 2 + (b / .195) ** 2) - 1) * .17), .02)
    st([[s * .09, -1.42, -.16], [s * .20, -1.315, -.08], [s * .335, -1.40, .03], [s * .345, -1.53, .06]], [.024, .023, .023, .024], 40)
    st([[s * .30, -1.62, .02], [s * .17, -1.70, .10], [s * .03, -1.76, .12]], [.032, .022, .026], 24); st([[s * .25, -1.70, -.02], [s * .17, -1.90, -.02], [s * .10, -1.88, .06], [s * .04, -1.79, .115]], [.036, .034, .022, .022], 30)
    lk((s * .255, -1.66, .01), .09, ellip(.062, .066, .058), .02)
    # Bein
    lk((s * .275, -1.67, .01), .08, ellip(.052, .052, .052), 0); st([[s * .28, -1.67, .01], [s * .345, -1.72, .0], [s * .37, -1.76, -.01]], [.034, .034, .042], 16)
    st([[s * .36, -1.76, 0], [s * .325, -2.15, .035], [s * .285, -2.55, .03], [s * .262, -2.86, 0]], [.042, .032, .033, .046], 70)
    for a in (-1, 1): lk((s * .262 + a * .034, -2.90, -.012), .08, ellip(.042, .044, .052), .01)
    lk((s * .262, -2.875, .068), .06, ellip(.037, .042, .020), 0)
    lk((s * .262, -2.985, 0), (.12, .07, .09), ellip(.076, .040, .052), .01); st([[s * .262, -3.0, .01], [s * .262, -3.12, .02], [s * .258, -3.5, .01], [s * .252, -3.92, 0]], [.05, .034, .026, .034], 60)
    st([[s * .335, -3.03, -.03], [s * .335, -3.4, -.03], [s * .305, -3.95, -.015]], [.022, .013, .02], 50)
    lk((s * .27, -3.985, .0), .07, ellip(.045, .038, .05), .01); lk((s * .27, -4.06, -.06), .08, ellip(.036, .045, .062), .01)
    for a in range(5):
        x = s * (.235 + .026 * a); st([[s * .27, -4.03, .06], [x, -4.075, .16], [x + s * .008 * a, -4.115, .28 - .012 * a], [x + s * .01 * a, -4.125, .37 - .024 * a]], [.024, .016, .018, .013 if a else .019], 22)
# Kreuzbein
lk((0, -1.60, -.17), (.16, .22, .10), lambda a, b, c: np.maximum(np.sqrt((c - .35 * b * b * 4 + .02) ** 2) - .032, np.abs(a) - .10 - .42 * b), .015)
p, t = netz(f, lo, h, .25)
fb = misch(hexf("e6d3b3"), hexf("fbf1dc"), farbrausch(p, 6)); kp = np.concatenate(knorpel); w = (p[:, 1] < .2) & (p[:, 1] > -1.1) & (p[:, 2] > .05); kd = np.full(len(p), 9.); kd[w] = naechste(p[w], kp)
objekt("knochen", p, t, misch(fb, hexf("b9d3d6"), glatt(.045, .025, kd)))

# Lunge: zwei Flügel mit Lappenfurchen, Platz fürs Herz ausgespart, dazu Luftröhre und Bronchien
h2 = .0145; lo2 = (-.52, -.98, -.30); X, Y, Z = gitter(lo2, (.52, .52, .34), h2); alle = np.full(X.shape, 9., np.float32)
for s in (-1, 1):
    b = Y + .36; br = .185 * np.clip(1 - np.maximum(b, 0) / .62, .02, 1) ** .55
    g = (np.sqrt(((X - s * (.225 - .10 * np.clip(b / .5, 0, 1) ** 2)) / br) ** 2 + ((Z - .03) / (br * 1.18)) ** 2 + (np.minimum(b, 0) / .40) ** 2) - 1) * .15
    g = smax(g, (b * -1 - .40 + .9 * (X * s - .22) ** 2 * -3), .03); sp = np.abs(Y + .42 - .55 * Z - .1 * s) - .006; g = smax(g, -sp, .012)
    if s < 0: g = smax(g, -(np.abs(Y + .28 + .15 * X) - .005 + 9 * (Z < 0)), .012)
    g = smax(g, Y - .115, .05)
    alle = np.minimum(alle, g + .006 * rausch(X, Y, Z, 26) + .008 * rausch(X, Y, Z, 6))
alle = smax(alle, -(np.sqrt(((X - .10) / .255) ** 2 + ((Y - HERZ[1]) / .36) ** 2 + ((Z - .08) / .30) ** 2) - 1) * .25, .03)
p, t = netz(alle, lo2, h2, .06); objekt("lunge", p, t, misch(hexf("cf7f8c"), hexf("f3b9b6"), farbrausch(p, 13)))
g = np.full(X.shape, 9., np.float32)
for q, r in (([[0, .50, .03], [0, .2, -.02], [0, .02, -.05]], .036), ([[0, .02, -.05], [-.09, -.08, -.06], [-.19, -.16, -.04]], .026), ([[0, .02, -.05], [.10, -.07, -.07], [.20, -.14, -.05]], .024)):
    k = kurve(q, 90); L = np.linalg.norm(k[-1] - k[0]); stempel(g, lo2, h2, k, r * (1 + .10 * np.sin(np.linspace(0, L / .034 * 6.28, 91))))
p, t = netz(g, lo2, h2, .05); objekt("luftroehre", p, t, hexf("cfe0dc"))

# Haut als geschlossene Körperform
h3 = .034; lo3 = (-1.15, -4.3, -.5); X, Y, Z = gitter(lo3, (1.15, 1.3, .6), h3); g = np.full(X.shape, 9., np.float32)
def ei(m, r, k=.09):
    global g
    g = smin(g, (np.sqrt(((X - m[0]) / r[0]) ** 2 + ((Y - m[1]) / r[1]) ** 2 + ((Z - m[2]) / r[2]) ** 2) - 1) * min(r), k)
def gl(pkt, r, k=.05):
    global g
    q = kurve(pkt, 90); d = np.full(X.shape, 9., np.float32); stempel(d, lo3, h3, q, np.interp(np.linspace(0, 1, 91), np.linspace(0, 1, len(r)), r)); g = smin(g, d, k)
ei((0, .89, -.01), (.245, .285, .285)); ei((0, .66, .07), (.165, .20, .18), .06); gl([[0, .60, -.03], [0, .4, -.05], [0, .22, -.05]], [.115, .112, .15], .05)
ei((0, -.18, 0), (.53, .50, .32), .12); ei((0, -.75, 0), (.42, .55, .28), .12); ei((0, -1.45, -.01), (.44, .40, .30), .12)
for s in (-1, 1):
    gl([[s * .30, .10, -.02], [s * .57, .03, -.01], [s * .66, -.35, 0], [s * .73, -.86, 0], [s * .785, -1.3, 0], [s * .81, -1.78, 0]], [.15, .14, .115, .085, .088, .055], .07)
    ei((s * .82, -1.95, .02), (.068, .15, .045), .04)
    for a in range(5): gl([[s * (.785 + .021 * a), -1.98, .01], [s * (.79 + .03 * (a - 1) + (0 if a else -.05)), -2.16 if a else -2.06, .03]], [.03, .024], .02)
    gl([[s * .23, -1.65, 0], [s * .29, -2.0, .02], [s * .27, -2.88, .01], [s * .27, -3.25, -.03], [s * .265, -3.9, 0]], [.20, .19, .115, .125, .066], .07); ei((s * .28, -4.1, .13), (.092, .075, .25), .05)
p, t = netz(g, lo3, h3, .02); objekt("haut", p, t, hexf("9fe6f2"))
for q in OBJ:
    if q[0] == "haut": q[1].hide_render = False
o = [q for q in OBJ if q[0] == "haut"][0][1]
schreiben("mensch", backen(.22, einzeln=("haut",)))
