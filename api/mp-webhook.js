// Notificações do Mercado Pago. Quando um Pix do checkout é aprovado, envia o acesso ao comprador e avisa a CProject.
// Evento: Order (Mercado Pago). Em produção é obrigatório MP_WEBHOOK_SECRET (assinatura secreta em Suas integrações > Webhooks):
// sem ela o aviso é recusado. Com a assinatura, só vale aviso assinado e recente (10 min). Fora de produção, para testar sem a
// assinatura é preciso ligar MP_WEBHOOK_TEST=1, e aí o e-mail ao comprador só sai para pedido criado nas últimas 3 horas.
const crypto = require('crypto');
const {mp, token, situacao, idOk, emailDaRef, entregaDe, produto, texto, slugDaRef, valorOk} = require('./_mp');
const VALIDADE_AVISO = 10 * 60000, PEDIDO_RECENTE = 3 * 3600000, JA_ENTREGUE = 30 * 60000;
// Pedidos já entregues nesta instância do servidor: um aviso repetido (inclusive as novas tentativas do Mercado Pago) não reenvia e-mails.
// Vale por instância; entre instâncias diferentes ainda pode sair um e-mail repetido.
const entregues = new Map();
// aviso interno já enviado: numa nova tentativa (porque só o e-mail do comprador falhou) não sai de novo
const avisados = new Map();
const {enviar} = require('./_smtp');

const brl = v => Number(v).toLocaleString('pt-BR', {style: 'currency', currency: 'BRL'});
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));

function assinaturaOk(req, dataId) {
  const segredo = process.env.MP_WEBHOOK_SECRET;
  if (!segredo) {
    if (process.env.VERCEL_ENV !== 'production' && process.env.MP_WEBHOOK_TEST === '1') return true;
    console.error('mp-webhook: MP_WEBHOOK_SECRET não configurado; aviso recusado (configure a assinatura secreta do webhook)');
    return false;
  }
  const sig = texto(req.headers['x-signature']), rid = texto(req.headers['x-request-id']);
  const partes = Object.fromEntries(sig.split(',').map(p => p.trim().split('=')));
  if (!partes.ts || !partes.v1) return false;
  const ts = Number(partes.ts), ms = ts < 1e12 ? ts * 1000 : ts; // o Mercado Pago manda em segundos ou milissegundos
  if (!Number.isFinite(ms) || Math.abs(Date.now() - ms) > VALIDADE_AVISO) return false;
  const manifesto = `id:${String(dataId).toLowerCase()};request-id:${rid};ts:${partes.ts};`;
  const h = crypto.createHmac('sha256', segredo).update(manifesto).digest('hex');
  try { return crypto.timingSafeEqual(Buffer.from(h), Buffer.from(partes.v1)); } catch { return false; }
}

module.exports = async (req, res) => {
  if (req.method !== 'POST') return res.status(200).json({ok: true});
  let b = req.body;
  if (typeof b === 'string') { try { b = JSON.parse(b); } catch { b = {}; } }
  b = b || {};
  const id = texto(req.query['data.id']) || texto(b.data && b.data.id);
  const tipo = b.type || req.query.type;
  if (tipo !== 'order' || !idOk(id)) return res.status(200).json({ok: true});
  // avisa só na notificação de order processada, para não enviar o acesso duas vezes
  if (b.action && b.action !== 'order.processed') return res.status(200).json({ok: true});
  if (!assinaturaOk(req, id)) return res.status(401).json({ok: false});
  if (!token()) return res.status(503).json({ok: false});

  try {
    const p = await mp(`/v1/orders/${encodeURIComponent(id)}`); // a fonte da verdade é sempre a API, nunca o corpo da notificação
    const slug = slugDaRef(p.external_reference);
    const prod = produto(slug);
    if (!prod || situacao(p) !== 'approved') return res.status(200).json({ok: true});
    if (!valorOk(p, prod)) { console.warn('mp-webhook: valor abaixo do catálogo, entrega bloqueada', p.id, p.total_amount); return res.status(200).json({ok: true}); }
    const criado = Date.parse(p.created_date || p.date_created || '');
    if (!process.env.MP_WEBHOOK_SECRET && !(Number.isFinite(criado) && Date.now() - criado <= PEDIDO_RECENTE)) {
      console.warn('mp-webhook: aviso sem assinatura de pedido antigo ou sem data ignorado (configure MP_WEBHOOK_SECRET)', p.id);
      return res.status(200).json({ok: true});
    }
    const agora = Date.now();
    for (const [k, t] of entregues) if (agora - t > JA_ENTREGUE) entregues.delete(k);
    if (entregues.has(p.id)) return res.status(200).json({ok: true, repetido: true});
    entregues.set(p.id, agora);
    const email = (p.payer && p.payer.email) || emailDaRef(p.external_reference);
    const nome = [p.payer && p.payer.first_name, p.payer && p.payer.last_name].filter(Boolean).join(' ');
    const link = entregaDe(slug, prod, p.id) || '';
    const semLink = !link; // sem chave ou URL configurada: o comprador recebe a confirmação e a CProject envia o link à mão
    const modelo = prod.tipo === 'modelo';
    const jaAvisou = avisados.has(p.id);
    const tarefas = [jaAvisou ? Promise.resolve(true) : enviar({subject: `Venda aprovada · ${prod.titulo} · ${brl(p.total_amount)} · ${nome || email || p.id}`, replyTo: email, text: [
      'Pix aprovado no checkout:', '', `Produto: ${prod.titulo}`, `Valor: ${brl(p.total_amount)}`, `Nome: ${nome || 've o e-mail "Pix gerado"'}`, `E-mail: ${email || 'não identificado (enviar acesso manualmente)'}`,
      'WhatsApp: veja o e-mail "Pix gerado" desta mesma order', `Order: ${p.id}`, link ? `Acesso enviado: ${link}` : 'ATENÇÃO: link de acesso não configurado (enviar manualmente).',
    ].join('\n')})];
    const ola = nome ? `Olá, ${esc(nome.split(' ')[0])}.` : 'Olá!';
    if (email && semLink) tarefas.push(enviar({to: email, replyTo: process.env.CONTACT_TO || 'contato@cproject.com.br', subject: `Pagamento confirmado · ${prod.titulo}`, html: `<div style="font-family:Arial,Helvetica,sans-serif;max-width:560px;margin:0 auto;padding:24px;color:#1D131E;line-height:1.55">
<h2 style="margin:0 0 12px;color:#3B286F">Pagamento confirmado!</h2>
<p style="margin:0 0 12px">${ola} Obrigado pela compra do <b>${esc(prod.titulo)}</b>. Seu link de acesso será enviado por este e-mail em até 1 hora (em horário comercial).</p>
<p style="margin:0 0 12px;font-size:14px;color:#555">Se precisar antes, responda este e-mail ou chame no WhatsApp +55 (11) 99754-6685 informando o pedido ${esc(p.id)}.</p>
<p style="margin:16px 0 0">Equipe CProject Lab</p></div>`}));
    const corpo = modelo
      ? `Obrigado pela compra do <b>${esc(prod.titulo)}</b>. Seu arquivo já está liberado: clique no botão abaixo para baixar a planilha. Ela abre no Excel e no Google Sheets, e a aba Como usar explica o passo a passo.`
      : `Obrigado pela compra do <b>${esc(prod.titulo)}</b>. Seu acesso já está liberado: é só clicar no botão abaixo e ${esc(prod.proximoPasso || 'começar a usar')}.`;
    const extra = modelo ? '<p style="margin:0 0 12px;font-size:14px;color:#555">Quer transformar a planilha preenchida em painel com insights escritos e modo apresentação? Conheça o Lab Data: https://cproject.com.br/lab-data/</p>' : '';
    if (email && !semLink) tarefas.push(enviar({to: email, replyTo: process.env.CONTACT_TO || 'contato@cproject.com.br', subject: modelo ? `Seu ${prod.titulo} está pronto para baixar` : `Seu acesso ao ${prod.titulo} está liberado`, html: `<div style="font-family:Arial,Helvetica,sans-serif;max-width:560px;margin:0 auto;padding:24px;color:#1D131E;line-height:1.55">
<h2 style="margin:0 0 12px;color:#3B286F">Pagamento confirmado!</h2>
<p style="margin:0 0 12px">${ola} ${corpo}</p>
<p style="margin:20px 0"><a href="${esc(link)}" style="display:inline-block;background:#3B286F;color:#ffffff;padding:14px 26px;border-radius:999px;text-decoration:none;font-weight:bold">${modelo ? 'Baixar a planilha' : esc(prod.botao || 'Acessar agora')}</a></p>
<p style="margin:0 0 12px;font-size:14px;color:#555">Guarde este e-mail ou salve o link nos favoritos: ${esc(link)}</p>
${extra}<p style="margin:0 0 12px;font-size:14px;color:#555">Ficou com alguma dúvida? Responda este e-mail ou chame no WhatsApp +55 (11) 99754-6685.</p>
<p style="margin:16px 0 0">Equipe CProject Lab</p></div>`}));
    const r = await Promise.allSettled(tarefas);
    // enviar() devolve false quando o SMTP não está configurado: conta como falha, para não registrar "enviado" sem ter enviado
    const falhou = r.map(x => x.status === 'rejected' || x.value === false);
    r.forEach((x, i) => { if (falhou[i]) console.error('mp-webhook: e-mail', i ? 'comprador' : 'aviso', 'não saiu:', x.status === 'rejected' ? x.reason && x.reason.message : 'SMTP não configurado'); });
    if (!falhou[0]) avisados.set(p.id, agora);
    for (const [k, t] of avisados) if (agora - t > JA_ENTREGUE) avisados.delete(k);
    if (falhou.some(Boolean)) {
      entregues.delete(p.id); // a próxima tentativa do Mercado Pago reenvia
      return res.status(500).json({ok: false});
    }
    console.log('mp-webhook: aprovado', p.id, 'e-mail comprador:', email ? 'enviado' : 'sem e-mail');
    return res.status(200).json({ok: true});
  } catch (e) {
    entregues.delete(id);
    console.error('mp-webhook:', e.message);
    return res.status(500).json({ok: false}); // o Mercado Pago tenta de novo
  }
};
