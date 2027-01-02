// Limite de pedidos por IP, por instância do servidor. Barra robôs e cliques repetidos; para um limite global,
// configure também uma regra de Rate Limiting no Firewall da Vercel para a rota.
const MAX_IPS = 5000;

// IP do visitante: na Vercel, x-real-ip e x-vercel-forwarded-for são preenchidos pela própria plataforma
// (o visitante não consegue trocar); x-forwarded-for fica só como reserva para rodar fora da Vercel.
function ipDe(req) {
  const h = req.headers || {};
  const v = h['x-real-ip'] || h['x-vercel-forwarded-for'] || h['x-forwarded-for'] || (req.socket && req.socket.remoteAddress) || '';
  return String(Array.isArray(v) ? v[0] : v).split(',')[0].trim();
}
// IPv6: uma pessoa costuma ter um bloco /64 inteiro, então o limite vale para o bloco. Sem IP, todos dividem o mesmo balde.
function expandeIPv6(ip) {
  ip = ip.replace(/^\[|\]$/g, '').split('%')[0];
  const v4 = ip.match(/^::ffff:(\d+\.\d+\.\d+\.\d+)$/i); // IPv4 escrito como IPv6: vale o IPv4
  if (v4) return v4[1];
  if (!ip.includes(':')) return ip;
  const [cab, cau = ''] = ip.split('::');
  const a = cab ? cab.split(':') : [], z = cau ? cau.split(':') : [];
  const meio = Array(Math.max(0, 8 - a.length - z.length)).fill('0');
  return [...a, ...meio, ...z].map(x => x || '0').join(':');
}
const chaveIp = ip => { const e = ip ? expandeIPv6(ip) : ''; return !e ? 'sem-ip' : e.includes(':') ? e.split(':').slice(0, 4).map(x => x.replace(/^0+(?=.)/, '').toLowerCase()).join(':') + '::/64' : e; };

// criaLimite({janela, max}) devolve excedeu(req): true quando o IP já usou as `max` vezes dentro da janela.
function criaLimite({janela, max}) {
  const usos = new Map();
  return function excedeu(req) {
    const k = chaveIp(ipDe(req)), agora = Date.now(), l = (usos.get(k) || []).filter(t => agora - t < janela);
    usos.delete(k); // reinsere no fim: a tabela fica em ordem do uso mais recente
    if (usos.size >= MAX_IPS) for (const velho of [...usos.keys()].slice(0, Math.ceil(MAX_IPS / 10))) usos.delete(velho);
    if (l.length >= max) { usos.set(k, l); return true; }
    l.push(agora); usos.set(k, l); return false;
  };
}

module.exports = {criaLimite, ipDe, chaveIp};
