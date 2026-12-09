// Notificações do Mercado Pago. Quando um Pix do checkout é aprovado, envia o acesso ao comprador e avisa a CProject.
// Evento: Order (Mercado Pago). Opcional: MP_WEBHOOK_SECRET (assinatura secreta em Suas integrações > Webhooks) para validar a origem.
const crypto = require('crypto');
const {mp, token, situacao, idOk, emailDaRef, entregaDe, PRODUTOS} = require('./_mp');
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
    const [slug] = String(p.external_reference || '').split('_');
    const prod = PRODUTOS[slug];
    if (!prod || situacao(p) !== 'approved') return res.status(200).json({ok: true});
    const email = (p.payer && p.payer.email) || emailDaRef(p.external_reference);
    const nome = [p.payer && p.payer.first_name, p.payer && p.payer.last_name].filter(Boolean).join(' ');
    const link = entregaDe(prod, p.id) || '';
    const modelo = prod.tipo === 'modelo';
    const tarefas = [enviar({subject: `Venda aprovada · ${prod.titulo} · ${brl(p.total_amount)} · ${nome || email || p.id}`, replyTo: email, text: [
      'Pix aprovado no checkout:', '', `Produto: ${prod.titulo}`, `Valor: ${brl(p.total_amount)}`, `Nome: ${nome || 've o e-mail "Pix gerado"'}`, `E-mail: ${email || 'não identificado (enviar acesso manualmente)'}`,
      'WhatsApp: veja o e-mail "Pix gerado" desta mesma order', `Order: ${p.id}`, link ? `Acesso enviado: ${link}` : 'ATENÇÃO: link de acesso não configurado (enviar manualmente).',
    ].join('\n')})];
    const ola = nome ? `Olá, ${esc(nome.split(' ')[0])}.` : 'Olá!';
    const texto = modelo
      ? `Obrigado pela compra do <b>${esc(prod.titulo)}</b>. Seu arquivo já está liberado: clique no botão abaixo para baixar a planilha. Ela abre no Excel e no Google Sheets, e a aba Como usar explica o passo a passo.`
      : `Obrigado pela compra do <b>${esc(prod.titulo)}</b>. Seu acesso já está liberado: é só clicar no botão abaixo e carregar a sua planilha.`;
    const extra = modelo ? '<p style="margin:0 0 12px;font-size:14px;color:#555">Quer transformar a planilha preenchida em painel com insights escritos e modo apresentação? Conheça o Lab Data: https://cproject.com.br/lab-data/</p>' : '';
    if (email) tarefas.push(enviar({to: email, replyTo: process.env.CONTACT_TO || 'contato@cproject.com.br', subject: modelo ? `Seu ${prod.titulo} está pronto para baixar` : `Seu acesso ao ${prod.titulo} está liberado`, html: `<div style="font-family:Arial,Helvetica,sans-serif;max-width:560px;margin:0 auto;padding:24px;color:#1D131E;line-height:1.55">
<h2 style="margin:0 0 12px;color:#3B286F">Pagamento confirmado!</h2>
<p style="margin:0 0 12px">${ola} ${texto}</p>
<p style="margin:20px 0"><a href="${esc(link)}" style="display:inline-block;background:#3B286F;color:#ffffff;padding:14px 26px;border-radius:999px;text-decoration:none;font-weight:bold">${modelo ? 'Baixar a planilha' : 'Acessar o dashboard'}</a></p>
<p style="margin:0 0 12px;font-size:14px;color:#555">Guarde este e-mail ou salve o link nos favoritos: ${esc(link)}</p>
${extra}<p style="margin:0 0 12px;font-size:14px;color:#555">Ficou com alguma dúvida? Responda este e-mail ou chame no WhatsApp +55 (11) 99754-6685.</p>
<p style="margin:16px 0 0">Equipe CProject Lab</p></div>`}));
    const r = await Promise.allSettled(tarefas);
    r.forEach((x, i) => { if (x.status === 'rejected') console.error('mp-webhook: e-mail', i ? 'comprador' : 'aviso', 'falhou:', x.reason && x.reason.message); });
    console.log('mp-webhook: aprovado', p.id, 'e-mail comprador:', email ? 'enviado' : 'sem e-mail');
    return res.status(200).json({ok: true});
  } catch (e) {
    console.error('mp-webhook:', e.message);
    return res.status(500).json({ok: false}); // o Mercado Pago tenta de novo
  }
};
