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
  await p.setContent(`<base href="${base}/"><link rel="stylesheet" href="/assets/site.css"><style>body{width:1200px;height:630px;overflow:hidden;position:relative;color:#1D131E;background:linear-gradient(165deg,#F6F0FB,#E0D2F1 50%,#F5EADC)}h1{position:absolute;left:72px;top:150px;width:600px;font-size:76px}h1 em{display:block;font-style:normal;color:#6A4FBF}p{position:absolute;left:74px;bottom:64px;font-size:26px;color:#3A2D45}.j{position:absolute;right:70px;bottom:0;width:470px;height:300px;border-radius:52px 52px 0 0;background:linear-gradient(160deg,#B79DE3,#8F72DD 60%,#6A4FBF)}img{position:absolute;right:-10px;bottom:-70px;width:640px}</style><h1>O Muse chegou. <em>Faltou o manual.</em></h1><p>Manual grátis da CProject Lab</p><div class="j"></div><img src="/assets/manual-muse/muse-acena-v2.webp">`, {waitUntil: 'load'});
  await p.evaluate(() => document.fonts.ready);
  await p.screenshot({path: path.join(raiz, 'assets/og/manual-muse.png')});
  await b.close();
})();
