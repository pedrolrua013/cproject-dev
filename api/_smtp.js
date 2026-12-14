// Envio de e-mail por SMTP sem dependências (compartilhado pelas funções da pasta api/).
const tls = require('tls');
const net = require('net');
const b64 = s => Buffer.from(s, 'utf8').toString('base64');

function smtpEnviar({host, port, secure, user, pass, from, to, subject, text, html, replyTo}) {
  return new Promise((resolve, reject) => {
    const sock = secure ? tls.connect({host, port, servername: host}) : net.connect({host, port});
    sock.setTimeout(15000, () => { sock.destroy(); reject(new Error('timeout')); });
    sock.on('error', reject);
    let buf = '';
    const fila = [];
    sock.on('data', d => {
      buf += d.toString('utf8');
      let i;
      while ((i = buf.indexOf('\r\n')) >= 0) {
        const linha = buf.slice(0, i); buf = buf.slice(i + 2);
        if (/^\d{3} /.test(linha)) { const f = fila.shift(); if (f) f(linha); }
      }
    });
    const espera = () => new Promise(r => fila.push(r));
    const cmd = async (c, ok) => {
      const p = espera();
      if (c !== null) sock.write(c + '\r\n');
      const r = await p;
      if (!ok.includes(r.slice(0, 3))) throw new Error('SMTP ' + r.slice(0, 3));
      return r;
    };
    (async () => {
      await cmd(null, ['220']);
      await cmd('EHLO cproject.com.br', ['250']);
      await cmd('AUTH LOGIN', ['334']);
      await cmd(b64(user), ['334']);
      await cmd(b64(pass), ['235']);
      await cmd(`MAIL FROM:<${user}>`, ['250']);
      await cmd(`RCPT TO:<${to}>`, ['250', '251']);
      await cmd('DATA', ['354']);
      const corpo = b64(html || text).replace(/.{1,76}/g, '$&\r\n');
      const msg = [
        `From: ${from}`, `To: <${String(to).replace(/[\r\n<>]/g, '')}>`, ...(replyTo ? [`Reply-To: <${String(replyTo).replace(/[\r\n<>]/g, '')}>`] : []), `Subject: =?UTF-8?B?${b64(subject)}?=`,
        `Date: ${new Date().toUTCString()}`, `Message-ID: <${Date.now()}.${Math.random().toString(36).slice(2)}@cproject.com.br>`,
        'MIME-Version: 1.0', `Content-Type: ${html ? 'text/html' : 'text/plain'}; charset=UTF-8`, 'Content-Transfer-Encoding: base64', '', corpo,
      ].join('\r\n');
      await cmd(msg + '\r\n.', ['250']);
      sock.write('QUIT\r\n'); sock.end();
      resolve();
    })().catch(e => { sock.destroy(); reject(e); });
  });
}


// Envia com as variáveis de ambiente do projeto. Retorna false se o SMTP não estiver configurado.
async function enviar({to, subject, text, html, replyTo}) {
  const user = process.env.SMTP_USER, pass = process.env.SMTP_PASS;
  if (!user || !pass) return false;
  const port = Number(process.env.SMTP_PORT || 465);
  await smtpEnviar({host: process.env.SMTP_HOST || 'smtp.hostinger.com', port, secure: port === 465, user, pass,
    from: `"CProject Lab" <${user}>`, to: to || process.env.CONTACT_TO || 'contato@cproject.com.br', subject: subject.replace(/[\r\n]/g, ' '), text, html, replyTo});
  return true;
}

module.exports = {smtpEnviar, enviar};
