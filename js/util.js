export const $ = (s, r = document) => r.querySelector(s);
export const $$ = (s, r = document) => [...r.querySelectorAll(s)];
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const ss = (a, b, x) => {
  const t = clamp((x - a) / (b - a));
  return t * t * (3 - 2 * t);
};
export const suave = t => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
export const salir = t => 1 - Math.pow(1 - t, 3);
export const espera = ms => new Promise(r => setTimeout(r, ms));
export const quieto = matchMedia('(prefers-reduced-motion: reduce)');

/* Anima de 0 a 1 y devuelve una promesa. */
export function anima(ms, fn, ease = suave) {
  return new Promise(fin => {
    if (quieto.matches) ms = Math.min(ms, 200);
    const t0 = performance.now();
    const paso = t => {
      const k = clamp((t - t0) / ms);
      fn(ease(k), k);
      k < 1 ? requestAnimationFrame(paso) : fin();
    };
    requestAnimationFrame(paso);
  });
}
const guardadas = new Map();
export function imagen(src) {
  if (!guardadas.has(src))
    guardadas.set(
      src,
      new Promise((ok, mal) => {
        const i = new Image();
        i.decoding = 'async';
        i.onload = () => (i.decode ? i.decode().catch(() => {}) : Promise.resolve()).then(() => ok(i));
        i.onerror = () => {
          guardadas.delete(src);
          mal(new Error('No cargó ' + src));
        };
        i.src = src;
      })
    );
  return guardadas.get(src);
}
