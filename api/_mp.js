// Chamadas à API do Mercado Pago e validações compartilhadas do checkout.
const crypto = require('crypto');
const PRODUTOS = require('./_produtos');
const {linkEntrega} = require('./_licenca');

const API = 'https://api.mercadopago.com';
// Só aceita produtos do catálogo: "constructor", "__proto__" e afins não existem aqui.
// Entrada vinda da internet: só texto (ou número) vira texto; objeto, lista ou {toString:null} vira vazio, sem derrubar a função.
const texto = v => typeof v === 'string' ? v : (typeof v === 'number' && Number.isFinite(v)) ? String(v) : '';
const slugDaRef = ref => texto(ref).split('_')[0];
// Pedido vindo das páginas do próprio site (Origin num POST; Referer num GET). Barra outros sites no navegador;
// um script pode forjar esses cabeçalhos, então isto não é autenticação (o limite por IP e o firewall da Vercel cuidam disso).
function mesmaOrigem(req) {
  const host = req.headers.host || '';
  for (const h of [req.headers.origin, req.headers.referer]) { if (!h) continue; try { return new URL(h).host === host; } catch { return false; } }
  return false;
}
const produto = slug => (typeof slug === 'string' && Object.prototype.hasOwnProperty.call(PRODUTOS, slug)) ? PRODUTOS[slug] : null;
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

// Link de entrega de um produto aprovado: modelos de planilha saem pela /api/template, que confere a order de novo;
// os demais usam o link do catálogo (assinado por pedido quando o produto tem `licenca`).
const SITE = process.env.SITE_URL || 'https://cproject.com.br';
function entregaDe(slug, prod, orderId) {
  if (!prod) return null;
  if (prod.arquivo) return `${SITE}/api/template?o=${encodeURIComponent(orderId)}`;
  return linkEntrega(slug, prod, orderId);
}

// Resumo público de uma order: nunca devolve dados do comprador.
function resumo(o) {
  const slug = slugDaRef(o.external_reference);
  const prod = produto(slug);
  const status = situacao(o);
  return {
    id: o.id, status, produto: slug, valor: Number(o.total_amount),
    entrega: status === 'approved' ? entregaDe(slug, prod, o.id) : null,
  };
}

const idOk = id => /^[A-Za-z0-9]{6,40}$/.test(String(id || ''));
const uuid = () => crypto.randomUUID();

// O GET /v1/orders não devolve o e-mail do comprador, então ele vai na external_reference, cifrado
// (quem vê o painel ou os relatórios do Mercado Pago não lê o e-mail). Formato: <slug>_k<nonce+e-mail cifrados, base64url>.
// Chave: REF_SEGREDO (opcional) ou, sem ela, derivada do MP_ACCESS_TOKEN. Referências antigas (<slug>__<e-mail>) continuam sendo lidas.
const chaveRef = () => crypto.createHash('sha256').update('ref:' + (process.env.REF_SEGREDO || token())).digest();
function fluxo(n, nonce) {
  const k = chaveRef(); let out = Buffer.alloc(0);
  for (let i = 0; out.length < n; i++) out = Buffer.concat([out, crypto.createHmac('sha256', k).update(Buffer.concat([nonce, Buffer.from([i])])).digest()]);
  return out.subarray(0, n);
}
function cifra(email) {
  const nonce = crypto.randomBytes(6), b = Buffer.from(String(email), 'utf8'), f = fluxo(b.length, nonce);
  return Buffer.concat([nonce, Buffer.from(b.map((c, i) => c ^ f[i]))]).toString('base64url');
}
function decifra(s) {
  try { const raw = Buffer.from(s, 'base64url'); if (raw.length < 7) return ''; const nonce = raw.subarray(0, 6), b = raw.subarray(6), f = fluxo(b.length, nonce);
    const e = Buffer.from(b.map((c, i) => c ^ f[i])).toString('utf8'); return EMAIL_OK.test(e) ? e : ''; } catch { return ''; }
}
const ESC = {'_': '_u', '.': '_d', '@': '_a', '+': '_p'};
function decodificaEmail(s) {
  const inv = Object.fromEntries(Object.entries(ESC).map(([k, v]) => [v[1], k]));
  return String(s || '').replace(/_(x[0-9a-f]{2}|[udap])/g, (m, g) => g[0] === 'x' ? String.fromCharCode(parseInt(g.slice(1), 16)) : inv[g]);
}
function referencia(slug, email) {
  const r = `${slug}_k${cifra(email)}`;
  return r.length <= 64 ? r : `${slug}_${uuid().replace(/-/g, '')}`; // e-mail longo demais: a CProject recebe o aviso "Pix gerado" e envia à mão
}
const EMAIL_OK = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
function emailDaRef(ref) {
  ref = String(ref || '');
  // formato atual primeiro: o base64url da parte cifrada pode conter "__" e não pode ser lido como o formato antigo
  const m = ref.match(/^[a-z0-9-]+_k([A-Za-z0-9_-]+)$/);
  const novo = m ? decifra(m[1]) : '';
  if (novo) return novo;
  const i = ref.indexOf('__');
  if (i < 0) return '';
  const antigo = decodificaEmail(ref.slice(i + 2)); // formato antigo: <slug>__<e-mail codificado>
  return EMAIL_OK.test(antigo) ? antigo : '';
}
// O valor cobrado é sempre o do catálogo no dia da compra. Aqui só se recusa pedido de valor simbólico: comparar com o preço de hoje
// travaria quem comprou antes de um aumento, ou com desconto.
const valorOk = (o, prod) => { const v = Number(o && o.total_amount); return !o || o.total_amount == null || !Number.isFinite(v) || v >= prod.valor * 0.1; };

module.exports = {mp, token, valorOk, entregaDe, cpfOk, cnpjOk, so, resumo, situacao, idOk, uuid, referencia, emailDaRef, produto, texto, slugDaRef, mesmaOrigem, PRODUTOS};
