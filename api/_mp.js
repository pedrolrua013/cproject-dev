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

// Resumo público de uma order: nunca devolve dados do comprador.
function resumo(o) {
  const [slug] = String(o.external_reference || '').split('_');
  const prod = PRODUTOS[slug];
  const status = situacao(o);
  return {
    id: o.id, status, produto: slug, valor: Number(o.total_amount),
    entrega: status === 'approved' && prod ? (process.env[prod.entregaEnv] || prod.entrega || null) : null,
  };
}

const idOk = id => /^[A-Za-z0-9]{6,40}$/.test(String(id || ''));
const uuid = () => crypto.randomUUID();
module.exports = {mp, token, cpfOk, cnpjOk, so, resumo, situacao, idOk, uuid, PRODUTOS};
