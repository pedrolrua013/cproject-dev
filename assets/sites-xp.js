/* CProject Lab · Sites e landing pages: experiência imersiva (só nesta página). */
(() => {
  const body = document.body;
  if (!body.classList.contains('pg-sites')) return;
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const reduz = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const fino = matchMedia('(hover: hover) and (pointer: fine)').matches;
  const largo = () => innerWidth >= 900 && innerHeight > 620;
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const ease = t => 1 - Math.pow(1 - t, 3);

  /* ---------- fundo vivo ---------- */
  const amb = document.createElement('div'); amb.className = 'sx-amb'; amb.setAttribute('aria-hidden', 'true');
  amb.innerHTML = '<span class="o o1"></span><span class="o o2"></span><div class="grid"></div><span class="grain"></span>';
  body.prepend(amb);
  const grid = $('.grid', amb), o1 = $('.o1', amb), o2 = $('.o2', amb);

  /* ---------- topo: página se montando ---------- */
  const ph = $('.ph');
  if (ph) {
    const B = [ // x, y, w, h (%), atraso, profundidade, tipo
      [6, 16, 18, 4, 0, 20, 't'], [62, 15, 9, 3, 60, 15, ''], [74, 15, 9, 3, 90, 15, ''], [86, 13, 9, 6, 120, 40, 'cta'],
      [6, 30, 48, 7, 220, 50, 't'], [6, 41, 38, 7, 300, 50, 't'], [6, 55, 40, 3, 380, 25, ''], [6, 61, 32, 3, 420, 25, ''],
      [6, 71, 20, 8, 520, 70, 'cta'], [58, 28, 36, 50, 260, 60, 'img'],
      [6, 86, 27, 10, 680, 30, ''], [37, 86, 27, 10, 740, 30, ''], [68, 86, 26, 10, 800, 30, '']
    ];
    const w = document.createElement('div'); w.className = 'sx-wire'; w.setAttribute('aria-hidden', 'true');
    w.innerHTML = '<div class="w"><div class="bar"><i></i><i></i><i></i><u></u></div>' +
      B.map(([x, y, ww, h, d, z, t]) => `<span class="b ${t}" style="left:${x}%;top:${y}%;width:${ww}%;height:${h}%;--d:${d};--z:${z}"></span>`).join('') +
      '<span class="scan"></span></div>' +
      '<span class="tag" style="left:-8%;top:24%;--d:900">Copy sob medida</span><span class="tag" style="right:-6%;top:58%;--d:1050">Design próprio</span><span class="tag" style="left:8%;bottom:-5%;--d:1200">99 no PageSpeed</span>';
    ph.appendChild(w);
  }

  /* ---------- títulos por palavra ---------- */
  if (!reduz) {
    const splitIO = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('sx-on'); splitIO.unobserve(e.target) } }), { rootMargin: '0px 0px -12% 0px' });
    $$('main h2').forEach(h => {
      let i = 0;
      const anda = n => { [...n.childNodes].forEach(c => {
        if (c.nodeType === 3) {
          const f = document.createDocumentFragment();
          c.textContent.split(/(\s+)/).forEach(p => { if (!p) return; if (/^\s+$/.test(p)) { f.appendChild(document.createTextNode(p)); return }
            const o = document.createElement('span'); o.className = 'sx-w'; const s = document.createElement('span'); s.style.setProperty('--i', i++); s.textContent = p; o.appendChild(s); f.appendChild(o) });
          c.replaceWith(f);
        } else if (c.nodeType === 1 && (c.tagName === 'EM' || c.classList.contains('g'))) {
          const o = document.createElement('span'); o.className = 'sx-w'; const s = document.createElement('span'); s.style.setProperty('--i', i++);
          c.replaceWith(o); s.appendChild(c); o.appendChild(s);
        } else if (c.nodeType === 1 && !c.classList.contains('sx-w') && c.tagName !== 'BR') anda(c);
      }) };
      anda(h); h.classList.add('sx-split'); splitIO.observe(h);
    });
  }

  /* ---------- showreel ---------- */
  const reel = $('[data-sx-reel]');
  let rv = null;
  if (reel) {
    const v = $('video', reel), scr = $('.sx-screen', reel), frame = $('.sx-frame', reel);
    const btPlay = $('[data-sx-pp]', reel), btSnd = $('[data-sx-snd]', reel), btFs = $('[data-sx-fs]', reel);
    const tr = $('.sx-tr', reel), tm = $('.sx-tm', reel), urlEl = $('[data-sx-url]', reel);
    const caps = $$('.sx-caps button', reel).map(b => ({ b, t: +b.dataset.t, url: b.dataset.url }));
    const DUR = +reel.dataset.dur || 37;
    tr.innerHTML = caps.map((c, i) => { const fim = i < caps.length - 1 ? caps[i + 1].t : DUR; return `<span style="flex:${fim - c.t}"><i></i></span>` }).join('');
    const segs = $$('span', tr);
    const ICO = { play: '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M8 5.5v13a1 1 0 0 0 1.5.86l11-6.5a1 1 0 0 0 0-1.72l-11-6.5A1 1 0 0 0 8 5.5z"/></svg>', pause: '<svg viewBox="0 0 24 24" fill="currentColor"><rect x="6" y="5" width="4" height="14" rx="1.2"/><rect x="14" y="5" width="4" height="14" rx="1.2"/></svg>' };
    let carregado = false, querTocar = false, usuarioPausou = false;
    const carregar = () => { if (carregado) return; carregado = true; v.src = innerWidth < 900 ? v.dataset.sxM : v.dataset.sxD; v.load() };
    const fmt = s => { s = Math.max(0, Math.floor(s || 0)); return `0:${String(s).padStart(2, '0')}` };
    const tocar = () => { carregar(); const p = v.play(); if (p) p.catch(() => {}) };
    const ui = () => {
      const on = !v.paused; scr.classList.toggle('on', on || v.currentTime > .1);
      btPlay.innerHTML = on ? ICO.pause : ICO.play; btPlay.setAttribute('aria-label', on ? 'Pausar vídeo' : 'Reproduzir vídeo');
    };
    v.addEventListener('play', ui); v.addEventListener('pause', ui);
    let capAtual = -1;
    v.addEventListener('timeupdate', () => {
      const t = v.currentTime; tm.textContent = `${fmt(t)} / ${fmt(DUR)}`;
      let k = 0; caps.forEach((c, i) => { if (t >= c.t) k = i });
      segs.forEach((s, i) => { const a = caps[i].t, b = i < caps.length - 1 ? caps[i + 1].t : DUR; s.firstChild.style.setProperty('--f', clamp((t - a) / (b - a), 0, 1)) });
      if (k !== capAtual) { capAtual = k; caps.forEach((c, i) => c.b.setAttribute('aria-current', i === k ? 'true' : 'false'));
        if (urlEl) { const u = caps[k].url || 'seusite.com.br'; urlEl.innerHTML = u.replace(/^([^/]+)/, '<b>$1</b>') } }
    });
    const ir = t => { carregar(); const go = () => { v.currentTime = t; usuarioPausou = false; tocar() }; v.readyState >= 1 ? go() : v.addEventListener('loadedmetadata', go, { once: true }) };
    caps.forEach(c => c.b.addEventListener('click', () => ir(c.t)));
    tr.addEventListener('click', e => { const r = tr.getBoundingClientRect(); ir(clamp((e.clientX - r.left) / r.width, 0, 1) * DUR) });
    tr.setAttribute('role', 'slider'); tr.setAttribute('tabindex', '0'); tr.setAttribute('aria-label', 'Posição do vídeo'); tr.setAttribute('aria-valuemin', '0'); tr.setAttribute('aria-valuemax', String(DUR));
    v.addEventListener('timeupdate', () => tr.setAttribute('aria-valuenow', String(Math.floor(v.currentTime))));
    tr.addEventListener('keydown', e => { if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') { e.preventDefault(); ir(clamp(v.currentTime + (e.key === 'ArrowRight' ? 5 : -5), 0, DUR - .2)) } });
    const alterna = () => { if (v.paused) { usuarioPausou = false; tocar() } else { usuarioPausou = true; v.pause() } };
    btPlay.addEventListener('click', alterna);
    scr.addEventListener('click', alterna);
    btSnd.addEventListener('click', () => { v.muted = !v.muted; btSnd.setAttribute('aria-pressed', String(!v.muted)); btSnd.querySelector('span').textContent = v.muted ? 'Ativar som' : 'Som ligado'; if (!v.muted && v.paused) { usuarioPausou = false; tocar() } });
    btFs.addEventListener('click', () => { const el = v; (el.requestFullscreen || el.webkitRequestFullscreen || el.webkitEnterFullscreen || (() => {})).call(el) });
    ui();
    /* toca sozinho (sem som) quando aparece; pausa fora da tela */
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(es => es.forEach(e => {
        if (e.isIntersecting) { carregar(); if (!reduz && !usuarioPausou) tocar() } else if (!v.paused) v.pause();
      }), { threshold: .35 }).observe(scr);
      new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) carregar() }), { rootMargin: '600px' }).observe(reel);
    }
    /* brilho da moldura segue o cursor */
    frame.addEventListener('pointermove', e => { const r = frame.getBoundingClientRect(); frame.style.setProperty('--gx', ((e.clientX - r.left) / r.width * 100) + '%'); frame.style.setProperty('--gy2', ((e.clientY - r.top) / r.height * 100) + '%') });
    rv = { reel, frame };
  }

  /* ---------- HUD de construção ---------- */
  const secs = $$('main > section').map(s => { const h = $('h1, h2', s); return { s, n: s.dataset.hud || (s.querySelector('.eb') && s.querySelector('.eb').textContent.trim()) || (h && h.textContent.trim()) || '' } });
  const hud = document.createElement('div'); hud.className = 'sx-hud'; hud.setAttribute('aria-hidden', 'true');
  hud.innerHTML = '<svg viewBox="0 0 30 30"><circle class="bg" cx="15" cy="15" r="12"/><circle class="fg" cx="15" cy="15" r="12"/></svg><span><b>Construindo</b><span data-h>—</span></span>';
  body.appendChild(hud);
  const hudTx = $('[data-h]', hud);

  /* ---------- loop: rolagem e cursor ---------- */
  let mx = innerWidth / 2, my = innerHeight / 2, cx = mx, cy = my, sy = scrollY, ultimoN = '';
  addEventListener('pointermove', e => { mx = e.clientX; my = e.clientY }, { passive: true });
  const wire = $('.sx-wire');
  function quadro() {
    sy += (scrollY - sy) * .18;
    cx += (mx - cx) * .08; cy += (my - cy) * .08;
    const nx = cx / innerWidth - .5, ny = cy / innerHeight - .5;
    grid.style.setProperty('--gy', (sy * .35 % 64) + 'px');
    o1.style.transform = `translate3d(${nx * 120}px,${ny * 90 - sy * .05}px,0)`;
    o2.style.transform = `translate3d(${-nx * 140}px,${-ny * 70 - sy * .08}px,0)`;
    if (wire) { wire.style.setProperty('--rx', nx.toFixed(3)); wire.style.setProperty('--ry', ny.toFixed(3)) }
    if (rv) {
      if (largo() && !reduz) {
        const r = rv.reel.querySelector('.sx-pin').getBoundingClientRect(), tot = r.height - innerHeight;
        const p = clamp((innerHeight * .9 - r.top) / (innerHeight * .9 + tot * .35), 0, 1), e = ease(p);
        rv.reel.style.setProperty('--p', p.toFixed(3)); rv.reel.style.setProperty('--e', e.toFixed(3));
        body.classList.toggle('sx-in-reel', r.top < innerHeight * .3 && r.bottom > innerHeight * .7);
      } else { rv.reel.style.setProperty('--e', 1); body.classList.remove('sx-in-reel') }
    }
    const doc = document.documentElement, hp = clamp(scrollY / (doc.scrollHeight - innerHeight), 0, 1);
    hud.style.setProperty('--hp', hp.toFixed(3)); hud.classList.toggle('on', scrollY > innerHeight * .4);
    let n = ''; for (const x of secs) { const r = x.s.getBoundingClientRect(); if (r.top < innerHeight * .5) n = x.n }
    n = `${n} · ${Math.round(hp * 100)}%`; if (n !== ultimoN) { hudTx.textContent = n; ultimoN = n }
    requestAnimationFrame(quadro);
  }
  if (!reduz) requestAnimationFrame(quadro); else if (rv) rv.reel.style.setProperty('--e', 1);

  /* ---------- cartões com profundidade ---------- */
  if (fino && !reduz) {
    $$('.plan, main .card').forEach(c => {
      c.addEventListener('pointermove', e => { const r = c.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - .5, y = (e.clientY - r.top) / r.height - .5;
        c.classList.add('sx-t'); c.style.setProperty('--ty2', (x * 7).toFixed(2) + 'deg'); c.style.setProperty('--tx2', (-y * 7).toFixed(2) + 'deg') });
      c.addEventListener('pointerleave', () => { c.classList.remove('sx-t'); c.style.setProperty('--ty2', '0deg'); c.style.setProperty('--tx2', '0deg') });
    });
    /* botões magnéticos */
    $$('main .btn').forEach(b => {
      b.addEventListener('pointermove', e => { const r = b.getBoundingClientRect(); b.style.transform = `translate(${((e.clientX - r.left) / r.width - .5) * 10}px,${((e.clientY - r.top) / r.height - .5) * 8}px)` });
      b.addEventListener('pointerleave', () => { b.style.transform = '' });
    });
    /* cursor */
    const cur = document.createElement('div'); cur.className = 'sx-cur'; cur.setAttribute('aria-hidden', 'true'); cur.innerHTML = '<em>Play</em>';
    const dot = document.createElement('div'); dot.className = 'sx-dot'; dot.setAttribute('aria-hidden', 'true');
    body.append(cur, dot); body.classList.add('sx-cur-on');
    let kx = mx, ky = my;
    (function seg() { kx += (mx - kx) * .2; ky += (my - ky) * .2; cur.style.transform = `translate3d(${kx}px,${ky}px,0)`; dot.style.transform = `translate3d(${mx}px,${my}px,0)`; requestAnimationFrame(seg) })();
    addEventListener('pointerover', e => {
      const t = e.target, scr = t.closest && t.closest('.sx-screen');
      cur.classList.toggle('big', !!scr && !t.closest('.sx-play'));
      if (scr) { const vv = $('video', scr); $('em', cur).textContent = vv && !vv.paused ? 'Pausar' : 'Play' }
      cur.classList.toggle('lk', !scr && !!(t.closest && t.closest('a, button, summary, input, select, textarea, label, [role=button]')));
    });
    document.addEventListener('pointerleave', () => { cur.style.opacity = 0; dot.style.opacity = 0 });
    document.addEventListener('pointerenter', () => { cur.style.opacity = ''; dot.style.opacity = '' });
  }
})();

/* ---------- simulação de PageSpeed: site comum x CProject ---------- */
(() => {
  const ps = document.querySelector('[data-ps]'); if (!ps) return;
  const reduz = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const $$ = s => [...ps.querySelectorAll(s)];
  const V = {
    comum: { m: { g: { des: 34, ace: 71, bp: 75, seo: 66 }, m: { fcp: 4.1, lcp: 8.6, tbt: 1380, cls: .31, si: 7.2 } },
             d: { g: { des: 58, ace: 71, bp: 78, seo: 66 }, m: { fcp: 1.9, lcp: 3.9, tbt: 520, cls: .24, si: 3.4 } } },
    cproject: { m: { g: { des: 100, ace: 100, bp: 100, seo: 100 }, m: { fcp: .8, lcp: 1.2, tbt: 0, cls: 0, si: 1.1 } },
                d: { g: { des: 100, ace: 100, bp: 100, seo: 100 }, m: { fcp: .3, lcp: .5, tbt: 0, cls: 0, si: .5 } } }
  };
  const URL = { comum: 'sitecomum.com.br', cproject: 'seusite.com.br · feito pela CProject Lab' };
  const LIM = { fcp: [1.8, 3], lcp: [2.5, 4], tbt: [200, 600], cls: [.1, .25], si: [3.4, 5.8] };
  const cor = v => v >= 90 ? 'var(--ok)' : v >= 50 ? 'var(--md)' : 'var(--bad)';
  const nivel = (k, v) => v <= LIM[k][0] ? 'ok' : v <= LIM[k][1] ? 'md' : 'bad';
  const fmtM = (k, v) => k === 'tbt' ? `${Math.round(v).toLocaleString('pt-BR')} ms` : k === 'cls' ? v.toFixed(2).replace('.', ',').replace(/^0,00$/, '0') : `${v.toFixed(1).replace('.', ',')} s`;
  const G = Object.fromEntries($$('[data-g]').map(e => [e.dataset.g, { e, b: e.querySelector('b'), v: 0 }]));
  const M = Object.fromEntries($$('[data-m]').map(e => [e.dataset.m, { e, b: e.querySelector('b'), v: 0 }]));
  const st = ps.querySelector('[data-ps-st]'), url = ps.querySelector('[data-ps-url]');
  let modo = 'comum', disp = 'm', anim = 0, viu = false;

  function pinta(gv, mv) {
    for (const k in G) { const v = Math.round(gv[k]); G[k].e.style.setProperty('--v', v); G[k].e.style.setProperty('--c', cor(v)); G[k].b.textContent = v }
    for (const k in M) { const v = mv[k], n = nivel(k, v); M[k].e.dataset.n = n; M[k].e.style.setProperty('--c', `var(--${n})`); M[k].b.textContent = fmtM(k, v) }
  }
  function vai(alvo, dur, depois) {
    cancelAnimationFrame(anim);
    const g0 = Object.fromEntries(Object.entries(G).map(([k, o]) => [k, o.v])), m0 = Object.fromEntries(Object.entries(M).map(([k, o]) => [k, o.v]));
    const t0 = performance.now(), e = t => 1 - Math.pow(1 - t, 3);
    const passo = now => {
      const t = reduz ? 1 : Math.min(1, (now - t0) / dur), k = e(t);
      const gv = {}, mv = {};
      for (const x in G) { gv[x] = g0[x] + (alvo.g[x] - g0[x]) * k; G[x].v = gv[x] }
      for (const x in M) { mv[x] = m0[x] + (alvo.m[x] - m0[x]) * k; M[x].v = mv[x] }
      pinta(gv, mv);
      if (t < 1) anim = requestAnimationFrame(passo); else if (depois) depois();
    };
    anim = requestAnimationFrame(passo);
  }
  function faisca() {
    if (reduz) return;
    Object.values(G).forEach(({ e }) => { const r = e.getBoundingClientRect(), p = ps.getBoundingClientRect();
      for (let i = 0; i < 8; i++) { const f = document.createElement('i'); f.className = 'ps-fx'; const a = Math.random() * 6.28, d = 30 + Math.random() * 40;
        f.style.left = (r.left - p.left + r.width / 2) + 'px'; f.style.top = (r.top - p.top + Math.min(r.width, 112) / 2) + 'px';
        f.style.setProperty('--dx', Math.cos(a) * d + 'px'); f.style.setProperty('--dy', Math.sin(a) * d + 'px'); ps.appendChild(f); setTimeout(() => f.remove(), 1000) } });
  }
  function analisar(novo) {
    modo = novo; ps.dataset.modo = modo; ps.classList.remove('fim');
    $$('.ps-sw button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.modo === modo)));
    url.textContent = URL[modo];
    ps.classList.remove('rodando'); void ps.offsetWidth; ps.classList.add('rodando');
    st.textContent = 'Analisando a página…';
    const zero = { g: { des: 0, ace: 0, bp: 0, seo: 0 }, m: Object.fromEntries(Object.entries(M).map(([k, o]) => [k, o.v])) };
    vai(zero, reduz ? 0 : 350, () => setTimeout(() => vai(V[modo][disp], modo === 'cproject' ? 1600 : 1300, () => {
      ps.classList.add('fim');
      if (modo === 'cproject') { st.innerHTML = '<b>100 em tudo.</b> Página leve, imagens otimizadas e código limpo.'; faisca() }
      else st.innerHTML = 'Lento no celular. Toque em <b>Com a CProject</b> para ver a diferença.';
    }), reduz ? 0 : 900));
  }
  $$('.ps-sw button').forEach(b => b.addEventListener('click', () => analisar(b.dataset.modo)));
  $$('.ps-dev button').forEach(b => b.addEventListener('click', () => {
    disp = b.dataset.d; ps.dataset.disp = disp;
    $$('.ps-dev button').forEach(x => x.setAttribute('aria-selected', String(x === b)));
    analisar(modo);
  }));
  pinta(V.comum.m.g, V.comum.m.m); for (const k in G) G[k].v = V.comum.m.g[k]; for (const k in M) M[k].v = V.comum.m.m[k];
  for (const k in G) { G[k].v = 0; G[k].e.style.setProperty('--v', 0); G[k].b.textContent = '0' }
  if ('IntersectionObserver' in window) {
    new IntersectionObserver((es, o) => es.forEach(e => { if (e.isIntersecting && !viu) { viu = true; o.disconnect(); analisar('comum') } }), { threshold: .45 }).observe(ps);
  } else analisar('comum');
})();
