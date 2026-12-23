#!/usr/bin/env python3
"""Gera as páginas do site da CProject Lab.

Uso (na raiz do repositório):  python3 _tools/gerar-paginas.py

- Blocos grandes de HTML ficam em _tools/partes/*.html (portfólio, frasco, linhas, catálogo...).
- Textos estruturados (topos, etapas, perguntas frequentes, formulários, rodapé) ficam
  nos dicionários deste arquivo.
Rodar o script regrava as páginas, o sitemap e o cabeçalho/rodapé do 404 e da privacidade.
"""
import json, re, subprocess
from pathlib import Path
from urllib.parse import quote

RAIZ = Path(__file__).resolve().parent.parent
PARTES = RAIZ / '_tools' / 'partes'
SITE = 'https://cproject.com.br'
VERSAO = '46'
HOJE = __import__('datetime').date.today().isoformat()
CNPJ = ''  # preencher quando o CNPJ estiver ativo, ex.: '00.000.000/0001-00'
WHATS = '5511997546685'

SYM = json.loads((RAIZ / '_tools' / 'simbolos.json').read_text())


# Preços dos produtos vendidos no checkout: a fonte única é api/_produtos.js (o mesmo arquivo que cobra no Pix).
# Nos textos e nas partes, escreva {{preco:slug}}, {{de:slug}} e {{economia:slug}} (ex.: {{preco:sobra}} vira 97).
# Se o formato de api/_produtos.js mudar e a leitura falhar, o gerador para com erro (nunca gera página com preço errado).
def _precos():
    # lê o catálogo com o próprio Node (o mesmo arquivo que as funções da Vercel usam): sem depender de indentação nem de regex
    js = "const p=require(process.argv[1]);console.log(JSON.stringify(Object.fromEntries(Object.entries(p).map(([k,v])=>[k,[v.valor,v.de??null]]))))"
    out = subprocess.run(['node', '-e', js, str(RAIZ / 'api' / '_produtos.js')], capture_output=True, text=True, check=True).stdout
    precos = {k: (float(v), float(d) if d is not None else None) for k, (v, d) in json.loads(out).items()}
    for slug, (v, d) in precos.items():  # o catálogo é em reais: um valor em centavos (9700) apareceria 100 vezes maior no site
        assert 0 <= v < 10000 and (d is None or v <= d < 10000), f'preço estranho no catálogo: {slug} {v} {d}'
    return precos


PRECOS = _precos()


def reais(v):
    t = f'{v:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
    return t[:-3] if t.endswith(',00') else t


def com_precos(t):
    def valor(tipo, slug):
        v, de = PRECOS[slug]
        return {'preco': v, 'de': de, 'economia': (de or v) - v}[tipo]
    r = re.sub(r'\{\{(preco|de|economia):([a-z0-9-]+)\}\}', lambda m: reais(valor(m.group(1), m.group(2))), t)
    # marcador escrito errado (ex.: {preco:x} dentro de f-string, que pede {{{{preco:x}}}}) não pode ir para o ar
    sobra = re.search(r'\{+(preco|de|economia):[^}]*\}+', r)
    assert not sobra, f'marcador de preço sem substituir: {sobra.group(0)}'
    return r


def parte(nome):
    return com_precos((PARTES / nome).read_text(encoding='utf-8').strip())


def wa(txt):
    return f'https://wa.me/{WHATS}?text=' + quote(txt, safe='')


def icone(k, cls='ic'):
    return f'<svg class="{cls}" viewBox="-52 -52 104 104" aria-hidden="true"><path fill="currentColor" fill-rule="evenodd" d="{SYM[k]}"/></svg>'


SETA = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>'
WA_ICON = re.search(r'<svg.*?</svg>', (PARTES / 'whatsapp-flutuante.html').read_text(encoding='utf-8'), re.S).group(0)

# ---------------------------------------------------------------- linhas
LINHAS = [
    # slug, nome comum, símbolo, problema, descrição, gancho, marca
    ('/sites-e-landing-pages/', 'Sites e landing pages', 'isotipo', 'Ser encontrado e escolhido',
     'Landing pages e sites completos, rápidos no celular e prontos para o Google.', 'A partir de 2x de R$ 500,00', ''),
    ('/sistemas-lab/', 'Sistemas de gestão', 'quadrado', 'Organizar agenda e atendimento',
     'Sistemas por assinatura feitos para a rotina de cada nicho, como clínicas odontológicas e barbearias.', 'Pré-lançamento · lista aberta', 'Sistemas Lab'),
    ('/intelligence/', 'IA e automação', 'asterisco', 'Ganhar tempo com IA',
     'IA sob medida para a sua rotina e automações que tiram tarefa repetitiva da equipe.', 'Projeto sob medida', 'CProject Intelligence'),
    ('/growth/', 'Tráfego e conteúdo', 'crescer', 'Atrair mais clientes',
     'Anúncios no Google e nas redes sociais e 12 posts por mês com templates da sua marca.', 'R$ 500/mês · os dois por R$ 750', 'CProject Growth'),
    ('/data/', 'Dashboards e BI', 'igual', 'Decidir com base em números',
     'Painéis sob medida com os seus dados, para acompanhar vendas, custos e metas.', 'Sob orçamento', 'CProject Data'),
    ('/lab-data/', 'Lab Data', 'barra', 'Transformar planilha em painel',
     'Carregue o Excel e receba indicadores, gráficos e insights escritos, prontos para a reunião.', 'R$ {{preco:lab-data}} · compra na hora', 'Produto digital'),
]

# menu do topo: rótulo, página, símbolo, título do painel, descrição, itens (nome, descrição, selo, link)
MENU = [
    ('Sites', '/sites-e-landing-pages/', 'isotipo', 'Sites e landing pages', 'Sites rápidos no celular, prontos para o Google e para o WhatsApp.', [
        ('Landing Page Personalizada', 'Página única sob medida para a sua oferta', '2x de R$ 500', '/sites-e-landing-pages/#sites'),
        ('Site Institucional + Painel', 'Várias páginas e painel para editar o conteúdo', '2x de R$ 997', '/sites-e-landing-pages/#sites'),
        ('Hospedagem e manutenção', 'Domínio, segurança e ajustes quando precisar', 'R$ 50/mês', '/sites-e-landing-pages/#sites')]),
    ('Sistemas', '/sistemas-lab/', 'quadrado', 'Sistemas de gestão · Sistemas Lab', 'Sistemas por assinatura feitos para a rotina de cada nicho.', [
        ('Sorrirmos', 'Clínicas odontológicas: agenda e marcação pelo WhatsApp', 'Pré-lançamento', '/sistemas-lab/#sorrirmos'),
        ('Cortando', 'Barbearias e salões de beleza', 'Em breve', '/sistemas-lab/#cortando')]),
    ('IA e automação', '/intelligence/', 'asterisco', 'IA e automação · CProject Intelligence', 'IA criada para a rotina da sua equipe e tarefas repetitivas rodando sozinhas.', [
        ('IA sob medida', 'Criada com a sua equipe, a partir dos seus processos', 'Sob orçamento', '/intelligence/#intelligence'),
        ('Automações', 'Atendimento, lembretes e integrações, inclusive no WhatsApp', 'Sob orçamento', '/intelligence/#intelligence')]),
    ('Tráfego', '/growth/', 'crescer', 'Tráfego e conteúdo · CProject Growth', 'Anúncios no Google e nas redes e conteúdo com a cara da sua marca.', [
        ('Tráfego pago', 'Campanhas no Google e nas redes sociais', 'R$ 500/mês', '/growth/#growth'),
        ('Conteúdo', '12 posts por mês com templates da sua marca', 'R$ 500/mês', '/growth/#growth'),
        ('Tráfego + conteúdo', 'Os dois juntos', 'R$ 750/mês', '/growth/#growth')]),
    ('Dashboards', '/data/', 'igual', 'Dashboards e BI · CProject Data', 'Os números da empresa num painel só, sem relatório feito à mão.', [
        ('Lab Data', 'Sua planilha vira dashboard. Compra na hora', 'R$ {{preco:lab-data}}', '/lab-data/'),
        ('Sobra.', 'Orçamento doméstico: quanto dá para gastar por dia', 'R$ {{preco:sobra}}', '/sobra/'),
        ('Modelos de planilha', 'Planilhas com painel pronto, grátis e completas', 'A partir de grátis', '/lab-data/#modelos'),
        ('Painel sob medida', 'Ligado ao seu sistema ou à sua planilha', 'Sob orçamento', '/data/')]),
]


# ---------------------------------------------------------------- cabeçalho e rodapé
def cabecalho(atual):
    def cur(p):
        return ' aria-current="page"' if p == atual else ''
    itens = []
    for rot, pag, sym, tit, desc, subs in MENU:
        ativo = ' aria-current="true"' if atual == pag or (pag == '/data/' and atual in ('/lab-data/', '/sobra/')) else ''
        lis = ''.join(f'<li><a href="{h}"><span class="mm-n">{n}</span><span class="mm-x">{x}</span><em>{t}</em></a></li>' for n, x, t, h in subs)
        itens.append(f'''<li class="mm"><a class="mm-a" href="{pag}"{ativo}><span class="mm-r">{icone(sym, "ic-s")}{rot}</span><span class="mm-d">{desc}</span></a>
<div class="mm-p"><a class="mm-h" href="{pag}">{icone(sym, "ic-s")}<span><b>{tit}</b><span>{desc}</span></span><span class="mm-ver">Ver página {SETA}</span></a><ul>{lis}</ul></div></li>''')
    menu = ''.join(itens) + f'<li><a class="mm-a" href="/#portfolio"><span class="mm-r">Portfólio</span><span class="mm-d">Sites e projetos que já estão no ar</span></a></li>'
    menu += f'<li class="mm-cta"><a class="btn" href="/consultoria/" data-origem="menu">Consultoria gratuita</a><a class="btn o" href="{wa("Olá! Vim pelo site da CProject Lab e quero um orçamento.")}" target="_blank" rel="noopener" data-origem="menu">{WA_ICON}Falar no WhatsApp</a></li>'
    return f'''<a class="skip" href="#conteudo">Pular para o conteúdo</a><header class="nav" id="topo">
  <div class="in">
    <a class="logo" href="/" aria-label="CProject Lab, página inicial"><img src="/assets/brand/logo.svg" width="134" height="47" alt="CProject Lab"></a>
    <button class="burg" type="button" aria-label="Abrir menu" aria-expanded="false" aria-controls="menu"><span></span></button>
    <ul id="menu">{menu}</ul>
    <a class="nw" href="{wa("Olá! Vim pelo site da CProject Lab e quero um orçamento.")}" target="_blank" rel="noopener" aria-label="Falar no WhatsApp" data-origem="nav">{WA_ICON}</a>
    <a class="btn nb" href="/consultoria/"{cur('/consultoria/')} data-origem="nav">Consultoria gratuita</a>
  </div>
</header>'''


def rodape():
    sol = ''.join(f'<li><a href="{p}">{n}</a></li>' for p, n, *_ in LINHAS) + '<li><a href="/sobra/">Sobra.</a></li>'
    cnpj = f'<span>CNPJ {CNPJ}</span>' if CNPJ else ''
    return f'''<footer>
  <div class="in">
    <div class="fg">
      <div><a class="logo" href="/" aria-label="CProject Lab, página inicial"><img src="/assets/brand/logo.svg" width="134" height="47" alt="CProject Lab"></a>
        <p>Um laboratório que estuda o seu negócio e desenvolve as soluções que fazem ele crescer.</p><p class="f-loc">Baixada Santista, SP · atendimento em todo o Brasil</p></div>
      <div><h3 class="fh">Soluções</h3><ul><li><a href="/consultoria/">Consultoria gratuita</a></li>{sol}</ul></div>
      <div><h3 class="fh">Empresa</h3><ul><li><a href="/#portfolio">Portfólio</a></li><li><a href="/#quem-somos">Quem somos</a></li><li><a href="/sistemas-lab/#sorrirmos">Sorrirmos</a></li><li><a href="/sistemas-lab/#cortando">Cortando</a></li><li><a href="/politica-de-privacidade/">Política de privacidade</a></li></ul></div>
      <div><h3 class="fh">Contato</h3><ul><li><a href="{wa('Olá! Vim pelo site da CProject Lab.')}" target="_blank" rel="noopener" data-origem="rodape">WhatsApp +55 (11) 99754-6685</a></li><li><a href="mailto:contato@cproject.com.br">contato@cproject.com.br</a></li><li><a href="https://instagram.com/cproject.lab" target="_blank" rel="noopener">@cproject.lab</a></li></ul></div>
    </div>
    <div class="cp"><span>© 2026 CProject Lab</span>{cnpj}<span>Testar. Desenvolver. Inovar.</span></div>
  </div>
</footer>'''


# ---------------------------------------------------------------- componentes
def topo(eb, h1, lead, ctas, sym, trilha=True, vis=None):
    bc = f'<nav aria-label="Trilha"><ol class="bc"><li><a href="/">Início</a></li><li aria-current="page">{eb}</li></ol></nav>' if trilha else ''
    bts = ''.join(f'<a class="btn{" o" if i else ""}" href="{h}"{" target=\"_blank\" rel=\"noopener\"" if h.startswith("http") else ""} data-origem="topo">{t}</a>' for i, (t, h) in enumerate(ctas))
    txt = f'{bc}<span class="eb">{eb}</span><h1 id="h1">{h1}</h1><p class="lead">{lead}</p><div class="ctas">{bts}</div>'
    if vis:
        return f'<section class="ph ph-v" aria-labelledby="h1"><div class="in ph-g"><div class="ph-t">{txt}</div><div class="ph-pv" aria-hidden="true">{vis}</div></div></section>'
    return f'<section class="ph sy-{sym}" aria-labelledby="h1"><div class="in">{txt}</div></section>'


def etapas(eb, titulo, texto, passos, cls='sec light'):
    lis = ''.join(f'<li class="tl-s" tabindex="0" data-i="{i}"><span class="tl-dot"><b>0{i + 1}</b></span><h3>{a}</h3><p>{b}</p></li>' for i, (a, b) in enumerate(passos))
    return f'''<section class="{cls}" aria-labelledby="t-como"><div class="in"><div class="hd rv"><span class="eb">{eb}</span><h2 id="t-como">{titulo}</h2><p>{texto}</p></div>
<div class="tl rv" style="--n:{len(passos)}" data-tl><div class="tl-line" aria-hidden="true"><i class="tl-fill"></i></div><ol>{lis}</ol></div></div></section>'''


def faq(itens, cls='sec light white', titulo='Perguntas frequentes'):
    ds = ''.join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q, a in itens)
    return f'<section class="{cls}" id="faq" aria-labelledby="t-faq"><div class="in"><div class="hd rv"><span class="eb">Perguntas frequentes</span><h2 id="t-faq">{titulo}</h2></div><div class="faq rv">{ds}</div></div></section>'


SEGMENTOS = ['Saúde e odontologia', 'Beleza, estética e barbearia', 'Advocacia e serviços profissionais', 'Comércio e varejo',
             'Alimentação', 'Indústria, logística e comércio exterior', 'Educação', 'Imobiliário e construção', 'Outro']


def formulario(eb, titulo, texto, interesse, botao, nota=''):
    segs = ''.join(f'<option>{s}</option>' for s in SEGMENTOS)
    nota = f'<p class="ct-n">{nota}</p>' if nota else ''
    return f'''<section class="sec teal" id="formulario" aria-labelledby="t-ct">
  <span id="diagnostico" aria-hidden="true"></span>
  <div class="in ct">
    <div class="rv"><span class="eb">{eb}</span><h2 id="t-ct" style="font-size:var(--h2);margin-top:16px">{titulo}</h2>
      <p style="color:var(--tx-2);margin-top:16px">{texto}</p>{nota}
      <div class="ch">
        <a href="{wa('Olá! Vim pelo site da CProject Lab e quero conversar sobre: ' + interesse + '.')}" target="_blank" rel="noopener" data-origem="contato">{WA_ICON}<span><small>WhatsApp</small>+55 (11) 99754-6685</span></a>
        <a href="mailto:contato@cproject.com.br"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="3"/><path d="m4 7 8 6 8-6"/></svg><span><small>E-mail</small>contato@cproject.com.br</span></a>
        <a href="https://instagram.com/cproject.lab" target="_blank" rel="noopener"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="currentColor"/></svg><span><small>Instagram</small>@cproject.lab</span></a>
      </div></div>
    <form class="fm rv" id="fm" method="post" action="/api/diagnostico" novalidate aria-label="{titulo}">
      <input type="hidden" name="interesse" value="{interesse}">
      <div class="fl"><label for="f-nome">Nome</label><input id="f-nome" name="nome" autocomplete="name" maxlength="120" required></div>
      <div class="fl"><label for="f-emp">Empresa</label><input id="f-emp" name="empresa" autocomplete="organization" maxlength="120" required></div>
      <div class="fl"><label for="f-seg">Segmento</label><select id="f-seg" name="segmento" required><option value="">Selecione</option>{segs}</select></div>
      <div class="fl"><label for="f-wpp">WhatsApp</label><input id="f-wpp" name="whatsapp" type="tel" inputmode="tel" autocomplete="tel" maxlength="20" placeholder="(13) 90000-0000" required></div>
      <div class="fl w"><label for="f-msg">O que você busca?</label><textarea id="f-msg" name="busca" maxlength="2000" required placeholder="Ex.: mais clientes, organizar a agenda, automatizar o atendimento."></textarea></div>
      <div class="hp" aria-hidden="true"><label for="f-site">Site</label><input id="f-site" name="site" tabindex="-1" autocomplete="off"></div>
      <button class="btn" type="submit">{botao}</button>
      <p class="fmsg" id="fmsg" role="status" aria-live="polite">Usamos seus dados só para entrar em contato. Veja a <a href="/politica-de-privacidade/">política de privacidade</a>.</p>
    </form>
  </div>
</section>'''


NOTA_CONSULTORIA = 'Não sabe se é a solução certa? <a href="/consultoria/">Conheça a consultoria gratuita</a>.'

# ---------------------------------------------------------------- home
FAQ_HOME = [
    ('O que a CProject Lab faz?', 'Criamos sites e landing pages, sistemas de gestão por assinatura (Sistemas Lab), IA e automações (CProject Intelligence), tráfego pago e conteúdo para redes sociais (CProject Growth) e dashboards (CProject Data e Lab Data). Cada solução pode ser contratada separadamente, e a consultoria gratuita ajuda a escolher por onde começar.'),
    ('Posso contratar só uma solução?', 'Sim. Cada solução pode ser contratada separadamente. A consultoria é indicada para quem ainda não sabe por onde começar ou quer um plano completo.'),
    ('Como funciona a consultoria gratuita?', 'Começa com uma entrevista inicial gratuita, em que entendemos o negócio, os fluxos, o que já existe e onde você quer chegar. Depois analisamos tudo e entregamos um plano de ação com as soluções recomendadas e o orçamento de cada uma.'),
    ('A entrevista inicial tem custo?', 'Não. A entrevista inicial é gratuita e sem compromisso de contratação.'),
    ('Vocês atendem fora da Baixada Santista?', 'Sim. Estamos na Baixada Santista e atendemos empresas de todo o Brasil de forma online.'),
    ('Como funciona o pagamento?', 'Projetos: 50% na aprovação da proposta e 50% na entrega. Mensalidades (hospedagem, gestão de tráfego e assinaturas) são cobradas todo mês. As formas de pagamento são informadas na proposta.'),
    ('Como funciona o suporte depois da entrega?', 'Ajustes e evolução são conversados direto com quem construiu o projeto, sem intermediário e sem fila de ticket.'),
]

CLIENTES = ['Fundação Virgínia Ferraz', 'ISTV', 'Rotary Club São Caetano do Sul - Olímpico', 'Gelomac', 'DRC Compressores', 'Figueiredo Barros Advocacia', 'Bonomi Almeida']


# ---------------------------------------------------------------- prévias visuais dos cartões da home
def _nav(url):
    return f'<span class="pv-bar"><i></i><i></i><i></i><span>{url}</span></span>'


PREVIAS = {
    '/sites-e-landing-pages/': '<span class="pv pv-sites" aria-hidden="true">'
        + ''.join(f'<span class="pv-win">{_nav(u)}<img src="/assets/portfolio/pf-{f}-560.webp" alt="" width="560" height="1050" loading="lazy"></span>'
                  for f, u in [('gelomac', 'gelomac.com.br'), ('drc', 'drccompressores.com.br')])
        + '<span class="pv-tag">Projetos reais do portfólio</span></span>',
    '/sistemas-lab/': '<span class="pv pv-sis" aria-hidden="true"><span class="pv-app"><span class="pv-ah">Agenda · hoje</span>'
        + ''.join(f'<span class="pv-row{c}"><b>{h}</b><span>{n}</span><em>{st}</em></span>' for h, n, st, c in [
            ('09:00', 'Ana S.', 'Confirmado', ''), ('10:30', 'Carlos L.', 'Confirmado', ''), ('14:00', 'Marina A.', 'Novo', ' pv-new')])
        + '</span><span class="pv-chat"><span>Queria marcar uma limpeza</span><span class="bot">Marcado: quinta às 14h ✓</span></span></span>',
    '/intelligence/': '<span class="pv pv-ia" aria-hidden="true"><span class="pv-msg me">Resuma este contrato e liste os prazos</span>'
        + '<span class="pv-msg ai"><b>Resumo pronto</b><i style="width:92%"></i><i style="width:78%"></i><i style="width:85%"></i></span>'
        + '<span class="pv-auto"><span class="pv-dot"></span>Automação: lembrete enviado ao cliente</span></span>',
    '/growth/': '<span class="pv pv-gr" aria-hidden="true"><span class="pv-search"><span class="pv-q">dentista em santos</span></span>'
        + '<span class="pv-ad"><small>Patrocinado · suaempresa.com.br</small><b>Sua empresa no topo do Google</b><span>Agende pelo WhatsApp em 1 minuto.</span></span>'
        + '<span class="pv-up">' + ''.join(f'<i style="height:{h}%"></i>' for h in [28, 36, 34, 48, 55, 66, 80]) + '<em>Contatos</em></span></span>',
    '/data/': '<span class="pv pv-data" aria-hidden="true"><span class="pv-kpis">'
        + ''.join(f'<span><small>{k}</small><i style="width:{w}%"></i></span>' for k, w in [('Faturamento', 70), ('Clientes', 55), ('Ticket médio', 62)])
        + '</span><span class="pv-chart">' + ''.join(f'<i style="height:{h}%"></i>' for h in [35, 48, 42, 60, 56, 72, 68, 85]) + '</span></span>',
    '/lab-data/': '<span class="pv pv-lab" aria-hidden="true"><span class="pv-win">' + _nav('lab-data · vendas-exemplo.xlsx')
        + '<img src="/assets/labdata/poster-720.webp" alt="" width="720" height="450" loading="lazy"></span></span>',
    '/consultoria/': '<span class="pv pv-plan" aria-hidden="true"><span class="pp-h"><b>Plano de ação</b><span>Sua empresa</span></span>'
        + ''.join(f'<span class="pp-r"><b>0{i + 1}</b><span>{a}</span><em class="pp-{c}">{t}</em></span>' for i, (a, t, c) in enumerate([
            ('Site novo com botão de WhatsApp', 'Prioridade', 'a'), ('Agenda com confirmação automática', 'Próximo passo', 'b'), ('Painel de vendas do mês', 'Em seguida', 'c')]))
        + '<span class="pp-f">Orçamento de cada solução incluso</span></span>',
}


def hero_home():
    curto = {'/sites-e-landing-pages/': 'A partir de 2x de R$ 500', '/sistemas-lab/': 'Para clínicas e barbearias', '/intelligence/': 'Sob medida para a sua rotina',
             '/growth/': 'A partir de R$ 500/mês', '/data/': 'Lab Data por R$ {{preco:lab-data}}'}
    tiles = ''.join(f'<li><a href="{p}"><span class="hx-i">{icone(sym)}</span><span><b>{n}</b><small>{curto[p]}</small></span></a></li>'
                    for p, n, sym, *_ in LINHAS[:5])
    return f'''<section class="hero hx" aria-labelledby="h1">
  <canvas class="lab" data-lab aria-hidden="true"></canvas>
  <div class="in hx-g">
    <div class="hx-t">
      <span class="eb">Baixada Santista e todo o Brasil</span>
      <h1 id="h1">Sites, sistemas e IA para o seu negócio <em class="g">vender mais</em>.</h1>
      <p class="lead">Criamos o site que traz o cliente, o sistema que organiza o atendimento, a IA que tira tarefa da equipe e os anúncios que enchem a agenda. Escolha a solução ou comece pela consultoria gratuita.</p>
      <div class="ctas"><a class="btn" href="{wa('Olá! Vim pelo site da CProject Lab e quero um orçamento.')}" target="_blank" rel="noopener" data-origem="hero">{WA_ICON}Pedir orçamento no WhatsApp</a><a class="btn o" href="/consultoria/" data-origem="hero">Consultoria gratuita</a></div>
    </div>
    <div class="hx-v" aria-hidden="true"></div>
    <ul class="hx-s" aria-label="Soluções">{tiles}</ul>
  </div>
</section>'''


def home():
    cards = ''.join(f'''<a class="sol-c rv" href="{p}">{PREVIAS[p]}<span class="sol-h"><span class="sol-i">{icone(s)}</span><span class="sol-l">{n}{f' <small>· {m}</small>' if m else ''}</span></span><h3>{prob}</h3><p>{d}</p><span class="sol-f"><b>{g}</b><span class="sol-go">{'Comprar' if p == '/lab-data/' else 'Ver solução'} {SETA}</span></span></a>''' for p, n, s, prob, d, g, m in LINHAS)
    solucoes = f'''<section class="sec light" id="solucoes" aria-labelledby="t-sol">
  <div class="in">
    <div class="hd rv"><span class="eb">Soluções</span><h2 id="t-sol">O que o seu negócio <em class="g">precisa resolver</em>?</h2><p>Escolha pelo problema. Cada solução pode ser contratada sozinha, com preço claro. Não sabe por onde começar? A <a href="/consultoria/">consultoria é gratuita</a>.</p></div>
    <div class="sol">{cards}</div>
  </div>
</section>'''
    labdata = f'''<section class="sec teal ldh" id="lab-data" aria-labelledby="t-ldh">
  <div class="in ldh-g">
    <div class="rv"><span class="eb">Compre agora · Lab Data</span><h2 id="t-ldh">Sua planilha vira <em class="g">dashboard</em> em segundos</h2>
      <p>Carregue o Excel e o Lab Data monta os indicadores, os gráficos, os insights escritos e uma apresentação pronta para a reunião. Tudo no navegador, sem instalar nada.</p>
      <div class="ldh-pr"><span>de <s>R$ {{{{de:lab-data}}}}</s> por</span><b><small>R$</small>{{{{preco:lab-data}}}}</b><em>preço de lançamento</em></div>
      <div class="ctas"><a class="btn" href="/checkout/?p=lab-data" data-origem="home-labdata" data-plano="Lab Data">Quero o Lab Data por R$ {{{{preco:lab-data}}}}</a><a class="btn o" href="/lab-data/">Ver como funciona</a></div></div>
    <a class="ldh-v rv" href="/lab-data/" aria-label="Ver o Lab Data"><span class="pv-win">{_nav('lab-data · vendas-exemplo.xlsx')}<img src="/assets/labdata/poster-720.webp" alt="" width="720" height="450" loading="lazy"></span></a>
  </div>
</section>'''
    equipe = f'''<section class="sec light" id="quem-somos" aria-labelledby="t-eq">
  <div class="in">
    <div class="hd rv"><span class="eb">Quem somos</span><h2 id="t-eq">Gente de verdade <em class="g">do outro lado</em></h2><p>Somos um laboratório que estuda soluções para potencializar negócios: antes de indicar tecnologia, entendemos como a sua empresa funciona. E você conversa direto com quem desenvolve, do primeiro contato ao suporte.</p><p class="slog">Testar. <span>Desenvolver.</span> Inovar.</p></div>
    {parte('equipe-cards.html')}
  </div>
</section>'''
    consult = parte('consultoria.html').replace('<span class="eb">CProject Consulting</span>', '<span class="eb">Não sabe por onde começar?</span>')
    return '\n\n'.join([hero_home(), solucoes,
                        parte('portfolio.html').replace('class="sec light" id="portfolio"', 'class="sec light white" id="portfolio"'),
                        labdata, consult, equipe,
                        faq(FAQ_HOME, 'sec light white', 'Antes de conversar'),
                        formulario('Consultoria gratuita', 'Vamos entender o seu negócio?', 'Preencha o formulário e entramos em contato para marcar a entrevista inicial gratuita. Se preferir, fale direto pelos canais abaixo.', 'Consultoria gratuita', 'Quero a consultoria gratuita')])


# ---------------------------------------------------------------- consultoria
FAQ_CONSULTORIA = [
    ('A consultoria tem custo?', 'A entrevista inicial é gratuita. Nela entendemos o seu negócio e, ao final, você recebe o plano de ação com as soluções recomendadas e o orçamento.'),
    ('Sou obrigado a contratar alguma solução depois?', 'Não. Você recebe o plano e o orçamento e decide com calma o que implementar e quando.'),
    ('E se eu já souber o que quero?', 'Você pode ir direto à solução: cada uma tem a sua página e pode ser contratada separadamente.'),
    ('Vocês atendem fora da Baixada Santista?', 'Sim. Estamos na Baixada Santista e atendemos empresas de todo o Brasil de forma online.'),
]


def consultoria():
    passos = [('Entrevista inicial', 'Uma conversa gratuita para entender o negócio por completo: como funciona hoje, o que já existe e onde você quer chegar.'),
              ('Análise dos fluxos', 'Mapeamos atendimento, vendas e rotina para encontrar onde a empresa perde tempo, dinheiro ou cliente.'),
              ('Plano de ação', 'Você recebe um plano claro, com prioridades e as soluções que fazem sentido para o seu momento.'),
              ('Soluções e orçamento', 'Junto com o plano vai o orçamento de cada solução. Você decide o que implementar e quando.')]
    recebe = ''.join(f'<article class="card rv"><span class="n">{n}</span><h3>{h}</h3><p>{p}</p></article>' for n, h, p in [
        ('01', 'Plano de ação', 'Prioridades claras: o que fazer primeiro, o que pode esperar e por quê.'),
        ('02', 'Soluções recomendadas', 'Quais soluções fazem sentido para você (site, sistema, IA, tráfego ou dados) e como elas se conectam.'),
        ('03', 'Orçamento', 'O valor de cada solução, para decidir com calma o que implementar e quando.')])
    quem = '<ul class="sl-pts rv">' + ''.join(f'<li><b>{a}</b><span>{b}</span></li>' for a, b in [
        ('Pequenos negócios locais', 'Comércios e serviços que querem sair do caderno e do WhatsApp manual.'),
        ('Profissionais liberais', 'Consultórios, escritórios e autônomos que precisam de agenda, presença e tempo.'),
        ('Empresas B2B médias', 'Operações com processos internos que pedem sistema, dados e automação.')]) + '</ul>'
    return '\n\n'.join([
        topo('Consultoria gratuita', 'Primeiro o negócio, <em class="g">depois</em> a tecnologia.',
             'A consultoria completa da CProject Lab: entendemos como a sua empresa funciona, onde ela perde tempo e cliente, e entregamos um plano de ação com as soluções certas e o orçamento. A entrevista inicial é gratuita.',
             [('Agendar minha consultoria gratuita', '#formulario'), ('Ver as soluções', '/#solucoes')], 'frasco', vis=PREVIAS['/consultoria/']),
        etapas('Como funciona', 'Quatro etapas, <em class="g">um plano claro</em>', 'Do primeiro contato ao orçamento, sem jargão técnico e sem compromisso.', passos),
        f'<section class="sec light white" aria-labelledby="t-rec"><div class="in"><div class="hd rv"><span class="eb">O que você recebe</span><h2 id="t-rec">Tudo para decidir <em class="g">com segurança</em></h2></div><div class="sv s3">{recebe}</div></div></section>',
        f'<section class="sec teal" aria-labelledby="t-quem"><div class="in"><div class="hd rv"><span class="eb">Para quem é</span><h2 id="t-quem">Feita para quem quer crescer <em class="g">com método</em></h2></div>{quem}</div></section>',
        faq(FAQ_CONSULTORIA, 'sec light'),
        formulario('Consultoria gratuita', 'Agende a sua entrevista inicial', 'Conte um pouco sobre a sua empresa e entramos em contato para marcar a conversa.', 'CProject Consulting', 'Quero a consultoria gratuita')])


# ---------------------------------------------------------------- páginas de produto
PRODUTOS = {
    '/sites-e-landing-pages/': dict(
        eb='Sites e landing pages', sym='isotipo', parte='linha-sites.html',
        h1='Seu negócio <em class="g">encontrado</em> e escolhido',
        lead='Sites e páginas criados para o seu público, rápidos no celular e prontos para transformar visita em contato.',
        ctas=[('Quero uma landing page', '#formulario'), ('Ver planos', '#sites')],
        extra=lambda: parte('portfolio.html').replace('<span class="eb">Portfólio</span>', '<span class="eb">Portfólio</span>'),
        passos=[('Briefing e proposta', 'Entendemos o negócio, o público e o objetivo, e enviamos a proposta com escopo, prazo e valor.'),
                ('Entrada de 50%', 'Com a proposta aprovada e a entrada paga, o projeto entra na agenda.'),
                ('Desenvolvimento e aprovação', 'Estrutura, textos e páginas com você acompanhando e aprovando antes de publicar.'),
                ('Entrega e publicação', 'Com os 50% restantes, publicamos com domínio e certificado de segurança. Hospedagem e manutenção seguem por R$ 50/mês.')],
        faq=[('O site aparece no Google?', 'Configuramos o SEO de cada página e os dados estruturados para o Google entender o seu negócio. A posição depende também da concorrência e do conteúdo, mas o site já sai preparado.'),
             ('Vocês cuidam de domínio e hospedagem?', 'Sim. Publicamos e mantemos o site no ar, com domínio, certificado de segurança e ajustes quando você precisar.'),
             ('Qual a diferença entre site e landing page?', 'O site apresenta a empresa como um todo, em várias páginas. A landing page é uma página única focada em uma oferta ou campanha.'),
             ('Quanto custa?', 'A Landing Page Personalizada sai a partir de 2x de R$ 500,00 e o Site Institucional com painel administrativo, a partir de 2x de R$ 997,00. A Landing Page Hospedada, com modelo pronto, sai por R$ 297 e está em produção.'),
             ('Como funciona o pagamento?', 'Projetos: 50% na aprovação da proposta e 50% na entrega. Mensalidades (hospedagem, gestão de tráfego e assinaturas) são cobradas todo mês. As formas de pagamento são informadas na proposta.')],
        form=('Sites e landing pages', 'Vamos criar o seu site?', 'Conte sobre o seu negócio e o que o site precisa ter. Respondemos com os próximos passos e o orçamento.', 'Quero um site')),
    '/sistemas-lab/': dict(
        eb='Sistemas de gestão · Sistemas Lab', sym='quadrado', parte='linha-sistemas.html',
        h1='Sistemas feitos para <em class="g">o seu nicho</em>',
        lead='Os Sistemas Lab são sistemas de gestão personalizados para nichos específicos. Cada um nasce do estudo da rotina de um segmento, já vem com o que aquele tipo de negócio precisa e funciona por assinatura.',
        ctas=[('Entrar na lista de lançamento', '#formulario'), ('Ver os sistemas e planos', '#sistemas-lista')],
        passos=[('Demonstração', 'Mostramos o sistema funcionando e tiramos as dúvidas da sua equipe.'),
                ('Implantação', 'Configuramos o sistema com os dados e a rotina da sua empresa.'),
                ('Dia a dia', 'Agenda, atendimento e lembretes rodando, com a equipe já usando.'),
                ('Suporte e evolução', 'Suporte direto com quem desenvolve e novas funções que nascem do uso real.')],
        faq=[('Quando o Sorrirmos estará disponível?', 'Está em fase final de desenvolvimento. Entre na lista de lançamento para ser avisado primeiro quando as assinaturas abrirem.'),
             ('Tem taxa de implantação?', 'Nos planos mensais do Sorrirmos há uma taxa única de implantação de R$ 297. No plano anual, a implantação é isenta.'),
             ('O custo das mensagens de WhatsApp está incluso?', 'Sim. O Sorrirmos usa o WhatsApp oficial e o custo das mensagens já está incluso nos planos.'),
             ('Como fica a LGPD?', 'O paciente dá o aceite antes de qualquer envio de mensagem.'),
             ('O meu segmento não tem um Sistema Lab. E agora?', 'Conte para a gente: novos Sistemas Lab nascem de nichos com a mesma necessidade. Se for urgente, um sistema sob medida pode ser indicado na consultoria.')],
        form=('Sistemas Lab', 'Entre na lista de lançamento', 'Deixe o seu contato e avisamos primeiro quando o Sorrirmos e o Cortando abrirem as assinaturas. Se o seu nicho ainda não tem sistema, conte qual é.', 'Entrar na lista')),
    '/intelligence/': dict(
        eb='IA e automação · CProject Intelligence', sym='asterisco', parte='linha-intelligence.html',
        h1='Inteligência artificial <em class="g">trabalhando</em> para o seu negócio',
        lead='IA criada junto com a sua equipe e automações que tiram tarefa repetitiva do dia a dia: o atendimento que responde sozinho no WhatsApp, o lembrete que sai na hora certa, o resumo do contrato em segundos.',
        ctas=[('Quero IA sob medida', '#formulario'), ('Ver as opções', '#intelligence')],
        passos_titulo='Como funciona o Intelligence Sob Medida',
        passos=[('Reuniões iniciais', 'Entendemos a rotina da equipe e onde a IA pode ajudar de verdade.'),
                ('Mapeamento das tarefas', 'Escolhemos as tarefas que mais tomam tempo e que a IA resolve bem.'),
                ('Proposta e entrada', 'Enviamos a proposta com escopo e valor; com a aprovação, 50% de entrada.'),
                ('Criação do pack', 'Montamos as skills, modelos e fluxos no padrão da sua empresa.'),
                ('Treinamento e acompanhamento', 'Treinamos a equipe e acompanhamos o uso para ajustar o que for preciso.')],
        faq=[('Os packs de IA prontos já estão à venda?', 'Ainda não. Os primeiros packs por profissão estão em produção. Deixe o seu contato para ser avisado no lançamento.'),
             ('E os dados sensíveis dos meus clientes?', 'Definimos com você o que pode e o que não pode ir para a IA, conforme a LGPD e o código de ética da sua profissão.'),
             ('A IA substitui o profissional?', 'Não. A IA apoia o trabalho, mas todo conteúdo técnico, jurídico ou clínico precisa ser revisado por quem responde por ele.'),
             ('Qual a diferença entre o pack pronto e o sob medida?', 'O pack pronto é feito para as tarefas comuns de uma profissão. O sob medida é criado em reuniões com a sua equipe, a partir dos seus documentos e processos.')],
        form=('CProject Intelligence', 'Vamos colocar a IA para trabalhar?', 'Conte quais tarefas mais tomam tempo da sua equipe. Respondemos com o caminho ideal: pack pronto, sob medida ou automação.', 'Quero falar sobre IA')),
    '/growth/': dict(
        eb='Tráfego e conteúdo · CProject Growth', sym='crescer', parte='linha-growth.html',
        h1='Mais clientes <em class="g">chegando até você</em>',
        lead='Tráfego pago no Google e nas redes sociais e conteúdo para o Instagram com templates da sua marca. Cada um por R$ 500 por mês, ou os dois juntos de R$ 1.000 por R$ 750 por mês.',
        ctas=[('Quero o Growth', '#formulario'), ('Ver os planos', '#growth')],
        passos=[('Briefing', 'Entendemos o negócio, o público, a região e o objetivo dos anúncios e do conteúdo.'),
                ('Planejamento', 'Montamos as campanhas e, no plano de conteúdo, os templates da sua marca e o calendário do mês.'),
                ('No ar', 'Campanhas publicadas e posts aprovados por você antes de ir para as redes.'),
                ('Acompanhamento e ajustes', 'Conversamos sobre os resultados direto com quem faz e ajustamos o que for preciso.')],
        faq=[('Qual a diferença entre os dois planos?', 'O Growth Tráfego cuida dos anúncios pagos no Google e nas redes sociais. O Growth Conteúdo cria 12 posts personalizados por mês para o seu perfil, com templates feitos para a sua marca. Cada um custa R$ 500 por mês sozinho. Juntos, saem de R$ 1.000 por R$ 750 por mês.'),
             ('O que entra nos 12 posts do Growth Conteúdo?', 'Doze conteúdos por mês entre feed, carrossel, reels e stories, definidos com você no calendário do mês, com legenda pronta.'),
             ('Os templates são exclusivos?', 'Sim. Os templates são desenvolvidos só para a sua marca, com as suas cores, fontes e identidade visual. Não usamos modelo genérico.'),
             ('Como funciona o pagamento?', 'Cada plano custa R$ 500 por mês, ou R$ 750 por mês os dois juntos, cobrados todo mês. No Growth Tráfego, a verba dos anúncios é paga direto à plataforma, no cartão ou boleto do próprio cliente.'),
             ('A verba dos anúncios está inclusa no Growth Tráfego?', 'Não. Os R$ 500 por mês são pela gestão das campanhas. A verba dos anúncios é definida com você e fica por conta do cliente.'),
             ('Em quais plataformas vocês anunciam?', 'No Google e nas redes sociais. A escolha depende do seu público e do objetivo.'),
             ('Quanto devo investir em anúncios?', 'Depende da região, da concorrência e do objetivo. Definimos o valor junto com você no briefing.'),
             ('Recebo relatório dos resultados?', 'Sim. Todo mês você recebe um relatório com cliques, contatos e custo por contato.'),
             ('Combina com um site novo?', 'Sim. Anúncio bom precisa de uma página que converta: sites e landing pages da CProject Lab já saem preparados para isso.')],
        form=('CProject Growth', 'Vamos trazer mais clientes?', 'Conte sobre o seu negócio, a região que você atende e se o interesse é tráfego, conteúdo ou os dois. Respondemos com os próximos passos.', 'Quero o Growth')),
    '/data/': dict(
        eb='Dashboards e BI · CProject Data', sym='igual', parte='linha-data.html',
        h1='Decisões com base em <em class="g">dados</em>',
        lead='Dashboards e BI que reúnem os números da empresa em um só lugar, sem montar relatório na mão toda semana. Com planilha? O Lab Data transforma o seu Excel em painel por R$ {{preco:lab-data}}.',
        ctas=[('Quero um painel sob medida', '#formulario'), ('Conhecer o Lab Data · R$ {{preco:lab-data}}', '/lab-data/')],
        passos=[('Briefing e proposta', 'Você conta quais números precisa acompanhar; enviamos a proposta e, com a aprovação, 50% de entrada.'),
                ('Conexão dos dados', 'Ligamos o painel à sua planilha, sistema ou banco de dados.'),
                ('Configuração', 'Ajustamos indicadores, gráficos e filtros ao seu jeito de decidir.'),
                ('Painel no ar', 'Com os 50% restantes, o painel vai ao ar e você acompanha tudo por um link.')],
        faq=[('De onde vêm os dados?', 'Da sua planilha, do seu sistema ou do seu banco de dados. Conectamos as fontes ao painel.'),
             ('Os templates de BI já estão à venda?', 'Ainda não. Os primeiros templates por segmento estão em produção. Deixe o seu contato para ser avisado no lançamento.'),
             ('Preciso esperar os templates?', 'Não. Montamos um dashboard sob medida, com os seus indicadores e fontes de dados.')],
        form=('CProject Data', 'Quais números você quer enxergar?', 'Conte de onde vêm os dados da sua empresa e o que você precisa acompanhar.', 'Quero falar sobre dados')),
}


def showreel():
    caps = [(0, 'Ponto de partida', 'suaempresa.com.br/index.html'), (6, 'Design sob medida', 'norte-arquitetura.com.br'), (12, 'Responsivo', 'norte-arquitetura.com.br/celular'),
            (17, 'Motion', 'norte-arquitetura.com.br/#projetos'), (23, 'Performance', 'pagespeed · norte-arquitetura.com.br'), (26, 'SEO', 'google.com/search?q=arquitetura'),
            (29, 'Resultado', 'norte-arquitetura.com.br/contato')]
    bts = ''.join(f'<li><button type="button" data-t="{t}" data-url="{u}" aria-current="false"><b>0{i + 1}</b>{n}</button></li>' for i, (t, n, u) in enumerate(caps))
    return f'''<section class="sx-reel" id="showreel" aria-labelledby="t-reel" data-sx-reel data-dur="37" data-hud="Showreel"><div class="in sx-hd-w"><div class="sx-head"><span class="eb">Sob medida, em 37 segundos</span><h2 id="t-reel">Do site comum ao site <em class="g">que trabalha por você</em></h2><p>Design, motion, performance e SEO: veja como uma página nasce no laboratório.</p></div></div><div class="sx-pin"><div class="in">

<div class="sx-stage"><div class="sx-glow" aria-hidden="true"></div><div class="sx-frame">
<div class="sx-bar"><span class="sx-dots" aria-hidden="true"><i></i><i></i><i></i></span><span class="sx-url" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg><span data-sx-url><b>suaempresa.com.br</b>/index.html</span></span><span class="sx-live">Em produção</span></div>
<div class="sx-screen" style="background-image:url(/assets/video/sob-medida-poster.webp)"><video playsinline muted loop preload="none" poster="/assets/video/sob-medida-poster.webp" data-sx-d="/assets/video/sob-medida-1080.mp4" data-sx-m="/assets/video/sob-medida-540.mp4" aria-label="Vídeo: como a CProject Lab cria um site sob medida, do design ao resultado"></video>
<button class="sx-play" type="button" aria-label="Reproduzir vídeo"><svg viewBox="0 0 24 24" fill="currentColor"><path d="M8 5.5v13a1 1 0 0 0 1.5.86l11-6.5a1 1 0 0 0 0-1.72l-11-6.5A1 1 0 0 0 8 5.5z"/></svg></button></div>
<div class="sx-ctl"><button type="button" data-sx-pp aria-label="Reproduzir vídeo"></button><div class="sx-tr"></div><span class="sx-tm">0:00 / 0:37</span>
<button type="button" class="snd" data-sx-snd aria-pressed="false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 5 6 9H2v6h4l5 4z"/><path d="M15.5 8.5a5 5 0 0 1 0 7M19 5a10 10 0 0 1 0 14"/></svg><span>Ativar som</span></button>
<button type="button" data-sx-fs aria-label="Tela cheia"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/></svg></button></div>
</div><ol class="sx-caps" hidden>{bts}</ol></div>
</div></div></section>'''


def pagespeed():
    gs = [('des', 'Desempenho'), ('ace', 'Acessibilidade'), ('bp', 'Boas práticas'), ('seo', 'SEO')]
    gauges = ''.join(f'<div class="ps-g" data-g="{k}"><svg viewBox="0 0 64 64" aria-hidden="true"><circle class="bg" cx="32" cy="32" r="27"/><circle class="fg" cx="32" cy="32" r="27"/></svg><b>0</b><span>{n}</span></div>' for k, n in gs)
    ms = [('fcp', 'Primeira renderização'), ('lcp', 'Maior renderização (LCP)'), ('tbt', 'Bloqueio total'), ('cls', 'Mudança de layout (CLS)'), ('si', 'Índice de velocidade')]
    mets = ''.join(f'<li data-m="{k}"><i></i><span>{n}</span><b>—</b></li>' for k, n in ms)
    return f'''<section class="sec ps-sec" id="performance" aria-labelledby="t-ps" data-hud="Performance"><div class="in">
<div class="hd rv"><span class="eb">Performance comprovada</span><h2 id="t-ps">Rápido de verdade, <em class="g">medido pelo Google</em></h2><p>Site lento perde cliente antes de carregar. Veja a diferença entre um site comum e um site feito pela CProject Lab no relatório de desempenho.</p></div>
<div class="ps-wrap rv"><div class="psp" data-ps data-modo="comum" data-disp="m">
<div class="ps-top"><span class="ps-tt">Relatório de desempenho</span><span class="ps-url"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" aria-hidden="true"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg><span data-ps-url>sitecomum.com.br</span></span>
<div class="ps-dev" role="tablist" aria-label="Dispositivo"><button type="button" role="tab" data-d="m" aria-selected="true">Celular</button><button type="button" role="tab" data-d="d" aria-selected="false">Computador</button></div></div>
<div class="ps-scan" aria-hidden="true"><i></i></div>
<div class="ps-body"><div class="ps-gs">{gauges}</div>
<div class="ps-ms"><p class="ps-mt">Métricas de carregamento</p><ul>{mets}</ul></div></div>
<div class="ps-ft"><div class="ps-sw" role="group" aria-label="Comparar"><button type="button" data-modo="comum" aria-pressed="true">Site comum</button>
<button type="button" class="ps-cp" data-modo="cproject" aria-pressed="false"><img src="/assets/brand/isotipo.svg" alt="" width="18" height="18">Com a CProject</button></div>
<p class="ps-st" aria-live="polite" data-ps-st>Toque em <b>Com a CProject</b> para analisar de novo.</p></div>
<div class="ps-ok" aria-hidden="true"><span>Performance comprovada</span></div>
</div><p class="ps-nota">Simulação ilustrativa. Os números variam por projeto; cada site da CProject Lab é medido no PageSpeed Insights antes da entrega.</p></div>
</div></section>'''


def produto(path):
    d = PRODUTOS[path]
    sites = path == '/sites-e-landing-pages/'
    vis = None if sites else PREVIAS.get(path)
    corpo = [topo(d['eb'], d['h1'], d['lead'], d['ctas'], d['sym'], vis=vis), parte(d['parte'])]
    if sites:
        corpo += [pagespeed(), showreel()]
    if 'extra' in d:
        corpo.append(d['extra']())
    corpo.append(etapas('Como funciona', d.get('passos_titulo', 'Do primeiro contato <em class="g">ao resultado</em>'), 'Um processo simples, com você acompanhando cada etapa.', d['passos'],
                        'sec light white' if sites else 'sec light'))
    corpo.append(faq(d['faq'], 'sec light' if sites else 'sec light white'))
    i, t, x, b = d['form']
    corpo.append(formulario(d['eb'], t, x, i, b, NOTA_CONSULTORIA))
    return '\n\n'.join(corpo)


def catalogo():
    return '\n\n'.join([
        topo('Catálogo', 'Escolha e compre <em class="g">direto</em>', 'Packs de IA por profissão e templates de BI por segmento, com preço fechado e compra na hora.',
             [('Packs de IA', '#packs'), ('Templates de BI', '#bi')], 'chevrons'),
        parte('catalogo-packs.html'), parte('catalogo-bi.html'),
        formulario('Dúvidas sobre o catálogo', 'Ficou alguma dúvida?', 'Fale com a gente antes de comprar. Se o seu nicho ou segmento não estiver no catálogo, também dá para criar sob medida.', 'Catálogo', 'Enviar dúvida', NOTA_CONSULTORIA)])


# ---------------------------------------------------------------- montagem
ORG = json.loads(parte('jsonld-org.json'))


def faq_ld(itens):
    return {'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in itens]}


def jsonld(path, nome, faqs):
    if path == '/':
        g = [x for x in ORG['@graph'] if x.get('@type') != 'FAQPage'] + [faq_ld(FAQ_HOME)]
        return {'@context': 'https://schema.org', '@graph': g}
    trilha = [{'@type': 'ListItem', 'position': 1, 'name': 'Início', 'item': SITE + '/'},
              {'@type': 'ListItem', 'position': 2, 'name': nome, 'item': SITE + path}]
    g = [{'@type': 'WebPage', '@id': SITE + path + '#pagina', 'url': SITE + path, 'name': nome,
          'isPartOf': {'@id': SITE + '/#site'}, 'about': {'@id': SITE + '/#org'}, 'inLanguage': 'pt-BR'},
         {'@type': 'BreadcrumbList', 'itemListElement': trilha}]
    if path in SERVICOS:
        tipo, descr, ofertas = SERVICOS[path]
        sv = {'@type': 'Service', '@id': SITE + path + '#servico', 'name': nome, 'serviceType': tipo, 'description': descr,
              'url': SITE + path, 'provider': {'@id': SITE + '/#org'}, 'inLanguage': 'pt-BR',
              'areaServed': [{'@type': 'Place', 'name': 'Baixada Santista, SP'}, {'@type': 'Country', 'name': 'Brasil'}]}
        if ofertas:
            sv['hasOfferCatalog'] = {'@type': 'OfferCatalog', 'name': nome, 'itemListElement': [
                {'@type': 'Offer', 'name': n, 'price': f'{v:.2f}', 'priceCurrency': 'BRL', 'url': SITE + path,
                 **({'priceSpecification': {'@type': 'UnitPriceSpecification', 'price': f'{v:.2f}', 'priceCurrency': 'BRL', 'unitCode': 'MON'}} if mensal else {})}
                for n, v, mensal in ofertas]}
        g[0]['mainEntity'] = {'@id': SITE + path + '#servico'}
        g.append(sv)
    if faqs:
        g.append(faq_ld(faqs))
    return {'@context': 'https://schema.org', '@graph': g}


SERVICOS = {
    '/consultoria/': ('Consultoria em transformação digital', 'Entrevista inicial gratuita e plano de ação com soluções digitais, prazos e orçamento.', [('Entrevista inicial', 0, False)]),
    '/sites-e-landing-pages/': ('Criação de sites e landing pages', 'Sites institucionais e landing pages sob medida, com SEO, performance e contato pelo WhatsApp.',
                                [('Landing Page Hospedada', 297, False), ('Landing Page Personalizada (a partir de)', 1000, False), ('Site Institucional + Painel (a partir de)', 1994, False)]),
    '/sistemas-lab/': ('Software de gestão por assinatura', 'Sistemas de gestão por nicho: Sorrirmos para clínicas odontológicas e Cortando para barbearias.', None),
    '/intelligence/': ('Inteligência artificial e automação de processos', 'Packs de IA por profissão, IA sob medida e automações, inclusive pelo WhatsApp.', None),
    '/growth/': ('Gestão de tráfego pago e marketing de conteúdo', 'Campanhas no Google e nas redes sociais e 12 posts personalizados por mês com templates da marca.',
                 [('Growth Tráfego', 500, True), ('Growth Conteúdo', 500, True), ('Growth Tráfego + Conteúdo', 750, True)]),
    '/lab-data/': ('Dashboard automático para planilhas', 'Dashboard que lê planilhas Excel ou CSV e gera KPIs, gráficos, achados escritos e modo apresentação.',
                   [('CProject Lab Data · preço de lançamento', PRECOS['lab-data'][0], False)]),
    '/sobra/': ('Aplicativo de orçamento doméstico', 'Aplicativo de finanças pessoais que mostra quanto a pessoa pode gastar por dia, com cartões, contas fixas, metas, relatórios e agentes de alerta.',
                [('Sobra. · preço de lançamento', PRECOS['sobra'][0], False)]),
    '/data/': ('Business intelligence e dashboards', 'Dashboards e BI sob medida, templates por segmento e integração de dados.', None),
}


def pagina(path, titulo, desc, nome, corpo, og, faqs=None):
    jl = jsonld(path, nome, faqs)
    if path == '/lab-data/':
        jl['@graph'].append({'@type': 'VideoObject', 'name': 'CProject Lab Data em ação', 'description': 'Em 26 segundos, uma planilha de vendas vira indicadores, gráfico, achados escritos e apresentação no CProject Lab Data.',
                             'thumbnailUrl': SITE + '/assets/labdata/promo-poster.webp', 'contentUrl': SITE + '/assets/labdata/promo-1920.mp4', 'uploadDate': '2026-12-09', 'duration': 'PT26S', 'inLanguage': 'pt-BR'})
    ld = json.dumps(jl, ensure_ascii=False, separators=(',', ':'))
    head = re.sub(r'\?v=\d+', '?v=' + VERSAO, parte('head-comum.html'))
    sx = path == '/sites-e-landing-pages/'
    sb = path == '/sobra/'
    lab = path == '/lab-data/' or sb
    xp_lab = (f'\n<link rel="stylesheet" href="/assets/sobra.css?v={VERSAO}">\n<link rel="preload" as="image" href="/assets/sobra/d-inicio.webp">' if sb
              else '\n<link rel="preload" as="image" href="/assets/labdata/poster.webp">')
    xp_head = f'\n<link rel="stylesheet" href="/assets/sites-xp.css?v={VERSAO}">' if sx else f'\n<link rel="stylesheet" href="/assets/labdata.css?v={VERSAO}">' + xp_lab if lab else ''
    xp_body = ' class="pg-sites"' if sx else ' class="pg-lab pg-sobra"' if sb else ' class="pg-lab"' if lab else ''
    xp_js = f'\n<script src="/assets/sites-xp.js?v={VERSAO}" defer></script>' if sx else f'\n<script src="/assets/labdata.js?v={VERSAO}" defer></script>' if lab else ''
    return f'''<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{titulo}</title>
<meta name="description" content="{desc}">
<meta name="robots" content="index,follow,max-image-preview:large,max-snippet:-1,max-video-preview:-1">
<meta name="google-site-verification" content="2vNHLOhcScBZVfOb1E5L3fmq1Gl3uFsUojf6T8sinZ4">
<link rel="canonical" href="{SITE}{path}">
<meta name="theme-color" content="#1D131E">
<meta property="og:type" content="website"><meta property="og:locale" content="pt_BR"><meta property="og:site_name" content="CProject Lab">
<meta property="og:title" content="{titulo}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{SITE}{path}">
<meta property="og:image" content="{SITE}/assets/og/{og}.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="{nome} · CProject Lab">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{titulo}"><meta name="twitter:description" content="{desc}"><meta name="twitter:image" content="{SITE}/assets/og/{og}.png">
{head}
<script src="/_vercel/insights/script.js" defer></script>{xp_head}
<script type="application/ld+json">{ld}</script>
</head>
<body{xp_body}>
{cabecalho(path)}
<main id="conteudo">
{corpo}
</main>
{rodape()}
{parte('whatsapp-flutuante.html')}
<script src="/assets/checkout.js?v={VERSAO}" defer></script>
<script src="/assets/site.js?v={VERSAO}" defer></script>{xp_js}
</body>
</html>
'''


FAQ_LABDATA = [
    ('Preciso instalar alguma coisa?', 'Não. O Lab Data funciona no navegador do computador: você abre, carrega a planilha e o painel aparece.'),
    ('Quais arquivos ele lê?', 'Planilhas do Excel (.xlsx, .xls e .xlsm), CSV, TSV e ODS. Se o arquivo tiver várias abas, você escolhe analisar todas juntas ou só uma.'),
    ('Funciona com qualquer planilha?', 'Funciona com planilhas em formato de tabela, com uma linha por registro e os nomes das colunas na primeira linha. O Lab Data reconhece sozinho datas, valores, categorias, status e identificadores, e você pode corrigir o tipo de uma coluna se precisar.'),
    ('Meus dados ficam seguros?', 'A leitura da planilha acontece no seu navegador: o arquivo é aberto no seu próprio computador para montar o painel.'),
    ('Posso usar nas reuniões com clientes?', 'Sim. O modo apresentação gera slides em tela cheia com capa, indicadores, evolução e composição, e o resumo dos achados pode ser copiado para e-mail ou WhatsApp.'),
    ('Os modelos de planilha funcionam no Google Sheets?', 'Sim. Os modelos são arquivos .xlsx que abrem no Excel e no Google Sheets (Arquivo > Importar). Cada um traz dados de exemplo, um painel com fórmulas e gráficos e a aba Como usar com o passo a passo.'),
    ('Como recebo um modelo pago?', 'Você paga com Pix no checkout seguro e o botão de download aparece na tela assim que o pagamento é aprovado. O mesmo link chega no seu e-mail. Os gratuitos são baixados na hora, depois de informar seu contato.'),
    ('Como faço a compra?', 'Clique em comprar, preencha seus dados no checkout seguro e pague com Pix pelo Mercado Pago. Assim que o pagamento é aprovado, o acesso é liberado na tela e enviado para o seu e-mail.'),
]


MODELOS = [
    # arquivo (grátis) ou slug do checkout (pago), área, título, descrição, itens, preço (0 = grátis; None = do catálogo), prévia
    ('fluxo-de-caixa-v1.xlsx', 'Financeiro', 'Fluxo de caixa simples', 'Entradas, saídas e saldo mês a mês, com as categorias que mais pesam no caixa.',
     ['Saldo mensal e acumulado', 'Contas previstas a pagar', 'Saídas por categoria'], 0, 'bars'),
    ('leads-e-funil-v1.xlsx', 'Comercial', 'Leads e funil de vendas', 'Cada contato, a etapa da negociação e quais origens trazem mais vendas.',
     ['Funil por etapa', 'Conversão por origem e responsável', 'Evolução mês a mês'], 0, 'funnel'),
    ('agenda-e-retorno-de-pacientes-v1.xlsx', 'Clínicas e consultórios', 'Agenda e retorno de pacientes', 'Atendimentos, faltas, faturamento por profissional e os retornos que precisam ser chamados.',
     ['Taxa de faltas', 'Faturamento por profissional e procedimento', 'Retornos vencidos e próximos'], 0, 'line'),
    ('comissao-de-profissionais-v1.xlsx', 'Salões e barbearias', 'Comissão de profissionais', 'O fechamento do mês pronto: quanto cada profissional faturou e quanto recebe.',
     ['Comissão por profissional', 'Faturamento por serviço', 'Formas de pagamento'], 0, 'cols'),
    ('modelo-vendas-metas', 'Comercial', 'Controle de vendas e metas', 'Faturamento, ticket médio e o ranking de vendedores contra a meta do mês.',
     ['Vendedores x meta', 'Produtos e canais', 'Meta x realizado no ano'], None, 'cols'),
    ('modelo-trafego-pago', 'Marketing', 'Dashboard de tráfego pago', 'Meta Ads e Google Ads num painel só, com custo por lead, custo por venda e ROAS.',
     ['CTR, CPC e CPM', 'Por plataforma e campanha', 'Investimento x receita no ano'], None, 'line'),
    ('modelo-dre', 'Financeiro', 'DRE gerencial', 'O resultado do negócio mês a mês, da receita bruta ao lucro líquido.',
     ['Margem de contribuição', 'Ponto de equilíbrio', 'Análise vertical do ano'], None, 'bars'),
    ('modelo-marketplace', 'Marketplaces', 'Rentabilidade de marketplace', 'Lucro real no Mercado Livre e na Shopee depois de tarifa, frete, ads, custo e imposto.',
     ['Lucro por marketplace', 'Curva ABC automática', 'Margem por produto'], None, 'abc'),
]

MODELOS = [(*m[:5], PRECOS[m[0]][0] if m[5] is None else m[5], m[6]) for m in MODELOS]

DIALOGO_MODELO = '''<dialog class="md-dlg" id="md-dlg" aria-labelledby="md-dlg-t">
<button class="md-x" type="button" data-md-fechar aria-label="Fechar">&times;</button>
<form class="fm md-f" novalidate data-md-form>
<span class="eb">Modelo grátis</span><h3 id="md-dlg-t">Baixar <span data-md-titulo></span></h3>
<p class="md-f-p">Deixe seu contato e o download começa na hora. A planilha vem com dados de exemplo e o passo a passo na aba Como usar.</p>
<input type="hidden" name="interesse" value="">
<div class="fl w"><label for="m-nome">Nome</label><input id="m-nome" name="nome" autocomplete="name" maxlength="120" required></div>
<div class="fl w"><label for="m-mail">Melhor e-mail</label><input id="m-mail" name="email" type="email" inputmode="email" autocomplete="email" maxlength="160" required placeholder="voce@empresa.com.br"></div>
<div class="fl w"><label for="m-wpp">Telefone (WhatsApp)</label><input id="m-wpp" name="whatsapp" type="tel" inputmode="tel" autocomplete="tel" maxlength="20" required placeholder="(13) 90000-0000"></div>
<div class="hp" aria-hidden="true"><label for="m-site">Site</label><input id="m-site" name="site" tabindex="-1" autocomplete="off"></div>
<button class="btn ld-buy" type="submit">Baixar a planilha</button>
<p class="fmsg" role="status" aria-live="polite"></p>
<p class="ld-amo-lg">Usamos seus dados só para falar com você sobre os produtos da CProject. Veja a <a href="/politica-de-privacidade/">política de privacidade</a>.</p>
</form>
<div class="md-ok" data-md-ok hidden><span class="md-ok-i" aria-hidden="true"></span><h3>Download iniciado</h3><p>Não começou? <a href="#" data-md-link download>Clique aqui para baixar</a>.</p>
<p class="md-ok-up">Preencheu a planilha? Carregue no <a href="#comprar" data-md-fechar>Lab Data</a> e receba o painel com achados escritos e modo apresentação.</p></div>
</dialog>'''


def previa(tipo):
    """mini painel ilustrativo do card (desenho, sem dados)."""
    kp = '<rect x="8" y="8" width="58" height="22" rx="5" class="k"/><rect x="72" y="8" width="58" height="22" rx="5" class="k"/><rect x="136" y="8" width="58" height="22" rx="5" class="k"/>'
    if tipo == 'bars':
        hs = [30, 42, 36, 50, 46, 58, 54, 66]
        g = ''.join(f'<rect x="{14 + i * 22}" y="{104 - h}" width="9" height="{h}" rx="2" class="a"/><rect x="{24 + i * 22}" y="{104 - round(h * .6)}" width="9" height="{round(h * .6)}" rx="2" class="b"/>' for i, h in enumerate(hs))
    elif tipo == 'cols':
        hs = [62, 48, 40, 30, 22]
        g = ''.join(f'<rect x="{18 + i * 36}" y="{104 - h}" width="24" height="{h}" rx="3" class="{"a" if i else "b"}"/>' for i, h in enumerate(hs))
    elif tipo == 'funnel':
        ws_ = [176, 140, 104, 70, 40]
        g = ''.join(f'<rect x="{round(101 - w / 2)}" y="{40 + i * 13}" width="{w}" height="10" rx="3" class="{"b" if i == 4 else "a"}"/>' for i, w in enumerate(ws_))
    elif tipo == 'line':
        pts = [(14, 90), (38, 80), (62, 84), (86, 66), (110, 70), (134, 52), (158, 56), (186, 42)]
        d = 'M' + ' L'.join(f'{x} {y}' for x, y in pts)
        g = f'<path d="{d} L186 104 L14 104 Z" class="f"/><path d="{d}" class="l"/><circle cx="186" cy="42" r="3" class="d"/>'
    else:  # curva abc
        hs = [64, 50, 38, 26, 18, 12, 9, 7]
        g = ''.join(f'<rect x="{14 + i * 22}" y="{104 - h}" width="16" height="{h}" rx="2" class="{"a" if i < 3 else "c" if i > 4 else "b"}"/>' for i, h in enumerate(hs))
        g += '<path d="M22 70 L44 56 L66 47 L88 42 L110 39 L132 37 L154 36 L176 35" class="l"/>'
    return f'<svg class="md-prev" viewBox="0 0 202 112" aria-hidden="true">{kp}{g}</svg>'


def modelos():
    tag_ld = '<span class="md-ld"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12.5 4.5 4.5L19 7.5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>Compatível com o Lab Data</span>'
    cards = []
    for ref, area, tit, desc, itens, preco, prev in MODELOS:
        li = ''.join(f'<li>{x}</li>' for x in itens)
        if preco:
            selo = f'<span class="md-sel pago">R$ {reais(preco)}</span>'
            cta = f'<a class="btn md-cta" href="/checkout/?p={ref}" data-origem="modelos" data-plano="{tit}">Comprar por R$ {reais(preco)}</a>'
            tipo = 'pago'
        else:
            selo = '<span class="md-sel gratis">Grátis</span>'
            cta = f'<button class="btn o md-cta" type="button" data-md-gratis="/assets/templates/{ref}" data-md-nome="{tit}">Baixar grátis</button>'
            tipo = 'gratis'
        cards.append(f'<li class="md-card" data-md-tipo="{tipo}"><div class="md-top">{previa(prev)}{selo}</div><div class="md-body"><span class="md-area">{area}</span><h3>{tit}</h3><p>{desc}</p><ul>{li}</ul>'
                     f'<div class="md-meta"><span>Excel e Google Sheets</span>{tag_ld}</div>{cta}</div></li>')
    qt = {'todos': len(MODELOS), 'gratis': sum(1 for m in MODELOS if not m[5]), 'pago': sum(1 for m in MODELOS if m[5])}
    filtros = ''.join(f'<button type="button" aria-pressed="{"true" if k == "todos" else "false"}" data-md-f="{k}">{n} <small>{qt[k]}</small></button>'
                      for k, n in [('todos', 'Todos'), ('gratis', 'Grátis'), ('pago', 'Completos')])
    pacote = ('<div class="md-pack rv" data-md-pack><div><span class="eb">Pacote completo</span><h3>Os 4 modelos completos num arquivo só</h3><p>Vendas e metas, tráfego pago, DRE gerencial e rentabilidade de marketplace, pelo valor de menos de três.</p></div>'
              '<div class="md-pack-r"><div class="ld-price"><span class="de">de <s>R$ {{de:modelo-pacote}}</s></span><span class="por"><small>R$</small><b>{{preco:modelo-pacote}}</b></span></div>'
              '<a class="btn ld-buy" href="/checkout/?p=modelo-pacote" data-origem="modelos" data-plano="Pacote de modelos">Comprar o pacote</a><p class="ld-n">Pix no checkout seguro. Download liberado assim que o pagamento é aprovado.</p></div></div>')
    return (f'<section class="sec md" id="modelos" aria-labelledby="t-md"><div class="in">'
            f'<div class="hd rv"><span class="eb">Modelos prontos</span><h2 id="t-md">Planilhas com painel pronto para <em class="g">organizar os seus números</em></h2>'
            f'<p>Baixe os modelos gratuitos ou escolha os completos. Todos abrem no Excel e no Google Sheets e já vêm no formato que o Lab Data lê: preencheu, carregou, o painel aparece.</p></div>'
            f'<div class="md-fil rv" role="group" aria-label="Filtrar modelos">{filtros}</div>'
            f'<ul class="md-grid rv">{"".join(cards)}</ul>{pacote}'
            f'<p class="md-sob rv">Precisa de um painel para o seu processo? <a href="/data/">Montamos sob medida com o CProject Data</a>.</p>'
            f'</div>{DIALOGO_MODELO}</section>')


def labdata():
    fim = '<section class="sec ld-fim" aria-labelledby="t-fim"><div class="in"><div class="hd rv"><h2 id="t-fim">Sua próxima reunião começa <em class="g">com o painel pronto</em></h2><p>De R$ {{de:lab-data}} por R$ {{preco:lab-data}} no lançamento.</p></div><div class="ctas rv" style="justify-content:center"><a class="btn ld-buy" href="/checkout/?p=lab-data" data-origem="fim" data-plano="Lab Data">Quero o Lab Data por R$ {{preco:lab-data}}</a></div></div></section>'
    return parte('lab-data.html') + modelos() + faq(FAQ_LABDATA) + fim


FAQ_SOBRA = [
    ('Preciso conectar minha conta do banco?', 'Não. O Sobra. não pede senha nem acesso ao seu banco. Você lança os gastos em segundos ou importa o extrato que o próprio banco gera, em OFX ou CSV.'),
    ('Funciona no celular?', 'Sim. O Sobra. abre no navegador do celular e do computador, e você pode adicioná-lo à tela inicial para usar como um aplicativo. Abra o seu link de acesso em cada aparelho que for usar.'),
    ('Como o Sobra. calcula quanto posso gastar por dia?', 'Ele soma o que você recebe no mês, desconta contas fixas, faturas, o que vai para as metas e o que já foi gasto no dia a dia, e divide o resto pelos dias que faltam até o fim do mês.'),
    ('Recebo em mais de uma data. Funciona para mim?', 'Funciona. Você cadastra cada recebimento com o seu dia, por exemplo salário no dia 30 e adiantamento no dia 15, e o Sobra. considera os dois.'),
    ('Onde ficam os meus dados?', 'Os lançamentos ficam salvos no próprio aparelho, no navegador que você usa. Você pode fazer backup em arquivo a qualquer momento e restaurar em outro aparelho.'),
    ('Tem mensalidade?', 'Não. O pagamento é único: você paga R$ {{preco:sobra}} uma vez e usa sem mensalidade.'),
    ('E se eu não gostar?', 'Você tem 7 dias de garantia. Peça o reembolso pelo WhatsApp ou pelo e-mail contato@cproject.com.br e devolvemos o valor integral.'),
    ('Como faço a compra?', 'Clique em comprar, preencha seus dados no checkout seguro e pague com Pix pelo Mercado Pago. Assim que o pagamento é aprovado, o seu link de acesso pessoal aparece na tela e chega no seu e-mail.'),
]


def sobra():
    fim = '<section class="sec ld-fim" aria-labelledby="t-fim"><div class="in"><div class="hd rv"><h2 id="t-fim">Comece o próximo mês <em class="g">sabendo quanto vai sobrar</em></h2><p>De R$ {{de:sobra}} por R$ {{preco:sobra}}, pagamento único. Garantia de 7 dias.</p></div><div class="ctas rv" style="justify-content:center"><a class="btn ld-buy" href="/checkout/?p=sobra" data-origem="fim" data-plano="Sobra">Quero o Sobra. por R$ {{preco:sobra}}</a></div></div></section>'
    return parte('sobra.html') + faq(FAQ_SOBRA) + fim


PAGINAS = [
    ('/', 'CProject Lab · Sites, sistemas, IA e tráfego pago',
     'Criamos sites, landing pages, sistemas de gestão, IA, automações e tráfego pago para o seu negócio. Consultoria gratuita. Baixada Santista e todo o Brasil.',
     'Início', home, 'home', None),
    ('/consultoria/', 'Consultoria digital gratuita para o seu negócio · CProject',
     'Entrevista inicial gratuita para entender o seu negócio e montar um plano de ação com as soluções digitais certas, prazos e orçamento. Sem compromisso.',
     'CProject Consulting', consultoria, 'consultoria', FAQ_CONSULTORIA),
    ('/sites-e-landing-pages/', 'Criação de sites e landing pages · CProject Lab',
     'Criação de sites institucionais e landing pages sob medida: rápidos no celular, com SEO, painel admin e contato pelo WhatsApp. A partir de 2x de R$ 500.',
     'Sites e landing pages', lambda: produto('/sites-e-landing-pages/'), 'sites', PRODUTOS['/sites-e-landing-pages/']['faq']),
    ('/sistemas-lab/', 'Sistemas de gestão para clínicas e barbearias · CProject',
     'Sistemas de gestão personalizados para nichos específicos, por assinatura: Sorrirmos para clínicas odontológicas e Cortando para barbearias.',
     'Sistemas Lab', lambda: produto('/sistemas-lab/'), 'sistemas-lab', PRODUTOS['/sistemas-lab/']['faq']),
    ('/intelligence/', 'IA e automação para empresas · CProject Intelligence',
     'Packs de IA por profissão, inteligência artificial sob medida para a sua empresa e automações de processos, inclusive atendimento pelo WhatsApp.',
     'CProject Intelligence', lambda: produto('/intelligence/'), 'intelligence', PRODUTOS['/intelligence/']['faq']),
    ('/growth/', 'Gestão de tráfego pago e conteúdo · CProject Growth',
     'Tráfego pago no Google e nas redes sociais e 12 posts personalizados por mês com templates da sua marca. R$ 500 por mês cada ou R$ 750 os dois.',
     'CProject Growth', lambda: produto('/growth/'), 'growth', PRODUTOS['/growth/']['faq']),
    ('/data/', 'Dashboards e BI para empresas · CProject Data',
     'Dashboards e BI sob medida, templates por segmento e integração dos seus dados para acompanhar vendas, custos e metas e decidir com base em números.',
     'CProject Data', lambda: produto('/data/'), 'data', PRODUTOS['/data/']['faq']),
    ('/lab-data/', 'Lab Data: planilha vira dashboard · R$ {{preco:lab-data}} · CProject',
     'Envie sua planilha de Excel e receba um dashboard com KPIs, gráficos, achados escritos e modo apresentação. De R$ {{de:lab-data}} por R$ {{preco:lab-data}} no lançamento.',
     'CProject Lab Data', labdata, 'lab-data', FAQ_LABDATA),
    ('/sobra/', 'Sobra.: saiba quanto pode gastar hoje · R$ {{preco:sobra}} · CProject',
     'Aplicativo de orçamento doméstico que mostra quanto você pode gastar por dia, com cartões, contas fixas, metas e alertas. Sem mensalidade: de R$ {{de:sobra}} por R$ {{preco:sobra}}.',
     'Sobra.', sobra, 'sobra', FAQ_SOBRA),
]


def main():
    for path, titulo, desc, nome, fn, og, faqs in PAGINAS:
        destino = RAIZ / (path.strip('/') or '.') / 'index.html'
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(com_precos(pagina(path, titulo, desc, nome, fn(), og, faqs)), encoding='utf-8')
        print('ok', path)
    for arq, path in [('404.html', '/404'), ('politica-de-privacidade/index.html', '/politica-de-privacidade/')]:
        p = RAIZ / arq
        t = p.read_text(encoding='utf-8')
        t = re.sub(r'<a class="skip".*?</header>', lambda m: cabecalho(path), t, count=1, flags=re.S)
        t = re.sub(r'<footer>.*?</footer>', lambda m: rodape(), t, count=1, flags=re.S)
        t = re.sub(r'\?v=\d+', '?v=' + VERSAO, t)
        p.write_text(com_precos(t), encoding='utf-8')
    # sitemap: lastmod só muda quando o conteúdo da página muda (ignora a versão dos arquivos)
    import hashlib, json as _j
    reg_p = RAIZ / '_tools' / 'lastmod.json'
    reg = _j.loads(reg_p.read_text()) if reg_p.exists() else {}
    urls = [p for p, *_ in PAGINAS] + ['/politica-de-privacidade/', '/en/portfolio/']
    linhas = []
    for u in urls:
        arq = RAIZ / (u.strip('/') or '.') / 'index.html'
        h = hashlib.sha1(re.sub(r'\?v=\d+', '', arq.read_text(encoding='utf-8')).encode()).hexdigest()
        if reg.get(u, {}).get('h') != h:
            reg[u] = {'h': h, 'd': HOJE}
        img = re.search(r'property="og:image" content="([^"]+)"', arq.read_text(encoding='utf-8'))
        pri = '1.0' if u == '/' else '0.3' if 'privacidade' in u else '0.6' if u.startswith('/en/') else '0.8'
        linhas.append(f'  <url><loc>{SITE}{u}</loc><lastmod>{reg[u]["d"]}</lastmod><priority>{pri}</priority>'
                      + (f'<image:image><image:loc>{img.group(1)}</image:loc></image:image>' if img else '') + '</url>\n')
    reg_p.write_text(_j.dumps(reg, indent=1, ensure_ascii=False))
    (RAIZ / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n'
                                      + ''.join(linhas) + '</urlset>\n', encoding='utf-8')


if __name__ == '__main__':
    main()
