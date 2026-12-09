// Notificações do Mercado Pago. Quando um Pix do checkout é aprovado, envia o acesso ao comprador e avisa a CProject.
// Evento: Order (Mercado Pago). Opcional: MP_WEBHOOK_SECRET (assinatura secreta em Suas integrações > Webhooks) para validar a origem.
const crypto = require('crypto');
const {mp, token, situacao, idOk, PRODUTOS} = require('./_mp');
const {enviar} = require('./_smtp');

const brl = v => Number(v).toLocaleString('pt-BR', {style: 'currency', currency: 'BRL'});
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));

function assinaturaOk(req, dataId) {
  const segredo = process.env.MP_WEBHOOK_SECRET;
  if (!segredo) return true;
  const sig = String(req.headers['x-signature'] || ''), rid = String(req.headers['x-request-id'] || '');
  const partes = Object.fromEntries(sig.split(',').map(p => p.trim().split('=')));
  if (!partes.ts || !partes.v1) return false;
  const manifesto = `id:${String(dataId).toLowerCase()};request-id:${rid};ts:${partes.ts};`;
  const h = crypto.createHmac('sha256', segredo).update(manifesto).digest('hex');
  try { return crypto.timingSafeEqual(Buffer.from(h), Buffer.from(partes.v1)); } catch { return false; }
}

module.exports = async (req, res) => {
  if (req.method !== 'POST') return res.status(200).json({ok: true});
  let b = req.body;
  if (typeof b === 'string') { try { b = JSON.parse(b); } catch { b = {}; } }
  b = b || {};
  const id = String(req.query['data.id'] || (b.data && b.data.id) || '');
  const tipo = b.type || req.query.type;
  if (tipo !== 'order' || !idOk(id)) return res.status(200).json({ok: true});
  // avisa só na notificação de order processada, para não enviar o acesso duas vezes
  if (b.action && b.action !== 'order.processed') return res.status(200).json({ok: true});
  if (!assinaturaOk(req, id)) return res.status(401).json({ok: false});
  if (!token()) return res.status(503).json({ok: false});

  try {
    const p = await mp(`/v1/orders/${encodeURIComponent(id)}`); // a fonte da verdade é sempre a API, nunca o corpo da notificação
    const [slug] = String(p.external_reference || '').split(':');
    const prod = PRODUTOS[slug];
    if (!prod || situacao(p) !== 'approved') return res.status(200).json({ok: true});
    const email = (p.payer && p.payer.email) || '';
    const nome = [p.payer && p.payer.first_name, p.payer && p.payer.last_name].filter(Boolean).join(' ') || 'cliente';
    const link = process.env[prod.entregaEnv] || '';
    const tarefas = [enviar({subject: `Venda aprovada · ${prod.titulo} · ${brl(p.total_amount)} · ${nome}`, replyTo: email, text: [
      'Pix aprovado no checkout:', '', `Produto: ${prod.titulo}`, `Valor: ${brl(p.total_amount)}`, `Nome: ${nome}`, `E-mail: ${email}`,
      'WhatsApp: veja o e-mail "Pix gerado" desta mesma order', `Order: ${p.id}`, link ? `Acesso enviado: ${link}` : 'ATENÇÃO: link de acesso não configurado (enviar manualmente).',
    ].join('\n')})];
    if (email) tarefas.push(enviar({to: email, subject: `Seu acesso ao ${prod.titulo}`, html: `<div style="font-family:Arial,sans-serif;max-width:560px;margin:auto;color:#1D131E">
<h2 style="color:#3B286F">Pagamento confirmado!</h2><p>Olá, ${esc(nome.split(' ')[0])}. Recebemos seu Pix de <b>${brl(p.total_amount)}</b> pelo <b>${esc(prod.titulo)}</b>.</p>
${link ? `<p><a href="${esc(link)}" style="display:inline-block;background:#3B286F;color:#fff;padding:14px 24px;border-radius:999px;text-decoration:none;font-weight:bold">Acessar o ${esc(prod.titulo)}</a></p><p style="font-size:13px;color:#555">Se o botão não abrir, copie este link: ${esc(link)}</p>` : '<p>Em instantes nossa equipe envia o seu acesso pelo WhatsApp.</p>'}
<p>Qualquer dúvida, é só responder este e-mail ou chamar no WhatsApp +55 (11) 99754-6685.</p><p>Equipe CProject Lab</p></div>`}));
    await Promise.allSettled(tarefas);
    return res.status(200).json({ok: true});
  } catch (e) {
    console.error('mp-webhook:', e.message);
    return res.status(500).json({ok: false}); // o Mercado Pago tenta de novo
  }
};
