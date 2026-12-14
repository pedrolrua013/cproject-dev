// Catálogo dos produtos vendidos no checkout. O preço vale só daqui (o navegador nunca define valor).
// entrega: link de acesso liberado depois do pagamento aprovado (entregaEnv permite trocar pela Vercel sem novo deploy).
// arquivo: modelos de planilha pagos. Ficam em api/_arquivos/ e só saem pela /api/template depois do Pix aprovado.
const modelo = (titulo, descricao, valor, arquivo, itens, de) => ({
  titulo, descricao, valor, de, arquivo, tipo: 'modelo', voltar: '/lab-data/#modelos',
  itens: [...itens, 'Arquivo .xlsx para Excel e Google Sheets', 'Compatível com o Lab Data'],
});

module.exports = {
  'lab-data': {
    titulo: 'CProject Lab Data',
    descricao: 'Dashboard que lê sua planilha e entrega indicadores, insights e apresentação prontos.',
    valor: 97.00,
    de: 497.00,
    imagem: '/assets/labdata/poster.webp',
    voltar: '/lab-data/',
    entrega: 'https://cproject.com.br/dashboard/',
    entregaEnv: 'LAB_DATA_URL',
    proximoPasso: 'carregar a sua planilha',
    botao: 'Acessar o dashboard',
    itens: ['Leitura de .xlsx, .xls, .csv e .ods', 'KPIs, tendência, rankings e insights escritos', 'Modo apresentação em tela cheia'],
  },
  'modelo-vendas-metas': modelo('Modelo · Controle de vendas e metas',
    'Faturamento, ticket médio e ranking de vendedores contra a meta, com produtos, canais e o ano.', 47.00, 'controle-de-vendas-e-metas.xlsx',
    ['Painel do mês com vendedores x meta', 'Produtos, canais e evolução do ano']),
  'modelo-trafego-pago': modelo('Modelo · Dashboard de tráfego pago',
    'Meta Ads e Google Ads num painel só: CTR, CPC, custo por lead, custo por venda e ROAS.', 47.00, 'dashboard-de-trafego-pago.xlsx',
    ['Indicadores por plataforma e campanha', 'Evolução do investimento e do retorno no ano']),
  'modelo-dre': modelo('Modelo · DRE gerencial',
    'Demonstrativo de resultado mês a mês, com margem de contribuição e ponto de equilíbrio.', 67.00, 'dre-gerencial.xlsx',
    ['DRE mês a mês com análise vertical', 'Margem de contribuição e ponto de equilíbrio']),
  'modelo-marketplace': modelo('Modelo · Rentabilidade de marketplace',
    'Lucro real no Mercado Livre e na Shopee depois de tarifa, frete, ads, custo e imposto, com Curva ABC.', 67.00, 'rentabilidade-de-marketplace.xlsx',
    ['Lucro e margem por marketplace', 'Curva ABC automática dos produtos']),
  'modelo-pacote': modelo('Pacote · 4 modelos pagos',
    'Vendas e metas, tráfego pago, DRE gerencial e rentabilidade de marketplace num arquivo .zip.', 147.00, 'pacote-modelos-cproject.zip',
    ['Os 4 modelos pagos da CProject Lab'], 228.00),
  'sobra': {
    titulo: 'Sobra.',
    descricao: 'Orçamento doméstico que mostra quanto você pode gastar por dia, com cartões, contas fixas, metas e alertas.',
    valor: 97.00,
    de: 297.00,
    imagem: '/assets/sobra/d-inicio.webp',
    voltar: '/sobra/',
    entrega: 'https://sobra-ten-mu.vercel.app/',
    entregaEnv: 'SOBRA_URL',
    licenca: true, // o link sai assinado (LICENCA_CHAVE) e o app só abre com ele
    proximoPasso: 'cadastrar a sua renda para ver quanto pode gastar por dia',
    botao: 'Abrir o Sobra.',
    itens: ['Quanto pode gastar por dia, atualizado sozinho', 'Cartões, contas fixas, metas e relatórios', 'Assistente e 8 agentes de alerta', 'Pagamento único, sem mensalidade'],
  },
};
