// Download dos modelos de planilha pagos. Só entrega o arquivo de uma order Pix aprovada no Mercado Pago.
// Uso: /api/template?o=<id da order> (link enviado no e-mail e mostrado no checkout depois do pagamento).
const fs = require('fs');
const path = require('path');
const {mp, token, situacao, idOk, produto, slugDaRef, valorOk} = require('./_mp');
const {criaLimite} = require('./_limite');
const excedeu = criaLimite({janela: 3600000, max: 30}); // 30 downloads por hora por IP: barra quem tenta números de pedido

const pagina = (res, status, titulo, texto) => res.status(status).setHeader('Content-Type', 'text/html; charset=utf-8').send(`<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>${titulo} · CProject Lab</title></head>
<body style="font-family:Arial,Helvetica,sans-serif;background:#1D131E;color:#F7F4FA;display:grid;place-items:center;min-height:100vh;margin:0;padding:24px"><div style="max-width:520px;text-align:center"><h1 style="font-size:24px">${titulo}</h1><p style="color:#D9CFE5;line-height:1.55">${texto}</p>
<p><a href="https://wa.me/5511997546685" style="display:inline-block;background:#5A3FA6;color:#fff;padding:12px 22px;border-radius:999px;text-decoration:none">Falar no WhatsApp</a></p></div></body></html>`);

module.exports = async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  res.setHeader('X-Robots-Tag', 'noindex, nofollow');
  if (req.method !== 'GET' && req.method !== 'HEAD') { res.setHeader('Allow', 'GET'); return pagina(res, 405, 'Link inválido', 'Abra o link do e-mail de confirmação da compra.'); }
  if (excedeu(req)) return pagina(res, 429, 'Muitas tentativas', 'Espere alguns minutos e abra o link do e-mail de novo.');
  const id = String(req.query.o || '');
  if (!idOk(id)) return pagina(res, 400, 'Link inválido', 'Confira o link do e-mail de confirmação da compra.');
  if (!token()) return pagina(res, 503, 'Download indisponível', 'Tente de novo em alguns minutos ou fale com a gente.');
  try {
    const o = await mp(`/v1/orders/${encodeURIComponent(id)}`);
    const prod = produto(slugDaRef(o.external_reference));
    if (!prod || !prod.arquivo) return pagina(res, 404, 'Compra não encontrada', 'Não achamos um modelo de planilha nesta compra.');
    if (situacao(o) !== 'approved') return pagina(res, 402, 'Pagamento ainda não aprovado', 'Assim que o Pix for aprovado, o download é liberado neste mesmo link.');
    if (!valorOk(o, prod)) return pagina(res, 402, 'Pagamento não confere', 'O valor pago não confere com o produto. Fale com a gente pelo WhatsApp.');
    const arq = path.join(__dirname, '_arquivos', path.basename(prod.arquivo));
    const dados = fs.readFileSync(arq);
    const tipo = arq.endsWith('.zip') ? 'application/zip' : 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet';
    res.setHeader('Content-Type', tipo);
    res.setHeader('Content-Disposition', `attachment; filename="${path.basename(prod.arquivo)}"`);
    res.setHeader('Content-Length', dados.length);
    console.log('template: download', slugDaRef(o.external_reference), o.id);
    return res.status(200).send(dados);
  } catch (e) {
    console.error('template:', e.message);
    return pagina(res, e.status === 404 ? 404 : 502, 'Não foi possível baixar agora', 'Tente de novo em alguns minutos ou fale com a gente pelo WhatsApp.');
  }
};
