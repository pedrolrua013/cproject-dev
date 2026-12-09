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

// Resumo público de um pagamento: nunca devolve dados do comprador.
function resumo(p) {
  const [slug] = String(p.external_reference || '').split(':');
  const prod = PRODUTOS[slug];
  const aprovado = p.status === 'approved';
  return {
    id: p.id, status: p.status, produto: slug, valor: p.transaction_amount,
    expira: p.date_of_expiration || null,
    entrega: aprovado && prod ? (process.env[prod.entregaEnv] || null) : null,
  };
}

// Data no formato que o Mercado Pago aceita: 2026-12-09T12:30:00.000-03:00
function expiraEm(min) {
  const d = new Date(Date.now() + min * 60000 - 3 * 3600000);
  return d.toISOString().replace('Z', '-03:00');
}

const uuid = () => crypto.randomUUID();
module.exports = {mp, token, cpfOk, cnpjOk, so, resumo, expiraEm, uuid, PRODUTOS};
