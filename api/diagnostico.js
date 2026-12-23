// Recebe o formulário do site e envia por e-mail para contato@cproject.com.br.
// Sem dependências: fala SMTP direto (o .vercelignore deixa o package.json fora da publicação).
// Sem SMTP configurado responde 503 e o navegador envia pelo FormSubmit (assets/site.js).
// Variáveis de ambiente (Vercel > Settings > Environment Variables):
//   SMTP_USER (ex.: contato@cproject.com.br), SMTP_PASS,
//   opcionais: SMTP_HOST (padrão smtp.hostinger.com), SMTP_PORT (padrão 465), CONTACT_TO (padrão contato@cproject.com.br)
const {smtpEnviar} = require('./_smtp');
const {mesmaOrigem} = require('./_mp');
const {criaLimite} = require('./_limite');
// 5 envios por hora por IP (cada envio vira um e-mail e gasta a cota do SMTP que também manda os e-mails de venda)
const excedeu = criaLimite({janela: 3600000, max: 5});

const LIMITES = {interesse: 80, nome: 120, empresa: 120, segmento: 80, whatsapp: 20, email: 160, busca: 2000};
const limpa = (v, max) => (typeof v === 'string' ? v : typeof v === 'number' ? String(v) : '').replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, '').trim().slice(0, max);

module.exports = async (req, res) => {
  if (req.method !== 'POST') { res.setHeader('Allow', 'POST'); return res.status(405).json({ok: false}); }
  if (!mesmaOrigem(req)) return res.status(403).json({ok: false}); // só o formulário do próprio site
  if (excedeu(req)) { res.setHeader('Retry-After', '3600'); return res.status(429).json({ok: false, erro: 'limite'}); }

  let b = req.body;
  if (typeof b === 'string') { try { b = JSON.parse(b); } catch { b = {}; } }
  b = b || {};
  if (b.site) return res.status(200).json({ok: true}); // honeypot: finge sucesso para robôs

  const d = Object.fromEntries(Object.entries(LIMITES).map(([k, max]) => [k, limpa(b[k], max)]));
  const digitos = d.whatsapp.replace(/\D/g, '');
  const amostra = d.interesse.startsWith('Amostra') || d.interesse.startsWith('Modelo grátis');
  const emailOk = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(d.email);
  if (amostra ? (d.nome.length < 2 || !emailOk || digitos.length < 10)
    : (d.nome.length < 2 || d.empresa.length < 2 || !d.segmento || digitos.length < 10 || d.busca.length < 2)) {
    return res.status(422).json({ok: false, erro: 'campos'});
  }
  const user = process.env.SMTP_USER, pass = process.env.SMTP_PASS;
  if (!user || !pass) {
    console.error('diagnostico: SMTP_USER/SMTP_PASS não configurados');
    return res.status(503).json({ok: false, erro: 'config'});
  }

  const port = Number(process.env.SMTP_PORT || 465);
  const wa = 'https://wa.me/55' + digitos.replace(/^55(?=\d{10,11}$)/, '');
  const texto = amostra ? [
    d.interesse.startsWith('Modelo') ? 'Novo download de modelo grátis pelo site:' : 'Nova amostra grátis do Lab Data pelo site:', '',
    `Nome: ${d.nome}`, `E-mail: ${d.email}`, `WhatsApp: ${d.whatsapp} (${wa})`, '',
    d.interesse.startsWith('Modelo') ? `Baixou: ${d.interesse.replace('Modelo grátis · ', '')}` : 'A pessoa foi levada para o dashboard de demonstração.',
  ].join('\n') : [
    'Novo contato pelo site:', '',
    `Interesse: ${d.interesse || 'Consultoria gratuita'}`,
    `Nome: ${d.nome}`, `Empresa: ${d.empresa}`, `Segmento: ${d.segmento}`, `WhatsApp: ${d.whatsapp} (${wa})`, '',
    'O que busca:', d.busca,
  ].join('\n');

  try {
    await smtpEnviar({
      host: process.env.SMTP_HOST || 'smtp.hostinger.com', port, secure: port === 465, user, pass,
      from: `"Site CProject Lab" <${user}>`,
      to: process.env.CONTACT_TO || 'contato@cproject.com.br',
      subject: `Site · ${d.interesse || 'Consultoria gratuita'} · ${d.empresa || d.nome}`.replace(/[\r\n]/g, ' '),
      text: texto,
    });
    return res.status(200).json({ok: true});
  } catch (e) {
    console.error('diagnostico: falha no envio', e.message);
    return res.status(502).json({ok: false});
  }
};
