/* Manual do Muse: mascote, conversa do formulário, cena dos três passos e botões de copiar */
(() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  window.dataLayer = window.dataLayer || [];
  const evento = (name, data) => { dataLayer.push({ event: name, ...data }); if (window.va) window.va('event', { name, data }); };

  /* copiar */
  $$('[data-copiar]').forEach(b => b.addEventListener('click', async () => {
    const alvo = document.getElementById(b.dataset.copiar), rot = b.dataset.rot || (b.dataset.rot = b.textContent);
    let ok = true;
    try { await navigator.clipboard.writeText(alvo.textContent); }
    catch {
      const s = getSelection(), r = document.createRange(); r.selectNodeContents(alvo); s.removeAllRanges(); s.addRange(r);
      try { ok = document.execCommand('copy'); } catch { ok = false; }
    }
    b.textContent = ok ? 'Copiado' : 'Texto selecionado: copie';
    evento('copiar_pedido', { pedido: b.dataset.copiar });
    setTimeout(() => { b.textContent = rot; }, 2200);
  }));

  /* mascote: vídeo com a cor em cima e a transparência embaixo, juntadas em WebGL.
     Cada clipe toca uma vez só e desenha em todos os lugares visíveis; sem suporte, fica o quadro parado. */
  const calmo = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const clipe = src => {
    const gc = document.createElement('canvas'), gl = gc.getContext('webgl', { alpha: true, premultipliedAlpha: true, antialias: false });
    if (!gl) return null;
    const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); return o; };
    const pr = gl.createProgram();
    gl.attachShader(pr, sh(gl.VERTEX_SHADER, 'attribute vec2 p;varying vec2 u;void main(){u=p*.5+.5;gl_Position=vec4(p,0.,1.);}'));
    gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, 'precision mediump float;uniform sampler2D t;varying vec2 u;void main(){float y=u.y*.498+.001;float a=texture2D(t,vec2(u.x,y)).g;a=clamp((a-.03)/.94,0.,1.);vec3 c=texture2D(t,vec2(u.x,y+.5)).rgb;gl_FragColor=vec4(min(c,vec3(a)),a);}'));
    gl.bindAttribLocation(pr, 0, 'p'); gl.linkProgram(pr);
    if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) return null;
    gl.useProgram(pr);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture()); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
    [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR]].forEach(([k, v]) => gl.texParameteri(gl.TEXTURE_2D, k, v));
    const v = document.createElement('video');
    v.muted = v.loop = v.playsInline = true; v.setAttribute('muted', ''); v.setAttribute('playsinline', ''); v.preload = 'auto'; v.src = src;
    const alvos = []; let ult = -1, pedido = 0;
    const quadro = () => {
      pedido = 0; if (v.paused) return;
      if (v.readyState > 1 && v.currentTime !== ult) {
        ult = v.currentTime;
        if (gc.width !== v.videoWidth) { gc.width = v.videoWidth; gc.height = v.videoHeight / 2; gl.viewport(0, 0, gc.width, gc.height); }
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, v); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
        alvos.forEach(a => {
          if (!a.visivel) return;
          const w = Math.min(gc.width, Math.round((a.el.clientWidth || 300) * Math.min(devicePixelRatio || 1, 3))), h = Math.round(w * gc.height / gc.width);
          if (a.c.width !== w || a.c.height !== h) { a.c.width = w; a.c.height = h; }
          a.x.imageSmoothingQuality = 'high'; a.x.clearRect(0, 0, w, h); a.x.drawImage(gc, 0, 0, w, h);
          if (a.el !== a.c) { a.el.replaceWith(a.c); a.troca(a.el, a.c); a.el = a.c; }
        });
      }
      pedido = requestAnimationFrame(quadro);
    };
    const ajusta = () => {
      if (alvos.some(a => a.visivel) && !document.hidden) {
        const r = v.play();
        if (r) r.then(() => { if (!pedido) pedido = requestAnimationFrame(quadro); }).catch(() => { });
      } else v.pause();
    };
    document.addEventListener('visibilitychange', ajusta);
    document.addEventListener('pointerdown', () => { if (v.paused) ajusta(); }, { passive: true });
    return {
      junta(im, troca) {
        const c = document.createElement('canvas'); c.className = im.className;
        if (im.alt) { c.setAttribute('role', 'img'); c.setAttribute('aria-label', im.alt); } else c.setAttribute('aria-hidden', 'true');
        alvos.push({ el: im, c, x: c.getContext('2d'), visivel: false, troca });
      },
      ve(el, sim) { alvos.forEach(a => { if (a.el === el) a.visivel = sim; }); ajusta(); }
    };
  };
  if (!calmo && 'IntersectionObserver' in window) {
    const clipes = {}, dono = new Map();
    const io = new IntersectionObserver(es => es.forEach(e => {
      const el = e.target; let k = dono.get(el);
      if (!k) {
        if (!e.isIntersecting) return;
        const s = el.dataset.clipe; k = s in clipes ? clipes[s] : (clipes[s] = clipe(s));
        if (!k) { io.unobserve(el); return; }
        dono.set(el, k);
        k.junta(el, (de, para) => { io.unobserve(de); dono.set(para, k); io.observe(para); });
      }
      k.ve(el, e.isIntersecting);
    }), { rootMargin: '120px' });
    const liga = () => $$('[data-clipe]').forEach(i => io.observe(i));
    if (document.readyState === 'complete') liga(); else addEventListener('load', liga);
  }

  /* o bonequinho inclina na direção do cursor */
  const hero = $('.mz-hero');
  if (hero && !calmo && matchMedia('(hover:hover)').matches) {
    let q = 0;
    hero.addEventListener('pointermove', e => {
      if (q) return;
      q = requestAnimationFrame(() => {
        q = 0; const r = hero.getBoundingClientRect();
        hero.style.setProperty('--px', ((e.clientX - r.left) / r.width * 2 - 1).toFixed(3));
        hero.style.setProperty('--py', ((e.clientY - r.top) / r.height * 2 - 1).toFixed(3));
      });
    });
  }

  /* cena dos três passos: anda sozinha até a pessoa tocar */
  const tel = $('[data-mz-tel]');
  if (tel) {
    const ps = $$('[data-mz-p]');
    let vez = 1, rel = 0, tocou = calmo;
    const vai = n => { vez = n; tel.dataset.v = n; ps.forEach(b => b.setAttribute('aria-pressed', String(+b.dataset.mzP === n))); };
    const para = () => { clearInterval(rel); rel = 0; tel.closest('section').classList.remove('anda'); };
    const anda = () => { if (tocou || rel) return; tel.closest('section').classList.add('anda'); rel = setInterval(() => vai(vez % 3 + 1), 5200); };
    ps.forEach(b => b.addEventListener('click', () => { tocou = true; para(); vai(+b.dataset.mzP); }));
    if ('IntersectionObserver' in window) new IntersectionObserver(es => es[0].isIntersecting ? anda() : para(), { threshold: .35 }).observe(tel);
  }

  $$('[data-mz-pdf]').forEach(a => a.addEventListener('click', () => evento('download_manual_muse', {})));
  $$('[data-mz-arq]').forEach(a => a.addEventListener('click', () => evento('download_arquivo_muse', {})));

  /* formulário */
  const fm = $('#mz-fm'); if (!fm) return;
  const GUIA = '/manual-muse/guia/', CHAVE = 'cp-lead', msg = $('.fmsg', fm), bt = $('button[type=submit]', fm);
  const comTempo = (p, ms) => Promise.race([p, new Promise((_, r) => setTimeout(() => r(new Error('tempo')), ms))]);
  const json = { 'Content-Type': 'application/json', Accept: 'application/json' };
  const registra = async d => {
    const r = await comTempo(fetch('/api/diagnostico', { method: 'POST', headers: json, body: JSON.stringify(d) }), 8000).catch(() => null);
    if (r && r.ok) return true;
    const f = await comTempo(fetch('https://formsubmit.co/ajax/contato@cproject.com.br', { method: 'POST', headers: json,
      body: JSON.stringify({ _subject: `Site · ${d.interesse} · ${d.nome}`, _template: 'table', _captcha: 'false', _honey: d.site || '', Interesse: d.interesse, Nome: d.nome, 'E-mail': d.email, WhatsApp: d.whatsapp }) }), 8000).catch(() => null);
    const j = f && f.ok ? await f.json().catch(() => ({})) : {};
    return String(j.success) === 'true';
  };
  const regras = { nome: v => v.trim().length > 1, email: v => /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v.trim()), whatsapp: v => v.replace(/\D/g, '').length >= 10 };
  const erros = { nome: 'Escreva o seu nome.', email: 'Confira o e-mail.', whatsapp: 'Informe o WhatsApp com DDD.' };

  /* o formulário vira conversa: um campo por vez */
  const ordem = ['nome', 'email', 'whatsapp'], bal = $('[data-mz-bal]'), rot = $('[data-mz-rot]', fm), voltar = $('[data-mz-vo]', fm), jan = $('[data-mz-jan]');
  let passo = 0;
  const pula = () => { if (!jan) return; jan.classList.remove('pula'); void jan.offsetWidth; jan.classList.add('pula'); };
  const fala = t => { if (bal.textContent === t) return; bal.textContent = t; bal.classList.remove('novo'); void bal.offsetWidth; bal.classList.add('novo'); pula(); };
  const primeiro = () => fm.elements.nome.value.trim().split(/\s+/)[0].slice(0, 18);
  const falas = [() => 'Oi! Como você se chama?', () => `Prazer, ${primeiro()}! Qual é o seu e-mail?`, () => 'Falta só o WhatsApp, com DDD.'];
  const mostra = (n, foco = true) => {
    passo = n;
    $$('.mz-pa', fm).forEach((x, i) => x.classList.toggle('on', i === n));
    $$('.mz-po i', fm).forEach((x, i) => x.classList.toggle('on', i <= n));
    rot.textContent = n < 2 ? 'Continuar' : 'Abrir o manual';
    fm.classList.toggle('fim', n === 2); voltar.hidden = n === 0;
    msg.className = 'fmsg'; msg.textContent = '';
    fala(falas[n]());
    if (foco) fm.elements[ordem[n]].focus({ preventScroll: true });
  };
  const avanca = () => {
    const k = ordem[passo], v = regras[k](fm.elements[k].value);
    fm.elements[k].setAttribute('aria-invalid', String(!v));
    if (!v) { msg.className = 'fmsg err'; msg.textContent = erros[k]; fm.elements[k].focus(); return; }
    evento('muse_passo', { passo: k }); mostra(passo + 1);
  };
  fm.classList.add('conv'); mostra(0, false);
  voltar.addEventListener('click', () => mostra(passo - 1));
  const oi = $('[data-mz-oi]'), graca = ['Oi, oi!', 'Pode mandar serviço.', 'Eu trabalho melhor com contexto.', 'Me conta o seu nome aqui embaixo.'];
  let g = 0; if (oi) oi.addEventListener('click', () => fala(graca[g++ % graca.length]));

  fm.addEventListener('submit', async e => {
    e.preventDefault();
    if (passo < 2) { avanca(); return; }
    const d = Object.fromEntries(new FormData(fm)), ruins = [];
    Object.entries(regras).forEach(([k, f]) => { const v = f(d[k]); fm.elements[k].setAttribute('aria-invalid', String(!v)); if (!v) ruins.push(k); });
    if (ruins.length) { msg.className = 'fmsg err'; msg.textContent = ruins.map(k => erros[k]).join(' '); mostra(ordem.indexOf(ruins[0])); msg.className = 'fmsg err'; msg.textContent = ruins.map(k => erros[k]).join(' '); return; }
    bt.disabled = true; msg.className = 'fmsg'; msg.textContent = 'Abrindo o manual...';
    const ok = await registra(d);
    if (ok) {
      if (!d.site) try { localStorage.setItem(CHAVE, JSON.stringify({ nome: d.nome, email: d.email, whatsapp: d.whatsapp })); } catch { }
      evento('lead', { interesse: 'manual-muse' });
      location.href = GUIA; return;
    }
    /* o contato não foi registrado: a pessoa recebe o manual mesmo assim */
    bt.disabled = false; msg.className = 'fmsg err';
    msg.innerHTML = 'Não conseguimos registrar o seu contato agora, mas o manual é seu: <a href="' + GUIA + '">abrir o manual</a>.';
    evento('lead_falhou', { interesse: 'manual-muse' });
  });
})();
