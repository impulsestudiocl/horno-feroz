import { estadoLocal } from './datos.js';
import { $, quieto } from './util.js';
import { iniciaMesa } from './mesa.js';
import { iniciaCarta } from './carta.js';
import { iniciaLocal } from './local.js';
import { sonido } from './sonido.js';

iniciaMesa();
iniciaCarta();
iniciaLocal();

const est = $('#estado'),
  tic = () => {
    const e = estadoLocal();
    est.textContent = e.texto;
  };
tic();
setInterval(tic, 60000);

$('#sonido').addEventListener('click', e => {
  const b = e.currentTarget,
    si = sonido.alternar();
  b.setAttribute('aria-pressed', si);
  if (si && $('#mesa').dataset.fase === 'horno') sonido.horno(true);
  else if (si) sonido.golpe(180, 0.2);
});

/* el encabezado toma la tinta de la sección que tiene debajo */
const tope = $('.tope'),
  OSCURA = '#1E1A17';
let ped = false,
  antes = scrollY;
const tinta = () => {
  ped = false;
  const y = 40,
    dy = scrollY - antes;
  if (Math.abs(dy) > 6) {
    tope.classList.toggle('fuera', dy > 0 && scrollY > innerHeight * 0.5);
    antes = scrollY;
  }
  let c = '';
  for (const s of [$('#mesa'), $('#carta'), $('#horno'), $('#local'), $('.pie')]) {
    const r = s.getBoundingClientRect();
    if (r.top <= y && r.bottom > y) {
      c = s.id === 'local' ? OSCURA : s.id === 'carta' ? s.dataset.tinta || '' : '';
      break;
    }
  }
  tope.classList.toggle(
    'cocina',
    $('#mesa').dataset.fase !== 'cerrada' && $('#mesa').getBoundingClientRect().bottom > 90
  );
  tope.style.color = c;
  tope.classList.toggle('solido', c === OSCURA && $('#local').getBoundingClientRect().top < -20);
};
addEventListener(
  'scroll',
  () => {
    if (!ped) {
      ped = true;
      requestAnimationFrame(tinta);
    }
  },
  { passive: true }
);
tinta();
new MutationObserver(tinta).observe($('#mesa'), { attributes: true, attributeFilter: ['data-fase'] });

/* el video del horno se carga al acercarse y corre solo a la vista */
const v2 = $('#video2'),
  pon = () => {
    const v = innerWidth / innerHeight < 0.8 ? 'alta' : 'ancha';
    if (v2.dataset.v === v) return;
    v2.dataset.v = v;
    v2.poster = `video/horno-${v}.webp`;
    if (v2.src) v2.src = `video/horno-${v}.mp4`;
  };
new IntersectionObserver(
  ([e]) => {
    if (!e.isIntersecting) return v2.pause();
    pon();
    if (quieto.matches) return;
    if (!v2.src) v2.src = `video/horno-${v2.dataset.v}.mp4`;
    v2.play().catch(() => {});
  },
  { rootMargin: '60% 0px' }
).observe($('#horno'));
