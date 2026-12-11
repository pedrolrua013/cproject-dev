// Link de acesso por compra. Produtos com `licenca: true` recebem no link uma assinatura ECDSA P-256 do pedido;
// o app confere com a chave pública e só abre para quem tem um link assinado.
// Variável (Vercel > Settings > Environment Variables): LICENCA_CHAVE = chave privada PEM (nunca vai para o navegador).
// O conteúdo assinado é só {produto, pedido}: o mesmo pedido sempre gera o mesmo conteúdo, então qualquer link que vazar
// mostra de qual pedido saiu (a assinatura ECDSA muda a cada geração, o pedido não).
// Reembolso ou link vazado: coloque o número do pedido no revogados.json do app e publique o app.
const crypto = require('crypto');
const b64u = b => Buffer.from(b).toString('base64url');

function assina(slug, pedido) {
  const pem = process.env.LICENCA_CHAVE;
  if (!pem) return null;
  const dados = b64u(JSON.stringify({p: slug, o: String(pedido)}));
  const sig = crypto.sign('sha256', Buffer.from(dados), {key: pem.replace(/\\n/g, '\n'), dsaEncoding: 'ieee-p1363'});
  return dados + '.' + b64u(sig);
}

// Devolve o link de entrega do pedido, ou null se não houver como entregar (o e-mail interno avisa para enviar à mão).
function linkEntrega(slug, prod, pedido) {
  const base = process.env[prod.entregaEnv] || prod.entrega || '';
  if (!base) return null;
  if (!prod.licenca) return base;
  try {
    const t = assina(slug, pedido);
    if (!t) console.error('licenca: LICENCA_CHAVE não configurada; o acesso de', slug, 'precisa ser enviado à mão');
    return t ? `${base.split('#')[0]}#acesso=${t}` : null;
  } catch (e) {
    console.error('licenca: falha ao assinar', e.message);
    return null;
  }
}

module.exports = {linkEntrega, assina};
