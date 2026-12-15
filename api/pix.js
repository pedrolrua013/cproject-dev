// Checkout Pix: GET ?produto=slug devolve os dados públicos do produto; POST cria a cobrança Pix no Mercado Pago (API de Orders).
// Variáveis (Vercel > Settings > Environment Variables): MP_ACCESS_TOKEN (obrigatória), LAB_DATA_URL e SOBRA_URL (links de acesso entregues), LICENCA_CHAVE (assina o link do Sobra.).
const {mp, token, cpfOk, cnpjOk, so, resumo, uuid, referencia, produto, texto, mesmaOrigem} = require('./_mp');
const {criaLimite} = require('./_limite');
const {enviar} = require('./_smtp');

const limpa = (v, max) => texto(v).replace(/[\u0000-\u001F<>]/g, '').trim().slice(0, max);
const brl = v => v.toLocaleString('pt-BR', {style: 'currency', currency: 'BRL'});
// Campos do catálogo que o navegador pode ver. Campo novo no catálogo fica privado até entrar nesta lista.
const PUBLICOS = ['titulo', 'descricao', 'valor', 'de', 'imagem', 'voltar', 'itens', 'tipo'];

// Limite de cobranças por IP: 5 a cada 15 minutos por instância (ver _limite.js). Configure também o Firewall da Vercel para /api/pix.
const excedeu = criaLimite({janela: 15 * 60000, max: 5});

module.exports = async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  if (req.method === 'GET') {
    const slug = texto(req.query.produto), p = produto(slug);
    if (!p) return res.status(404).json({ok: false});
    const pub = Object.fromEntries(PUBLICOS.filter(k => k in p).map(k => [k, p[k]]));
    return res.status(200).json({ok: true, produto: {slug, ...pub}, ativo: !!token()});
  }
  if (req.method !== 'POST') { res.setHeader('Allow', 'GET, POST'); return res.status(405).json({ok: false}); }
  if (!mesmaOrigem(req)) return res.status(403).json({ok: false});

  let b = req.body;
  if (typeof b === 'string') { try { b = JSON.parse(b); } catch { b = {}; } }
  b = b || {};
  if (b.site) return res.status(400).json({ok: false});

  const slug = limpa(b.produto, 40), prod = produto(slug);
  const pj = b.tipo === 'pj';
  const d = {nome: limpa(b.nome, 120), email: limpa(b.email, 160).toLowerCase(), whatsapp: limpa(b.whatsapp, 20), doc: so(b.doc)};
  const erros = [];
  if (!prod) erros.push('produto');
  if (d.nome.split(/\s+/).filter(w => /\p{L}/u.test(w)).length < (pj ? 1 : 2)) erros.push('nome'); // partes com letra: emoji não conta
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(d.email)) erros.push('email');
  if (so(d.whatsapp).length < 10) erros.push('whatsapp');
  if (!(pj ? cnpjOk(d.doc) : cpfOk(d.doc))) erros.push('doc');
  if (erros.length) return res.status(422).json({ok: false, erro: 'campos', campos: erros});
  if (!token()) { console.error('pix: MP_ACCESS_TOKEN não configurado'); return res.status(503).json({ok: false, erro: 'config'}); }

  // conta só as cobranças de verdade (erro de digitação no formulário não gasta tentativa)
  if (excedeu(req)) { res.setHeader('Retry-After', '900'); return res.status(429).json({ok: false, erro: 'limite'}); }

  const [primeiro, ...resto] = d.nome.split(/\s+/);
  const ref = referencia(slug, d.email);
  // chave do navegador (repetida numa nova tentativa com os mesmos dados) + produto: evita cobrança em dobro
  const chave = /^[0-9a-z-]{16,64}$/i.test(String(b.chave || '')) ? require('crypto').createHash('sha256').update([slug, b.chave, d.email, d.doc, d.nome].join('|')).digest('hex') : uuid(); // dados diferentes = outra cobrança
  const valor = prod.valor.toFixed(2);
  try {
    const p = await mp('/v1/orders', {
      method: 'POST', headers: {'X-Idempotency-Key': chave},
      body: JSON.stringify({
        type: 'online', processing_mode: 'automatic', total_amount: valor, external_reference: ref,
        transactions: {payments: [{amount: valor, payment_method: {id: 'pix', type: 'bank_transfer'}, expiration_time: 'PT30M'}]},
        payer: {email: d.email, first_name: primeiro, last_name: resto.join(' ') || primeiro,
          identification: {type: pj ? 'CNPJ' : 'CPF', number: d.doc}},
      }),
    });
    const pm = ((((p.transactions || {}).payments || [])[0]) || {}).payment_method || {};
    const t = {qr_code: pm.qr_code, qr_code_base64: pm.qr_code_base64};
    if (!t.qr_code) throw new Error('sem qr_code');
    // aguardado: na Vercel, o que não é aguardado pode ser interrompido quando a resposta sai
    await enviar({subject: `Checkout · Pix gerado · ${prod.titulo} · ${d.nome}`, replyTo: d.email, text: [
      'Um Pix foi gerado no checkout (ainda não pago):', '', `Produto: ${prod.titulo} (${brl(prod.valor)})`, `Nome: ${d.nome}`,
      `E-mail: ${d.email}`, `WhatsApp: ${d.whatsapp} (https://wa.me/55${so(d.whatsapp).replace(/^55(?=\d{10,11}$)/, '')})`, `Order: ${p.id}`,
    ].join('\n')}).catch(e => console.error('pix: aviso por e-mail falhou', e.message));
    return res.status(200).json({ok: true, ...resumo(p), expira: new Date(Date.now() + 30 * 60000).toISOString(), qr: t.qr_code, qr64: t.qr_code_base64 || null});
  } catch (e) {
    const pg = (((e.body || {}).data || {}).transactions || {}).payments || [];
    console.error('pix: falha ao criar cobrança', e.message, JSON.stringify((e.body || {}).errors || {}).slice(0, 400),
      'pagamentos:', JSON.stringify(pg.map(x => ({status: x.status, detalhe: x.status_detail, motivo: x.reason || x.error || null}))).slice(0, 600),
      'email-dominio:', d.email.split('@')[1] || '');
    return res.status(502).json({ok: false, erro: 'mp'});
  }
};
