// Checkout Pix: GET ?produto=slug devolve os dados públicos do produto; POST cria a cobrança Pix no Mercado Pago.
// Variáveis (Vercel > Settings > Environment Variables): MP_ACCESS_TOKEN (obrigatória), LAB_DATA_URL (link de acesso entregue).
const {mp, token, cpfOk, cnpjOk, so, resumo, expiraEm, uuid, PRODUTOS} = require('./_mp');
const {enviar} = require('./_smtp');

const limpa = (v, max) => String(v ?? '').replace(/[\u0000-\u001F<>]/g, '').trim().slice(0, max);
const brl = v => v.toLocaleString('pt-BR', {style: 'currency', currency: 'BRL'});

module.exports = async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  if (req.method === 'GET') {
    const p = PRODUTOS[String(req.query.produto || '')];
    if (!p) return res.status(404).json({ok: false});
    const {entregaEnv, ...pub} = p;
    return res.status(200).json({ok: true, produto: {slug: req.query.produto, ...pub}, ativo: !!token()});
  }
  if (req.method !== 'POST') { res.setHeader('Allow', 'GET, POST'); return res.status(405).json({ok: false}); }
  const origem = req.headers.origin;
  try { if (origem && new URL(origem).host !== (req.headers.host || '')) return res.status(403).json({ok: false}); }
  catch { return res.status(403).json({ok: false}); }

  let b = req.body;
  if (typeof b === 'string') { try { b = JSON.parse(b); } catch { b = {}; } }
  b = b || {};
  if (b.site) return res.status(400).json({ok: false});

  const slug = limpa(b.produto, 40), prod = PRODUTOS[slug];
  const pj = b.tipo === 'pj';
  const d = {nome: limpa(b.nome, 120), email: limpa(b.email, 160).toLowerCase(), whatsapp: limpa(b.whatsapp, 20), doc: so(b.doc)};
  const erros = [];
  if (!prod) erros.push('produto');
  if (d.nome.split(/\s+/).filter(Boolean).length < (pj ? 1 : 2)) erros.push('nome');
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(d.email)) erros.push('email');
  if (so(d.whatsapp).length < 10) erros.push('whatsapp');
  if (!(pj ? cnpjOk(d.doc) : cpfOk(d.doc))) erros.push('doc');
  if (erros.length) return res.status(422).json({ok: false, erro: 'campos', campos: erros});
  if (!token()) { console.error('pix: MP_ACCESS_TOKEN não configurado'); return res.status(503).json({ok: false, erro: 'config'}); }

  const [primeiro, ...resto] = d.nome.split(/\s+/);
  const host = req.headers.host && !/localhost|vercel\.app/.test(req.headers.host) ? `https://${req.headers.host}` : 'https://cproject.com.br';
  const ref = `${slug}:${uuid()}`;
  try {
    const p = await mp('/v1/payments', {
      method: 'POST', headers: {'X-Idempotency-Key': uuid()},
      body: JSON.stringify({
        transaction_amount: prod.valor, description: prod.titulo, payment_method_id: 'pix',
        external_reference: ref, notification_url: `${host}/api/mp-webhook/`, date_of_expiration: expiraEm(30),
        statement_descriptor: 'CPROJECT',
        payer: {email: d.email, first_name: primeiro, last_name: resto.join(' ') || primeiro,
          identification: {type: pj ? 'CNPJ' : 'CPF', number: d.doc}},
        metadata: {produto: slug, whatsapp: so(d.whatsapp), nome: d.nome},
        additional_info: {items: [{id: slug, title: prod.titulo, description: prod.descricao, quantity: 1, unit_price: prod.valor, category_id: 'services'}]},
      }),
    });
    const t = (p.point_of_interaction || {}).transaction_data || {};
    if (!t.qr_code) throw new Error('sem qr_code');
    enviar({subject: `Checkout · Pix gerado · ${prod.titulo} · ${d.nome}`, replyTo: d.email, text: [
      'Um Pix foi gerado no checkout (ainda não pago):', '', `Produto: ${prod.titulo} (${brl(prod.valor)})`, `Nome: ${d.nome}`,
      `E-mail: ${d.email}`, `WhatsApp: ${d.whatsapp} (https://wa.me/55${so(d.whatsapp).replace(/^55(?=\d{10,11}$)/, '')})`, `Pagamento: ${p.id}`,
    ].join('\n')}).catch(e => console.error('pix: aviso por e-mail falhou', e.message));
    return res.status(200).json({ok: true, ...resumo(p), qr: t.qr_code, qr64: t.qr_code_base64 || null});
  } catch (e) {
    console.error('pix: falha ao criar cobrança', e.message, JSON.stringify(e.body || {}).slice(0, 500));
    return res.status(502).json({ok: false, erro: 'mp'});
  }
};
