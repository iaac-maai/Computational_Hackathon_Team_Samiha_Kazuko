/* Lux Map pitch engine (same idea as the Fitwell pitch, new theme).
   Content, notes, timing and background videos live in slides.json. Colours in styles/theme.css.
   - Every slide has a full-screen background video (cross-fades between slides).
   - Titles appear by themselves; items marked as steps appear one per click, then the next click changes slide.
   - A floating gallery of the festival videos drifts in depth; the camera flies forward on every slide. */
{
const $ = s => document.querySelector(s);
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const br = v => esc(v).replace(/\n/g, '<br>');
const V = name => `assets/video/${name}.mp4`, P = name => `assets/video/${name}.jpg`;
let a = 0, k = 0;                                   // auto-reveal and click-step counters per slide
const A = (cls = '') => `data-a="${a++}" class="${cls}"`;   // appears on arrival
const S = (cls = '') => `data-s="${k++}" class="${cls}"`;   // appears on click
const vid = (name, cls = '') => `<video class="${cls}" src="${V(name)}" poster="${P(name)}" muted loop playsinline autoplay preload="auto"></video>`;

const head = s => `
  ${s.eyebrow ? `<p ${A('eyebrow ' + (s.eyeColor || ''))}>${esc(s.eyebrow)}</p>` : ''}
  <h2 ${A()}>${br(s.title)}</h2>
  ${s.sub ? `<p ${A('sub')}>${br(s.sub)}</p>` : ''}`;

const layouts = {
  hero: s => `<div class="copy">
      ${s.eyebrow ? `<p ${A('eyebrow pink')}>${esc(s.eyebrow)}</p>` : ''}
      <h1 class="hook">${s.lines.map((l, i) => `<span ${A(i ? 'glowtext' : '')}>${esc(l)}</span>`).join('')}</h1>
      <p ${A('tag')}>${esc(s.tagline)}</p>
      <p ${A('names')}>${esc(s.names)}</p></div>`,

  statement: s => `<div class="copy">
      ${s.eyebrow ? `<p ${A('eyebrow ' + (s.eyeColor || ''))}>${esc(s.eyebrow)}</p>` : ''}
      <h1 ${A('statement')}>${br(s.title)}</h1>
      ${(s.points || []).map(p => `<p ${S('point')}><b style="color:${p.color || 'var(--cyan)'}">${esc(p.k)}</b> ${esc(p.text)}</p>`).join('')}
      ${s.sub ? `<p ${S('sub big')}>${br(s.sub)}</p>` : ''}</div>`,

  tiles: s => `<div>${head(s)}</div>
    <div class="tiles">${s.tiles.map(t => `<figure ${S('tile grow')}>${vid(t.video)}<figcaption><b>${esc(t.place)}</b><span>${esc(t.fest)}</span></figcaption></figure>`).join('')}</div>`,

  rows: s => `<div class="col narrow">${head(s)}
    <div class="rows">${s.rows.map(r => `<div ${S('frow from-left')}><span><b>${esc(r.place)}</b> · ${esc(r.fest)}</span><em>${esc(r.when)}</em></div>`).join('')}</div></div>`,

  cards: s => `<div>${head(s)}</div>
    <div class="cards n${s.cards.length}">${s.cards.map(c => `<div ${S('card grow')} style="--c:${c.color || 'var(--cyan)'}">
      ${c.big ? `<b class="bignum">${esc(c.big)}</b>` : `<i class="dot"></i>`}<h3>${esc(c.title)}</h3><p>${esc(c.text)}</p></div>`).join('')}</div>
    ${s.formula ? `<div ${S('formula')}><b>${esc(s.formula)}</b><span>${esc(s.formulaNote)}</span></div>` : ''}`,

  chart: s => {
    // x: 18:00 → 07:00 (13 h), y: 0 → 14 lux
    const X = h => 110 + ((h - 18 + 24) % 24) * (1440 / 13), Y = l => 520 - l * 34;
    const grid = [0, 2, 5, 10].map(l => `<line x1="110" x2="1550" y1="${Y(l)}" y2="${Y(l)}" class="grid"/><text x="96" y="${Y(l) + 8}" class="ax" text-anchor="end">${l} lux</text>`).join('');
    const ticks = [18, 20, 22, 0, 3, 7].map(h => `<text x="${X(h)}" y="566" class="ax" text-anchor="middle">${String(h).padStart(2, '0')}:00</text>`).join('');
    const lim = `M${X(18)} ${Y(10)} H${X(23)} V${Y(2)} H${X(7)}`;
    return `<div>${head(s)}</div>
    <div class="chartbox" ${A('grow')}>
    <svg viewBox="0 0 1600 590" role="img" aria-label="Comfortable light on a window through the night: 10 lux until 23:00, then 2 lux until 07:00. A projection at 11 lux until 01:00 is over the limit.">
      <defs><linearGradient id="okg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3DDC84" stop-opacity=".35"/><stop offset="1" stop-color="#3DDC84" stop-opacity=".04"/></linearGradient></defs>
      <rect x="${X(23)}" y="40" width="${X(7) - X(23)}" height="480" class="night"/>
      ${grid}${ticks}
      <path d="${lim} V${Y(0)} H${X(18)} Z" fill="url(#okg)"/>
      <path d="${lim}" class="limit draw"/>
      <line x1="${X(23)}" x2="${X(23)}" y1="40" y2="520" class="curfew"/>
      <text x="${X(23) + 16}" y="70" class="lab cy">23:00 curfew · lights down</text>
      <text x="${X(18) + 30}" y="${Y(10) + 44}" class="lab ok">Comfortable: under 10 lux</text>
      <text x="${X(3)}" y="${Y(2) - 18}" class="lab ok">Sleep: under 2 lux</text>
      <g ${S('proj')}>
        <path d="M${X(23)} ${Y(11)} H${X(1)} V${Y(2)} H${X(23)} Z" class="over"/>
        <path d="M${X(18)} ${Y(11)} H${X(1)}" class="projline"/>
        <circle cx="${X(1)}" cy="${Y(11)}" r="11" class="projdot"/>
        <text x="${X(1) + 24}" y="${Y(11) + 8}" class="lab bad">A show at 11 lux until 01:00: over the limit, 5× after 23:00</text>
      </g>
    </svg></div>
    <p ${A('source')}>${esc(s.note)}</p>`;
  },

  steps: s => `<div class="col">${head(s)}
      <div class="steps">${s.steps.map(t => `<div ${S('step from-left')}><b style="color:${t.color}">${esc(t.n)}</b><div><h3>${esc(t.title)}</h3><p>${esc(t.text)}</p></div></div>`).join('')}</div></div>
    <figure ${A('media grow glow')}>${vid(s.video)}</figure>`,

  flow: s => `<div>${head(s)}</div>
    <div class="flowrow"><div class="wire"></div>${s.nodes.map(n => `<div ${S('node grow')} style="--c:${n.color}"><i></i><h3>${esc(n.title)}</h3><p>${esc(n.text)}</p></div>`).join('')}</div>
    ${s.foot ? `<p ${S('foot')}>${s.foot}</p>` : ''}`,

  shot: s => `<div class="col">${head(s)}
      <div class="stats">${(s.stats || []).map(t => `<div ${S('stat from-left')}><b style="color:${t.color}">${esc(t.v)}</b><span>${esc(t.l)}</span></div>`).join('')}
      ${(s.items || []).map(t => `<div ${S('ctl from-left')}><span class="chip" style="background:${t.color}">${esc(t.k)}</span><span>${esc(t.text)}</span></div>`).join('')}</div>
      ${s.note ? `<p ${S('source')}>${esc(s.note)}</p>` : ''}</div>
    <figure ${A('frame grow ' + (s.paper ? 'paper' : ''))}>${s.video ? vid(s.video) : `<img src="${esc(s.image)}" alt="${esc(s.alt)}">`}</figure>`,

  windows: s => {
    const B = [[0, 12, [1.5, 5.5, 9.5]], [13, 8, [1.5, 5.5]], [22, 10, [2, 6.5]]], F = [3.5, 6.7, 9.9, 13.1], sc = 30, H = 560;
    const lux = (x, z) => 7.69 * Math.pow(100 / ((x - 13) ** 2 + (z + 0.9 - 9) ** 2 + 100), 1.6);
    const col = (e, l) => e < 0.7 * l ? 'var(--ok)' : e < l ? 'var(--warn)' : 'var(--bad)';
    let rects = '';
    B.forEach(([x0, w, xs]) => F.forEach(z => xs.forEach(xr => {
      const x = x0 + xr, e = lux(x, z);
      rects += `<rect class="win" x="${(x * sc - 18).toFixed(0)}" y="${(H - (z + 1.8) * sc).toFixed(0)}" width="36" height="54" rx="4" data-ev="${col(e, 10)}" data-ni="${col(e, 2)}"/>`;
    })));
    const blds = B.map(([x0, w]) => `<rect x="${x0 * sc}" y="${H - 18 * sc}" width="${w * sc}" height="${18 * sc}" class="bld"/>`).join('');
    return `<div>${head(s)}</div>
    <div class="winrow">
      <div ${A('grow winbox')}><svg viewBox="-10 0 980 ${H + 6}" role="img" aria-label="Elevation of the 3 neighbour buildings with 28 windows">${blds}${rects}<rect x="-10" y="${H}" width="980" height="6" class="ground"/></svg></div>
      <div class="col">
        <div class="legend" ${A()}><span><i style="background:var(--ok)"></i>Green · under 70% of the limit</span><span><i style="background:var(--warn)"></i>Yellow · close to the limit</span><span><i style="background:var(--bad)"></i>Red · over the limit</span></div>
        ${s.facts.map(f => `<div ${S('fact from-left')} data-paint="${f.paint}"><h3 style="color:${f.color}">${esc(f.title)}</h3><p>${esc(f.text)}</p></div>`).join('')}
      </div></div>`;
  },

  live: s => `<div>${head(s)}</div>
    <div class="livegrid">
      <figure ${S('clip grow')}>${vid('our_original')}<figcaption><b>1</b> Us, in front of the camera</figcaption></figure>
      <figure ${S('clip grow glow')}>${vid('our_led')}<figcaption><b>2</b> The same moment on the LED wall</figcaption></figure>
      <figure ${S('clip wide grow')}>${vid('our_laptop')}<figcaption><b>3</b> Our laptop: tracking → LED show → Rhino</figcaption></figure>
      <div class="col">
        ${s.bullets.map(b => `<p ${A('point small from-left')}><b>${esc(b.k)}</b> ${esc(b.text)}</p>`).join('')}
      </div>
    </div>`,

  close: s => `<div class="copy center">
      <h1 ${A('hook')}>${esc(s.title)}</h1>
      <p ${A('tag')}>${esc(s.line)}</p>
      <p ${A('link')}><a href="${esc(s.link)}" target="_blank" rel="noopener">${esc(s.link.replace('https://', ''))}</a></p>
      <p ${A('names')}>${esc(s.names)}</p></div>`
};

let deck, cfg, slides = [], cur = -1, timers = [], t0 = Date.now(), bgFront = 0;

function render() {
  $('#stage').innerHTML = deck.slides.map((s, i) => {
    a = 0; k = 0;
    return `<section class="slide L-${s.layout} shade-${s.shade || 'left'}" data-i="${i}" aria-label="Slide ${i + 1}: ${esc((s.title || s.lines?.[0] || '').replace(/\n/g, ' '))}">${layouts[s.layout](s)}</section>`;
  }).join('');
  slides = [...document.querySelectorAll('.slide')];
}

// ---------- background video (cross-fade between two layers) ----------
function background(s) {
  const layers = document.querySelectorAll('#bg .layer');
  $('#bg').className = s.bg ? 'shade-' + (s.shade || 'left') : 'none';
  $('#space').classList.toggle('show', !s.bg || !!s.gallery);
  if (!s.bg) { layers.forEach(v => v.classList.remove('show')); return; }
  const front = layers[bgFront];
  if (front.dataset.name === s.bg && front.classList.contains('show')) return;
  bgFront = 1 - bgFront;
  const v = layers[bgFront], old = layers[1 - bgFront];
  if (v.dataset.name !== s.bg) { v.dataset.name = s.bg; v.poster = P(s.bg); v.src = V(s.bg); }
  v.currentTime = 0; v.play().catch(() => {});
  v.classList.add('show'); old.classList.remove('show');
  setTimeout(() => { if (!old.classList.contains('show')) old.pause(); }, cfg.transitionMs + 200);
}

// ---------- floating gallery in depth ----------
function buildSpace() {
  const names = cfg.gallery; let seed = 11; const rnd = () => (seed = (seed * 9301 + 49297) % 233280) / 233280;
  const count = cfg.galleryCards, depth = cfg.cameraStep * (deck.slides.length + 2);
  $('#world').innerHTML = Array.from({ length: count }, (_, i) => {
    const side = i % 2 ? 1 : -1, n = names[i % names.length];
    const x = side * (16 + rnd() * 38), y = -32 + rnd() * 60, z = -(i / count) * depth - 200, w = 15 + rnd() * 13;
    const media = i % 5 === 0 ? `<video src="${V(n)}" poster="${P(n)}" muted loop playsinline autoplay preload="none"></video>` : '';
    return `<div class="card3d" style="--x:${x.toFixed(1)}vw;--y:${y.toFixed(1)}vh;--z:${z.toFixed(0)}px;--w:${w.toFixed(1)}vw;background-image:url('${P(n)}')">${media}</div>`;
  }).join('');
  document.querySelectorAll('.card3d').forEach(c => c.dataset.z = parseFloat(c.style.getPropertyValue('--z')));
  $('#stars').innerHTML = Array.from({ length: 90 }, () =>
    `<i style="left:${(rnd() * 100).toFixed(1)}%;top:${(rnd() * 100).toFixed(1)}%;animation-delay:-${(rnd() * 6).toFixed(1)}s;animation-duration:${(2.5 + rnd() * 4).toFixed(1)}s;--h:${[330, 190, 45, 280][Math.floor(rnd() * 4)]}"></i>`).join('');
}
function camera(i) {
  const z = i * cfg.cameraStep, x = Math.sin(i * 1.3) * cfg.cameraSway;
  $('#world').style.transform = `translate3d(${(-x).toFixed(1)}vw,0,${z}px)`;
  document.querySelectorAll('.card3d').forEach(c => {
    const d = Math.abs(+c.dataset.z + z + 350), near = +c.dataset.z + z;
    c.style.filter = `blur(${Math.min(8, d / 160).toFixed(1)}px) brightness(${Math.max(.45, 1 - d / 3500).toFixed(2)})`;
    c.style.opacity = near > 300 ? 0 : 1;
    const v = c.querySelector('video');
    if (v) { if (d < 900 && near < 300) v.play().catch(() => {}); else v.pause(); }
  });
}

// ---------- reveals ----------
function arrive(el) {
  timers.forEach(clearTimeout); timers = [];
  [...el.querySelectorAll('[data-a]')].sort((p, q) => p.dataset.a - q.dataset.a)
    .forEach((it, n) => timers.push(setTimeout(() => it.classList.add('in'), cfg.revealDelayMs + n * cfg.revealStaggerMs)));
  el.pending = [...el.querySelectorAll('[data-s]')].sort((p, q) => p.dataset.s - q.dataset.s);
  el.querySelectorAll('video').forEach(v => { if (!v.closest('.card3d')) { v.currentTime = 0; v.play().catch(() => {}); } });
  el.querySelectorAll('.win').forEach(w => w.style.fill = '');
  el.querySelectorAll('.draw').forEach(p => { p.classList.remove('go'); void p.getBoundingClientRect(); setTimeout(() => p.classList.add('go'), 400); });
}
function step(it) {
  it.classList.add('in');
  if (it.dataset.paint) it.closest('.slide').querySelectorAll('.win').forEach((w, n) =>
    setTimeout(() => w.style.fill = w.dataset[it.dataset.paint], n * 35));
}

function go(i, back = false) {
  i = Math.max(0, Math.min(slides.length - 1, i));
  if (i === cur) return;
  const prev = slides[cur];
  if (prev) {
    prev.classList.remove('on'); prev.classList.add('off'); prev.classList.toggle('back', back);
    setTimeout(() => { if (!prev.classList.contains('on')) { prev.classList.remove('off', 'back'); prev.querySelectorAll('.in').forEach(e => e.classList.remove('in')); prev.querySelectorAll('video').forEach(v => v.pause()); } }, cfg.transitionMs + 60);
  }
  cur = i;
  const el = slides[i], s = deck.slides[i];
  el.classList.remove('off', 'back'); void el.offsetWidth; el.classList.add('on');
  background(s); camera(i); arrive(el);
  if (back) el.pending.splice(0).forEach(step);          // going back shows the slide complete
  $('#progress i').style.width = ((i + 1) / slides.length * 100) + '%';
  $('#count').textContent = `${i + 1} / ${slides.length}`;
  $('#notesTitle').textContent = `${i + 1}. ${(s.title || s.lines.join(' ')).replace(/\n/g, ' ')}`;
  $('#notesTime').textContent = `${s.time} · about ${s.seconds}s`;
  $('#notesText').textContent = s.notes;
  if (location.hash !== '#' + (i + 1)) history.replaceState(null, '', '#' + (i + 1));
}
function next() {
  const el = slides[cur];
  if (el?.pending?.length) { step(el.pending.shift()); return; }
  go(cur + 1);
}
const prev = () => go(cur - 1, true);

// ---------- your own video on the live slide ----------
function ownVideo() {
  const box = $('#livebox'), v = $('#ownvid');
  if (!box) return;
  const s = deck.slides.find(x => x.layout === 'live');
  const use = src => { v.src = src; v.play().catch(() => {}); box.classList.add('has'); };
  fetch(s.ownVideo, { method: 'HEAD' }).then(r => { if (r.ok) use(s.ownVideo); }).catch(() => {});
  box.addEventListener('dragover', e => { e.preventDefault(); box.classList.add('over'); });
  box.addEventListener('dragleave', () => box.classList.remove('over'));
  box.addEventListener('drop', e => { e.preventDefault(); box.classList.remove('over'); const f = e.dataTransfer.files[0]; if (f) use(URL.createObjectURL(f)); });
}

function syncPair() {
  const o = document.querySelector('video[src*="our_original"]'), d = document.querySelector('.livegrid video[src*="our_led"]');
  if (!o || !d) return;
  o.addEventListener('timeupdate', () => { if (Math.abs(d.currentTime - o.currentTime) > .2 && d.duration) d.currentTime = Math.min(o.currentTime, d.duration - .05); });
}

function bind() {
  $('#next').onclick = e => { e.stopPropagation(); next(); };
  $('#prev').onclick = e => { e.stopPropagation(); prev(); };
  $('#notesBtn').onclick = e => { e.stopPropagation(); $('#notes').hidden = !$('#notes').hidden; };
  $('#fsBtn').onclick = e => { e.stopPropagation(); document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.().catch(() => {}); };
  $('#timerReset').onclick = () => { t0 = Date.now(); };
  $('#notes').onclick = e => e.stopPropagation();
  $('#stage').onclick = e => { if (e.target.closest('a')) return; if (e.clientX < innerWidth * 0.15) prev(); else next(); };
  addEventListener('keydown', e => {
    if (['ArrowRight', 'PageDown', ' ', 'Enter'].includes(e.key)) { e.preventDefault(); next(); }
    else if (['ArrowLeft', 'PageUp', 'Backspace'].includes(e.key)) { e.preventDefault(); prev(); }
    else if (e.key === 'Home') go(0, true);
    else if (e.key === 'End') go(slides.length - 1);
    else if (e.key.toLowerCase() === 'n') $('#notesBtn').click();
    else if (e.key.toLowerCase() === 'f') $('#fsBtn').click();
    else if (e.key.toLowerCase() === 'r') document.body.classList.toggle('recording');
  });
  let sx = null;
  $('#stage').addEventListener('touchstart', e => { sx = e.touches[0].clientX; }, { passive: true });
  $('#stage').addEventListener('touchend', e => { const dx = e.changedTouches[0].clientX - sx; if (Math.abs(dx) > 50) { dx < 0 ? next() : prev(); e.preventDefault(); } });
  addEventListener('hashchange', () => { const h = parseInt(location.hash.slice(1)); if (h) go(h - 1, h - 1 < cur); });
  setInterval(() => { const s = Math.floor((Date.now() - t0) / 1000); $('#timer').textContent = `${String(s / 60 | 0).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`; }, 500);
}

fetch('slides.json', { cache: 'no-store' }).then(r => r.json()).then(d => {
  deck = d; cfg = d.settings;
  const st = document.documentElement.style;
  st.setProperty('--t-slide', cfg.transitionMs + 'ms');
  st.setProperty('--t-reveal', cfg.revealMs + 'ms');
  st.setProperty('--t-camera', cfg.cameraMs + 'ms');
  st.setProperty('--ease', cfg.ease);
  document.title = d.title;
  render(); buildSpace(); bind(); ownVideo(); syncPair();
  const h = parseInt(location.hash.slice(1));
  go(h ? h - 1 : 0);
}).catch(err => { console.error(err); $('#loadError').hidden = false; });
}
