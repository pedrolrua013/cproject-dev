#!/usr/bin/env python3
"""Gera os modelos de planilha da seção "Modelos prontos" do Lab Data.

Uso (na raiz do repositório):  python3 _tools/gerar-templates.py

- Gratuitos vão para assets/templates/ (download liberado depois do formulário).
- Pagos vão para api/_arquivos/ (só saem pela /api/template depois do Pix aprovado).
- Toda planilha tem a aba Base no formato que o Lab Data lê (cabeçalho na linha 1,
  uma linha por registro, sem células mescladas), uma aba Painel com fórmulas e
  gráficos e uma aba Como usar. Os dados de exemplo são fictícios.
"""
import random, zipfile
from datetime import date, timedelta
from pathlib import Path
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation

RAIZ = Path(__file__).resolve().parent.parent
GRATIS = RAIZ / 'assets' / 'templates'
PAGOS = RAIZ / 'api' / '_arquivos'
V = 'v1'  # muda o nome do arquivo gratuito quando o conteúdo mudar (cache imutável em /assets)

ROXO, ROXO_L, CINZA, AMARELO = '3B286F', 'EDE8F6', 'F3F3F5', 'FFF2B3'
F = 'Arial'
fn = lambda **k: Font(name=F, **k)
LINHA = Side(style='thin', color='D9D4E3')
BORDA = Border(top=LINHA, bottom=LINHA, left=LINHA, right=LINHA)
MOEDA = 'R$ #,##0.00;-R$ #,##0.00;-'
MOEDA0 = 'R$ #,##0;-R$ #,##0;-'
INT = '#,##0;-#,##0;-'
PCT = '0.0%;-0.0%;-'
DATA = 'dd/mm/yyyy'
MES = 'mmm/yy'
NROWS = 5000  # alcance das fórmulas com SUMPRODUCT

MESES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez']


# ---------------------------------------------------------------- utilitários
def novo():
    wb = Workbook()
    wb.remove(wb.active)
    return wb


def base(wb, nome, cabecalho, linhas, formatos, larguras):
    ws = wb.create_sheet(nome)
    ws.append(cabecalho)
    for c in ws[1]:
        c.font = fn(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor=ROXO)
        c.alignment = Alignment(vertical='center', wrap_text=True)
    ws.row_dimensions[1].height = 30
    for r in linhas:
        ws.append(r)
    for i, (fmt, w) in enumerate(zip(formatos, larguras), 1):
        ws.column_dimensions[L(i)].width = w
        if fmt:
            for row in ws.iter_rows(min_row=2, max_row=max(2, len(linhas) + 1), min_col=i, max_col=i):
                row[0].number_format = fmt
    for row in ws.iter_rows(min_row=2, max_row=len(linhas) + 1):
        for c in row:
            c.font = fn()
    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = f'A1:{L(len(cabecalho))}{len(linhas) + 1}'
    return ws


def listas(wb, cols):
    """cols: [(titulo, [valores])] → aba Listas; devolve {titulo: 'Listas!$X$2:$X$n'}."""
    ws = wb.create_sheet('Listas')
    refs = {}
    for i, (t, vals) in enumerate(cols, 1):
        c = ws.cell(1, i, t); c.font = fn(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor=ROXO)
        for j, v in enumerate(vals, 2):
            ws.cell(j, i, v).font = fn()
        ws.column_dimensions[L(i)].width = max(16, len(t) + 4)
        refs[t] = (f'Listas!${L(i)}$2:${L(i)}$60', [f'Listas!${L(i)}${j}' for j in range(2, len(vals) + 2)])
    ws.cell(len(max((v for _, v in cols), key=len)) + 3, 1, 'Edite ou acrescente itens nestas listas: eles aparecem nos menus da aba Base.').font = fn(italic=True, color='6B6478')
    return ws, refs


def validar(ws, col, ref):
    dv = DataValidation(type='list', formula1=f'={ref}', allow_blank=True, showErrorMessage=False)
    ws.add_data_validation(dv)
    dv.add(f'{col}2:{col}{NROWS}')


def titulo(ws, texto, sub):
    ws.sheet_view.showGridLines = False
    ws.column_dimensions['A'].width = 3
    ws['B2'] = texto; ws['B2'].font = fn(bold=True, size=18, color=ROXO)
    ws['B3'] = sub; ws['B3'].font = fn(size=10, color='6B6478')


def entrada(ws, cel, rotulo, valor, fmt=None, nota=''):
    r = ws[cel].row; c = ws[cel].column
    lab = ws.cell(r, c - 1, rotulo); lab.font = fn(bold=True); lab.alignment = Alignment(horizontal='right')
    x = ws[cel]; x.value = valor; x.fill = PatternFill('solid', fgColor=AMARELO); x.font = fn(bold=True, color='0000FF'); x.border = BORDA
    x.alignment = Alignment(horizontal='center')
    if fmt: x.number_format = fmt
    if nota:
        n = ws.cell(r, c + 1, nota); n.font = fn(size=9, italic=True, color='6B6478')


def kpis(ws, linha, col0, itens):
    """itens: [(rótulo, fórmula, formato)] em cartões lado a lado (2 colunas cada)."""
    for i, (rot, f, fmt) in enumerate(itens):
        c = col0 + i * 2
        a = ws.cell(linha, c, rot); a.font = fn(size=9, bold=True, color='6B6478'); a.fill = PatternFill('solid', fgColor=ROXO_L)
        ws.cell(linha, c + 1).fill = PatternFill('solid', fgColor=ROXO_L)
        b = ws.cell(linha + 1, c, f); b.font = fn(size=14, bold=True, color=ROXO); b.number_format = MOEDA0 if fmt == MOEDA and not any(k in rot for k in ('CPC', 'CPM', 'Custo por', 'Ticket')) else fmt; b.fill = PatternFill('solid', fgColor=ROXO_L)
        ws.cell(linha + 1, c + 1).fill = PatternFill('solid', fgColor=ROXO_L)
        ws.__dict__.setdefault('_cards', set()).add(c)
        ws.merge_cells(start_row=linha, start_column=c, end_row=linha, end_column=c + 1)
        ws.merge_cells(start_row=linha + 1, start_column=c, end_row=linha + 1, end_column=c + 1)
        ws.row_dimensions[linha + 1].height = 28


def tabela(ws, linha, col, titulo_t, cab, rotulos, formulas, formatos, total=None):
    """Tabela com cabeçalho; formulas: lista de funções (rot_ref, r) → fórmula. Devolve (1ª linha, última)."""
    t = ws.cell(linha, col, titulo_t); t.font = fn(bold=True, size=12, color=ROXO)
    for j, h in enumerate(cab):
        c = ws.cell(linha + 1, col + j, h); c.font = fn(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor=ROXO)
        c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
    r0 = linha + 2
    for i, rot in enumerate(rotulos):
        r = r0 + i
        a = ws.cell(r, col, rot); a.font = fn(); a.border = BORDA
        if isinstance(rot, str) and rot.startswith('=DATE'):
            a.number_format = MES
        ref = f'${L(col)}{r}'
        for j, (f, fmt) in enumerate(zip(formulas, formatos), 1):
            c = ws.cell(r, col + j, f(ref, r)); c.font = fn(); c.number_format = fmt; c.border = BORDA
        if i % 2:
            for j in range(len(cab)):
                ws.cell(r, col + j).fill = PatternFill('solid', fgColor=CINZA)
    r1 = r0 + len(rotulos) - 1
    if total:
        r = r1 + 1
        a = ws.cell(r, col, 'Total'); a.font = fn(bold=True); a.border = BORDA
        for j, (f, fmt) in enumerate(zip(total, formatos), 1):
            if f is None: continue
            c = ws.cell(r, col + j, f(r0, r1, L(col + j))); c.font = fn(bold=True); c.number_format = fmt; c.border = BORDA
            c.fill = PatternFill('solid', fgColor=ROXO_L)
        ws.cell(r, col).fill = PatternFill('solid', fgColor=ROXO_L)
    return r0, r1


SOMA = lambda r0, r1, c: f'=SUM({c}{r0}:{c}{r1})'


def grafico(ws, tipo, titulo_g, cats, series, ancora, largura=18, altura=8, eixo_fmt=None):
    ch = BarChart() if tipo in ('bar', 'barh') else LineChart()
    if tipo == 'barh': ch.type = 'bar'; ch.x_axis.scaling.orientation = 'maxMin'
    ch.y_axis.scaling.min = 0
    if tipo in ('bar', 'barh'): ch.grouping = 'clustered'; ch.gapWidth = 60
    ch.title = titulo_g; ch.style = 10; ch.width = largura; ch.height = altura
    ch.roundedCorners = False
    for s in series:
        ch.add_data(s, titles_from_data=True)
    ch.set_categories(cats)
    cores = ['5A3FA6', 'C9A227', '7CBFA0', 'E07A5F']
    for i, s in enumerate(ch.series):
        cor = cores[i % len(cores)]
        s.graphicalProperties.solidFill = cor
        s.graphicalProperties.line.solidFill = cor
        if tipo == 'line': s.smooth = False; s.graphicalProperties.line.width = 28000
    ch.legend.position = 'b'; ch.legend.overlay = False
    ch.title.overlay = False
    ch.x_axis.delete = False; ch.y_axis.delete = False
    if eixo_fmt: ch.y_axis.numFmt = eixo_fmt; ch.y_axis.number_format = eixo_fmt
    if len(ch.series) == 1: ch.legend = None
    ws.add_chart(ch, ancora)


def como_usar(wb, nome, resumo, passos, abas):
    ws = wb.create_sheet('Como usar', 0)
    ws.sheet_view.showGridLines = False
    ws.column_dimensions['A'].width = 3; ws.column_dimensions['B'].width = 26; ws.column_dimensions['C'].width = 92
    ws['B2'] = nome; ws['B2'].font = fn(bold=True, size=20, color=ROXO)
    ws['B3'] = 'Modelo CProject Lab · compatível com o Lab Data'; ws['B3'].font = fn(size=10, color='6B6478')
    ws['B5'] = resumo; ws['B5'].font = fn(size=11); ws['B5'].alignment = Alignment(wrap_text=True, vertical='top')
    ws.merge_cells('B5:C5'); ws.row_dimensions[5].height = 46
    r = 7
    ws.cell(r, 2, 'Passo a passo').font = fn(bold=True, size=12, color=ROXO); r += 1
    for i, p in enumerate(passos, 1):
        ws.cell(r, 2, f'{i}.').font = fn(bold=True); c = ws.cell(r, 3, p); c.font = fn(); c.alignment = Alignment(wrap_text=True, vertical='top')
        ws.row_dimensions[r].height = 30 if len(p) > 95 else 16; r += 1
    r += 1
    ws.cell(r, 2, 'Abas').font = fn(bold=True, size=12, color=ROXO); r += 1
    for a, d in abas:
        ws.cell(r, 2, a).font = fn(bold=True); c = ws.cell(r, 3, d); c.font = fn(); c.alignment = Alignment(wrap_text=True, vertical='top'); r += 1
    r += 1
    ws.cell(r, 2, 'Legenda').font = fn(bold=True, size=12, color=ROXO); r += 1
    a = ws.cell(r, 2, 'Fundo amarelo'); a.fill = PatternFill('solid', fgColor=AMARELO); a.font = fn(bold=True, color='0000FF')
    ws.cell(r, 3, 'Célula que você altera (ano, mês de referência, metas, custos, parâmetros).').font = fn(); r += 1
    a = ws.cell(r, 2, 'Cabeçalho roxo'); a.fill = PatternFill('solid', fgColor=ROXO); a.font = fn(bold=True, color='FFFFFF')
    ws.cell(r, 3, 'Nas abas de dados, preencha uma linha por registro abaixo do cabeçalho. Não mude os nomes das colunas.').font = fn(); r += 1
    ws.cell(r, 2, 'Demais células').font = fn(bold=True)
    ws.cell(r, 3, 'Calculadas por fórmula. O painel se atualiza sozinho quando você lança dados.').font = fn(); r += 2
    ws.cell(r, 2, 'Dados de exemplo').font = fn(bold=True, size=12, color=ROXO); r += 1
    c = ws.cell(r, 2, 'As linhas que já vêm na aba Base são fictícias, só para você ver o painel funcionando. Apague essas linhas (a partir da linha 2) e lance os seus dados. Os nomes de pessoas e empresas são inventados.')
    c.font = fn(); c.alignment = Alignment(wrap_text=True); ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=3); ws.row_dimensions[r].height = 32; r += 2
    ws.cell(r, 2, 'Com o Lab Data').font = fn(bold=True, size=12, color=ROXO); r += 1
    c = ws.cell(r, 2, 'Quer o painel com achados escritos e modo apresentação? Abra o CProject Lab Data, carregue este arquivo e escolha a aba Base. As colunas já estão no formato que ele reconhece. Saiba mais em cproject.com.br/lab-data')
    c.font = fn(); c.alignment = Alignment(wrap_text=True); ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=3); ws.row_dimensions[r].height = 32; r += 2
    ws.cell(r, 2, 'Funciona no Excel e no Google Sheets (Arquivo > Importar). © CProject Lab · cproject.com.br').font = fn(size=9, color='6B6478')
    return ws


def periodo(d, m, extra=''):
    """critério de data de um mês: m = referência da célula com o 1º dia do mês."""
    return f'Base!${d}:${d},">="&{m},Base!${d}:${d},"<"&EDATE({m},1){extra}'


def ano_crit(d, ano):
    return f'Base!${d}:${d},">="&DATE({ano},1,1),Base!${d}:${d},"<"&DATE({ano}+1,1,1)'


def rng(col, aba='Base'):
    return f'{aba}!${col}$2:${col}${NROWS}'


def meses_ano(ano_ref):
    return [f'=DATE({ano_ref},{m},1)' for m in range(1, 13)]


def dias(ini, fim):
    d = ini
    while d <= fim:
        yield d
        d += timedelta(days=1)


def salvar(wb, destino):
    destino.parent.mkdir(parents=True, exist_ok=True)
    for ws in wb.worksheets:
        if ws.title not in ('Base', 'Listas'):
            for row in ws.iter_rows():
                for cel in row:
                    if cel.value is None or type(cel).__name__ == 'MergedCell' or cel.coordinate in ws.merged_cells: continue
                    minimo = 15 if cel.number_format in (MOEDA, MOEDA0) else 17 if cel.number_format == 'mmmm/yyyy' else 0
                    cd = ws.column_dimensions[cel.column_letter]
                    if minimo and (cd.width or 13) < minimo: cd.width = minimo
        for c in getattr(ws, '_cards', ()):
            a, b = ws.column_dimensions[L(c)], ws.column_dimensions[L(c + 1)]
            wa, wb_ = a.width or 13, b.width or 13
            if wa + wb_ < 24: b.width = 24 - wa
        if ws.title in ('Painel', 'DRE', 'Curva ABC'): ws.sheet_properties.tabColor = ROXO
        ws.page_setup.orientation = 'landscape'; ws.page_setup.paperSize = ws.PAPERSIZE_A4
        ws.sheet_properties.pageSetUpPr.fitToPage = True; ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0
    wb.active = [ws.title for ws in wb.worksheets].index('Painel') if 'Painel' in wb.sheetnames else 0
    wb.save(destino)
    print('ok', destino.relative_to(RAIZ))


# ---------------------------------------------------------------- 1. fluxo de caixa (grátis)
def fluxo_caixa():
    rnd = random.Random(1)
    cats_e = ['Vendas', 'Serviços', 'Outras entradas']
    cats_s = ['Fornecedores', 'Folha de pagamento', 'Aluguel', 'Impostos', 'Marketing', 'Contas de consumo', 'Outras saídas']
    formas = ['Pix', 'Cartão', 'Boleto', 'Transferência', 'Dinheiro']
    linhas = []
    for m in range(1, 13):
        for _ in range(rnd.randint(8, 12)):
            d = date(2026, m, rnd.randint(1, 28)); c = rnd.choice(cats_e[:2]) if rnd.random() < .9 else 'Outras entradas'
            linhas.append([d, f'{"Venda" if c == "Vendas" else "Serviço" if c == "Serviços" else "Receita"} #{rnd.randint(100, 999)}', 'Entrada', c, rnd.choice(formas), round(rnd.uniform(400, 4800) * (1 + m / 30), 2), 'Pago' if m < 12 else 'Previsto'])
        fixos = [('Aluguel do espaço', 'Aluguel', 3200), ('Salários', 'Folha de pagamento', 9800), ('Energia e internet', 'Contas de consumo', 780), ('DAS Simples Nacional', 'Impostos', 1900)]
        for desc, c, v in fixos:
            linhas.append([date(2026, m, 5 if c != 'Impostos' else 20), desc, 'Saída', c, 'Boleto', round(v * rnd.uniform(.95, 1.08), 2), 'Pago' if m < 12 else 'Previsto'])
        for _ in range(rnd.randint(3, 6)):
            c = rnd.choice(['Fornecedores', 'Fornecedores', 'Marketing', 'Outras saídas'])
            linhas.append([date(2026, m, rnd.randint(1, 28)), f'{c} · NF {rnd.randint(1000, 9999)}', 'Saída', c, rnd.choice(formas), round(rnd.uniform(300, 2600), 2), 'Pago' if m < 12 else 'Previsto'])
    linhas.sort(key=lambda x: x[0])
    wb = novo()
    b = base(wb, 'Base', ['Data', 'Descrição', 'Tipo', 'Categoria', 'Forma de pagamento', 'Valor', 'Status'], linhas,
             [DATA, None, None, None, None, MOEDA, None], [13, 30, 11, 22, 20, 14, 12])
    _, refs = listas(wb, [('Tipo', ['Entrada', 'Saída']), ('Categoria', cats_e + cats_s), ('Forma de pagamento', formas), ('Status', ['Pago', 'Previsto'])])
    validar(b, 'C', refs['Tipo'][0]); validar(b, 'D', refs['Categoria'][0]); validar(b, 'E', refs['Forma de pagamento'][0]); validar(b, 'G', refs['Status'][0])

    ws = wb.create_sheet('Painel', 0)
    titulo(ws, 'Fluxo de caixa', 'Entradas, saídas e saldo do ano. Altere o ano na célula amarela.')
    entrada(ws, 'C5', 'Ano', 2026, '0')
    A = '$C$5'
    s = lambda tipo, extra='': f'SUMIFS(Base!$F:$F,Base!$C:$C,"{tipo}",{ano_crit("A", A)}{extra})'
    kpis(ws, 7, 2, [('Entradas no ano', f'={s("Entrada")}', MOEDA), ('Saídas no ano', f'={s("Saída")}', MOEDA),
                    ('Saldo do ano', f'={s("Entrada")}-{s("Saída")}', MOEDA), ('A pagar (previsto)', f'={s("Saída", ",Base!$G:$G,\"Previsto\"")}', MOEDA)])
    me = lambda tipo: (lambda m, r: f'=SUMIFS(Base!$F:$F,Base!$C:$C,"{tipo}",{periodo("A", m)})')
    r0, r1 = tabela(ws, 11, 2, 'Mês a mês', ['Mês', 'Entradas', 'Saídas', 'Saldo do mês', 'Saldo acumulado'], meses_ano(A),
                    [me('Entrada'), me('Saída'), lambda m, r: f'=C{r}-D{r}', lambda m, r: f'=E{r}' if r == 13 else f'=F{r - 1}+E{r}'],
                    [MOEDA] * 4, total=[SOMA, SOMA, SOMA, None])
    rs0, rs1 = tabela(ws, 11, 8, 'Para onde vai o dinheiro (saídas no ano)', ['Categoria', 'Total no ano', '% das saídas'], [f'={x}' for x in refs['Categoria'][1][3:]],
                      [lambda c, r: f'=SUMIFS(Base!$F:$F,Base!$C:$C,"Saída",Base!$D:$D,{c},{ano_crit("A", A)})',
                       lambda c, r: f'=IFERROR(I{r}/SUM($I$13:$I$19),0)'],
                      [MOEDA, PCT])
    for col, w in zip('BCDEFGHIJ', [16, 16, 16, 16, 18, 3, 26, 16, 14]):
        ws.column_dimensions[col].width = w
    grafico(ws, 'bar', 'Entradas x saídas por mês', Reference(ws, min_col=2, min_row=r0, max_row=r1),
            [Reference(ws, min_col=3, min_row=r0 - 1, max_row=r1), Reference(ws, min_col=4, min_row=r0 - 1, max_row=r1)], 'B28', 24, 9)
    como_usar(wb, 'Fluxo de caixa simples', 'Controle de entradas e saídas com saldo mês a mês, saldo acumulado e as categorias que mais pesam no caixa.',
              ['Na aba Base, apague as linhas de exemplo e lance cada movimentação: data, descrição, tipo (Entrada ou Saída), categoria, forma de pagamento, valor e status.',
               'Use o status Previsto para contas futuras e troque para Pago quando quitar.',
               'Na aba Painel, informe o ano na célula amarela. Os indicadores, a tabela mês a mês e o gráfico se atualizam sozinhos.',
               'Para criar categorias novas, acrescente na aba Listas.'],
              [('Painel', 'Indicadores do ano, saldo mês a mês e saídas por categoria.'), ('Base', 'Onde você lança as movimentações (uma por linha).'), ('Listas', 'Itens dos menus: tipos, categorias, formas de pagamento e status.')])
    salvar(wb, GRATIS / f'fluxo-de-caixa-{V}.xlsx')


# ---------------------------------------------------------------- 2. leads e funil (grátis)
ETAPAS = ['Novo', 'Contato feito', 'Proposta enviada', 'Negociação', 'Ganho', 'Perdido']


def leads_funil():
    rnd = random.Random(2)
    origens = ['Instagram', 'Google', 'Indicação', 'WhatsApp', 'Site', 'Evento']
    resp = ['Ana', 'Bruno', 'Carla']
    nomes = ['Padaria Sol', 'Studio Vida', 'Auto Center Norte', 'Clínica Bem', 'Loja Aurora', 'Pet Feliz', 'Escola Saber', 'Café Grão', 'Ótica Visão', 'Academia Forte',
             'Imobiliária Lar', 'Farmácia Viva', 'Buffet Festa', 'Marcenaria Arte', 'Contábil Prime', 'Doce Mel', 'Barbearia Rei', 'Floricultura Lis', 'Hotel Mar', 'Gráfica Cor']
    linhas = []
    for m in range(1, 12):
        for _ in range(rnd.randint(14, 24)):
            d = date(2026, m, rnd.randint(1, 28)); o = rnd.choices(origens, [4, 3, 3, 2, 2, 1])[0]
            p = rnd.random(); conv = .32 if o == 'Indicação' else .2
            et = 'Ganho' if p < conv else 'Perdido' if p < conv + .35 else rnd.choice(ETAPAS[:4]) if m >= 10 else 'Perdido'
            fech = d + timedelta(days=rnd.randint(5, 40)) if et in ('Ganho', 'Perdido') else None
            linhas.append([d, f'{rnd.choice(nomes)} {rnd.randint(1, 99)}', o, rnd.choice(resp), et, round(rnd.uniform(800, 9000), -1), fech])
    linhas.sort(key=lambda x: x[0])
    wb = novo()
    b = base(wb, 'Base', ['Data de entrada', 'Lead', 'Origem', 'Responsável', 'Etapa', 'Valor estimado', 'Data de fechamento'], linhas,
             [DATA, None, None, None, None, MOEDA, DATA], [15, 26, 14, 14, 18, 15, 17])
    _, refs = listas(wb, [('Origem', origens), ('Responsável', resp), ('Etapa', ETAPAS)])
    validar(b, 'C', refs['Origem'][0]); validar(b, 'D', refs['Responsável'][0]); validar(b, 'E', refs['Etapa'][0])

    ws = wb.create_sheet('Painel', 0)
    titulo(ws, 'Leads e funil de vendas', 'Quantos leads entraram, onde estão no funil e quais origens convertem. Altere o ano na célula amarela.')
    entrada(ws, 'C5', 'Ano', 2026, '0')
    A = '$C$5'; ac = ano_crit('A', A)
    cnt = lambda extra='': f'COUNTIFS({ac}{extra})'
    sm = lambda extra='': f'SUMIFS(Base!$F:$F,{ac}{extra})'
    g = ',Base!$E:$E,"Ganho"'
    kpis(ws, 7, 2, [('Leads no ano', f'={cnt()}', INT), ('Vendas ganhas', f'={cnt(g)}', INT), ('Taxa de conversão', f'=IFERROR({cnt(g)}/{cnt()},0)', PCT),
                    ('Valor ganho', f'={sm(g)}', MOEDA), ('Em aberto no funil', f'={sm()}-{sm(g)}-{sm(",Base!$E:$E,\"Perdido\"")}', MOEDA)])
    r0, r1 = tabela(ws, 11, 2, 'Funil por etapa', ['Etapa', 'Leads', '% do total', 'Valor'], ETAPAS,
                    [lambda e, r: f'=COUNTIFS(Base!$E:$E,{e},{ac})', lambda e, r: f'=IFERROR(C{r}/SUM($C$13:$C$18),0)', lambda e, r: f'=SUMIFS(Base!$F:$F,Base!$E:$E,{e},{ac})'],
                    [INT, PCT, MOEDA], total=[SOMA, None, SOMA])
    por = lambda col: [lambda e, r: f'=COUNTIFS(Base!${col}:${col},{e},{ac})', lambda e, r: f'=COUNTIFS(Base!${col}:${col},{e},Base!$E:$E,"Ganho",{ac})',
                       lambda e, r: f'=IFERROR(J{r}/I{r},0)', lambda e, r: f'=SUMIFS(Base!$F:$F,Base!${col}:${col},{e},Base!$E:$E,"Ganho",{ac})']
    o0, o1 = tabela(ws, 11, 8, 'Por origem', ['Origem', 'Leads', 'Ganhos', 'Conversão', 'Valor ganho'], [f'={x}' for x in refs['Origem'][1]], por('C'), [INT, INT, PCT, MOEDA], total=[SOMA, SOMA, None, SOMA])
    tabela(ws, 22, 8, 'Por responsável', ['Responsável', 'Leads', 'Ganhos', 'Conversão', 'Valor ganho'], [f'={x}' for x in refs['Responsável'][1]], por('D'), [INT, INT, PCT, MOEDA], total=[SOMA, SOMA, None, SOMA])
    m0, m1 = tabela(ws, 22, 2, 'Mês a mês', ['Mês', 'Leads', 'Ganhos', 'Conversão'], meses_ano(A),
                    [lambda m, r: f'=COUNTIFS({periodo("A", m)})', lambda m, r: f'=COUNTIFS({periodo("A", m)},Base!$E:$E,"Ganho")', lambda m, r: f'=IFERROR(D{r}/C{r},0)'],
                    [INT, INT, PCT], total=[SOMA, SOMA, None])
    for col, w in zip('BCDEFGHIJKL', [18, 12, 12, 16, 4, 4, 16, 10, 10, 12, 16]):
        ws.column_dimensions[col].width = w
    grafico(ws, 'barh', 'Funil (leads por etapa)', Reference(ws, min_col=2, min_row=r0, max_row=r1), [Reference(ws, min_col=3, min_row=r0 - 1, max_row=r1)], 'H30', 15, 8)
    grafico(ws, 'bar', 'Leads e vendas por mês', Reference(ws, min_col=2, min_row=m0, max_row=m1),
            [Reference(ws, min_col=3, min_row=m0 - 1, max_row=m1), Reference(ws, min_col=4, min_row=m0 - 1, max_row=m1)], 'B39', 15, 8)
    como_usar(wb, 'Controle de leads e funil de vendas', 'Registro de cada contato que chega, a etapa em que ele está e o valor em jogo, com conversão por origem e por responsável.',
              ['Na aba Base, apague as linhas de exemplo e cadastre cada lead: data de entrada, nome, origem, responsável, etapa e valor estimado.',
               'Atualize a coluna Etapa conforme a negociação anda. Quando fechar (Ganho ou Perdido), preencha a data de fechamento.',
               'Na aba Painel, escolha o ano. O funil, a conversão por origem e por responsável e a evolução mês a mês se atualizam sozinhos.',
               'Origens, responsáveis e etapas ficam na aba Listas.'],
              [('Painel', 'Funil, conversão por origem e por responsável e evolução mensal.'), ('Base', 'Um lead por linha.'), ('Listas', 'Itens dos menus.')])
    salvar(wb, GRATIS / f'leads-e-funil-{V}.xlsx')


# ---------------------------------------------------------------- 3. clínica: atendimentos e retornos (grátis)
def clinica():
    rnd = random.Random(3)
    procs = {'Avaliação': 150, 'Consulta': 220, 'Limpeza': 260, 'Restauração': 380, 'Clareamento': 900, 'Retorno': 0}
    profs = ['Dra. Ana', 'Dr. Bruno', 'Dra. Carla']
    st = ['Agendado', 'Realizado', 'Faltou', 'Cancelado']
    linhas = []
    pac = [f'Paciente {i:03d}' for i in range(1, 160)]
    for d in dias(date(2026, 1, 5), date(2026, 12, 23)):
        if d.weekday() > 4: continue
        for _ in range(rnd.randint(3, 7)):
            p = rnd.choices(list(procs), [3, 3, 3, 2, 1, 2])[0]
            if d > date(2026, 12, 9): s = 'Agendado'
            else: s = rnd.choices(st[1:], [84, 11, 5])[0]
            ret = d + timedelta(days=rnd.choice([30, 60, 90, 180])) if s == 'Realizado' and p != 'Retorno' and rnd.random() < .55 else None
            linhas.append([d, rnd.choice(pac), p, rnd.choice(profs), s, round(procs[p] * rnd.uniform(.9, 1.15), 0) if s == 'Realizado' else 0, ret])
    wb = novo()
    b = base(wb, 'Base', ['Data', 'Paciente', 'Procedimento', 'Profissional', 'Status', 'Valor', 'Próximo retorno'], linhas,
             [DATA, None, None, None, None, MOEDA, DATA], [13, 18, 16, 14, 13, 12, 16])
    _, refs = listas(wb, [('Procedimento', list(procs)), ('Profissional', profs), ('Status', st)])
    validar(b, 'C', refs['Procedimento'][0]); validar(b, 'D', refs['Profissional'][0]); validar(b, 'E', refs['Status'][0])

    ws = wb.create_sheet('Painel', 0)
    titulo(ws, 'Atendimentos e retornos', 'Agenda realizada, faltas, faturamento e retornos a chamar. Altere o ano na célula amarela.')
    entrada(ws, 'C5', 'Ano', 2026, '0')
    A = '$C$5'; ac = ano_crit('A', A)
    real, falt = ',Base!$E:$E,"Realizado"', ',Base!$E:$E,"Faltou"'
    kpis(ws, 7, 2, [('Atendimentos realizados', f'=COUNTIFS({ac}{real})', INT), ('Faltas', f'=COUNTIFS({ac}{falt})', INT),
                    ('Taxa de faltas', f'=IFERROR(COUNTIFS({ac}{falt})/(COUNTIFS({ac}{real})+COUNTIFS({ac}{falt})),0)', PCT),
                    ('Faturamento', f'=SUMIFS(Base!$F:$F,{ac}{real})', MOEDA), ('Ticket médio', f'=IFERROR(SUMIFS(Base!$F:$F,{ac}{real})/COUNTIFS({ac}{real}),0)', MOEDA)])
    kpis(ws, 10, 2, [('Retornos vencidos', '=COUNTIFS(Base!$G:$G,"<"&TODAY())', INT), ('Retornos nos próximos 30 dias', '=COUNTIFS(Base!$G:$G,">="&TODAY(),Base!$G:$G,"<="&TODAY()+30)', INT)])
    ws['G11'] = 'Apague a data de retorno quando o paciente voltar, para ele sair da contagem.'; ws['G11'].font = fn(size=9, italic=True, color='6B6478')
    pr = lambda col: [lambda e, r: f'=COUNTIFS(Base!${col}:${col},{e},{ac}{real})', lambda e, r: f'=COUNTIFS(Base!${col}:${col},{e},{ac}{falt})',
                      lambda e, r: f'=SUMIFS(Base!$F:$F,Base!${col}:${col},{e},{ac}{real})', lambda e, r: f'=IFERROR(SUMIFS(Base!$F:$F,Base!${col}:${col},{e},{ac}{real})/COUNTIFS(Base!${col}:${col},{e},{ac}{real}),0)']
    p0, p1 = tabela(ws, 14, 2, 'Por profissional', ['Profissional', 'Realizados', 'Faltas', 'Faturamento', 'Ticket médio'], [f'={x}' for x in refs['Profissional'][1]], pr('D'),
                    [INT, INT, MOEDA, MOEDA], total=[SOMA, SOMA, SOMA, None])
    tabela(ws, 14, 9, 'Por procedimento', ['Procedimento', 'Realizados', 'Faltas', 'Faturamento', 'Ticket médio'], [f'={x}' for x in refs['Procedimento'][1]], pr('C'),
           [INT, INT, MOEDA, MOEDA], total=[SOMA, SOMA, SOMA, None])
    m0, m1 = tabela(ws, 24, 2, 'Mês a mês', ['Mês', 'Realizados', 'Faltas', 'Faturamento'], meses_ano(A),
                    [lambda m, r: f'=COUNTIFS({periodo("A", m)}{real})', lambda m, r: f'=COUNTIFS({periodo("A", m)}{falt})', lambda m, r: f'=SUMIFS(Base!$F:$F,{periodo("A", m)}{real})'],
                    [INT, INT, MOEDA], total=[SOMA, SOMA, SOMA])
    for col, w in zip('BCDEFGHIJKLM', [18, 13, 13, 15, 14, 3, 3, 3, 16, 12, 12, 15]):
        ws.column_dimensions[col].width = w
    ws.column_dimensions['N'].width = 14
    grafico(ws, 'bar', 'Faturamento por mês', Reference(ws, min_col=2, min_row=m0, max_row=m1), [Reference(ws, min_col=5, min_row=m0 - 1, max_row=m1)], 'I24', 18, 8)
    como_usar(wb, 'Agenda e retorno de pacientes', 'Registro dos atendimentos da clínica com faltas, faturamento por profissional e procedimento e a lista de retornos a chamar.',
              ['Na aba Base, apague as linhas de exemplo e lance cada atendimento: data, paciente, procedimento, profissional, status e valor.',
               'Quando o paciente precisar voltar, preencha o Próximo retorno. Apague essa data quando ele voltar.',
               'Filtre a coluna Próximo retorno na aba Base para ver quem chamar esta semana.',
               'Na aba Painel, escolha o ano para ver realizados, faltas, faturamento e ticket médio.'],
              [('Painel', 'Indicadores, profissionais, procedimentos e evolução mensal.'), ('Base', 'Um atendimento por linha.'), ('Listas', 'Procedimentos, profissionais e status.')])
    salvar(wb, GRATIS / f'agenda-e-retorno-de-pacientes-{V}.xlsx')


# ---------------------------------------------------------------- 4. comissão (grátis)
def comissao():
    rnd = random.Random(4)
    serv = {'Corte': 55, 'Barba': 40, 'Corte + barba': 85, 'Coloração': 160, 'Escova': 70, 'Manicure': 45}
    profs = {'Léo': .4, 'Rafa': .45, 'Duda': .4, 'Bia': .5}
    formas = ['Pix', 'Cartão de crédito', 'Cartão de débito', 'Dinheiro']
    linhas = []
    for d in dias(date(2026, 1, 2), date(2026, 12, 9)):
        if d.weekday() == 6: continue
        for _ in range(rnd.randint(6, 14)):
            s = rnd.choices(list(serv), [5, 2, 4, 1, 1, 1])[0]; p = rnd.choice(list(profs))
            linhas.append([d, f'Cliente {rnd.randint(1, 400):03d}', s, p, rnd.choice(formas), serv[s], profs[p]])
    wb = novo()
    b = base(wb, 'Base', ['Data', 'Cliente', 'Serviço', 'Profissional', 'Forma de pagamento', 'Valor', '% Comissão'], linhas,
             [DATA, None, None, None, None, MOEDA, '0%'], [13, 14, 16, 14, 19, 12, 13])
    _, refs = listas(wb, [('Serviço', list(serv)), ('Profissional', list(profs)), ('Forma de pagamento', formas)])
    validar(b, 'C', refs['Serviço'][0]); validar(b, 'D', refs['Profissional'][0]); validar(b, 'E', refs['Forma de pagamento'][0])

    ws = wb.create_sheet('Painel', 0)
    titulo(ws, 'Comissão de profissionais', 'Faturamento e comissão de cada profissional no mês. Escolha o mês na célula amarela.')
    entrada(ws, 'C5', 'Mês de referência', date(2026, 11, 1), 'mmmm/yyyy', 'Digite qualquer dia do mês, ex.: 01/11/2026')
    M = 'DATE(YEAR($C$5),MONTH($C$5),1)'
    dt = rng('A')
    sp = lambda cond: f'SUMPRODUCT(({dt}>={M})*({dt}<EDATE({M},1)){cond}*{rng("F")}*{rng("G")})'
    kpis(ws, 7, 2, [('Faturamento do mês', f'=SUMIFS(Base!$F:$F,{periodo("A", M)})', MOEDA), ('Atendimentos', f'=COUNTIFS({periodo("A", M)})', INT),
                    ('Comissões a pagar', f'={sp("")}', MOEDA), ('Ticket médio', f'=IFERROR(B8/D8,0)', MOEDA)])
    p0, p1 = tabela(ws, 11, 2, 'Fechamento por profissional', ['Profissional', 'Atendimentos', 'Faturamento', 'Comissão', 'Ticket médio', '% do faturamento'],
                    [f'={x}' for x in refs['Profissional'][1]],
                    [lambda e, r: f'=COUNTIFS(Base!$D:$D,{e},{periodo("A", M)})', lambda e, r: f'=SUMIFS(Base!$F:$F,Base!$D:$D,{e},{periodo("A", M)})',
                     lambda e, r: '=' + sp(f'*({rng("D")}={e})'), lambda e, r: f'=IFERROR(D{r}/C{r},0)', lambda e, r: f'=IFERROR(D{r}/$B$8,0)'],
                    [INT, MOEDA, MOEDA, MOEDA, PCT], total=[SOMA, SOMA, SOMA, None, None])
    tabela(ws, 11, 10, 'Por forma de pagamento', ['Forma', 'Valor', '%'], [f'={x}' for x in refs['Forma de pagamento'][1]],
           [lambda e, r: f'=SUMIFS(Base!$F:$F,Base!$E:$E,{e},{periodo("A", M)})', lambda e, r: f'=IFERROR(K{r}/$B$8,0)'], [MOEDA, PCT], total=[SOMA, None])
    tabela(ws, 20, 10, 'Por serviço', ['Serviço', 'Quantidade', 'Valor'], [f'={x}' for x in refs['Serviço'][1]],
           [lambda e, r: f'=COUNTIFS(Base!$C:$C,{e},{periodo("A", M)})', lambda e, r: f'=SUMIFS(Base!$F:$F,Base!$C:$C,{e},{periodo("A", M)})'], [INT, MOEDA], total=[SOMA, SOMA])
    m0, m1 = tabela(ws, 20, 2, 'Ano do mês de referência', ['Mês', 'Faturamento', 'Comissões'], meses_ano('YEAR($C$5)'),
                    [lambda m, r: f'=SUMIFS(Base!$F:$F,{periodo("A", m)})', lambda m, r: f'=SUMPRODUCT(({dt}>={m})*({dt}<EDATE({m},1))*{rng("F")}*{rng("G")})'],
                    [MOEDA, MOEDA], total=[SOMA, SOMA])
    for col, w in zip('BCDEFGHIJKL', [18, 14, 15, 15, 14, 14, 3, 3, 20, 14, 12]):
        ws.column_dimensions[col].width = w
    grafico(ws, 'bar', 'Faturamento x comissão por profissional', Reference(ws, min_col=2, min_row=p0, max_row=p1),
            [Reference(ws, min_col=4, min_row=p0 - 1, max_row=p1), Reference(ws, min_col=5, min_row=p0 - 1, max_row=p1)], 'B37', 18, 8)
    como_usar(wb, 'Comissão de profissionais', 'Fechamento mensal de salões e barbearias: quanto cada profissional faturou e quanto recebe de comissão, por serviço e forma de pagamento.',
              ['Na aba Base, apague as linhas de exemplo e lance cada atendimento: data, cliente, serviço, profissional, forma de pagamento, valor e % de comissão (ex.: 40%).',
               'O % de comissão fica na linha, então cada serviço ou profissional pode ter um percentual diferente.',
               'Na aba Painel, digite um dia do mês que quer fechar na célula amarela. O fechamento por profissional sai pronto para pagar.'],
              [('Painel', 'Fechamento do mês por profissional, forma de pagamento e serviço.'), ('Base', 'Um atendimento por linha.'), ('Listas', 'Serviços, profissionais e formas de pagamento.')])
    salvar(wb, GRATIS / f'comissao-de-profissionais-{V}.xlsx')


# ---------------------------------------------------------------- 5. vendas e metas (pago)
def vendas_metas():
    rnd = random.Random(5)
    prods = {'Kit Essencial': ('Kits', 189), 'Kit Premium': ('Kits', 349), 'Serum Facial': ('Skincare', 119), 'Hidratante 200ml': ('Skincare', 79),
             'Protetor Solar': ('Skincare', 99), 'Shampoo Pro': ('Cabelo', 69), 'Máscara Capilar': ('Cabelo', 89), 'Óleo Reparador': ('Cabelo', 59)}
    vend = ['Ana', 'Bruno', 'Carla', 'Diego']
    canais = ['Loja', 'WhatsApp', 'Site', 'Representante']
    linhas = []; n = 1000
    for d in dias(date(2026, 1, 2), date(2026, 12, 9)):
        if d.weekday() == 6: continue
        for _ in range(rnd.randint(3, 9)):
            p = rnd.choice(list(prods)); q = rnd.choices([1, 2, 3, 4], [6, 3, 1, .5])[0]; n += 1
            linhas.append([d, f'PED-{n}', f'Cliente {rnd.randint(1, 600):03d}', p, prods[p][0], rnd.choices(vend, [4, 3, 3, 2])[0], rnd.choices(canais, [3, 4, 2, 1])[0],
                           q, round(prods[p][1] * q * rnd.uniform(.92, 1), 2), 'Cancelado' if rnd.random() < .04 else 'Faturado'])
    wb = novo()
    b = base(wb, 'Base', ['Data', 'Pedido', 'Cliente', 'Produto', 'Categoria', 'Vendedor', 'Canal', 'Quantidade', 'Valor total', 'Status'], linhas,
             [DATA, None, None, None, None, None, None, INT, MOEDA, None], [12, 11, 14, 18, 12, 12, 14, 11, 13, 11])
    _, refs = listas(wb, [('Produto', list(prods)), ('Categoria', sorted({c for c, _ in prods.values()})), ('Vendedor', vend), ('Canal', canais), ('Status', ['Faturado', 'Cancelado'])])
    for col, k in zip('DEFGJ', ['Produto', 'Categoria', 'Vendedor', 'Canal', 'Status']):
        validar(b, col, refs[k][0])

    mt = wb.create_sheet('Metas')
    mt.sheet_view.showGridLines = False
    mt['A1'] = 'Vendedor'
    entrada(mt, 'Q2', 'Ano das metas', 2026, '0')
    mt.column_dimensions['P'].width = 15
    for m in range(12):
        c = mt.cell(1, 2 + m, f'=DATE($Q$2,{m + 1},1)'); c.number_format = MES
    for c in mt[1][:13]:
        c.font = fn(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor=ROXO); c.alignment = Alignment(horizontal='center')
    base_meta = {'Ana': 15000, 'Bruno': 6000, 'Carla': 6000, 'Diego': 3000}
    for i, v in enumerate(vend, 2):
        a = mt.cell(i, 1, f'={refs["Vendedor"][1][i - 2]}'); a.font = fn(bold=True)
        for m in range(12):
            c = mt.cell(i, 2 + m, round(base_meta[v] * (1 + m * .02), -2)); c.number_format = MOEDA
            c.fill = PatternFill('solid', fgColor=AMARELO); c.font = fn(color='0000FF'); c.border = BORDA
    mt.column_dimensions['A'].width = 16
    for m in range(12): mt.column_dimensions[L(2 + m)].width = 11
    mt['A8'] = 'Metas mensais de faturamento por vendedor. Os nomes vêm da aba Listas.'; mt['A8'].font = fn(italic=True, size=9, color='6B6478')

    ws = wb.create_sheet('Painel', 0)
    titulo(ws, 'Vendas e metas', 'Faturamento do mês, ranking de vendedores contra a meta, produtos e canais. Escolha o mês na célula amarela.')
    entrada(ws, 'C5', 'Mês de referência', date(2026, 11, 1), 'mmmm/yyyy', 'Digite qualquer dia do mês, ex.: 01/11/2026')
    M = 'DATE(YEAR($C$5),MONTH($C$5),1)'; ANT = f'EDATE({M},-1)'
    fat = ',Base!$J:$J,"Faturado"'
    meta_mes = lambda m: f'SUMPRODUCT((Metas!$B$1:$M$1={m})*Metas!$B$2:$M$30)'
    kpis(ws, 7, 2, [('Faturamento do mês', f'=SUMIFS(Base!$I:$I,{periodo("A", M)}{fat})', MOEDA), ('Pedidos', f'=COUNTIFS({periodo("A", M)}{fat})', INT),
                    ('Ticket médio', '=IFERROR(B8/D8,0)', MOEDA), ('Meta do mês', f'={meta_mes(M)}', MOEDA), ('% da meta', '=IFERROR(B8/H8,0)', PCT),
                    ('Vs. mês anterior', f'=IFERROR(B8/SUMIFS(Base!$I:$I,{periodo("A", ANT)}{fat})-1,0)', PCT)])
    meta_v = lambda e: f'IFERROR(INDEX(Metas!$B$2:$M$30,MATCH({e},Metas!$A$2:$A$30,0),MATCH({M},Metas!$B$1:$M$1,0)),0)'
    v0, v1 = tabela(ws, 11, 2, 'Vendedores x meta', ['Vendedor', 'Realizado', 'Meta', '% atingido', 'Falta para a meta', 'Pedidos', 'Ticket médio'], [f'={x}' for x in refs['Vendedor'][1]],
                    [lambda e, r: f'=SUMIFS(Base!$I:$I,Base!$F:$F,{e},{periodo("A", M)}{fat})', lambda e, r: '=' + meta_v(e), lambda e, r: f'=IFERROR(C{r}/D{r},0)',
                     lambda e, r: f'=MAX(0,D{r}-C{r})', lambda e, r: f'=COUNTIFS(Base!$F:$F,{e},{periodo("A", M)}{fat})', lambda e, r: f'=IFERROR(C{r}/G{r},0)'],
                    [MOEDA, MOEDA, PCT, MOEDA, INT, MOEDA], total=[SOMA, SOMA, lambda a, b, c: f'=IFERROR(C{b + 1}/D{b + 1},0)', SOMA, SOMA, None])
    tabela(ws, 11, 11, 'Produtos no mês', ['Produto', 'Unidades', 'Faturamento', '%'], [f'={x}' for x in refs['Produto'][1]],
           [lambda e, r: f'=SUMIFS(Base!$H:$H,Base!$D:$D,{e},{periodo("A", M)}{fat})', lambda e, r: f'=SUMIFS(Base!$I:$I,Base!$D:$D,{e},{periodo("A", M)}{fat})', lambda e, r: f'=IFERROR(M{r}/$B$8,0)'],
           [INT, MOEDA, PCT], total=[SOMA, SOMA, None])
    tabela(ws, 24, 11, 'Canais no mês', ['Canal', 'Pedidos', 'Faturamento', '%'], [f'={x}' for x in refs['Canal'][1]],
           [lambda e, r: f'=COUNTIFS(Base!$G:$G,{e},{periodo("A", M)}{fat})', lambda e, r: f'=SUMIFS(Base!$I:$I,Base!$G:$G,{e},{periodo("A", M)}{fat})', lambda e, r: f'=IFERROR(M{r}/$B$8,0)'],
           [INT, MOEDA, PCT], total=[SOMA, SOMA, None])
    m0, m1 = tabela(ws, 19, 2, 'Ano do mês de referência', ['Mês', 'Faturamento', 'Meta', '% da meta'], meses_ano('YEAR($C$5)'),
                    [lambda m, r: f'=SUMIFS(Base!$I:$I,{periodo("A", m)}{fat})', lambda m, r: '=' + meta_mes(m), lambda m, r: f'=IFERROR(C{r}/D{r},0)'],
                    [MOEDA, MOEDA, PCT], total=[SOMA, SOMA, lambda a, b, c: f'=IFERROR(C{b + 1}/D{b + 1},0)'])
    for col, w in zip('BCDEFGHIJKLMN', [18, 15, 14, 12, 15, 10, 13, 3, 3, 18, 11, 14, 9]):
        ws.column_dimensions[col].width = w
    grafico(ws, 'bar', 'Realizado x meta por vendedor', Reference(ws, min_col=2, min_row=v0, max_row=v1),
            [Reference(ws, min_col=3, min_row=v0 - 1, max_row=v1), Reference(ws, min_col=4, min_row=v0 - 1, max_row=v1)], 'B36', 16, 8)
    grafico(ws, 'line', 'Faturamento x meta no ano', Reference(ws, min_col=2, min_row=m0, max_row=m1),
            [Reference(ws, min_col=3, min_row=m0 - 1, max_row=m1), Reference(ws, min_col=4, min_row=m0 - 1, max_row=m1)], 'H36', 18, 8)
    como_usar(wb, 'Controle de vendas com metas por vendedor', 'Faturamento, ticket médio, ranking de vendedores contra a meta, produtos e canais, com evolução do ano. Pronto para a reunião comercial.',
              ['Cadastre produtos, categorias, vendedores e canais na aba Listas.', 'Na aba Metas, informe o ano e a meta mensal de cada vendedor (células amarelas).',
               'Na aba Base, apague as linhas de exemplo e lance cada pedido. Pedidos cancelados ficam com status Cancelado e saem das contas.',
               'Na aba Painel, digite um dia do mês que quer analisar. Tudo se atualiza: vendedores x meta, produtos, canais e o ano.'],
              [('Painel', 'Indicadores do mês, vendedores x meta, produtos, canais e o ano.'), ('Base', 'Um pedido por linha.'), ('Metas', 'Meta mensal por vendedor.'), ('Listas', 'Produtos, categorias, vendedores, canais e status.')])
    salvar(wb, PAGOS / 'controle-de-vendas-e-metas.xlsx')


# ---------------------------------------------------------------- 6. tráfego pago (pago)
def trafego():
    rnd = random.Random(6)
    camps = {'Meta · Conversão Loja': ('Meta Ads', 120, .012, 1.1), 'Meta · Remarketing': ('Meta Ads', 45, .018, .7), 'Meta · Leads WhatsApp': ('Meta Ads', 80, .015, 1.0),
             'Google · Pesquisa Marca': ('Google Ads', 35, .09, .9), 'Google · Pesquisa Genérica': ('Google Ads', 110, .045, 1.6), 'Google · Performance Max': ('Google Ads', 90, .02, 1.2)}
    linhas = []
    for d in dias(date(2026, 1, 1), date(2026, 12, 8)):
        sazon = 1 + .25 * (d.month in (5, 11, 12)) + .1 * (d.weekday() in (0, 1))
        for c, (pl, inv, ctr, cpc_k) in camps.items():
            i = round(inv * rnd.uniform(.8, 1.2) * sazon, 2)
            cpm = (22 if pl == 'Meta Ads' else 40) * rnd.uniform(.85, 1.2)
            imp = int(i / cpm * 1000); cl = int(imp * ctr * rnd.uniform(.8, 1.2))
            ld = int(cl * rnd.uniform(.05, .12)); vd = int(ld * rnd.uniform(.12, .3)) if rnd.random() < .9 else 0
            linhas.append([d, pl, c, i, imp, cl, ld, vd, round(vd * rnd.uniform(180, 260), 2)])
    wb = novo()
    b = base(wb, 'Base', ['Data', 'Plataforma', 'Campanha', 'Investimento', 'Impressões', 'Cliques', 'Leads', 'Vendas', 'Receita'], linhas,
             [DATA, None, None, MOEDA, INT, INT, INT, INT, MOEDA], [12, 13, 28, 14, 13, 10, 9, 9, 14])
    _, refs = listas(wb, [('Plataforma', ['Meta Ads', 'Google Ads', 'TikTok Ads', 'LinkedIn Ads']), ('Campanha', list(camps))])
    validar(b, 'B', refs['Plataforma'][0]); validar(b, 'C', refs['Campanha'][0])

    ws = wb.create_sheet('Painel', 0)
    titulo(ws, 'Tráfego pago', 'Investimento, custo por resultado e retorno por plataforma e campanha. Escolha o mês na célula amarela.')
    entrada(ws, 'C5', 'Mês de referência', date(2026, 11, 1), 'mmmm/yyyy', 'Digite qualquer dia do mês, ex.: 01/11/2026')
    M = 'DATE(YEAR($C$5),MONTH($C$5),1)'
    s = lambda col, extra='': f'SUMIFS(Base!${col}:${col},{periodo("A", M)}{extra})'
    kpis(ws, 7, 2, [('Investimento', f'={s("D")}', MOEDA), ('Impressões', f'={s("E")}', INT), ('Cliques', f'={s("F")}', INT), ('CTR', '=IFERROR(F8/D8,0)', '0.00%'),
                    ('CPC', '=IFERROR(B8/F8,0)', MOEDA), ('CPM', '=IFERROR(B8/D8*1000,0)', MOEDA)])
    kpis(ws, 10, 2, [('Leads', f'={s("G")}', INT), ('Custo por lead', '=IFERROR(B8/B11,0)', MOEDA), ('Vendas', f'={s("H")}', INT), ('Custo por venda', '=IFERROR(B8/F11,0)', MOEDA),
                     ('Receita', f'={s("I")}', MOEDA), ('ROAS', '=IFERROR(J11/B8,0)', '0.00"x"')])
    met = lambda col: [lambda e, r: f'=SUMIFS(Base!$D:$D,Base!${col}:${col},{e},{periodo("A", M)})', lambda e, r: f'=SUMIFS(Base!$F:$F,Base!${col}:${col},{e},{periodo("A", M)})',
                       lambda e, r: f'=IFERROR(D{r}/SUMIFS(Base!$E:$E,Base!${col}:${col},{e},{periodo("A", M)}),0)', lambda e, r: f'=IFERROR(C{r}/D{r},0)',
                       lambda e, r: f'=SUMIFS(Base!$G:$G,Base!${col}:${col},{e},{periodo("A", M)})', lambda e, r: f'=IFERROR(C{r}/G{r},0)',
                       lambda e, r: f'=SUMIFS(Base!$H:$H,Base!${col}:${col},{e},{periodo("A", M)})', lambda e, r: f'=IFERROR(C{r}/I{r},0)',
                       lambda e, r: f'=SUMIFS(Base!$I:$I,Base!${col}:${col},{e},{periodo("A", M)})', lambda e, r: f'=IFERROR(K{r}/C{r},0)']
    cab = ['Investimento', 'Cliques', 'CTR', 'CPC', 'Leads', 'CPL', 'Vendas', 'CPA', 'Receita', 'ROAS']
    fm = [MOEDA, INT, '0.00%', MOEDA, INT, MOEDA, INT, MOEDA, MOEDA, '0.00"x"']
    tabela(ws, 14, 2, 'Por plataforma', ['Plataforma'] + cab, [f'={x}' for x in refs['Plataforma'][1]], met('B'), fm)
    c0, c1 = tabela(ws, 21, 2, 'Por campanha', ['Campanha'] + cab, [f'={x}' for x in refs['Campanha'][1]], met('C'), fm)
    y = lambda col, m: f'SUMIFS(Base!${col}:${col},{periodo("A", m)})'
    m0, m1 = tabela(ws, 30, 2, 'Ano do mês de referência', ['Mês', 'Investimento', 'Leads', 'Custo por lead', 'Receita', 'ROAS'], meses_ano('YEAR($C$5)'),
                    [lambda m, r: '=' + y('D', m), lambda m, r: '=' + y('G', m), lambda m, r: f'=IFERROR(C{r}/D{r},0)', lambda m, r: '=' + y('I', m), lambda m, r: f'=IFERROR(F{r}/C{r},0)'],
                    [MOEDA, INT, MOEDA, MOEDA, '0.00"x"'], total=[SOMA, SOMA, lambda a, b, c: f'=IFERROR(C{b + 1}/D{b + 1},0)', SOMA, lambda a, b, c: f'=IFERROR(F{b + 1}/C{b + 1},0)'])
    for col, w in zip('BCDEFGHIJKLM', [28, 16, 11, 10, 11, 15, 12, 10, 12, 15, 10, 10]):
        ws.column_dimensions[col].width = w
    grafico(ws, 'bar', 'Investimento x receita no ano', Reference(ws, min_col=2, min_row=m0, max_row=m1),
            [Reference(ws, min_col=3, min_row=m0 - 1, max_row=m1), Reference(ws, min_col=6, min_row=m0 - 1, max_row=m1)], 'I30', 18, 8)
    como_usar(wb, 'Dashboard de tráfego pago', 'Consolida Meta Ads, Google Ads e outras plataformas num painel só: CTR, CPC, CPM, custo por lead, custo por venda e ROAS por plataforma e campanha.',
              ['Exporte do gerenciador de anúncios o relatório por dia e por campanha (investimento, impressões, cliques, resultados).',
               'Na aba Base, apague as linhas de exemplo e cole os dados, uma linha por dia e campanha. Leads, vendas e receita podem vir do CRM ou da loja.',
               'Cadastre as campanhas e plataformas na aba Listas para aparecerem nas tabelas do Painel.',
               'Na aba Painel, digite um dia do mês que quer analisar.'],
              [('Painel', 'Indicadores do mês, plataformas, campanhas e evolução do ano.'), ('Base', 'Uma linha por dia e campanha.'), ('Listas', 'Plataformas e campanhas.')])
    salvar(wb, PAGOS / 'dashboard-de-trafego-pago.xlsx')


# ---------------------------------------------------------------- 7. DRE gerencial (pago)
GRUPOS = ['Receita bruta', 'Deduções da receita', 'Custos variáveis', 'Despesas fixas', 'Despesas financeiras', 'Impostos sobre o lucro']


def dre():
    rnd = random.Random(7)
    plano = [('Receita bruta', 'Venda de produtos', 62000), ('Receita bruta', 'Prestação de serviços', 18000), ('Deduções da receita', 'Impostos sobre vendas', .08),
             ('Deduções da receita', 'Devoluções e descontos', .015), ('Custos variáveis', 'Custo das mercadorias', .34), ('Custos variáveis', 'Comissões de venda', .04),
             ('Custos variáveis', 'Taxas de cartão e meios de pagamento', .025), ('Custos variáveis', 'Fretes', .02), ('Despesas fixas', 'Salários e encargos', 14500),
             ('Despesas fixas', 'Aluguel', 4800), ('Despesas fixas', 'Marketing', 3000), ('Despesas fixas', 'Sistemas e software', 900), ('Despesas fixas', 'Contabilidade', 1200),
             ('Despesas fixas', 'Energia, água e internet', 1100), ('Despesas financeiras', 'Juros e tarifas bancárias', 650), ('Impostos sobre o lucro', 'IRPJ e CSLL', .035)]
    centros = ['Comercial', 'Administrativo', 'Operação']
    linhas = []
    for m in range(1, 12):
        saz = 1 + .2 * (m in (5, 11)) + m * .012
        rec = 0
        for g, c, v in plano:
            if g == 'Receita bruta':
                for k in range(4):
                    x = round(v / 4 * saz * rnd.uniform(.85, 1.15), 2); rec += x
                    linhas.append([date(2026, m, 3 + k * 7), f'{c} · semana {k + 1}', g, c, x, 'Comercial'])
        for g, c, v in plano:
            if g == 'Receita bruta': continue
            x = round(rec * v * rnd.uniform(.9, 1.1), 2) if v < 1 else round(v * rnd.uniform(.95, 1.06), 2)
            linhas.append([date(2026, m, rnd.randint(5, 25)), c, g, c, x, 'Operação' if g == 'Custos variáveis' else rnd.choice(centros[1:]) if g == 'Despesas fixas' else 'Administrativo'])
    linhas.sort(key=lambda x: x[0])
    wb = novo()
    b = base(wb, 'Base', ['Data', 'Descrição', 'Grupo DRE', 'Categoria', 'Valor', 'Centro de custo'], linhas, [DATA, None, None, None, MOEDA, None], [12, 34, 22, 34, 14, 16])
    _, refs = listas(wb, [('Grupo DRE', GRUPOS), ('Categoria', [c for _, c, _ in plano]), ('Grupo da categoria', [g for g, _, _ in plano]), ('Centro de custo', centros)])
    validar(b, 'C', refs['Grupo DRE'][0]); validar(b, 'D', refs['Categoria'][0]); validar(b, 'F', refs['Centro de custo'][0])

    ws = wb.create_sheet('DRE', 0)
    titulo(ws, 'DRE gerencial', 'Demonstrativo de resultado mês a mês, com margem de contribuição e ponto de equilíbrio. Altere o ano na célula amarela.')
    entrada(ws, 'C5', 'Ano', 2026, '0')
    ws.column_dimensions['B'].width = 34
    hdr = ['Linha do DRE'] + [f'=DATE($C$5,{m},1)' for m in range(1, 13)] + ['Ano', '% da receita líq.']
    for j, h in enumerate(hdr):
        c = ws.cell(7, 2 + j, h); c.font = fn(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor=ROXO); c.alignment = Alignment(horizontal='center')
        if j and j <= 12: c.number_format = MES
        ws.column_dimensions[L(2 + j)].width = 14 if j else 34
    ws.column_dimensions['O'].width = 16; ws.column_dimensions['P'].width = 16
    g = lambda grp, col: f'SUMIFS(Base!$E:$E,Base!$C:$C,"{grp}",{periodo("A", col + "$7")})'
    linhas_dre = [
        ('Receita bruta', lambda c, r: '=' + g('Receita bruta', c), 'n'),
        ('(-) Deduções da receita', lambda c, r: '=-' + g('Deduções da receita', c), 'n'),
        ('(=) Receita líquida', lambda c, r: f'={c}8+{c}9', 'b'),
        ('(-) Custos variáveis', lambda c, r: '=-' + g('Custos variáveis', c), 'n'),
        ('(=) Margem de contribuição', lambda c, r: f'={c}10+{c}11', 'b'),
        ('Margem de contribuição %', lambda c, r: f'=IFERROR({c}12/{c}10,0)', 'p'),
        ('(-) Despesas fixas', lambda c, r: '=-' + g('Despesas fixas', c), 'n'),
        ('(=) Resultado operacional', lambda c, r: f'={c}12+{c}14', 'b'),
        ('(-) Despesas financeiras', lambda c, r: '=-' + g('Despesas financeiras', c), 'n'),
        ('(=) Resultado antes dos impostos', lambda c, r: f'={c}15+{c}16', 'b'),
        ('(-) Impostos sobre o lucro', lambda c, r: '=-' + g('Impostos sobre o lucro', c), 'n'),
        ('(=) Lucro líquido', lambda c, r: f'={c}17+{c}18', 'B'),
        ('Margem líquida %', lambda c, r: f'=IFERROR({c}19/{c}10,0)', 'p'),
        ('Ponto de equilíbrio (receita líquida)', lambda c, r: f'=IFERROR(-({c}14+{c}16)/{c}13,0)', 'n'),
    ]
    for i, (rot, f, est) in enumerate(linhas_dre):
        r = 8 + i
        a = ws.cell(r, 2, rot); a.font = fn(bold=est in 'bB'); a.border = BORDA
        for j in range(13):
            col = L(3 + j)
            if j < 12: v = f(col, r)
            else: v = f'=SUM(C{r}:N{r})' if est in 'nbB' and i != 13 else f(col, r)
            c = ws.cell(r, 3 + j, v); c.number_format = PCT if est == 'p' else MOEDA0; c.font = fn(bold=est in 'bB' or j == 12); c.border = BORDA
        if est != 'p' and i != 13:
            c = ws.cell(r, 16, f'=IFERROR(O{r}/$O$10,0)'); c.number_format = PCT; c.font = fn(italic=True); c.border = BORDA
        fill = ROXO_L if est in 'bB' else None
        if fill:
            for j in range(15): ws.cell(r, 2 + j).fill = PatternFill('solid', fgColor=fill)
    ws['O21'] = '=IFERROR(-(O14+O16)/O13,0)'
    ws['B22'] = 'Valores em reais. Receitas positivas; custos e despesas aparecem com sinal negativo. O ponto de equilíbrio é a receita líquida que cobre despesas fixas e financeiras.'
    ws['B22'].font = fn(size=9, italic=True, color='6B6478')
    ws.freeze_panes = 'C8'
    c0, c1 = tabela(ws, 24, 2, 'Despesas fixas por categoria (ano)', ['Categoria', 'Total no ano', '% das fixas'], [f'={x}' for x in refs['Categoria'][1][8:14]],
                    [lambda e, r: f'=SUMIFS(Base!$E:$E,Base!$D:$D,{e},{ano_crit("A", "$C$5")})', lambda e, r: f'=IFERROR(C{r}/SUM($C$26:$C$31),0)'], [MOEDA0, PCT], total=[SOMA, None])
    ch_c = Reference(ws, min_col=3, max_col=14, min_row=7)
    bar = BarChart(); bar.type = 'col'; bar.grouping = 'clustered'; bar.title = 'Receita líquida x lucro líquido'; bar.width = 26; bar.height = 9; bar.roundedCorners = False
    for r, cor in ((10, '5A3FA6'), (19, 'C9A227')):
        from openpyxl.chart import Series
        s = Series(Reference(ws, min_col=3, max_col=14, min_row=r), title_from_data=False, title=ws.cell(r, 2).value.replace('(=) ', ''))
        s.graphicalProperties.solidFill = cor; bar.series.append(s)
    bar.set_categories(ch_c); bar.legend.position = 'b'; bar.legend.overlay = False; bar.title.overlay = False
    bar.x_axis.delete = False; bar.y_axis.delete = False; bar.x_axis.number_format = MES
    ws.add_chart(bar, 'F24')
    como_usar(wb, 'DRE gerencial para pequenas e médias empresas', 'Demonstrativo de resultado do exercício mês a mês, com receita líquida, margem de contribuição, resultado operacional, lucro líquido e ponto de equilíbrio.',
              ['Revise o plano de contas na aba Listas: cada categoria pertence a um grupo do DRE (colunas Categoria e Grupo da categoria).',
               'Na aba Base, apague as linhas de exemplo e lance receitas, custos e despesas com o valor sempre positivo. O DRE coloca o sinal certo.',
               'Escolha o Grupo DRE de cada lançamento: Receita bruta, Deduções, Custos variáveis, Despesas fixas, Despesas financeiras ou Impostos sobre o lucro.',
               'Na aba DRE, informe o ano. O demonstrativo, a análise vertical e o gráfico se atualizam sozinhos.'],
              [('DRE', 'Demonstrativo mês a mês, total do ano, análise vertical e despesas fixas por categoria.'), ('Base', 'Um lançamento por linha.'), ('Listas', 'Grupos do DRE, plano de contas e centros de custo.')])
    salvar(wb, PAGOS / 'dre-gerencial.xlsx')


# ---------------------------------------------------------------- 8. marketplace + curva ABC (pago)
def marketplace():
    rnd = random.Random(8)
    prods = [(f'SKU-{100 + i}', n, c, cu, pv) for i, (n, c, cu, pv) in enumerate([
        ('Garrafa Térmica 1L', 'Casa', 28, 79.9), ('Kit Potes Herméticos', 'Casa', 34, 89.9), ('Luminária LED Mesa', 'Casa', 41, 119.9), ('Organizador de Gaveta', 'Casa', 12, 39.9),
        ('Fone Bluetooth', 'Eletrônicos', 52, 149.9), ('Carregador Turbo', 'Eletrônicos', 19, 59.9), ('Suporte de Celular', 'Eletrônicos', 9, 34.9), ('Cabo USB-C 2m', 'Eletrônicos', 6, 24.9),
        ('Mochila Notebook', 'Acessórios', 64, 169.9), ('Necessaire Viagem', 'Acessórios', 15, 49.9), ('Carteira Couro', 'Acessórios', 38, 99.9), ('Relógio Digital', 'Acessórios', 47, 129.9),
        ('Tapete Yoga', 'Esporte', 33, 99.9), ('Elástico Treino Kit', 'Esporte', 14, 54.9), ('Squeeze 750ml', 'Esporte', 8, 29.9)])]
    peso = [8, 6, 3, 9, 5, 10, 12, 14, 2, 4, 2, 2, 3, 5, 7]
    mkts = {'Mercado Livre': (.16, 1.0), 'Shopee': (.20, .75)}
    linhas = []; n = 5000
    for d in dias(date(2026, 1, 1), date(2026, 12, 8)):
        for _ in range(rnd.randint(8, 20)):
            p = rnd.choices(prods, peso)[0]; mk = rnd.choices(list(mkts), [6, 4])[0]; q = rnd.choices([1, 2, 3], [8, 2, .5])[0]; n += 1
            rec = round(p[4] * q * rnd.uniform(.93, 1), 2)
            linhas.append([d, mk, f'{"ML" if mk == "Mercado Livre" else "SH"}-{n}', p[0], p[1], q, rec, round(rec * mkts[mk][0] + (6.5 if p[4] < 79 and mk == 'Mercado Livre' else 0), 2),
                           round(rnd.uniform(0, 22) if mk == 'Mercado Livre' and p[4] >= 79 else 0, 2), round(rec * rnd.uniform(.02, .09), 2)])
    wb = novo()
    b = base(wb, 'Base', ['Data', 'Marketplace', 'Pedido', 'SKU', 'Produto', 'Quantidade', 'Receita bruta', 'Tarifa do marketplace', 'Frete pago pelo vendedor', 'Ads'],
             linhas, [DATA, None, None, None, None, INT, MOEDA, MOEDA, MOEDA, MOEDA], [12, 15, 12, 10, 22, 11, 14, 14, 14, 11])
    _, refs = listas(wb, [('Marketplace', list(mkts) + ['Amazon', 'Magalu', 'TikTok Shop'])])
    validar(b, 'B', refs['Marketplace'][0])

    pr = wb.create_sheet('Produtos')
    cab = ['SKU', 'Produto', 'Categoria', 'Custo unitário', 'Unidades no ano', 'Receita no ano', 'Tarifas', 'Frete', 'Ads', 'Custo total', 'Imposto', 'Lucro', 'Margem', 'chave']
    for j, h in enumerate(cab, 1):
        c = pr.cell(1, j, h); c.font = fn(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor=ROXO); c.alignment = Alignment(horizontal='center', wrap_text=True)
    pr.row_dimensions[1].height = 30
    AN = "Painel!$C$6"
    for i in range(2, 202):
        if i - 2 < len(prods):
            sku, nome, cat, cu, _ = prods[i - 2]
            for j, v in enumerate([sku, nome, cat], 1): pr.cell(i, j, v).font = fn()
            c = pr.cell(i, 4, cu); c.number_format = MOEDA; c.fill = PatternFill('solid', fgColor=AMARELO); c.font = fn(color='0000FF')
        else:
            pr.cell(i, 4).fill = PatternFill('solid', fgColor=AMARELO)
        crit = f'Base!$D:$D,$A{i},{ano_crit("A", AN)}'
        for j, col in zip(range(5, 10), 'FGHIJ'):
            c = pr.cell(i, j, f'=IF($A{i}="","",SUMIFS(Base!${col}:${col},{crit}))'); c.number_format = INT if col == 'F' else MOEDA; c.font = fn()
        for j, f, fmt in [(10, f'=IF($A{i}="","",E{i}*D{i})', MOEDA), (11, f'=IF($A{i}="","",F{i}*Painel!$C$5)', MOEDA),
                          (12, f'=IF($A{i}="","",F{i}-G{i}-H{i}-I{i}-J{i}-K{i})', MOEDA), (13, f'=IF($A{i}="","",IFERROR(L{i}/F{i},0))', PCT),
                          (14, f'=IF($A{i}="","",F{i}+ROW()/1000000)', '0.000000')]:
            c = pr.cell(i, j, f); c.number_format = fmt; c.font = fn(color='9A93A8' if j == 14 else '000000')
    for j, w in enumerate([10, 22, 13, 12, 11, 14, 12, 11, 11, 13, 11, 13, 9, 10], 1):
        pr.column_dimensions[L(j)].width = w
    pr.freeze_panes = 'C2'
    pr.column_dimensions['N'].hidden = True

    ws = wb.create_sheet('Painel', 0)
    titulo(ws, 'Rentabilidade de marketplace', 'Lucro real depois de tarifas, frete, ads, custo do produto e imposto, por marketplace. Ajuste as células amarelas.')
    entrada(ws, 'C5', 'Imposto sobre a venda', .06, '0.0%', 'Alíquota sobre a receita (ex.: Simples Nacional)')
    entrada(ws, 'C6', 'Ano da Curva ABC', 2026, '0')
    entrada(ws, 'C7', 'Mês de referência', date(2026, 11, 1), 'mmmm/yyyy', 'Digite qualquer dia do mês, ex.: 01/11/2026')
    M = 'DATE(YEAR($C$7),MONTH($C$7),1)'
    P, D_ = 'Produtos!$A$2:$A$201', 'Produtos!$D$2:$D$201'
    custo = lambda extra='': f'SUMPRODUCT(SUMIFS(Base!$F:$F,Base!$D:$D,{P},{periodo("A", M)}{extra})*{D_})'
    s = lambda col, extra='': f'SUMIFS(Base!${col}:${col},{periodo("A", M)}{extra})'
    kpis(ws, 9, 2, [('Receita bruta', f'={s("G")}', MOEDA), ('Pedidos', f'=COUNTIFS({periodo("A", M)})', INT), ('Unidades', f'={s("F")}', INT),
                    ('Lucro líquido', f'=B10-{s("H")}-{s("I")}-{s("J")}-{custo()}-B10*$C$5', MOEDA), ('Margem líquida', '=IFERROR(H10/B10,0)', PCT), ('TACOS (ads/receita)', f'=IFERROR({s("J")}/B10,0)', PCT)])
    mk = lambda e: f',Base!$B:$B,{e}'
    cabm = ['Marketplace', 'Receita bruta', 'Pedidos', 'Tarifas', 'Frete', 'Ads', 'Custo dos produtos', 'Imposto', 'Lucro líquido', 'Margem', 'Ticket médio']
    m0, m1 = tabela(ws, 13, 2, 'Por marketplace (mês de referência)', cabm, [f'={x}' for x in refs['Marketplace'][1]],
                    [lambda e, r: '=' + s('G', mk(e)), lambda e, r: f'=COUNTIFS({periodo("A", M)}{mk(e)})', lambda e, r: '=' + s('H', mk(e)), lambda e, r: '=' + s('I', mk(e)),
                     lambda e, r: '=' + s('J', mk(e)), lambda e, r: '=' + custo(mk(e)), lambda e, r: f'=C{r}*$C$5', lambda e, r: f'=C{r}-E{r}-F{r}-G{r}-H{r}-I{r}',
                     lambda e, r: f'=IFERROR(J{r}/C{r},0)', lambda e, r: f'=IFERROR(C{r}/D{r},0)'],
                    [MOEDA, INT, MOEDA, MOEDA, MOEDA, MOEDA, MOEDA, MOEDA, PCT, MOEDA], total=[SOMA, SOMA, SOMA, SOMA, SOMA, SOMA, SOMA, SOMA, lambda a, b, c: f'=IFERROR(J{b + 1}/C{b + 1},0)', None])
    y0, y1 = tabela(ws, 22, 2, 'Ano do mês de referência', ['Mês', 'Receita bruta', 'Lucro líquido', 'Margem'], meses_ano('YEAR($C$7)'),
                    [lambda m, r: f'=SUMIFS(Base!$G:$G,{periodo("A", m)})',
                     lambda m, r: f'=C{r}-SUMIFS(Base!$H:$H,{periodo("A", m)})-SUMIFS(Base!$I:$I,{periodo("A", m)})-SUMIFS(Base!$J:$J,{periodo("A", m)})-SUMPRODUCT(SUMIFS(Base!$F:$F,Base!$D:$D,{P},{periodo("A", m)})*{D_})-C{r}*$C$5',
                     lambda m, r: f'=IFERROR(D{r}/C{r},0)'], [MOEDA, MOEDA, PCT], total=[SOMA, SOMA, lambda a, b, c: f'=IFERROR(D{b + 1}/C{b + 1},0)'])
    for col, w in zip('BCDEFGHIJKL', [18, 16, 15, 14, 12, 12, 16, 12, 15, 10, 13]):
        ws.column_dimensions[col].width = w
    grafico(ws, 'bar', 'Receita x lucro no ano', Reference(ws, min_col=2, min_row=y0, max_row=y1),
            [Reference(ws, min_col=3, min_row=y0 - 1, max_row=y1), Reference(ws, min_col=4, min_row=y0 - 1, max_row=y1)], 'G22', 20, 9)

    ab = wb.create_sheet('Curva ABC', 1)
    ab.sheet_view.showGridLines = False
    titulo(ab, 'Curva ABC de produtos', 'Produtos ordenados pela receita do ano (Painel, célula Ano da Curva ABC). A = até 80% da receita, B = até 95%, C = o resto.')
    cab = ['Posição', 'SKU', 'Produto', 'Receita no ano', '% da receita', '% acumulado', 'Classe', 'Unidades', 'Lucro', 'Margem']
    for j, h in enumerate(cab):
        c = ab.cell(5, 2 + j, h); c.font = fn(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor=ROXO); c.alignment = Alignment(horizontal='center')
    K = 'Produtos!$N$2:$N$201'
    for k in range(1, 201):
        r = 5 + k
        idx = f'MATCH(LARGE({K},$B{r}),{K},0)'
        vals = [k, f'=IFERROR(INDEX(Produtos!$A$2:$A$201,{idx}),"")', f'=IFERROR(INDEX(Produtos!$B$2:$B$201,{idx}),"")', f'=IFERROR(INDEX(Produtos!$F$2:$F$201,{idx}),"")',
                f'=IF(E{r}="","",IFERROR(E{r}/SUM(Produtos!$F$2:$F$201),0))', f'=IF(E{r}="","",SUM($F$6:F{r}))', f'=IF(E{r}="","",IF(G{r}<=0.8,"A",IF(G{r}<=0.95,"B","C")))',
                f'=IFERROR(INDEX(Produtos!$E$2:$E$201,{idx}),"")', f'=IFERROR(INDEX(Produtos!$L$2:$L$201,{idx}),"")', f'=IFERROR(INDEX(Produtos!$M$2:$M$201,{idx}),"")']
        for j, (v, fmt) in enumerate(zip(vals, ['0', None, None, MOEDA, PCT, PCT, None, INT, MOEDA, PCT])):
            c = ab.cell(r, 2 + j, v); c.font = fn(bold=j == 6); c.border = BORDA if k <= len(prods) + 5 else Border()
            if fmt: c.number_format = fmt
            if j == 6: c.alignment = Alignment(horizontal='center')
    from openpyxl.formatting.rule import CellIsRule
    for cls, cor in (('A', 'D7F0DF'), ('B', 'FFF2B3'), ('C', 'F8D7D3')):
        ab.conditional_formatting.add('H6:H205', CellIsRule(operator='equal', formula=[f'"{cls}"'], fill=PatternFill('solid', fgColor=cor)))
    for col, w in zip('BCDEFGHIJK', [9, 11, 24, 15, 12, 13, 8, 11, 14, 10]):
        ab.column_dimensions[col].width = w
    ab.freeze_panes = 'B6'
    tabela(ab, 5, 13, 'Resumo por classe', ['Classe', 'Produtos', 'Receita', '% da receita'], ['A', 'B', 'C'],
           [lambda e, r: f'=COUNTIF($H$6:$H$205,{e})', lambda e, r: f'=SUMIF($H$6:$H$205,{e},$E$6:$E$205)', lambda e, r: f'=IFERROR(O{r}/SUM($O$7:$O$9),0)'], [INT, MOEDA, PCT])
    for col, w in zip('MNOP', [10, 11, 15, 13]): ab.column_dimensions[col].width = w
    como_usar(wb, 'Rentabilidade de marketplace com Curva ABC', 'Lucro real de cada venda no Mercado Livre, Shopee e outros marketplaces, depois de tarifa, frete, ads, custo do produto e imposto, com Curva ABC dos produtos.',
              ['Na aba Produtos, cadastre SKU, nome, categoria e o custo unitário (célula amarela). As demais colunas são calculadas.',
               'Na aba Base, apague as linhas de exemplo e cole as vendas exportadas dos marketplaces: data, marketplace, pedido, SKU, quantidade, receita, tarifa, frete e ads.',
               'No Painel, informe a alíquota de imposto sobre a venda, o ano da Curva ABC e o mês de referência.',
               'A aba Curva ABC ordena os produtos pela receita do ano e mostra classe, lucro e margem de cada um.'],
              [('Painel', 'Lucro e margem por marketplace no mês e evolução do ano.'), ('Curva ABC', 'Produtos ordenados por receita com classe A, B e C.'), ('Base', 'Uma venda por linha.'),
               ('Produtos', 'Cadastro de SKUs e custo unitário, com totais do ano por produto.'), ('Listas', 'Marketplaces.')])
    salvar(wb, PAGOS / 'rentabilidade-de-marketplace.xlsx')


def pacote():
    destino = PAGOS / 'pacote-modelos-cproject.zip'
    with zipfile.ZipFile(destino, 'w', zipfile.ZIP_DEFLATED) as z:
        for a in ['controle-de-vendas-e-metas.xlsx', 'dashboard-de-trafego-pago.xlsx', 'dre-gerencial.xlsx', 'rentabilidade-de-marketplace.xlsx']:
            z.write(PAGOS / a, a)
    print('ok', destino.relative_to(RAIZ))


if __name__ == '__main__':
    for f in (fluxo_caixa, leads_funil, clinica, comissao, vendas_metas, trafego, dre, marketplace):
        f()
    pacote()
