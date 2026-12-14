/* CProject Lab · checkout Pix (Mercado Pago). O valor vem sempre do servidor (/api/pix). */
/* mesma chave para os mesmos dados: se o navegador desistir de esperar e a pessoa tentar de novo, o Mercado Pago não cria uma segunda cobrança */
let CHAVE_PIX = null, DADOS_PIX = '';
function chavePix(d) { const k = JSON.stringify(d); if (!CHAVE_PIX || k !== DADOS_PIX) { CHAVE_PIX = (crypto.randomUUID ? crypto.randomUUID() : Date.now().toString(16) + Math.random().toString(16).slice(2)); DADOS_PIX = k } return CHAVE_PIX }
(() => {
  if (!document.getElementById('ck-f')) return; // o script também é carregado nas páginas de venda: só roda no checkout
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const slug = new URLSearchParams(location.search).get('p') || ''; // sem produto no endereço, não vende nada por engano
  const CHAVE = 'cp-pix:' + slug;
  const brl = v => Number(v).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
  const so = v => String(v || '').replace(/\D/g, '');
  const guarda = { get: () => { try { return JSON.parse(sessionStorage.getItem(CHAVE)) } catch { return null } },
    set: v => { try { v ? sessionStorage.setItem(CHAVE, JSON.stringify(v)) : sessionStorage.removeItem(CHAVE) } catch {} } };
  window.dataLayer = window.dataLayer || [];

  const f = $('#ck-f'), msg = $('.fmsg', f), conf = $('#ck-conf');
  let produto = null, pedido = null, poll = null, relogio = null, dados = null;

  const etapa = nome => {
    $$('.ck-step').forEach(s => { s.hidden = s.dataset.etapa !== nome });
    const atual = $(`.ck-step[data-etapa="${nome}"]`);
    if (nome !== 'dados' && atual) { atual.scrollIntoView({ behavior: 'smooth', block: 'start' }); }
  };

  /* ---------- produto ---------- */
  const semProduto = (titulo, texto) => {
    $('#p-tit').textContent = titulo; $('#p-desc').textContent = texto;
    f.hidden = true; const off = $('#ck-off'); off.hidden = false;
    off.querySelector('p').innerHTML = 'Veja as soluções: <a href="/lab-data/">CProject Lab Data</a> e <a href="/sobra/">Sobra.</a>, ou fale com a gente pelo WhatsApp.';
  };
  const comTempo = (url, op = {}, ms = 25000) => { const c = new AbortController(), t = setTimeout(() => c.abort(), ms); return fetch(url, { ...op, signal: c.signal }).finally(() => clearTimeout(t)) };
  if (!slug) { semProduto('Escolha o produto', 'Este endereço não indica qual produto você quer comprar.'); return; }
  comTempo('/api/pix/?produto=' + encodeURIComponent(slug), {}, 15000).then(r => r.ok ? r.json() : Promise.reject(r.status)).then(j => {
    produto = j.produto;
    document.title = `Checkout · ${produto.titulo} · CProject Lab`;
    $('#p-tit').textContent = produto.titulo;
    $('#p-desc').textContent = produto.descricao || '';
    if (produto.imagem) { const im = $('#p-img'); im.src = produto.imagem; im.alt = ''; im.hidden = false; }
    $('#p-itens').innerHTML = '';
    (produto.itens || []).forEach(t => { const li = document.createElement('li'); li.textContent = t; $('#p-itens').append(li) });
    $('#p-val').textContent = brl(produto.valor);
    $('#ck-val2').textContent = brl(produto.valor);
    if (produto.de) { $('#p-de').textContent = 'de ' + brl(produto.de); const e = $('#p-eco'); e.textContent = `Você economiza ${brl(produto.de - produto.valor)}`; e.hidden = false; }
    const wa = `Olá! Quero comprar o ${produto.titulo} por ${brl(produto.valor)}.`;
    $('#ck-wa').href = 'https://wa.me/5511997546685?text=' + encodeURIComponent(wa);
    if (!j.ativo) { f.hidden = true; $('#ck-off').hidden = false; }
    dataLayer.push({ event: 'begin_checkout', currency: 'BRL', value: produto.valor, items: [{ item_id: slug, item_name: produto.titulo, price: produto.valor }] });
    retoma();
  }).catch(st => {
    if (st === 404) { semProduto('Produto não encontrado', 'Confira o endereço ou escolha uma das soluções abaixo.'); return }
    $('#p-tit').textContent = 'Não conseguimos carregar o checkout';
    $('#p-desc').textContent = 'Verifique sua internet e recarregue a página. Se continuar, compre pelo WhatsApp.';
    f.hidden = true; $('#ck-off').hidden = false;
    $('#ck-off p').textContent = 'Sem conexão com o servidor agora. Você pode recarregar a página ou finalizar pelo WhatsApp.';
  });

  /* ---------- máscaras ---------- */
  const tipo = () => (f.elements.tipo.value || 'pf');
  const mascDoc = v => {
    const d = so(v);
    if (tipo() === 'pj') return d.slice(0, 14).replace(/^(\d{2})(\d)/, '$1.$2').replace(/^(\d{2})\.(\d{3})(\d)/, '$1.$2.$3').replace(/\.(\d{3})(\d)/, '.$1/$2').replace(/(\d{4})(\d)/, '$1-$2');
    return d.slice(0, 11).replace(/(\d{3})(\d)/, '$1.$2').replace(/(\d{3})(\d)/, '$1.$2').replace(/(\d{3})(\d{1,2})$/, '$1-$2');
  };
  const mascTel = v => { let d = so(v); if (d.length > 11 && d.startsWith('55')) d = d.slice(2); d = d.slice(0, 11); return d.length > 10 ? d.replace(/(\d{2})(\d{5})(\d{0,4})/, '($1) $2-$3') : d.replace(/(\d{2})(\d{0,4})(\d{0,4})/, (m, a, b, c) => `(${a}${a.length === 2 ? ') ' : ''}${b}${c ? '-' + c : ''}`) };
  f.elements.doc.addEventListener('input', e => { e.target.value = mascDoc(e.target.value) });
  f.elements.whatsapp.addEventListener('input', e => { e.target.value = mascTel(e.target.value) });
  $$('input[name=tipo]', f).forEach(r => r.addEventListener('change', () => {
    const pj = tipo() === 'pj';
    $$('label[data-pf]', f).forEach(l => { l.textContent = pj ? l.dataset.pj : l.dataset.pf });
    const d = f.elements.doc; d.placeholder = pj ? '00.000.000/0000-00' : '000.000.000-00'; d.value = mascDoc(d.value);
    f.elements.nome.autocomplete = pj ? 'organization' : 'name';
  }));

  /* ---------- validação ---------- */
  const cpfOk = c => { c = so(c); if (c.length !== 11 || /^(\d)\1{10}$/.test(c)) return false;
    for (const n of [9, 10]) { let s = 0; for (let i = 0; i < n; i++) s += +c[i] * (n + 1 - i); if ((s * 10 % 11) % 10 !== +c[n]) return false } return true };
  const cnpjOk = c => { c = so(c); if (c.length !== 14 || /^(\d)\1{13}$/.test(c)) return false;
    const dv = n => { const p = n === 12 ? [5,4,3,2,9,8,7,6,5,4,3,2] : [6,5,4,3,2,9,8,7,6,5,4,3,2]; const r = p.reduce((a, w, i) => a + +c[i] * w, 0) % 11; return r < 2 ? 0 : 11 - r };
    return dv(12) === +c[12] && dv(13) === +c[13] };
  const regras = {
    nome: v => { const p = v.trim().split(/\s+/).filter(w => /\p{L}/u.test(w)); return tipo() === 'pj' ? p.length >= 1 && v.trim().length > 1 : p.length > 1 }, // cada parte com pelo menos uma letra (recusa emoji)
    doc: v => tipo() === 'pj' ? cnpjOk(v) : cpfOk(v),
    whatsapp: v => so(v).length >= 10,
    email: v => /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v.trim()),
  };
  const textos = { nome: 'Informe nome e sobrenome.', doc: 'Confira o CPF.', whatsapp: 'Informe um WhatsApp com DDD.', email: 'Informe um e-mail válido.' };

  f.addEventListener('submit', e => {
    e.preventDefault();
    const ruins = Object.keys(regras).filter(k => { const c = f.elements[k], ok = regras[k](c.value); c.setAttribute('aria-invalid', String(!ok)); return !ok });
    if (ruins.length) {
      msg.className = 'fmsg err';
      msg.textContent = ruins.map(k => k === 'doc' && tipo() === 'pj' ? 'Confira o CNPJ.' : k === 'nome' && tipo() === 'pj' ? 'Informe a razão social.' : textos[k]).join(' ');
      f.elements[ruins[0]].focus(); return;
    }
    msg.className = 'fmsg'; msg.textContent = '';
    dados = Object.fromEntries(new FormData(f));
    $('#ck-conf-mail').textContent = dados.email.trim();
    conf.hidden = false; $('[data-conf=ok]', conf).focus();
  });
  conf.addEventListener('click', e => {
    const a = e.target.closest('[data-conf]'); if (!a) return;
    conf.hidden = true;
    if (a.dataset.conf === 'corrigir') { f.elements.email.focus(); f.elements.email.select(); return }
    gera();
  });

  /* ---------- gerar pix ---------- */
  async function gera() {
    const bt = $('.ck-go', f); bt.disabled = true; msg.className = 'fmsg'; msg.textContent = 'Gerando seu código Pix...';
    try {
      let r;
      try { r = await comTempo('/api/pix/', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ...dados, produto: slug, chave: chavePix(dados) }) }) }
      catch { throw new Error('O Pix demorou para ser gerado. Verifique sua internet e tente de novo; se repetir, compre pelo WhatsApp.') }
      const j = await r.json().catch(() => ({}));
      if (r.ok && j.ok && !j.qr) throw new Error('Não conseguimos gerar o Pix agora. Tente de novo em instantes ou compre pelo WhatsApp.');
      if (!r.ok || !j.ok) {
        if (j.erro === 'campos') throw new Error('Confira os dados informados (' + (j.campos || []).map(c => ({ doc: tipo() === 'pj' ? 'CNPJ' : 'CPF', nome: 'nome', email: 'e-mail', whatsapp: 'WhatsApp' }[c] || c)).join(', ') + ').');
        if (j.erro === 'config') { f.hidden = true; $('#ck-off').hidden = false; throw new Error('') }
        if (j.erro === 'limite') throw new Error('Muitas tentativas seguidas. Espere alguns minutos ou compre pelo WhatsApp.');
        throw new Error('Não conseguimos gerar o Pix agora. Tente de novo em instantes ou compre pelo WhatsApp.');
      }
      CHAVE_PIX = null; // Pix criado: um novo pedido depois (expirado ou "gerar novo") recebe chave nova
      pedido = { id: j.id, qr: j.qr, qr64: j.qr64, expira: j.expira, valor: j.valor, email: dados.email.trim() };
      guarda.set(pedido);
      dataLayer.push({ event: 'add_payment_info', payment_type: 'pix', currency: 'BRL', value: j.valor });
      mostraPix();
      msg.textContent = '';
    } catch (err) {
      msg.className = 'fmsg err'; msg.textContent = err.message;
    } finally { bt.disabled = false }
  }

  function mostraPix() {
    $('#ck-qr').src = pedido.qr64 ? 'data:image/png;base64,' + pedido.qr64 : '';
    $('#ck-qr').closest('.ck-qr').hidden = !pedido.qr64;
    $('#ck-cc').value = pedido.qr;
    $('#ck-st').textContent = 'Aguardando confirmação do pagamento...';
    etapa('pix');
    if (matchMedia('(max-width: 760px)').matches) { const alvo = pedido.qr64 ? $('#ck-qr').closest('.ck-qr') : $('#ck-cc'); setTimeout(() => alvo.scrollIntoView({ behavior: 'smooth', block: 'center' }), 50) } // no celular o resumo fica em cima: leva direto ao QR
    contagem(); acompanha();
  }

  function contagem() {
    clearInterval(relogio);
    const fim = pedido.expira ? new Date(pedido.expira).getTime() : Date.now() + 30 * 60000;
    const tick = () => {
      const s = Math.max(0, Math.round((fim - Date.now()) / 1000));
      $('#ck-tm').textContent = `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
      $('.ck-tm').classList.toggle('alerta', s < 180);
      if (!s) { clearInterval(relogio); verifica().then(st => { if (st !== 'approved') expira() }) }
    };
    tick(); relogio = setInterval(tick, 1000);
  }

  async function verifica() {
    if (!pedido) return null;
    try {
      const r = await comTempo('/api/pix-status/?id=' + encodeURIComponent(pedido.id), { cache: 'no-store' }, 15000);
      if (!r.ok) { falhas++; return null; }
      const j = await r.json(); falhas = 0;
      if (j.status === 'approved') aprovado(j);
      else if (j.status === 'expired') expira(); // o servidor só devolve approved, pending ou expired (api/_mp.js, situacao)
      return j.status;
    } catch { falhas++; return null }
  }
  let falhas = 0; // consultas seguidas sem resposta: na hora de expirar, avisa quem pode já ter pagado
  function acompanha() {
    clearTimeout(poll);
    let n = 0;
    const loop = async () => { const st = await verifica(); if (st === 'approved' || !pedido) return; n++; poll = setTimeout(loop, n < 60 ? 4000 : 8000) };
    poll = setTimeout(loop, 4000);
  }
  document.addEventListener('visibilitychange', () => { if (!document.hidden && pedido) verifica() });

  function aprovado(j) {
    clearTimeout(poll); clearInterval(relogio);
    $('#ck-ok-mail').textContent = pedido.email;
    const a = $('#ck-acesso');
    const entrega = j.entrega || pedido.entrega;
    if (entrega) { a.href = entrega; a.textContent = produto && produto.tipo === 'modelo' ? 'Baixar a planilha' : `Acessar o ${produto ? produto.titulo : 'produto'}`; a.hidden = false; }
    if (!pedido.ok) dataLayer.push({ event: 'purchase', transaction_id: String(pedido.id), currency: 'BRL', value: j.valor, items: [{ item_id: slug, item_name: produto && produto.titulo, price: j.valor }] });
    pedido.ok = true; if (entrega) pedido.entrega = entrega; guarda.set(pedido);
    const tot = $('.ck-tot span'); if (tot) tot.textContent = 'Total pago';
    etapa('ok'); $('.ck-step[data-etapa=ok]').focus({ preventScroll: true });
  }
  function expira() {
    clearTimeout(poll); clearInterval(relogio);
    guarda.set(null); pedido = null;
    $('#ck-exp-pago').hidden = falhas < 3;
    etapa('exp');
  }

  /* ---------- ações da etapa pix ---------- */
  $('#ck-copy').addEventListener('click', async e => {
    const b = e.currentTarget, inp = $('#ck-cc');
    try { await navigator.clipboard.writeText(inp.value) } catch { inp.select(); document.execCommand('copy') }
    b.textContent = 'Copiado!'; b.classList.add('feito');
    setTimeout(() => { b.textContent = 'Copiar'; b.classList.remove('feito') }, 2200);
  });
  $('#ck-cc').addEventListener('focus', e => e.target.select());
  $('#ck-ja').addEventListener('click', async e => {
    const b = e.currentTarget; b.disabled = true; $('#ck-st').textContent = 'Verificando...';
    const st = await verifica();
    if (st !== 'approved') $('#ck-st').textContent = 'Ainda não recebemos a confirmação. Pode levar alguns segundos depois do pagamento.';
    b.disabled = false;
  });
  $('#ck-novo').addEventListener('click', () => { clearTimeout(poll); clearInterval(relogio); guarda.set(null); pedido = null; etapa('dados'); f.elements.nome.focus() });
  $('#ck-regera').addEventListener('click', () => { etapa('dados'); if (dados) gera(); else f.elements.nome.focus() });

  /* ---------- retoma um pix em aberto após recarregar ---------- */
  function retoma() {
    const g = guarda.get(); if (!g || !g.id) return;
    pedido = g;
    if (g.ok) { aprovado({ entrega: g.entrega, valor: g.valor }); verifica(); return } // já aprovado: mostra na hora, sem depender da API
    if (g.expira && new Date(g.expira).getTime() < Date.now()) { guarda.set(null); pedido = null; return }
    mostraPix();
  }
})();
