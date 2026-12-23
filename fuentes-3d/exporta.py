"""Convierte los renders (PNG/NPZ) en los archivos que usa la web.
Uso: python fuentes-3d/exporta.py CARPETA_RENDERS CARPETA_WEB [seccion...]
Secciones: capas caja mesa carta logo llama. Se salta lo que todavía no está renderizado."""
import sys, os, json, glob
import numpy as np, cv2
from PIL import Image
from scipy import ndimage as nd
F, W = sys.argv[1], sys.argv[2]; SEC = sys.argv[3:] or ['capas', 'caja', 'mesa', 'carta', 'logo', 'llama']
IDS = 'mozzarella pepperoni albahaca aji cebolla oregano gorgonzola cabra parmesano miel'.split(); ALTO = .30
os.makedirs(f'{W}/img/capas', exist_ok=True)
def lee(p): return np.asarray(Image.open(p).convert('RGBA')).copy()
def guarda(a, p, q=86, **k):
    im = Image.fromarray(a) if isinstance(a, np.ndarray) else a; im.save(p, 'WEBP', quality=q, method=6, alpha_quality=k.pop('aq', 90), **k); print(os.path.relpath(p, W), im.size, os.path.getsize(p) // 1024, 'KB')
def listo(dst, *src):  # el archivo web ya está al día con sus renders
    return os.path.exists(dst) and all(os.path.getmtime(dst) >= os.path.getmtime(x) for x in src)
def limpia(a, umbral=3):
    a[a[..., 3] <= umbral] = 0; return a
def sombra(a, ids, u=16):  # quita el velo casi invisible que el recolector de sombras deja lejos de cada pieza
    al = a[..., 3].astype(np.float32); m = ids == 0; al[m] = np.clip((al[m] - u) * 255 / (255 - u), 0, 255); a[..., 3] = (al + .5).astype(np.uint8); return limpia(a, 1)
def orilla(a, px):  # la sombra se desvanece antes de llegar al borde de la imagen
    h, w = a.shape[:2]; y, x = np.mgrid[0:h, 0:w]; d = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)) / px; d = np.clip(d, 0, 1); a[..., 3] = (a[..., 3] * (d * d * (3 - 2 * d)) + .5).astype(np.uint8); return limpia(a, 1)
def escala(a, w, h):  # con alfa premultiplicado para no ensuciar bordes
    f = a.astype(np.float32); f[..., :3] *= f[..., 3:] / 255; r = cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA if w < a.shape[1] else cv2.INTER_LANCZOS4); al = np.clip(r[..., 3:], 0, 255); r[..., :3] = np.where(al > .5, r[..., :3] / np.maximum(al, .5) * 255, 0); r[..., 3:] = al; return np.clip(r + .5, 0, 255).astype(np.uint8)
def alisa(h, k=.9):  # el volcado de vértices deja huecos de un píxel: se cierran y se suaviza
    c = nd.grey_closing(h, 3); return np.where(c > 0, np.maximum(nd.gaussian_filter(c, k), 0), 0)
def ladera(h, k):  # limita la pendiente: sin esto los bordes caen como pared y no como masa redondeada
    h = h.copy(); d = k * 2.3 / h.shape[0]; dg = d * 2**.5
    for _ in range(int(h.max() / d) + 2):
        p = np.pad(h, 1, mode='edge'); n = np.minimum.reduce([p[:-2, 1:-1] + d, p[2:, 1:-1] + d, p[1:-1, :-2] + d, p[1:-1, 2:] + d, p[:-2, :-2] + dg, p[2:, 2:] + dg, p[:-2, 2:] + dg, p[2:, :-2] + dg, h])
        if np.abs(n - h).max() < 1e-5: break
        h = n
    return h
def caja_de(m, mar=2):
    y, x = np.where(m); return max(0, x.min() - mar), max(0, y.min() - mar), min(m.shape[1], x.max() + 1 + mar), min(m.shape[0], y.max() + 1 + mar)

if 'capas' in SEC:
    # fuera del contorno el relieve sigue a la altura del borde (la transparencia lo recorta); el costado lo dibuja aparte pizza3d.js con js/borde.js
    ALFA = [np.asarray(Image.open(f'{F}/base_{b}.png').convert('RGBA'))[..., 3] for b in (0, 1)]
    def base_h(b):
        h = alisa(np.load(f'{F}/h_base_{b}.npz')['h'], .9); m = cv2.resize(ALFA[b], (512, 512), interpolation=cv2.INTER_AREA) > 250; m = nd.binary_erosion(m, iterations=1); ix = nd.distance_transform_edt(~m, return_distances=False, return_indices=True); h = h[ix[0], ix[1]]
        return np.where(m, nd.gaussian_filter(ladera(h, 2.0), 1.0), nd.gaussian_filter(h, 2.0))
    BASE_H = [base_h(b) for b in (0, 1)]
    A = 256; rr = np.linspace(1.14, .6, 1200); B = {}
    for b in (0, 1):
        r = []
        for k in range(A):
            t = k / A * 2 * np.pi; al = ALFA[b][((.5 - rr * np.sin(t) / 2.3) * 1280).astype(int).clip(0, 1279), ((.5 + rr * np.cos(t) / 2.3) * 1280).astype(int).clip(0, 1279)]; r.append(rr[np.argmax(al > 128)])
        r = nd.gaussian_filter1d(np.array(r), .6, mode='wrap'); q = r - .012; t = np.arange(A) / A * 2 * np.pi; z = nd.map_coordinates(BASE_H[b], [(.5 - q * np.sin(t) / 2.3) * 512, (.5 + q * np.cos(t) / 2.3) * 512], order=1); B[f'r{b}'] = r; B[f'z{b}'] = nd.gaussian_filter1d(z, .8, mode='wrap')
    open(f'{W}/js/borde.js', 'w').write('/* Generado por fuentes-3d/exporta.py: contorno de la masa cruda (0) y horneada (1), radio y altura cada 360/256 grados. */\nexport const BORDE = {\n' + ',\n'.join(f'  {k}: [' + ','.join(f'{x:.3f}'.replace('0.', '.', 1) if x < 1 else f'{x:.3f}' for x in v) + ']' for k, v in B.items()) + '\n};\n'); print('borde', {k: (round(float(v.min()), 3), round(float(v.max()), 3)) for k, v in B.items()})
    sobre = lambda h, b: np.where(alisa(h) > 0, nd.gaussian_filter(ladera(np.maximum(alisa(h), BASE_H[b]), 2.2), .7), 0)
    for s, d in [('base', 'base'), ('baseblanca', 'blanca')]:
        for b, n in [(0, 'cruda'), (1, 'horneada')]:
            if not listo(f'{W}/img/capas/{d}-{n}.webp', f'{F}/{s}_{b}.png'): guarda(limpia(lee(f'{F}/{s}_{b}.png')), f'{W}/img/capas/{d}-{n}.webp', 88)
    h = BASE_H; z = np.zeros_like(h[0]); guarda((np.clip(np.stack([h[0], h[1], z], -1) / ALTO, 0, 1) * 255 + .5).astype(np.uint8), f'{W}/img/capas/base-altura.webp', 100, lossless=True)
    C = {}
    for t in IDS:
        fs = [f'{F}/{t}_{b}.png' for b in (0, 1)] + [f'{F}/i_{t}_{b}.npz' for b in (0, 1)]
        if not all(map(os.path.exists, fs)): print('falta', t); continue
        J = f'{F}/i_{t}.json'
        if listo(J, *fs) and os.path.exists(f'{W}/img/capas/{t}-altura.webp'): C[t] = json.load(open(J)); continue
        z0, z1 = np.load(fs[2]), np.load(fs[3]); ids = z0['id']; a, b = sombra(lee(fs[0]), ids), sombra(lee(fs[1]), z1['id']); n = int(ids.max())
        # cada píxel (sombra incluida) pertenece a la pieza más cercana
        ix = nd.distance_transform_edt(ids == 0, return_distances=False, return_indices=True); due = ids[ix[0], ix[1]]
        P = []
        for i in range(1, n + 1):
            m = (due == i) & (a[..., 3] > 0)
            if m.sum() < 30: continue
            x0, y0, x1, y1 = caja_de(m, 1); r = a[y0:y1, x0:x1].copy(); r[~m[y0:y1, x0:x1]] = 0; P.append((r, x0, y0))
        an = max(900, max(p[0].shape[1] for p in P) + 4); ord_ = sorted(range(len(P)), key=lambda i: -P[i][0].shape[0]); x = y = 2; fila = 0; pos = {}
        for i in ord_:
            hh, ww = P[i][0].shape[:2]
            if x + ww + 2 > an: x = 2; y += fila + 3; fila = 0
            pos[i] = (x, y); x += ww + 3; fila = max(fila, hh)
        at = np.zeros((y + fila + 2, an, 4), np.uint8)
        for i, (r, dx, dy) in enumerate(P): px, py = pos[i]; at[py:py + r.shape[0], px:px + r.shape[1]] = r
        guarda(at, f'{W}/img/capas/{t}-cruda.webp', 88)
        x0, y0, x1, y1 = caja_de(b[..., 3] > 0); guarda(b[y0:y1, x0:x1], f'{W}/img/capas/{t}-horneada.webp', 88)
        H = np.stack([sobre(z0['h'], 0), sobre(z1['h'], 1), np.zeros_like(z0['h'])], -1); guarda((np.clip(H / ALTO, 0, 1) * 255 + .5).astype(np.uint8), f'{W}/img/capas/{t}-altura.webp', 100, lossless=True)
        C[t] = dict(res=1280, p=[[*map(int, pos[i]), int(P[i][0].shape[1]), int(P[i][0].shape[0]), int(P[i][1]), int(P[i][2])] for i in range(len(P))], h=[int(x0), int(y0), int(x1 - x0), int(y1 - y0)]); json.dump(C[t], open(J, 'w'))
    open(f'{W}/js/capas.js', 'w').write('/* Generado por fuentes-3d/exporta.py: dónde está cada pieza en su hoja y dónde cae en la pizza. */\nexport const CAPAS = {\n' + ',\n'.join(f'  {k}: ' + json.dumps(v, separators=(',', ':')).replace('"', '') for k, v in C.items()) + '\n};\n')

if 'caja' in SEC:
    os.makedirs(f'{W}/img/caja', exist_ok=True); K = f'{F}/caja'
    if os.path.exists(f'{K}/box_tray.png') and not listo(f'{W}/img/caja/bandeja.webp', f'{K}/box_tray.png'): guarda(orilla(lee(f'{K}/box_tray.png'), 148), f'{W}/img/caja/bandeja.webp', 84)
    if os.path.exists(f'{K}/box_closed.png') and not listo(f'{W}/img/caja/cerrada.webp', f'{K}/box_closed.png'): guarda(orilla(lee(f'{K}/box_closed.png'), 150), f'{W}/img/caja/cerrada.webp', 86)
    # la tapa en movimiento se renderizó con más luz: los primeros cuadros parten igualados a la caja cerrada
    g0 = np.ones(3)
    if os.path.exists(f'{K}/lidc_00.png'):
        a, b = lee(f'{K}/box_closed.png').astype(np.float32), lee(f'{K}/lidc_00.png').astype(np.float32); u = a.shape[0] / 2.9; v = b.shape[1] / 3.7; ca = a[int(u * .35):int(u * 2.55), int(u * .35):int(u * 2.55), :3]; yc = b.shape[0] / 2 + .57 * v; cb = b[int(yc - 1.1 * v):int(yc + 1.1 * v), int(b.shape[1] / 2 - 1.1 * v):int(b.shape[1] / 2 + 1.1 * v), :3]; g0 = (ca.mean((0, 1)) / cb.mean((0, 1))); print('igualar', g0.round(3))
    for i in range(26):
        c, s = f'{K}/lidc_{i:02d}.png', f'{K}/lids_{i:02d}.png'
        if not (os.path.exists(c) and os.path.exists(s)) or listo(f'{W}/img/caja/tapa-{i:02d}-m.webp', c, s): continue
        a = lee(c).astype(np.float32) / 255; h, w = a.shape[:2]; m_ = min(1, i / 11); a[..., :3] *= g0 * (1 - m_) + m_; so = cv2.resize(np.asarray(Image.open(s).convert('RGBA')).astype(np.float32)[..., 3] / 255, (w, h), interpolation=cv2.INTER_CUBIC); so = np.clip(cv2.GaussianBlur(so, (0, 0), w / 370), 0, 1)
        k = 1 if i <= 6 else 1 - .72 * ((i - 6) / 19) ** .8; so = so * k; al = a[..., 3]; o = al + so * (1 - al); rgb = np.where(o[..., None] > .002, a[..., :3] * al[..., None] / np.maximum(o[..., None], .002), 0); im = (np.dstack([rgb, o]) * 255 + .5).clip(0, 255).astype(np.uint8); m = orilla(im.copy(), w * .09); im[al < .5] = m[al < .5]
        guarda(im, f'{W}/img/caja/tapa-{i:02d}.webp', 82, aq=80); guarda(escala(im, 740, 860), f'{W}/img/caja/tapa-{i:02d}-m.webp', 80, aq=78)

if 'mesa' in SEC:
    os.makedirs(f'{W}/img/mesa', exist_ok=True); M = f'{F}/mesa'
    for t in IDS + ['tomates', 'ajies', 'ramita', 'pano']:
        if os.path.exists(f'{M}/{t}.png') and not listo(f'{W}/img/mesa/{t}.webp', f'{M}/{t}.png'):
            a = lee(f'{M}/{t}.png'); m = orilla(a.copy(), a.shape[0] * .10); k = a[..., 3] < 225; a[k] = m[k]; guarda(a, f'{W}/img/mesa/{t}.webp', 86)
    if os.path.exists(f'{M}/mesa.png') and not listo(f'{W}/img/mesa/piedra.webp', f'{M}/mesa.png'): guarda(Image.open(f'{M}/mesa.png').convert('RGB'), f'{W}/img/mesa/piedra.webp', 74)

def borra_hilos(a):  # dos hilos de miel quedaron punteados en el render de la pepperoni: se borran con relleno local
    M = np.zeros(a.shape[:2], np.uint8)
    for L, g in ([[(868, 321), (912, 318), (960, 333), (1000, 350), (1056, 364), (1100, 390), (1124, 414), (1160, 440), (1180, 480), (1196, 552), (1200, 580)], 13], [[(1024, 480), (1044, 516), (1060, 548), (1067, 584), (1066, 640)], 14], [[(1044, 516), (1072, 544), (1088, 584), (1091, 608)], 13]):
        cv2.polylines(M, [np.array(L, np.int32)], False, 255, g, cv2.LINE_AA)
    b = cv2.inpaint(a[..., :3].copy(), (M > 40).astype(np.uint8), 7, cv2.INPAINT_TELEA); a = a.copy(); a[..., :3] = b; return a
if 'carta' in SEC:
    os.makedirs(f'{W}/img/carta', exist_ok=True)
    for t in ['margarita', 'pepperoni', 'quesos', 'fugazzeta']:
        if os.path.exists(f'{F}/carta/{t}.png') and not listo(f'{W}/img/carta/{t}.webp', f'{F}/carta/{t}.png'): guarda(limpia((borra_hilos if t == 'pepperoni' else lambda x: x)(lee(f'{F}/carta/{t}.png'))), f'{W}/img/carta/{t}.webp', 88)

if 'logo' in SEC:
    a = lee(f'{F}/../logo.webp'); guarda(a, f'{W}/img/emblema.webp', 90)
    for n in (240, 96): guarda(escala(a, n, n), f'{W}/img/emblema-{n}.webp', 90)

if 'llama' in SEC:  # brillo del fuego cuadro a cuadro, para que la pizza titile igual que el video
    f = sorted(glob.glob(f'{F}/../cache/fl/*.npy')); K = 20; M = len(f) - K; e = np.array([np.load(p).mean() for p in f]); e /= e.mean(); e = nd.gaussian_filter1d(e, 1.1); t = (np.arange(K) + .5) / K; t = t * t * (3 - 2 * t); v = e[:M].copy(); v[:K] = e[:K] * t + e[M:] * (1 - t); v = 1 + (v - 1) * 1.15
    open(f'{W}/js/llama.js', 'w').write('/* Generado: intensidad de la llama en cada cuadro del video del horno. */\nexport const LLAMA = [' + ','.join(f'{x:.2f}' for x in v) + '];\n'); print('llama', M, v.min(), v.max())
