// Gera o PDF do Manual do Muse e a imagem de compartilhamento a partir das páginas prontas.
// Uso: NODE_PATH=<pasta com puppeteer-core> CHROME=<caminho do Chrome> node _tools/manual-muse-pdf.cjs http://localhost:8080
const path = require('path');
const pp = require('puppeteer-core');
const base = process.argv[2] || 'http://localhost:8080', raiz = path.join(__dirname, '..');
(async () => {
  const b = await pp.launch({executablePath: process.env.CHROME || '/usr/bin/google-chrome', args: ['--no-sandbox']});
  const p = await b.newPage();
  await p.goto(base + '/manual-muse/guia/', {waitUntil: 'load'});
  await p.evaluate(() => document.fonts.ready);
  // os links do PDF apontam para o site, não para o servidor local
  await p.evaluate(b => document.querySelectorAll('a[href]').forEach(a => { if (a.href.startsWith(b)) a.href = a.href.replace(b, 'https://cproject.com.br'); }), base);
  await p.pdf({path: path.join(raiz, 'assets/manual-muse/manual-do-muse-cproject-v1.pdf'), preferCSSPageSize: true, printBackground: true});
  await p.setViewport({width: 1200, height: 630});
  await p.setContent(`<base href="${base}/"><link rel="stylesheet" href="/assets/site.css"><style>body{width:1200px;height:630px;display:grid;grid-template-columns:1fr 400px;gap:40px;align-items:center;padding:0 80px;background:radial-gradient(700px 500px at 92% 10%,#6A4FBF,transparent 70%),linear-gradient(150deg,#3B286F,#1D131E)}h1{font-size:76px}.c{height:450px;padding:34px;border-radius:8px 20px 20px 8px;transform:rotate(4deg);color:#1D131E;background:linear-gradient(135deg,#E9F3E4,#C3B1D7);display:flex;flex-direction:column;justify-content:space-between;box-shadow:inset 14px 0 0 -4px #3b286f44,0 40px 70px -20px #000}.c b{font:800 58px/1 var(--d);letter-spacing:-.03em}.c span{font-size:22px}</style><h1>O Muse chegou. Faltou o manual.</h1><div class="c"><span>CProject Lab</span><b>Manual<br>do Muse</b><span>Leia antes de pedir qualquer coisa.</span></div>`, {waitUntil: 'load'});
  await p.evaluate(() => document.fonts.ready);
  await p.screenshot({path: path.join(raiz, 'assets/og/manual-muse.png')});
  await b.close();
})();
