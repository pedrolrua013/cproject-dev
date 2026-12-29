/* Manual do Muse: captura do contato, comparação de pedidos e botões de copiar */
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

  /* comparação */
  const tel = $('[data-mz-tel]');
  $$('[data-mz]').forEach(b => b.addEventListener('click', () => {
    tel.dataset.v = b.dataset.mz;
    $$('[data-mz]').forEach(x => x.setAttribute('aria-pressed', String(x === b)));
  }));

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

  fm.addEventListener('submit', async e => {
    e.preventDefault();
    const d = Object.fromEntries(new FormData(fm)), ruins = [];
    Object.entries(regras).forEach(([k, f]) => { const v = f(d[k]); fm.elements[k].setAttribute('aria-invalid', String(!v)); if (!v) ruins.push(k); });
    if (ruins.length) { msg.className = 'fmsg err'; msg.textContent = ruins.map(k => erros[k]).join(' '); fm.elements[ruins[0]].focus(); return; }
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
