// Catálogo dos produtos vendidos no checkout. O preço vale só daqui (o navegador nunca define valor).
// entregaEnv: variável de ambiente com o link de acesso liberado depois do pagamento aprovado.
module.exports = {
  'lab-data': {
    titulo: 'CProject Lab Data',
    descricao: 'Dashboard que lê sua planilha e entrega indicadores, achados e apresentação prontos.',
    valor: 97.00,
    de: 497.00,
    imagem: '/assets/labdata/poster.webp',
    voltar: '/lab-data/',
    entregaEnv: 'LAB_DATA_URL',
    itens: ['Leitura de .xlsx, .xls, .csv e .ods', 'KPIs, tendência, rankings e achados escritos', 'Modo apresentação em tela cheia'],
  },
};
