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

  /* mascote: o quadro parado vira animação só quando aparece na tela */
  const calmo = matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!calmo && 'IntersectionObserver' in window) {
    const io = new IntersectionObserver(es => es.forEach(e => {
      if (!e.isIntersecting) return;
      io.unobserve(e.target);
      const im = new Image(); im.onload = () => { e.target.src = im.src; }; im.src = e.target.dataset.anim;
    }), { rootMargin: '160px' });
    const liga = () => $$('[data-anim]').forEach(i => io.observe(i));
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
