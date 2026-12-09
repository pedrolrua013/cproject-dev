// Consulta o status de uma cobrança Pix criada pelo checkout (o navegador pergunta a cada poucos segundos).
const {mp, token, resumo, PRODUTOS} = require('./_mp');

module.exports = async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  const id = String(req.query.id || '');
  if (!/^\d{6,20}$/.test(id)) return res.status(400).json({ok: false});
  if (!token()) return res.status(503).json({ok: false, erro: 'config'});
  try {
    const p = await mp(`/v1/payments/${id}`);
    const [slug] = String(p.external_reference || '').split(':');
    if (!PRODUTOS[slug] || p.payment_method_id !== 'pix') return res.status(404).json({ok: false});
    return res.status(200).json({ok: true, ...resumo(p)});
  } catch (e) {
    return res.status(e.status === 404 ? 404 : 502).json({ok: false});
  }
};
