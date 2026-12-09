// Catálogo dos produtos vendidos no checkout. O preço vale só daqui (o navegador nunca define valor).
// entrega: link de acesso liberado depois do pagamento aprovado (entregaEnv permite trocar pela Vercel sem novo deploy).
module.exports = {
  'lab-data': {
    titulo: 'CProject Lab Data',
    descricao: 'Dashboard que lê sua planilha e entrega indicadores, achados e apresentação prontos.',
    valor: 97.00,
    de: 497.00,
    imagem: '/assets/labdata/poster.webp',
    voltar: '/lab-data/',
    entrega: 'https://cproject.com.br/dashboard/',
    entregaEnv: 'LAB_DATA_URL',
    proximoPasso: 'carregar a sua planilha',
    botao: 'Acessar o dashboard',
    itens: ['Leitura de .xlsx, .xls, .csv e .ods', 'KPIs, tendência, rankings e achados escritos', 'Modo apresentação em tela cheia'],
  },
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
