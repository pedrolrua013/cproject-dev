// Consulta a situação de uma order Pix criada pelo checkout (o navegador pergunta a cada poucos segundos).
const {mp, token, resumo, idOk, PRODUTOS} = require('./_mp');

module.exports = async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  const id = String(req.query.id || '');
  if (!idOk(id)) return res.status(400).json({ok: false});
  if (!token()) return res.status(503).json({ok: false, erro: 'config'});
  try {
    const o = await mp(`/v1/orders/${encodeURIComponent(id)}`);
    const [slug] = String(o.external_reference || '').split('_');
    if (!PRODUTOS[slug]) return res.status(404).json({ok: false});
    return res.status(200).json({ok: true, ...resumo(o)});
  } catch (e) {
    return res.status(e.status === 404 ? 404 : 502).json({ok: false});
  }
};
