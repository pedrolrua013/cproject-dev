/* CProject Lab Data · motion da página de venda */
(() => {
  const body = document.body; if (!body.classList.contains('pg-lab')) return;
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const reduz = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const fino = matchMedia('(hover: hover) and (pointer: fine)').matches;
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

  const amb = document.createElement('div'); amb.className = 'ld-amb'; amb.setAttribute('aria-hidden', 'true');
  amb.innerHTML = '<i class="a"></i><i class="b"></i><span class="g"></span>'; body.prepend(amb);
  const oa = $('.a', amb), ob = $('.b', amb), og = $('.g', amb);

  /* vídeo do palco: escolhe o tamanho e só toca na tela */
  const v = $('.ld-screen video');
  if (v) {
    v.src = innerWidth < 900 ? v.dataset.ldM : v.dataset.ldD;
    if (reduz) { v.removeAttribute('autoplay'); v.pause() }
    new IntersectionObserver(es => es.forEach(e => { if (reduz) return; e.isIntersecting ? v.play().catch(() => {}) : v.pause() }), { threshold: .2 }).observe(v);
  }

  /* filme promocional: carrega só no clique, com som e controles */
  const film = $('[data-ld-film]');
  if (film) {
    const fv = $('video', film), bt = $('.ld-film-play', film);
    bt.addEventListener('click', () => {
      if (!fv.src) fv.src = innerWidth < 900 ? fv.dataset.ldM : fv.dataset.ldD;
      fv.controls = true; film.classList.add('on'); fv.play().catch(() => {}); fv.focus({ preventScroll: true });
      if (window.dataLayer) dataLayer.push({ event: 'video_play', video: 'lab-data-promo' });
    });
    fv.addEventListener('ended', () => { film.classList.remove('on'); fv.controls = false; fv.currentTime = 0; fv.load() });
    new IntersectionObserver(es => es.forEach(e => { if (!e.isIntersecting && !fv.paused) fv.pause() }), { threshold: .25 }).observe(film);
  }

  /* amostra grátis: registra o contato e leva ao dashboard de demonstração */
  const fa = $('[data-ld-amostra]');
  if (fa) {
    const destino = fa.dataset.ldAmostra, bt = $('button[type=submit]', fa), msg = $('.fmsg', fa);
    const vai = () => { location.href = destino };
    const comTempo = (p, ms) => Promise.race([p, new Promise((_, r) => setTimeout(() => r(new Error('tempo')), ms))]);
    fa.addEventListener('submit', async e => {
      e.preventDefault();
      const d = Object.fromEntries(new FormData(fa)); let ok = true;
      const regras = { nome: v => v.trim().length > 1, email: v => /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v.trim()), whatsapp: v => v.replace(/\D/g, '').length >= 10 };
      Object.entries(regras).forEach(([k, f]) => { const c = fa.elements[k], v = f(c.value); c.setAttribute('aria-invalid', String(!v)); if (!v) ok = false });
      if (!ok) { msg.className = 'fmsg err'; msg.textContent = 'Preencha seu nome, um e-mail válido e um telefone com DDD.'; $('[aria-invalid=true]', fa).focus(); return }
      bt.disabled = true; msg.className = 'fmsg'; msg.textContent = 'Liberando seu acesso...';
      try {
        const r = await comTempo(fetch('/api/diagnostico', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(d) }), 6000).catch(() => null);
        if (!r || !r.ok) await comTempo(fetch('https://formsubmit.co/ajax/contato@cproject.com.br', { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
          body: JSON.stringify({ _subject: `Site · Amostra grátis · Lab Data · ${d.nome}`, _template: 'table', _captcha: 'false', _honey: d.site || '', Interesse: 'Amostra grátis · Lab Data', Nome: d.nome, 'E-mail': d.email, WhatsApp: d.whatsapp }) }), 6000).catch(() => null);
      } finally {
        if (window.dataLayer) dataLayer.push({ event: 'generate_lead', interesse: 'Amostra grátis · Lab Data' });
        if (window.va) window.va('event', { name: 'lead', data: { interesse: 'amostra-lab-data' } });
        msg.textContent = 'Pronto! Abrindo o dashboard...'; setTimeout(vai, 400);
      }
    });
  }

  /* contadores dos chips */
  $$('[data-ld-n]').forEach(el => {
    const alvo = +el.dataset.ldN, f = el.dataset.ldF, fmt = n => f === 'pct' ? '+' + n.toFixed(1).replace('.', ',') + '%' : f === 'dec' ? n.toFixed(1).replace('.', ',') : String(Math.round(n));
    if (reduz) return; const t0 = performance.now() + 1200, d = 1600;
    const passo = t => { const k = clamp((t - t0) / d, 0, 1), e = 1 - Math.pow(1 - k, 3); el.textContent = fmt(alvo * e); if (k < 1) requestAnimationFrame(passo) };
    el.textContent = fmt(0); requestAnimationFrame(passo);
  });

  /* história guiada pela rolagem */
  const story = $('[data-ld-story]');
  if (story) {
    const steps = $$('.ld-steps li', story), ims = $$('.ld-vf img', story);
    steps.forEach((li, i) => { const im = ims[i]; if (im) li.style.setProperty('--im', `url(${im.getAttribute('src')})`) });
    const marca = i => { steps.forEach((s, k) => s.classList.toggle('on', k === i)); ims.forEach((m, k) => m.classList.toggle('on', k === i)) };
    const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) marca(+e.target.dataset.i) }), { rootMargin: '-45% 0px -45% 0px' });
    steps.forEach(st => io.observe(st));
  }

  /* telão de slides */
  const tv = $('[data-ld-tv]');
  if (tv) {
    const ims = $$('.ld-tv-in img', tv), dots = $$('.ld-tv-dots button', tv); let i = 0, tm = 0;
    const vai = k => { i = (k + ims.length) % ims.length; ims.forEach((m, j) => m.classList.toggle('on', j === i)); dots.forEach((d, j) => { d.setAttribute('aria-selected', String(j === i)); const c = d.cloneNode(true); d.replaceWith(c) }); liga(); agenda() };
    const liga = () => $$('.ld-tv-dots button', tv).forEach((d, j) => d.onclick = () => vai(j));
    const agenda = () => { clearTimeout(tm); if (!reduz) tm = setTimeout(() => vai(i + 1), 4500) };
    liga();
    new IntersectionObserver(es => es.forEach(e => { e.isIntersecting ? agenda() : clearTimeout(tm) }), { threshold: .3 }).observe(tv);
  }

  /* loop: parallax do fundo, inclinação do palco e do telão */
  let mx = innerWidth / 2, my = innerHeight / 2, cx = mx, cy = my;
  addEventListener('pointermove', e => { mx = e.clientX; my = e.clientY }, { passive: true });
  const stage = $('.ld-stage'), tvIn = $('.ld-tv-in');
  function quadro() {
    cx += (mx - cx) * .07; cy += (my - cy) * .07;
    const nx = cx / innerWidth - .5, ny = cy / innerHeight - .5;
    oa.style.transform = `translate3d(${nx * 110}px,${ny * 80 - scrollY * .06}px,0)`;
    ob.style.transform = `translate3d(${-nx * 130}px,${-ny * 60 - scrollY * .1}px,0)`;
    og.style.setProperty('--gy', (-scrollY * .15) + 'px');
    if (stage && fino) { stage.style.setProperty('--rx', nx.toFixed(3)); stage.style.setProperty('--ry', ny.toFixed(3)) }
    if (tvIn) { const r = tvIn.getBoundingClientRect(); tvIn.style.setProperty('--tv', clamp((innerHeight - r.top) / (innerHeight * .75), 0, 1).toFixed(3)) }
    requestAnimationFrame(quadro);
  }
  if (!reduz) requestAnimationFrame(quadro);

  /* bento com profundidade */
  if (fino && !reduz) $$('.ld-b').forEach(c => {
    c.addEventListener('pointermove', e => { const r = c.getBoundingClientRect(); c.classList.add('t'); c.style.setProperty('--ty2', (((e.clientX - r.left) / r.width - .5) * 6).toFixed(2) + 'deg'); c.style.setProperty('--tx2', (-((e.clientY - r.top) / r.height - .5) * 6).toFixed(2) + 'deg') });
    c.addEventListener('pointerleave', () => { c.classList.remove('t'); c.style.setProperty('--ty2', '0deg'); c.style.setProperty('--tx2', '0deg') });
  });
})();

/* CProject Lab Data · modelos prontos: filtro, download dos gratuitos com captura do contato */
(() => {
  const sec = document.getElementById('modelos'); if (!sec) return;
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  window.dataLayer = window.dataLayer || [];

  /* filtro grátis / completos */
  const pack = $('[data-md-pack]', sec);
  $$('[data-md-f]', sec).forEach(b => b.addEventListener('click', () => {
    const f = b.dataset.mdF;
    $$('[data-md-f]', sec).forEach(x => x.setAttribute('aria-pressed', String(x === b)));
    $$('.md-card', sec).forEach(c => { c.hidden = f !== 'todos' && c.dataset.mdTipo !== f });
    if (pack) pack.hidden = f === 'gratis';
  }));

  /* download dos gratuitos */
  const dlg = $('#md-dlg'), fm = $('[data-md-form]', dlg), ok = $('[data-md-ok]', dlg), msg = $('.fmsg', fm), bt = $('button[type=submit]', fm);
  if (!dlg || !fm) return;
  const CHAVE = 'cp-lead';
  const lead = { get: () => { try { return JSON.parse(localStorage.getItem(CHAVE)) } catch { return null } }, set: v => { try { localStorage.setItem(CHAVE, JSON.stringify(v)) } catch {} } };
  const comTempo = (p, ms) => Promise.race([p, new Promise((_, r) => setTimeout(() => r(new Error('tempo')), ms))]);
  let atual = null;

  const abre = () => { if (typeof dlg.showModal === 'function') { if (!dlg.open) dlg.showModal() } else dlg.setAttribute('open', '') };
  const fecha = () => { if (typeof dlg.close === 'function') dlg.close(); else dlg.removeAttribute('open') };
  const baixa = () => {
    const a = document.createElement('a'); a.href = atual.arq; a.download = atual.arq.split('/').pop(); document.body.append(a); a.click(); a.remove();
    $('[data-md-link]', ok).href = atual.arq;
    fm.hidden = true; ok.hidden = false; abre(); $('h3', ok).focus?.();
    dataLayer.push({ event: 'file_download', file_name: a.download, modelo: atual.nome });
    if (window.va) window.va('event', { name: 'download_modelo', data: { modelo: atual.nome } });
  };
  const registra = d => comTempo(fetch('/api/diagnostico', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(d) }), 6000).catch(() => null)
    .then(r => (r && r.ok) ? r : comTempo(fetch('https://formsubmit.co/ajax/contato@cproject.com.br', { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify({ _subject: `Site · ${d.interesse} · ${d.nome}`, _template: 'table', _captcha: 'false', _honey: d.site || '', Interesse: d.interesse, Nome: d.nome, 'E-mail': d.email, WhatsApp: d.whatsapp }) }), 6000).catch(() => null));

  $$('[data-md-gratis]', sec).forEach(b => b.addEventListener('click', () => {
    atual = { arq: b.dataset.mdGratis, nome: b.dataset.mdNome };
    fm.elements.interesse.value = 'Modelo grátis · ' + atual.nome;
    $('[data-md-titulo]', dlg).textContent = atual.nome;
    const l = lead.get();
    if (l && l.email) { registra({ ...l, interesse: fm.elements.interesse.value }); baixa(); return; }
    fm.hidden = false; ok.hidden = true; msg.className = 'fmsg'; msg.textContent = ''; bt.disabled = false;
    abre(); setTimeout(() => fm.elements.nome.focus(), 50);
  }));

  fm.addEventListener('submit', async e => {
    e.preventDefault();
    const d = Object.fromEntries(new FormData(fm)); let valido = true;
    const regras = { nome: v => v.trim().length > 1, email: v => /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v.trim()), whatsapp: v => v.replace(/\D/g, '').length >= 10 };
    Object.entries(regras).forEach(([k, f]) => { const c = fm.elements[k], v = f(c.value); c.setAttribute('aria-invalid', String(!v)); if (!v) valido = false });
    if (!valido) { msg.className = 'fmsg err'; msg.textContent = 'Preencha seu nome, um e-mail válido e um telefone com DDD.'; $('[aria-invalid=true]', fm).focus(); return }
    bt.disabled = true; msg.className = 'fmsg'; msg.textContent = 'Preparando o download...';
    await registra(d);
    if (!d.site) lead.set({ nome: d.nome, email: d.email, whatsapp: d.whatsapp });
    dataLayer.push({ event: 'generate_lead', interesse: d.interesse });
    if (window.va) window.va('event', { name: 'lead', data: { interesse: 'modelo-gratis' } });
    bt.disabled = false; baixa();
  });

  $$('[data-md-fechar]', dlg).forEach(b => b.addEventListener('click', fecha));
  dlg.addEventListener('click', e => { if (e.target === dlg) fecha() });
})();
