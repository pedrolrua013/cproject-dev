// Consulta a situação de uma order Pix criada pelo checkout (o navegador pergunta a cada poucos segundos).
const {mp, token, resumo, idOk, produto, texto, slugDaRef, mesmaOrigem} = require('./_mp');
const {criaLimite} = require('./_limite');
// O link de entrega só volta aqui nos 2 primeiros dias (a tela do checkout); depois disso ele fica só no e-mail do comprador,
// para que o número do pedido sozinho não sirva de senha.
const LINK_NA_TELA = 2 * 86400000;
const excedeu = criaLimite({janela: 15 * 60000, max: 400}); // o checkout consulta a cada 4–8 s

module.exports = async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  if (req.method !== 'GET') { res.setHeader('Allow', 'GET'); return res.status(405).json({ok: false}); }
  if (!mesmaOrigem(req)) return res.status(403).json({ok: false}); // a página do checkout manda Referer do próprio site
  const id = texto(req.query.id);
  if (!idOk(id)) return res.status(400).json({ok: false});
  if (!token()) return res.status(503).json({ok: false, erro: 'config'});
  if (excedeu(req)) { res.setHeader('Retry-After', '900'); return res.status(429).json({ok: false, erro: 'limite'}); }
  try {
    const o = await mp(`/v1/orders/${encodeURIComponent(id)}`);
    if (!produto(slugDaRef(o.external_reference))) return res.status(404).json({ok: false});
    const r = resumo(o), criado = Date.parse(o.created_date || o.date_created || '');
    if (r.entrega && !(Date.now() - criado < LINK_NA_TELA)) r.entrega = null;
    return res.status(200).json({ok: true, ...r});
  } catch (e) {
    return res.status(e.status === 404 ? 404 : 502).json({ok: false});
  }
};
