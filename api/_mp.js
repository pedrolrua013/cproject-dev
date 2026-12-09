// Chamadas à API do Mercado Pago e validações compartilhadas do checkout.
const crypto = require('crypto');
const PRODUTOS = require('./_produtos');

const API = 'https://api.mercadopago.com';
const token = () => process.env.MP_ACCESS_TOKEN || '';

async function mp(caminho, opts = {}) {
  const r = await fetch(API + caminho, {...opts, headers: {Authorization: `Bearer ${token()}`, 'Content-Type': 'application/json', ...(opts.headers || {})}});
  const j = await r.json().catch(() => ({}));
  if (!r.ok) { const e = new Error(`MP ${r.status}: ${j.message || j.error || ''}`); e.status = r.status; e.body = j; throw e; }
  return j;
}

const so = v => String(v ?? '').replace(/\D/g, '');
function cpfOk(c) {
  c = so(c); if (c.length !== 11 || /^(\d)\1{10}$/.test(c)) return false;
  for (const n of [9, 10]) { let s = 0; for (let i = 0; i < n; i++) s += +c[i] * (n + 1 - i); if ((s * 10 % 11) % 10 !== +c[n]) return false; }
  return true;
}
function cnpjOk(c) {
  c = so(c); if (c.length !== 14 || /^(\d)\1{13}$/.test(c)) return false;
  const dv = n => { const p = n === 12 ? [5,4,3,2,9,8,7,6,5,4,3,2] : [6,5,4,3,2,9,8,7,6,5,4,3,2]; const s = p.reduce((a, w, i) => a + +c[i] * w, 0); const r = s % 11; return r < 2 ? 0 : 11 - r; };
  return dv(12) === +c[12] && dv(13) === +c[13];
}

// Situação simplificada de uma order para o navegador: approved, pending ou expired.
function situacao(o) {
  const pg = ((o.transactions || {}).payments || [])[0] || {};
  if (o.status === 'processed' && (o.status_detail === 'accredited' || pg.status_detail === 'accredited')) return 'approved';
  if (['canceled', 'cancelled', 'expired', 'failed', 'refunded', 'charged_back'].includes(o.status) || o.status_detail === 'expired') return 'expired';
  return 'pending';
}

// Link de entrega de um produto aprovado: modelos de planilha saem pela /api/template, que confere a order de novo.
const SITE = process.env.SITE_URL || 'https://cproject.com.br';
function entregaDe(prod, orderId) {
  if (!prod) return null;
  if (prod.arquivo) return `${SITE}/api/template?o=${encodeURIComponent(orderId)}`;
  return process.env[prod.entregaEnv] || prod.entrega || null;
}

// Resumo público de uma order: nunca devolve dados do comprador.
function resumo(o) {
  const [slug] = String(o.external_reference || '').split('_');
  const prod = PRODUTOS[slug];
  const status = situacao(o);
  return {
    id: o.id, status, produto: slug, valor: Number(o.total_amount),
    entrega: status === 'approved' ? entregaDe(prod, o.id) : null,
  };
}

const idOk = id => /^[A-Za-z0-9]{6,40}$/.test(String(id || ''));
const uuid = () => crypto.randomUUID();

// O GET /v1/orders não devolve o e-mail do comprador, então ele vai codificado na external_reference.
// Padrão aceito pelo Mercado Pago: letras, números, - e _ (até 64). Formato: <slug>__<email codificado>.
const ESC = {'_': '_u', '.': '_d', '@': '_a', '+': '_p'};
function codificaEmail(e) {
  return [...String(e)].map(c => /[A-Za-z0-9-]/.test(c) ? c : ESC[c] || '_x' + c.charCodeAt(0).toString(16).padStart(2, '0')).join('');
}
function decodificaEmail(s) {
  const inv = Object.fromEntries(Object.entries(ESC).map(([k, v]) => [v[1], k]));
  return String(s || '').replace(/_(x[0-9a-f]{2}|[udap])/g, (m, g) => g[0] === 'x' ? String.fromCharCode(parseInt(g.slice(1), 16)) : inv[g]);
}
function referencia(slug, email) {
  const r = `${slug}__${codificaEmail(email)}`;
  return r.length <= 64 ? r : `${slug}_${uuid().replace(/-/g, '')}`;
}
function emailDaRef(ref) {
  const i = String(ref || '').indexOf('__');
  return i < 0 ? '' : decodificaEmail(ref.slice(i + 2));
}
module.exports = {mp, token, entregaDe, cpfOk, cnpjOk, so, resumo, situacao, idOk, uuid, referencia, emailDaRef, PRODUTOS};
