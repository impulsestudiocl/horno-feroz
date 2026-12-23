/* Sonido sintetizado: crepitar de leña y golpecitos. Apagado hasta que el visitante lo enciende. */
let ctx,
  maestro,
  fuego,
  activo = false,
  reloj;
const ruido = seg => {
  const b = ctx.createBuffer(1, ctx.sampleRate * seg, ctx.sampleRate),
    d = b.getChannelData(0);
  for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  return b;
};
function arma() {
  ctx = new (window.AudioContext || window.webkitAudioContext)();
  maestro = ctx.createGain();
  maestro.gain.value = 0.8;
  maestro.connect(ctx.destination);
  const s = ctx.createBufferSource();
  s.buffer = ruido(4);
  s.loop = true;
  const f = ctx.createBiquadFilter();
  f.type = 'lowpass';
  f.frequency.value = 260;
  fuego = ctx.createGain();
  fuego.gain.value = 0;
  s.connect(f).connect(fuego).connect(maestro);
  s.start();
}
function chispa(v) {
  const t = ctx.currentTime,
    s = ctx.createBufferSource(),
    f = ctx.createBiquadFilter(),
    g = ctx.createGain();
  s.buffer = ruido(0.05);
  f.type = 'bandpass';
  f.frequency.value = 900 + Math.random() * 3800;
  f.Q.value = 2.5;
  g.gain.setValueAtTime(v, t);
  g.gain.exponentialRampToValueAtTime(0.0008, t + 0.02 + Math.random() * 0.05);
  s.connect(f).connect(g).connect(maestro);
  s.start(t);
}
export const sonido = {
  alternar() {
    if (!ctx) arma();
    activo = !activo;
    activo ? ctx.resume() : ctx.suspend();
    return activo;
  },
  golpe(tono = 150, v = 0.22) {
    if (!activo) return;
    const t = ctx.currentTime,
      o = ctx.createOscillator(),
      g = ctx.createGain();
    o.frequency.setValueAtTime(tono, t);
    o.frequency.exponentialRampToValueAtTime(tono * 0.5, t + 0.09);
    g.gain.setValueAtTime(v, t);
    g.gain.exponentialRampToValueAtTime(0.001, t + 0.13);
    o.connect(g).connect(maestro);
    o.start(t);
    o.stop(t + 0.15);
  },
  horno(si) {
    if (!ctx) return;
    fuego.gain.linearRampToValueAtTime(si ? 0.55 : 0, ctx.currentTime + 1);
    clearInterval(reloj);
    if (si)
      reloj = setInterval(() => {
        if (activo && Math.random() < 0.5) chispa(0.05 + Math.random() * 0.3);
      }, 70);
  }
};
