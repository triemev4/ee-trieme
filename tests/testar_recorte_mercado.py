"""Recorte do mercado: conferência, contas, uma fonte só e placar, com dados fictícios."""
from copy import deepcopy
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

RAIZ = Path(__file__).resolve().parents[1]
SCRIPT = RAIZ / 'scripts/recorte_mercado.py'
CAMADAS = RAIZ / 'scripts/pesquisa_camadas.py'
CALCULAR = RAIZ / 'scripts/calcular.py'
GUIA = RAIZ / 'skills/pesquisa-mercado/SKILL.md'

FICHA = """# Cliente fictício

## Números-fonte

| id | dado | valor | unidade | período | dono do número | fonte e data | situação | decisivo | usado em |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| N07 | Compras por ano de um cliente atual | 20 | compras | 2025 | Cliente | Planilha fictícia | vigente | sim | S2 |
"""


def linha(ident, camada, item, valor, unidade, periodo, dado='Medida fictícia'):
    return {'id': ident, 'camada': camada, 'item': item, 'papel': 'parcela', 'dado': dado,
            'valor': valor, 'unidade': unidade, 'periodo': periodo, 'pendente': valor is None,
            'fonte': 'Fonte fictícia', 'tipo_fonte': 'oficial'}


DADOS = [
    linha('D101', 'dinheiro', 'mercado_comparacao', '200', 'Mil Reais', '2023', 'Classe A do produto'),
    linha('D102', 'dinheiro', 'mercado_comparacao', '100', 'Mil Reais', '2023', 'Classe B do produto'),
    linha('D103', 'dinheiro', 'mercado_comparacao', '260', 'Mil Reais', '2024', 'Classe A, tabela nova'),
    linha('D104', 'dinheiro', 'mercado_comparacao', '90', 'Toneladas', '2023', 'Classe B em volume'),
    linha('D200', 'empresas', 'compradores_comparacao', '1000', 'empresas', '2023'),
    linha('D201', 'empresas', 'compradores_recorte', '80', 'empresas', '2023'),
    linha('D202', 'empresas', 'compradores_recorte', '20', 'empresas', '2023'),
    linha('D203', 'empresas', 'compradores_recorte', '25', 'empresas', '2022'),
    linha('D300', 'dinheiro', 'mercado_recorte', '10000', 'Mil Reais', '2022', 'PIB do local de comparação'),
    linha('D301', 'dinheiro', 'mercado_recorte', '1500', 'Mil Reais', '2022', 'PIB do recorte'),
    linha('D302', 'dinheiro', 'mercado_recorte', '1600', 'Mil Reais', '2023', 'PIB do recorte, ano seguinte'),
    linha('D400', 'dinheiro', 'mercado_recorte', '500', 'Toneladas', '2023', 'Produção do local de comparação'),
    linha('D401', 'dinheiro', 'mercado_recorte', '150', 'Toneladas', '2023', 'Produção do recorte'),
    # Curva de vários anos das mesmas classes do mercado; 2024 vem de outra tabela.
    linha('D110', 'dinheiro', 'crescimento', '140', 'Mil Reais', '2019', 'Classe A do produto'),
    linha('D120', 'dinheiro', 'crescimento', '40', 'Mil Reais', '2019', 'Classe B do produto'),
    linha('D111', 'dinheiro', 'crescimento', '150', 'Mil Reais', '2020', 'Classe A do produto'),
    linha('D121', 'dinheiro', 'crescimento', '50', 'Mil Reais', '2020', 'Classe B do produto'),
    linha('D112', 'dinheiro', 'crescimento', '170', 'Mil Reais', '2021', 'Classe A do produto'),
    linha('D122', 'dinheiro', 'crescimento', '70', 'Mil Reais', '2021', 'Classe B do produto'),
    linha('D113', 'dinheiro', 'crescimento', '190', 'Mil Reais', '2022', 'Classe A do produto'),
    linha('D123', 'dinheiro', 'crescimento', '80', 'Mil Reais', '2022', 'Classe B do produto'),
    linha('D124', 'dinheiro', 'crescimento', '120', 'Mil Reais', '2024', 'Classe B, tabela nova'),
    linha('D204', 'empresas', 'compradores_recorte', '50', 'empresas', '2023'),
    linha('D500', 'dinheiro', 'mercado_recorte', None, 'Mil Reais', '2023', 'Linha sem valor'),
]

# Somas da curva: 2019 180, 2020 200, 2021 240, 2022 270, 2023 300, 2024 380.
PONTOS = [{'periodo': '2019', 'ids': ['D110', 'D120']}, {'periodo': '2020', 'ids': ['D111', 'D121']},
          {'periodo': '2021', 'ids': ['D112', 'D122']}, {'periodo': '2022', 'ids': ['D113', 'D123']},
          {'periodo': '2023', 'ids': ['D101', 'D102']}, {'periodo': '2024', 'ids': ['D103', 'D124']}]
CRESCIMENTO = 'Recorte do mercado · crescimento · '

RECORTE = {
    'esquema_recorte': 1,
    'produto': 'produto fictício',
    'mercado': {
        'descricao': 'Receita da indústria do produto no local de comparação',
        'periodo': '2023',
        'parcelas': [{'id': 'D101', 'rotulo': 'classe A'}, {'id': 'D102', 'rotulo': 'classe B'}],
        'fora': [{'id': 'D103', 'motivo': 'ano mais novo, de outra tabela'}],
    },
    'bases': [
        {'tipo': 'compradores', 'papel': 'principal', 'descricao': 'empresas compradoras do recorte sobre as do local',
         'periodo': '2023', 'numerador': ['D201', 'D202'], 'denominador': ['D200']},
        {'tipo': 'demanda', 'papel': 'conferencia', 'descricao': 'PIB do recorte sobre o do local',
         'periodo': '2022', 'numerador': ['D301'], 'denominador': ['D300']},
        {'tipo': 'oferta', 'papel': 'teto', 'descricao': 'produção do recorte sobre a do local',
         'periodo': '2023', 'numerador': ['D401'], 'denominador': ['D400']},
    ],
    'premissas_da_meta': [
        {'id': 'compras_por_ano', 'descricao': 'compras por ano de um cliente novo', 'piso': '12', 'teto': '25',
         'fundamento': 'o piso é uma compra por mês', 'origem': 'premissa: consultoria (proposta), 14/12/2026'},
        {'id': 'meses_ate_comprar', 'descricao': 'meses até a primeira compra', 'piso': '1,5', 'teto': '2',
         'fundamento': 'ciclo de teste do comprador', 'origem': 'premissa: consultoria (proposta), 14/12/2026'},
    ],
    'confirmacao': {'estado': 'proposto'},
}


class RecorteDoMercado(unittest.TestCase):
    def setUp(self):
        area = TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.pasta = Path(area.name)
        self.semana = self.pasta / 'semana'
        self.fonte = self.semana / '_fonte'
        self.ficha = self.pasta / 'Ficha.md'
        self.ficha.write_text(FICHA, encoding='utf-8')
        self.gravar('dados-pesquisa.json', {'dados': deepcopy(DADOS)})
        self.recorte = deepcopy(RECORTE)

    def gravar(self, nome, valor):
        caminho = self.fonte / nome
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_text(json.dumps(valor, ensure_ascii=False), encoding='utf-8')
        return caminho

    def ler(self, nome):
        return json.loads((self.fonte / nome).read_text(encoding='utf-8'))

    def cli(self, script, *args, codigo=0):
        r = subprocess.run([sys.executable, '-B', str(script), *map(str, args)],
                           capture_output=True, encoding='utf-8', timeout=60)
        self.assertEqual(r.returncode, codigo, r.stdout + r.stderr)
        return r.stdout + r.stderr

    def contas(self, codigo=0, ficha=True):
        self.gravar('recorte-mercado.json', self.recorte)
        extra = ('--ficha', self.ficha) if ficha else ()
        return self.cli(SCRIPT, 'contas', '--semana', self.semana, *extra, codigo=codigo)

    def calcular(self):
        saida = self.fonte / 'contas.resultado.json'
        self.cli(CALCULAR, self.fonte / 'contas.json', '--ficha', self.ficha,
                 '--dados', self.fonte / 'dados-pesquisa.json', '--saida', saida, '--data', '14/12/2026')
        return {r['dado']: r for r in json.loads(saida.read_text(encoding='utf-8'))['resultados']}

    # Recorte válido e cálculo
    def test_recorte_valido_passa_e_bate_com_a_conta_feita_a_mao(self):
        saida = self.contas()
        self.assertIn('Recorte conferido', saida)
        resultado = self.ler('recorte-mercado.resultado.json')
        mercado = 200 + 100
        principal = (80 + 20) / 1000
        conferencia = 1500 / 10000
        teto = 150 / 500
        self.assertEqual(float(resultado['mercado']['valor_num']), mercado)
        bases = {b['papel']: b for b in resultado['bases']}
        for papel, participacao in (('principal', principal), ('conferencia', conferencia), ('teto', teto)):
            with self.subTest(papel=papel):
                self.assertAlmostEqual(float(bases[papel]['participacao_num']), participacao * 100)
                self.assertAlmostEqual(float(bases[papel]['recorte_num']), mercado * participacao)
        self.assertEqual(resultado['recorte_principal']['valor_num'], bases['principal']['recorte_num'])
        # Ano da base de conferência diferente do mercado: aviso, sem reprovar.
        self.assertTrue(any('2022' in a and '2023' in a for a in resultado['avisos']), resultado['avisos'])
        self.assertIn('Aviso', saida)

        geradas = [c for c in self.ler('contas.json')['contas'] if c.get('caminho') == 'recorte']
        # Mercado, 3 participações, 3 recortes, 2 premissas e, com a base de compradores, o total de compradores.
        self.assertEqual(len(geradas), 1 + 3 + 3 + 2 + 1)
        for conta in geradas:
            for entrada in conta['entradas'].values():
                self.assertTrue(re.fullmatch(r'dados-pesquisa\.json#D\d+|N\d+|premissa: .+', entrada['origem']),
                                entrada['origem'])
        calculadas = self.calcular()
        mercado_conta = calculadas['Recorte do mercado · mercado de comparação']
        self.assertEqual(float(mercado_conta['valor_num']), mercado)
        self.assertEqual(mercado_conta['estimativa']['degrau'], 2)
        self.assertEqual(mercado_conta['estimativa']['cobre'], ['dinheiro.mercado_comparacao'])
        self.assertEqual(mercado_conta['caminho'], 'recorte')
        recortes = [r for d, r in calculadas.items() if d.startswith('Recorte do mercado · recorte')]
        self.assertEqual(len(recortes), 3)
        for conta in recortes:
            self.assertEqual(conta['estimativa']['degrau'], 2)
            self.assertEqual(conta['estimativa']['cobre'], ['dinheiro.mercado_recorte'])
        self.assertEqual(sorted(float(r['valor_num']) for r in recortes),
                         sorted([mercado * principal, mercado * conferencia, mercado * teto]))
        principal_conta, = [r for r in recortes if '(principal)' in r['dado']]
        self.assertEqual(principal_conta['decisivo'], 'sim')
        ficha = self.ficha.read_text(encoding='utf-8')
        self.assertIn('Recorte do mercado · mercado de comparação', ficha)
        self.assertIn('dados-pesquisa.json#D101', ficha)

    def test_uma_parcela_so_e_dado_direto(self):
        self.recorte['mercado']['parcelas'] = [{'id': 'D101', 'rotulo': 'classe A'}]
        self.contas()
        mercado = self.calcular()['Recorte do mercado · mercado de comparação']
        self.assertNotIn('estimativa', mercado)
        self.assertEqual(mercado['cobre'], ['dinheiro.mercado_comparacao'])

    # Cada regra de conferência
    def test_cada_regra_reprova_com_a_mensagem(self):
        def mudar(caminho, valor):
            def aplicar(recorte):
                alvo = recorte
                for chave in caminho[:-1]:
                    alvo = alvo[chave]
                alvo[caminho[-1]] = valor
            return aplicar

        def acrescentar_base(**base):
            def aplicar(recorte):
                recorte['bases'].append(base)
            return aplicar

        casos = [
            ('id inexistente', mudar(('mercado', 'parcelas', 0, 'id'), 'D999'), ['D999', 'não existe']),
            ('linha sem valor', mudar(('bases', 0, 'denominador'), ['D500']), ['D500', 'sem valor']),
            ('parcela de outro ano', mudar(('mercado', 'parcelas', 1, 'id'), 'D103'), ['regra 1', 'D103', '2024']),
            ('parcela de outra unidade', mudar(('mercado', 'parcelas', 1, 'id'), 'D104'), ['regra 1', 'D104', 'unidade']),
            ('base com anos diferentes', mudar(('bases', 0, 'numerador'), ['D201', 'D203']), ['regra 4', 'D203', '2022']),
            ('base com unidades diferentes', mudar(('bases', 1, 'numerador'), ['D401']), ['regra 4', 'D401', 'unidade']),
            ('nenhuma principal', mudar(('bases', 0, 'papel'), 'conferencia'), ['regra 3', 'exatamente uma', 'principal']),
            ('duas principais', mudar(('bases', 1, 'papel'), 'principal'), ['regra 3', 'exatamente uma', 'principal']),
            ('principal de oferta', lambda r: (r['bases'][0].update(papel='conferencia'),
                                               r['bases'][2].update(papel='principal')),
             ['regra 3', 'oferta', 'principal']),
            ('principal fora da ordem', lambda r: (r['bases'][0].update(papel='conferencia'),
                                                   r['bases'][1].update(papel='principal')),
             ['regra 3', 'demanda', 'compradores']),
            ('direto existe e principal é compradores',
             acrescentar_base(tipo='direto', papel='conferencia', descricao='mercado do recorte', periodo='2023',
                              numerador=['D101'], denominador=['D101']),
             ['regra 3', 'compradores', 'direto']),
            ('oferta fora do teto', mudar(('bases', 2, 'papel'), 'conferencia'), ['regra 3', 'oferta', 'teto']),
            ('fora sem motivo', mudar(('mercado', 'fora', 0, 'motivo'), ' '), ['regra 1', 'D103', 'motivo']),
            ('premissa sem fundamento', lambda r: r['premissas_da_meta'][0].pop('fundamento'),
             ['regra 5', 'compras_por_ano', 'fundamento']),
            ('premissa sem piso', lambda r: r['premissas_da_meta'][0].pop('piso'),
             ['regra 5', 'compras_por_ano', 'piso']),
            ('premissa sem teto', lambda r: r['premissas_da_meta'][1].pop('teto'),
             ['regra 5', 'meses_ate_comprar', 'teto']),
            ('premissa sem origem', lambda r: r['premissas_da_meta'][1].pop('origem'),
             ['regra 5', 'meses_ate_comprar', 'origem']),
            ('piso maior que teto', mudar(('premissas_da_meta', 0, 'piso'), '30'),
             ['regra 5', 'compras_por_ano', 'piso', 'maior']),
        ]
        for nome, aplicar, trechos in casos:
            with self.subTest(regra=nome):
                self.recorte = deepcopy(RECORTE)
                aplicar(self.recorte)
                self.gravar('recorte-mercado.json', self.recorte)
                saida = self.cli(SCRIPT, 'conferir', '--semana', self.semana, codigo=1)
                for trecho in trechos:
                    self.assertIn(trecho, saida)
                self.assertIn('reprovado', saida)
                self.assertFalse((self.fonte / 'contas.json').exists())

    def test_conferir_aprova_e_contas_nao_grava_recorte_reprovado(self):
        self.gravar('recorte-mercado.json', self.recorte)
        self.assertIn('Recorte conferido', self.cli(SCRIPT, 'conferir', '--semana', self.semana))
        self.recorte['bases'][0]['papel'] = 'conferencia'
        self.contas(codigo=1)
        self.assertFalse((self.fonte / 'contas.json').exists())
        self.assertFalse((self.fonte / 'recorte-mercado.resultado.json').exists())

    # Centro das premissas
    def test_centro_da_premissa(self):
        self.recorte['premissas_da_meta'].append(
            {'id': 'pedido_medio', 'descricao': 'compras de um cliente novo, pelo dado do cliente', 'piso': '12',
             'teto': '25', 'fundamento': 'o cliente já mede', 'origem': 'premissa: consultoria (proposta), 14/12/2026',
             'dado_do_cliente': 'N07'})
        self.contas()
        premissas = {p['id']: p for p in self.ler('recorte-mercado.resultado.json')['premissas_da_meta']}
        self.assertEqual(premissas['compras_por_ano']['centro'], '18')
        self.assertEqual(premissas['meses_ate_comprar']['centro'], '1,75')
        self.assertEqual(premissas['pedido_medio']['centro'], '20')
        self.assertEqual(premissas['pedido_medio']['origem_do_centro'], 'N07')
        calculadas = self.calcular()
        compras = calculadas['Recorte do mercado · premissa da meta · compras_por_ano']
        self.assertEqual(compras['valor_num'], '18')
        self.assertEqual(compras['premissas_propostas'], ['compras_por_ano'])
        self.assertEqual(compras['decisivo'], 'não')
        cliente = calculadas['Recorte do mercado · premissa da meta · pedido_medio']
        self.assertEqual(cliente['entradas']['pedido_medio']['origem'], 'N07')
        self.assertEqual(cliente['valor_num'], '20')

    def test_dado_do_cliente_exige_a_ficha(self):
        self.recorte['premissas_da_meta'][0]['dado_do_cliente'] = 'N07'
        self.assertIn('--ficha', self.contas(codigo=1, ficha=False))

    # Uma fonte só
    def test_duas_rodadas_dao_o_mesmo_arquivo(self):
        self.contas()
        antes = {n: (self.fonte / n).read_bytes() for n in ('contas.json', 'recorte-mercado.resultado.json')}
        self.contas()
        depois = {n: (self.fonte / n).read_bytes() for n in ('contas.json', 'recorte-mercado.resultado.json')}
        self.assertEqual(antes, depois)

    def test_regravar_as_contas_repoe_o_recorte_sem_duplicar(self):
        self.contas()
        geradas = [c for c in self.ler('contas.json')['contas'] if c.get('caminho') == 'recorte']
        propria = {'dado': 'Fatia da meta no recorte', 'formula': 'a', 'unidade': '%',
                   'entradas': {'a': {'valor': '5', 'unidade': '%', 'origem': 'N07'}}}
        # Quem escreve regrava o arquivo inteiro, com a sua conta e uma cópia velha de uma conta do recorte.
        velha = dict(geradas[0], entradas={'D101': {'valor': '1', 'unidade': 'Mil Reais',
                                                    'origem': 'dados-pesquisa.json#D101'}})
        self.gravar('contas.json', {'contas': [propria, velha]})
        self.contas()
        contas = self.ler('contas.json')['contas']
        self.assertEqual([c for c in contas if c.get('caminho') == 'recorte'], geradas)
        self.assertEqual([c for c in contas if c.get('caminho') != 'recorte'], [propria])

    def test_conferido_da_premissa_sobrevive_a_nova_rodada(self):
        self.contas()
        contas = self.ler('contas.json')
        nome = 'Recorte do mercado · premissa da meta · compras_por_ano'
        conta = next(c for c in contas['contas'] if c['dado'] == nome)
        conta['entradas']['compras_por_ano']['conferido'] = 'Consultor fictício, 15/12/2026'
        self.gravar('contas.json', contas)
        self.contas()
        conta = next(c for c in self.ler('contas.json')['contas'] if c['dado'] == nome)
        self.assertEqual(conta['entradas']['compras_por_ano']['conferido'], 'Consultor fictício, 15/12/2026')
        self.recorte['premissas_da_meta'][0]['teto'] = '24'
        self.contas()
        conta = next(c for c in self.ler('contas.json')['contas'] if c['dado'] == nome)
        self.assertNotIn('conferido', conta['entradas']['compras_por_ano'])

    # Placar
    def placar(self, contas=None):
        self.gravar('plano-pesquisa.json', {
            'camadas': [{'id': 'dinheiro', 'estado': 'prevista', 'nome': 'dinheiro',
                         'itens': [{'id': 'mercado_comparacao', 'tipo': 'moeda', 'obrigatorio': False},
                                   {'id': 'mercado_recorte', 'tipo': 'moeda', 'obrigatorio': False}]}],
            'minimos': {'cobertura_obrigatorios': 0, 'tentativas_para_lacuna': 3, 'uso_no_deck': 0}})
        argumentos = ['placar', '--semana', self.semana]
        if contas is not None:
            argumentos += ['--contas', self.gravar('contas-teste.resultado.json', {'resultados': contas})]
        self.cli(CAMADAS, *argumentos)
        return self.ler('placar-pesquisa.json')

    def test_placar_acusa_recorte_ausente_reprovado_e_conta_por_fora(self):
        motivos = self.placar()['motivos']
        self.assertIn('recorte do mercado ausente', motivos)
        self.recorte['bases'][2]['papel'] = 'conferencia'
        self.gravar('recorte-mercado.json', self.recorte)
        motivos = self.placar()['motivos']
        reprovado = [m for m in motivos if m.startswith('recorte do mercado reprovado: ')]
        self.assertEqual(len(reprovado), 1)
        self.assertIn('regra 3', reprovado[0])
        self.assertNotIn('recorte do mercado ausente', motivos)

        self.recorte = deepcopy(RECORTE)
        self.contas()
        do_recorte = [{'id': 'N10', 'dado': 'Recorte do mercado · mercado de comparação', 'valor': '300',
                       'unidade': 'Mil Reais', 'caminho': 'recorte',
                       'estimativa': {'degrau': 2, 'cobre': ['dinheiro.mercado_comparacao']}}]
        por_fora = {'id': 'N11', 'dado': 'Mercado do recorte por outra base', 'valor': '50', 'unidade': 'Mil Reais',
                    'estimativa': {'degrau': 2, 'cobre': ['dinheiro.mercado_recorte']}}
        copiada = {'id': 'N12', 'dado': 'Mercado inventado com a marca do recorte', 'valor': '70',
                   'unidade': 'Mil Reais', 'caminho': 'recorte', 'cobre': ['dinheiro.mercado_comparacao']}
        baixo = {'id': 'N13', 'dado': 'Compradores vezes gasto por comprador', 'valor': '40', 'unidade': 'Mil Reais',
                 'caminho': 'baixo_para_cima', 'estimativa': {'degrau': 2, 'cobre': ['dinheiro.mercado_recorte']}}
        motivos = self.placar(do_recorte + [por_fora, copiada, baixo])['motivos']
        self.assertIn('conta de mercado fora do recorte: Mercado do recorte por outra base', motivos)
        self.assertIn('conta de mercado fora do recorte: Mercado inventado com a marca do recorte', motivos)
        self.assertFalse(any('Compradores vezes gasto' in m for m in motivos), motivos)
        self.assertFalse(any('mercado de comparação' in m for m in motivos), motivos)
        self.assertFalse(any(m.startswith('recorte do mercado') for m in motivos), motivos)

    def test_sem_camada_dinheiro_com_valor_nada_se_cobra(self):
        dados = [d for d in DADOS if d['camada'] != 'dinheiro'] + [DADOS[-1]]
        self.gravar('dados-pesquisa.json', {'dados': dados})
        por_fora = {'id': 'N11', 'dado': 'Mercado sem recorte', 'valor': '50', 'unidade': 'Mil Reais',
                    'estimativa': {'degrau': 2, 'cobre': ['dinheiro.mercado_recorte']}}
        motivos = self.placar([por_fora])['motivos']
        self.assertFalse(any('recorte' in m for m in motivos), motivos)

    # Curva de vários anos, recorte por parte e compradores (regras 6 e 7)
    def serie(self, ident, pontos, quebras=()):
        self.recorte.setdefault('series', []).append(
            {'id': ident, 'descricao': f'curva {ident}, em valores correntes', 'pontos': deepcopy(pontos),
             'quebras': [{'depois_de': p, 'motivo': 'a fonte trocou de tabela'} for p in quebras]})

    def placar_com_crescimento(self):
        self.gravar('plano-pesquisa.json', {
            'camadas': [{'id': 'dinheiro', 'estado': 'prevista', 'nome': 'dinheiro',
                         'itens': [{'id': 'mercado_comparacao', 'tipo': 'moeda', 'obrigatorio': True},
                                   {'id': 'mercado_recorte', 'tipo': 'moeda', 'obrigatorio': True},
                                   {'id': 'crescimento', 'tipo': 'percentual', 'obrigatorio': True},
                                   {'id': 'por_regiao', 'tipo': 'moeda', 'obrigatorio': False}]}],
            'minimos': {'cobertura_obrigatorios': 0, 'tentativas_para_lacuna': 3, 'uso_no_deck': 0}})
        self.cli(CAMADAS, 'placar', '--semana', self.semana)
        return self.ler('placar-pesquisa.json')

    def test_curva_de_quatro_pontos_da_a_taxa_ao_ano_e_responde_ao_crescimento(self):
        self.serie('receita', PONTOS[1:5])
        self.contas()
        curva, = self.ler('recorte-mercado.resultado.json')['series']
        self.assertEqual(curva['trecho']['de'], '2020')
        self.assertEqual(curva['trecho']['ate'], '2023')
        self.assertEqual([p['valor_num'] for p in curva['pontos']], ['200', '240', '270', '300'])
        taxa = ((300 / 200) ** (1 / 3) - 1) * 100       # 3 anos entre 2020 e 2023
        self.assertAlmostEqual(float(curva['taxa_ao_ano_num']), taxa, places=8)
        self.assertAlmostEqual(float(curva['variacao_total_num']), 50, places=8)
        calculada = self.calcular()[CRESCIMENTO + 'receita']
        self.assertAlmostEqual(float(calculada['valor_num']), taxa, places=8)
        self.assertEqual(calculada['unidade'], '%')
        self.assertEqual(calculada['estimativa']['cobre'], ['dinheiro.crescimento'])
        self.assertEqual(calculada['caminho'], 'recorte')
        for entrada in calculada['entradas'].values():
            self.assertRegex(entrada['origem'], r'^dados-pesquisa\.json#D1\d\d$')
        item = self.placar_com_crescimento()['itens']['dinheiro.crescimento']
        self.assertIn(item['estado'], ('dado', 'estimativa'))
        self.assertIn(calculada['id'], item['ids'])

    def test_curva_com_quebra_usa_o_trecho_mais_longo_e_mostra_o_ponto_de_fora(self):
        self.serie('receita', PONTOS[1:], quebras=['2023'])
        self.serie('empate', PONTOS, quebras=['2021'])   # 2019-2021 e 2022-2024: vale o mais recente
        self.contas()
        receita, empate = self.ler('recorte-mercado.resultado.json')['series']
        self.assertEqual((receita['trecho']['de'], receita['trecho']['ate']), ('2020', '2023'))
        self.assertEqual(receita['pontos'][-1], {'periodo': '2024', 'valor': '380', 'valor_num': '380'})
        self.assertEqual(receita['quebras'], [{'depois_de': '2023', 'motivo': 'a fonte trocou de tabela'}])
        self.assertAlmostEqual(float(receita['taxa_ao_ano_num']), ((300 / 200) ** (1 / 3) - 1) * 100, places=8)
        self.assertEqual((empate['trecho']['de'], empate['trecho']['ate']), ('2022', '2024'))
        self.assertAlmostEqual(float(empate['taxa_ao_ano_num']), ((380 / 270) ** (1 / 2) - 1) * 100, places=8)
        calculadas = self.calcular()
        self.assertEqual(calculadas[CRESCIMENTO + 'receita']['estimativa']['cobre'], ['dinheiro.crescimento'])
        self.assertFalse(calculadas[CRESCIMENTO + 'empate']['estimativa'].get('cobre'))
        geradas = {c['dado']: c for c in self.ler('contas.json')['contas']}
        self.assertNotIn('D124', geradas[CRESCIMENTO + 'receita']['entradas'])

    def test_curva_de_dois_pontos_avisa_e_nao_gera_crescimento(self):
        self.serie('receita', PONTOS[3:5])
        saida = self.contas()
        self.assertIn('regra 6', saida)
        resultado = self.ler('recorte-mercado.resultado.json')
        self.assertTrue(any('regra 6' in a and 'três pontos' in a for a in resultado['avisos']), resultado['avisos'])
        self.assertNotIn('taxa_ao_ano', resultado['series'][0])
        self.assertFalse(any(c['dado'].startswith(CRESCIMENTO) for c in self.ler('contas.json')['contas']))

    def test_cada_erro_da_curva_e_das_partes_reprova(self):
        def com_pontos(pontos, quebras=()):
            return lambda r: (r.setdefault('series', []).append(
                {'id': 'receita', 'pontos': pontos, 'quebras': list(quebras)}))

        def com_rotulos(*pares):
            return lambda r: r['bases'][0].update(numerador=[{'id': i, 'rotulo': t} for i, t in pares])

        casos = [
            ('ponto com id que não existe', com_pontos([PONTOS[1], {'periodo': '2021', 'ids': ['D112', 'D998']},
                                                        PONTOS[3]]), ['regra 6', 'D998', 'não existe']),
            ('ponto sem valor', com_pontos([PONTOS[1], {'periodo': '2021', 'ids': ['D112', 'D500']}, PONTOS[3]]),
             ['regra 6', 'D500', 'sem valor']),
            ('unidades diferentes', com_pontos([PONTOS[2], PONTOS[3], {'periodo': '2023', 'ids': ['D101', 'D104']}]),
             ['regra 6', 'D104', 'unidade']),
            ('período repetido', com_pontos([PONTOS[1], PONTOS[2], dict(PONTOS[3], periodo='2021')]),
             ['regra 6', '2021', 'ordem']),
            ('período fora de ordem', com_pontos([PONTOS[2], PONTOS[1], PONTOS[3]]), ['regra 6', '2020', 'ordem']),
            ('parcelas diferentes', com_pontos([PONTOS[1], PONTOS[2], {'periodo': '2022', 'ids': ['D113']}]),
             ['regra 6', '2022', 'parcelas']),
            ('quebra fora da curva', com_pontos(PONTOS[1:4], [{'depois_de': '2030', 'motivo': 'troca'}]),
             ['regra 6', '2030', 'quebra']),
            ('quebra sem motivo', com_pontos(PONTOS[1:4], [{'depois_de': '2021', 'motivo': ' '}]),
             ['regra 6', '2021', 'motivo']),
            ('rótulo repetido', com_rotulos(('D201', 'Estado A'), ('D202', 'Estado A')),
             ['regra 7', 'Estado A', 'repetido']),
            ('rótulo vazio', com_rotulos(('D201', 'Estado A'), ('D202', ' ')), ['regra 7', 'D202', 'rótulo']),
            ('mais de oito partes', com_rotulos(*[('D201', f'Parte {n}') for n in range(9)]),
             ['regra 7', 'oito']),
        ]
        for nome, aplicar, trechos in casos:
            with self.subTest(erro=nome):
                self.recorte = deepcopy(RECORTE)
                aplicar(self.recorte)
                self.gravar('recorte-mercado.json', self.recorte)
                saida = self.cli(SCRIPT, 'conferir', '--semana', self.semana, codigo=1)
                for trecho in trechos:
                    self.assertIn(trecho, saida)
                self.assertIn('reprovado', saida)

    def test_tres_partes_somam_o_recorte_e_cobrem_por_regiao(self):
        self.recorte['bases'][0]['numerador'] = [{'id': 'D201', 'rotulo': 'Estado A'},
                                                 {'id': 'D202', 'rotulo': 'Estado B'},
                                                 {'id': 'D204', 'rotulo': 'Estado C'}]
        self.contas()
        resultado = self.ler('recorte-mercado.resultado.json')
        partes = resultado['recorte_por_parte']
        self.assertEqual([p['rotulo'] for p in partes], ['Estado A', 'Estado B', 'Estado C'])
        mercado = 300
        esperado = [mercado * 80 / 1000, mercado * 20 / 1000, mercado * 50 / 1000]
        for parte, valor in zip(partes, esperado):
            self.assertAlmostEqual(float(parte['valor_num']), valor)
        self.assertAlmostEqual(sum(float(p['valor_num']) for p in partes),
                               float(resultado['recorte_principal']['valor_num']))
        self.assertEqual(resultado['compradores_do_recorte']['valor_num'], '150')
        calculadas = self.calcular()
        for parte, valor in zip(partes, esperado):
            conta = calculadas[parte['conta']]
            self.assertEqual(conta['estimativa']['cobre'], ['dinheiro.por_regiao'])
            self.assertAlmostEqual(float(conta['valor_num']), valor)
        compradores = calculadas['Recorte do mercado · compradores do recorte']
        self.assertEqual(compradores['valor_num'], '150')
        self.assertNotIn('cobre', compradores)
        self.assertNotIn('estimativa', compradores)
        self.assertEqual(compradores['caminho'], 'recorte')

    def test_parte_sem_item_no_plano_sai_sem_cobre(self):
        self.recorte['bases'][0]['numerador'] = [{'id': 'D201', 'rotulo': 'Estado A'},
                                                 {'id': 'D202', 'rotulo': 'Estado B'}]
        self.gravar('plano-pesquisa.json', {'camadas': [{'id': 'dinheiro', 'estado': 'prevista', 'itens': [
            {'id': 'mercado_comparacao', 'tipo': 'moeda', 'obrigatorio': True}]}]})
        saida = self.contas()
        self.assertIn('dinheiro.por_regiao', saida)
        partes = [c for c in self.ler('contas.json')['contas'] if c['dado'].startswith('Recorte do mercado · parte')]
        self.assertEqual(len(partes), 2)
        self.assertFalse(any(c['estimativa'].get('cobre') for c in partes))

    def test_recorte_sem_curva_sem_rotulos_e_sem_compradores_da_o_resultado_de_antes(self):
        # Foto tirada com o recorte_mercado.py anterior à curva e às partes (mesmo recorte, mesmos dados).
        import hashlib
        self.recorte['bases'] = [b for b in self.recorte['bases'] if b['tipo'] != 'compradores']
        self.recorte['bases'][0]['papel'] = 'principal'
        self.contas(ficha=False)
        fotos = {'contas.json': 'bc5d59f64737d29f46c37ab0a6fb0d429f103b93235926f084b3bc34b20e8273',
                 'recorte-mercado.resultado.json': '9b832799bd357b4e9809cdb07aff359e60f080da2d3bf587df814c8c1fed3907'}
        for nome, foto in fotos.items():
            with self.subTest(arquivo=nome):
                self.assertEqual(hashlib.sha256((self.fonte / nome).read_bytes()).hexdigest(), foto)

    def test_curva_e_partes_duas_rodadas_dao_o_mesmo_arquivo(self):
        self.serie('receita', PONTOS, quebras=['2023'])
        self.recorte['bases'][0]['numerador'] = [{'id': 'D201', 'rotulo': 'Estado A'},
                                                 {'id': 'D202', 'rotulo': 'Estado B'}]
        self.contas()
        antes = {n: (self.fonte / n).read_bytes() for n in ('contas.json', 'recorte-mercado.resultado.json')}
        self.contas()
        depois = {n: (self.fonte / n).read_bytes() for n in ('contas.json', 'recorte-mercado.resultado.json')}
        self.assertEqual(antes, depois)
        nomes = [c['dado'] for c in self.ler('contas.json')['contas']]
        self.assertEqual(len(nomes), len(set(nomes)))

    # Guia
    def test_guia_cita_o_comando_e_a_regra_e_mantem_os_passos(self):
        texto = GUIA.read_text(encoding='utf-8')
        self.assertIn('scripts/recorte_mercado.py" contas', texto)
        self.assertIn('recorte-do-mercado.md', texto)
        self.assertIn('recorte-mercado.json', texto)
        self.assertIn('o recorte traz a curva e os rótulos das partes', texto)
        # As contas do passo 6 moram com quem escreve o deck, quando há o arquivo de escrita.
        escrita = GUIA.parent / 'escrita-do-deck.md'
        contas = escrita.read_text(encoding='utf-8') if escrita.is_file() else texto
        self.assertIn('baixo_para_cima', contas)
        self.assertIn('Como aparece no deck', contas)
        passos = re.findall(r'^## (\d+b?)\. ', texto, flags=re.M)
        self.assertEqual(passos, ['1', '2', '3', '4', '4b', '5', '6', '7', '8', '9', '10', '11'])
        self.assertTrue((RAIZ / 'skills/pesquisa-mercado/recorte-do-mercado.md').is_file())


if __name__ == '__main__':
    unittest.main()
