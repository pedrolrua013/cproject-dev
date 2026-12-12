// Consulta a situação de uma order Pix criada pelo checkout (o navegador pergunta a cada poucos segundos).
const {mp, token, resumo, idOk, produto, texto, slugDaRef, mesmaOrigem} = require('./_mp');

module.exports = async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  if (!mesmaOrigem(req)) return res.status(403).json({ok: false}); // a página do checkout manda Referer do próprio site
  const id = texto(req.query.id);
  if (!idOk(id)) return res.status(400).json({ok: false});
  if (!token()) return res.status(503).json({ok: false, erro: 'config'});
  try {
    const o = await mp(`/v1/orders/${encodeURIComponent(id)}`);
    if (!produto(slugDaRef(o.external_reference))) return res.status(404).json({ok: false});
    return res.status(200).json({ok: true, ...resumo(o)});
  } catch (e) {
    return res.status(e.status === 404 ? 404 : 502).json({ok: false});
  }
};
