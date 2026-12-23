"""Mesa de tablones oscuros, vista desde arriba: anillos de crecimiento cortados en ángulo, poros, cantos gastados y harina."""
import sys, numpy as np, cv2
from PIL import Image
out = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 2400
R = np.random.default_rng(23); e = N / 2400
def ruido(w, h, fx, fy, r):  # ruido suave con fx, fy celdas por imagen
    g = r.normal(0, 1, (int(fy) + 4, int(fx) + 4)).astype(np.float32); m = cv2.resize(g, (int(w * (fx + 4) / fx) + 1, int(h * (fy + 4) / fy) + 1), interpolation=cv2.INTER_CUBIC); return m[:h, :w]
def fbm(w, h, fx, fy, r, oct=5, k=.5):
    s = np.zeros((h, w), np.float32); a = 1; t = 0
    for i in range(oct): s += a * ruido(w, h, min(fx * 2**i, w / 2), min(fy * 2**i, h / 2), r); t += a * a; a *= k
    return s / t**.5
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
hx = lambda c: (np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255) ** 2.2
A = np.zeros((N, N, 3), np.float32); Hh = np.zeros((N, N), np.float32); Rg = np.zeros((N, N), np.float32)
anchos = np.array([292, 338, 270, 356, 310, 284, 330, 300]) * e; anchos = (anchos / anchos.sum() * N).astype(int); anchos[-1] += N - anchos.sum(); y0 = 0
for k, h in enumerate(anchos):
    r = np.random.default_rng(100 + k * 7); w = N; x = np.arange(w, dtype=np.float32)[None] / N * 7.6; y = (np.arange(h, dtype=np.float32)[:, None] - h / 2) / N * 7.6
    # corte tangencial: el corazón del árbol pasa bajo la tabla, inclinado
    yc = r.uniform(-.35, .35) + .10 * ruido(w, h, 3, 1, r); prof = r.uniform(.10, .22) + (x - r.uniform(1, 6.6)) * r.uniform(.035, .085) * r.choice([-1, 1]); q = np.sqrt((y - yc) ** 2 * 1.0 + prof**2 * 1.6)
    for _ in range(r.integers(0, 3)):  # nudos: desvían la veta a su alrededor
        nx, ny, nr = r.uniform(.4, 7.2), r.uniform(-.28, .28), r.uniform(.035, .075); d = np.sqrt(((x - nx) * .62) ** 2 + (y - ny) ** 2); q = q + .16 * np.exp(-(d / nr / 2.1) ** 1.3) * np.sign(r.normal())
    q = q + .012 * fbm(w, h, 9, 5, r, 4) + .0035 * fbm(w, h, 30, 60, r, 3); fr = r.uniform(26, 36); f = (q * fr) % 1; anillo = ss(.35, .93, f) * (1 - ss(.94, 1.0, f)); var = ruido(1, h, 1, 14, r)[:, :1] if False else .5 + .25 * fbm(w, h, 2, 10, r, 3)
    fibra = fbm(w, h, 14, min(h / 2.2, 260), r, 3, .7); por = fbm(w, h, 70, min(h / 1.7, 300), r, 2, .8); por = ss(1.05, 2.0, por) * (.35 + .65 * (1 - anillo)); manch = fbm(w, h, 5, 2.4, r, 4)
    c0, c1, c2 = hx('#54443a'), hx('#211813'), hx('#8a705a'); t = np.clip(.42 + .52 * anillo * (.6 + .5 * var) + .16 * fibra + .13 * manch, 0, 1)[..., None]; C = c0 * (1 - t) + c1 * t; C = C * (1 - .62 * por[..., None]); C = C * (1 + .16 * np.clip(fibra, -1.5, 1.5)[..., None]) * r.uniform(.66, 1.22) * np.array([1, r.uniform(.96, 1.02), r.uniform(.92, 1.02)], np.float32)
    canto = np.minimum(np.arange(h), h - 1 - np.arange(h))[:, None] / e; canto = canto + .9 * ruido(w, h, 24, 1, r) + .5 * ruido(w, h, 160, 1, r); gasto = np.exp(-((canto - 7) / 5) ** 2) * ss(-.3, 1.2, ruido(w, h, 16, 1, r)); C = C * (1 - .30 * gasto[..., None]) + c2 * .30 * gasto[..., None]
    hh = .55 * anillo - 1.5 * por + .22 * fibra + .35 * manch - 9.0 * np.clip(1 - canto / 7, 0, 1) ** 1.8; gap = ss(2.6, .6, canto); C = C * (1 - .97 * gap[..., None])
    A[y0:y0 + h] = C; Hh[y0:y0 + h] = hh + r.uniform(-.6, .6); Rg[y0:y0 + h] = .40 + .16 * anillo - .10 * manch * .5 + .25 * por; y0 += h
# rayas de cuchillo
ray = np.zeros((N, N), np.float32)
for _ in range(70):
    x, y, a, l = R.uniform(0, N), R.uniform(0, N), R.normal(.5, .5), R.uniform(40, 330) * e; b = a + R.normal(0, .06); p = np.array([[x, y], [x + np.cos(a) * l * .5, y + np.sin(a) * l * .5], [x + np.cos(a) * l * .5 + np.cos(b) * l * .5, y + np.sin(a) * l * .5 + np.sin(b) * l * .5]]); cv2.polylines(ray, [(p * 16).astype(np.int32)], False, float(R.uniform(.25, 1)), 1, cv2.LINE_AA, 4)
Hh -= ray * 1.3; A *= (1 + .55 * ray[..., None])
# harina: poca, metida en la veta, lejos de donde van los textos
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32) / N; zona = lambda cx, cy, rx, ry, a: np.exp(-((((xx - cx) * np.cos(a) + (yy - cy) * np.sin(a)) / rx) ** 2 + ((-(xx - cx) * np.sin(a) + (yy - cy) * np.cos(a)) / ry) ** 2))
Z = zona(.37, .77, .17, .060, -.12) + zona(.62, .225, .14, .045, .10) * .8 + zona(.70, .74, .10, .05, .3) * .5; nb = fbm(N, N, 7, 11, R, 7, .72); gr = R.normal(0, 1, (N, N)).astype(np.float32); gr = cv2.GaussianBlur(gr, (0, 0), .7 * e) * 1.8
barr = fbm(N, N, 5, 40, R, 5, .6)  # barridas con la mano, a lo largo de la veta
hondo = np.clip(-(Hh - cv2.GaussianBlur(Hh, (0, 0), 7 * e)), 0, 2); fl = np.clip(Z, 0, 1) ** .8 * ss(-.9, 1.9, nb + .7 * barr) * np.clip(.55 + .45 * gr, 0, 1.2) * (.30 + .42 * hondo); fl = np.clip(fl, 0, .62)
mot = np.zeros((N, N), np.float32); P = Z / Z.sum(); idx = R.choice(N * N, 1100, p=cv2.GaussianBlur(P, (0, 0), 60 * e).ravel() / cv2.GaussianBlur(P, (0, 0), 60 * e).sum())
for i in idx: cv2.circle(mot, (int(i % N * 16 + R.integers(16)), int(i // N * 16)), int((.35 + 1.5 * R.power(.35)) * 16 * e), float(R.uniform(.35, .95)), -1, cv2.LINE_AA, 4)
mot = cv2.GaussianBlur(mot, (0, 0), .75 * e) * 1.25; fl = np.maximum(fl, np.clip(mot, 0, 1) * .72); A = A * (1 - fl[..., None]) + hx('#efe4d0') * .80 * fl[..., None]; Hh += 1.4 * fl; Rg = Rg * (1 - fl) + .95 * fl
# luz rasante de la ventana, arriba a la izquierda (la misma dirección que las sombras de los renders)
hs = cv2.GaussianBlur(Hh, (0, 0), .7 * e); gx = cv2.Sobel(hs, cv2.CV_32F, 1, 0, ksize=3) / 8 / e; gy = cv2.Sobel(hs, cv2.CV_32F, 0, 1, ksize=3) / 8 / e; k = .42; nz = 1 / np.sqrt(1 + (k * gx) ** 2 + (k * gy) ** 2); nx, ny = -k * gx * nz, -k * gy * nz
L = np.array([-.52, -.60, .61]); dif = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, None) / L[2]; hv = L + np.array([0, 0, 1]); hv /= np.linalg.norm(hv); nh = np.clip(nx * hv[0] + ny * hv[1] + nz * hv[2], 0, 1); br = 8 + 60 * np.clip(1 - Rg, 0, 1) ** 2; spec = nh**br * np.clip(1.05 - Rg, 0, 1) ** 2
caida = np.exp(-(((xx - .26) / .74) ** 2 + ((yy - .16) / .78) ** 2) * .85); luz = .26 + 1.26 * caida; brillo = np.exp(-(((xx - .20) / .50) ** 2 + ((yy - .08) / .34) ** 2))
I = A * dif[..., None] * luz[..., None] * np.array([1.05, .99, .92]) + (spec * (.030 + .15 * brillo))[..., None] * np.array([1, .95, .88]); v = 1 - .42 * ss(.36, .80, np.hypot(xx - .5, yy - .5)); I *= v[..., None] * .92
I = I / (1 + .25 * I); I = np.clip(I, 0, 1) ** (1 / 2.2); I += R.normal(0, .005, (N, N))[..., None]; Image.fromarray((np.clip(I, 0, 1) * 255 + .5).astype(np.uint8)).save(out)
