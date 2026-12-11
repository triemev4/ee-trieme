"""Receitas públicas pela CLI, com bases oficiais simuladas em HTTP local."""
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Barrier, Lock, Thread
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, unquote, urlsplit

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / 'scripts'))
from coletar_fontes import conferir_na_coleta
from dados_publicos import gravar_json

FIXTURES = Path(__file__).parent / 'fixtures/dados-publicos'


class DadosPublicos(unittest.TestCase):
    def test_cache_compartilhado_publica_com_temporarios_exclusivos(self):
        cache = self.pasta / 'cache' / 'metadados.json'
        barreira = Barrier(2)
        um_por_vez = Lock()
        substituir = os.replace

        def simultaneo(temporario, destino):
            barreira.wait(timeout=3)
            with um_por_vez:
                return substituir(temporario, destino)

        with patch.object(os, 'replace', side_effect=simultaneo) as troca, ThreadPoolExecutor(max_workers=2) as pool:
            gravacoes = [pool.submit(gravar_json, cache, {'origem': autor}) for autor in ('a', 'b')]
            for gravacao in gravacoes:
                gravacao.result(timeout=5)
        self.assertEqual(troca.call_count, 2)
        self.assertIn(json.loads(cache.read_text(encoding='utf-8')), [{'origem': 'a'}, {'origem': 'b'}])
        self.assertEqual(list(cache.parent.iterdir()), [cache])

    def setUp(self):
        tmp = TemporaryDirectory(prefix='empresa-ficticia-')
        self.addCleanup(tmp.cleanup)
        self.pasta = Path(tmp.name)
        self.saida = self.pasta / 'populacao.script.json'
        self.coleta = self.pasta / 'coleta'
        self.pedidos = []
        self.respostas = {}
        teste = self

        class Servidor(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_GET(self):
                teste.pedidos.append(self.path)
                partes = urlsplit(self.path).path.split('/')
                if 'agregados' in partes and partes[-1] != 'agregados':
                    tabela = partes[partes.index('agregados') + 1]
                    if partes[-1] == 'metadados':
                        nome = f'meta-{tabela}'
                    elif partes[-1] == 'periodos':
                        nome = f'periodos-{tabela}'
                    elif 'localidades' in partes:
                        nome = f'locais-{tabela}-{partes[-1]}'
                    else:
                        nome = f'sidra-{tabela}-{partes[-1]}'
                elif 'bcdata.sgs.' in self.path:
                    serie = self.path.split('bcdata.sgs.')[1].split('/')[0]
                    nome = f'sgs-{serie}'
                else:
                    nome = {'municipios': 'municipios', 'classes': 'classes', 'subclasses': 'subclasses',
                            'agregados': 'tabelas', 'ExpectativasMercadoAnuais': 'focus'}.get(partes[-1])
                resposta = teste.respostas.get(nome)
                if resposta == 'demora':
                    import time
                    time.sleep(3)
                if resposta == 'erro':
                    self.send_error(500)
                    return
                caminho = FIXTURES / f'{nome}.json'
                if resposta is None and not caminho.exists():
                    self.send_error(404)
                    return
                corpo = json.dumps(resposta).encode() if resposta is not None else caminho.read_bytes()
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                try:
                    self.wfile.write(corpo)
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    pass

        self.servidor = ThreadingHTTPServer(('127.0.0.1', 0), Servidor)
        self.addCleanup(self.servidor.server_close)
        self.addCleanup(self.servidor.shutdown)
        Thread(target=self.servidor.serve_forever, daemon=True).start()
        base = f'http://127.0.0.1:{self.servidor.server_port}'
        self.env = dict(os.environ, EE_IBGE_BASE=base, EE_BCB_SGS_BASE=base,
                        EE_BCB_OLINDA_BASE=base, PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')

    def cli(self, receita, *args, codigo=0, gravar=True):
        comando = [sys.executable, '-B', str(RAIZ / 'scripts/dados_publicos.py'), receita, *args]
        if gravar:
            comando.extend(['--coleta', str(self.coleta), '--saida', str(self.saida),
                            '--camada', 'populacao', '--item', 'habitantes'])
        r = subprocess.run(comando, env=self.env, capture_output=True, encoding='utf-8', timeout=40)
        self.assertEqual(r.returncode, codigo, r.stdout + r.stderr)
        self.assertLessEqual(len(r.stdout.splitlines()), 15)
        return json.loads(self.saida.read_text(encoding='utf-8')) if gravar and codigo == 0 else r

    def test_populacao_tem_duas_medidas_e_prova_reaberta_na_coleta(self):
        resultado = self.cli('populacao', '--local', 'MUN:4106902')
        self.assertEqual(len(resultado['dados']), 2)
        self.assertEqual(resultado['camada'], 'populacao')
        self.assertEqual(resultado['autor'], 'script')
        censo = resultado['dados'][0]
        self.assertEqual(censo['valor'], '1773718')
        self.assertEqual(censo['periodo'], '2022')
        for d in resultado['dados']:
            for campo in ('item', 'papel', 'valor', 'unidade', 'periodo', 'fonte', 'tipo_fonte',
                          'tipo_valor', 'via', 'prova', 'data_coleta', 'link', 'trecho'):
                self.assertTrue(d.get(campo), campo)
            self.assertEqual((d['via'], d['tipo_fonte'], d['prova']), ('api', 'oficial', 'normal'))
            self.assertTrue(conferir_na_coleta(d['link'], d['valor'], d['ref'], self.coleta)[0])
            self.assertNotRegex(d['link'], r'''[\s"']''')
        periodos = {d['periodo'] for d in resultado['dados']}
        self.assertEqual({unquote(urlsplit(d['link']).path).split('/')[6] for d in resultado['dados']}, periodos)
        indice = json.loads((self.coleta / 'indice.json').read_text(encoding='utf-8'))
        self.assertEqual({r['url'] for r in indice}, {d['link'] for d in resultado['dados']})
        self.assertTrue(all(r['api']['url'] == r['url'] for r in indice))
        evidencias = {p['id']: p for r in indice for p in r['procurar']}
        for d in resultado['dados']:
            self.assertEqual(evidencias[d['ref']]['contexto'], [d['trecho'].split(' | valor cru ')[0]])

    def test_empresas_resolve_categoria_pelos_metadados_e_tres_periodos(self):
        resultado = self.cli('empresas', '--local', 'MUN:4106902', '--cnae', '47.11-3')
        self.assertEqual(len(resultado['dados']), 9)
        self.assertEqual(len({d['periodo'] for d in resultado['dados']}), 3)
        links = {unquote(urlsplit(d['link']).path).split('/')[6] for d in resultado['dados']}
        self.assertEqual(links, {'|'.join(sorted({d['periodo'] for d in resultado['dados']}))})
        self.assertTrue(any('classificacao=12762%5B' in p for p in self.pedidos))
        self.assertFalse(any('47113' in p or '47.11-3' in p for p in self.pedidos))
        self.saida.unlink()
        resultado = self.cli('empresas', '--local', 'BR', '--cnae', '00.00-0')
        self.assertEqual(resultado['dados'], [])
        self.assertEqual(resultado['tentativas'][0]['resultado'], 'sem dado')
        self.assertIn('CNAE', resultado['tentativas'][0]['detalhe'])

    def conferir_serie_de_dinheiro(self, receita, opcoes, valores):
        resultado = self.cli(receita, *opcoes)
        linhas = resultado['dados']
        observados = {(urlsplit(d['link']).path.split('/')[4], urlsplit(d['link']).path.split('/')[-1],
                       d['periodo'], d['valor'], d['unidade']) for d in linhas}
        self.assertEqual(observados, valores)
        self.assertEqual(len(linhas), len(valores))
        for d in linhas:
            periodos = unquote(urlsplit(d['link']).path).split('/')[6].split('|')
            self.assertIn(d['periodo'], periodos)
            self.assertTrue(all(p.isdigit() for p in periodos))
            self.assertTrue(conferir_na_coleta(d['link'], d['valor'], d['ref'], self.coleta)[0])
        repeticao = self.cli(receita, *opcoes)
        self.assertEqual([d['ref'] for d in repeticao['dados']], [d['ref'] for d in linhas])
        return resultado

    def test_industria_usa_a_receita_do_grupo_e_so_as_areas_publicadas(self):
        resultado = self.conferir_serie_de_dinheiro(
            'industria', ('--local', 'BR,UF:MG,UF:ES,REGIAO:NE', '--cnae', '31.01-2'),
            {('10454', '836', '2024', '56557650', 'Mil Reais'),
             ('10454', '836', '2024', '6929161', 'Mil Reais')})
        for d in resultado['dados']:
            for termo in ('grupo 31.0', '31.01-2', '31.02-1'):
                self.assertIn(termo, d['obs'])
            self.assertEqual(parse_qs(urlsplit(d['link']).query)['localidades'], ['N1[all]|N3[31]'])
        faltas = ' '.join(t['detalhe'] for t in resultado['tentativas'])
        self.assertIn('UF:ES', faltas)
        self.assertIn('REGIAO:NE', faltas)

    def test_comercio_usa_compras_e_quantidade_com_o_agrupamento_publicado(self):
        resultado = self.conferir_serie_de_dinheiro(
            'comercio', ('--local', 'BR,UF:GO', '--cnae', '47.51-2'),
            {('10645', '504', '2024', '26089267', 'Mil Reais'),
             ('10645', '310', '2024', '45099', 'Unidades')})
        for d in resultado['dados']:
            for termo in ('classes', '47.51-2', '47.52-1'):
                self.assertIn(termo, d['obs'])
            self.assertEqual(parse_qs(urlsplit(d['link']).query)['localidades'], ['N1[all]'])
        self.assertIn('UF:GO', ' '.join(t['detalhe'] for t in resultado['tentativas']))

    def test_industria_preserva_brasil_quando_a_lista_de_ufs_falha(self):
        self.respostas['locais-10454-N3'] = 'erro'
        resultado = self.cli('industria', '--local', 'UF:MG,BR', '--cnae', '31.01-2')
        self.assertTrue(resultado['dados'])
        self.assertEqual({parse_qs(urlsplit(d['link']).query)['localidades'][0] for d in resultado['dados']},
                         {'N1[all]'})
        self.assertTrue(any(t['resultado'] == 'falhou' and '/localidades/N3' in t['o_que']
                            and 'UF:MG' in t['detalhe'] for t in resultado['tentativas']))

    def test_industria_aceita_classe_e_subclasse_sem_ponto(self):
        for cnae in ('3101-2', '3101-2/00'):
            with self.subTest(cnae=cnae):
                self.assertTrue(self.cli('industria', '--local', 'BR', '--cnae', cnae)['dados'])

    def test_produto_busca_classe_e_usa_serie_corrente_e_anterior(self):
        busca = self.cli('produto', '--buscar', 'bicicletas e outros ciclos', gravar=False)
        self.assertIn('56305', busca.stdout)
        self.assertFalse(self.saida.exists())
        self.conferir_serie_de_dinheiro('produto', ('--classe', '56305'), {
            ('10476', '215', '2024', '1849697', 'Mil Reais'),
            ('10476', '864', '2024', '1552266', 'Mil Reais'),
            ('10476', '1982', '2024', '3244', 'Mil unidades'),
            ('7752', '215', '2022', '1951462', 'Mil Reais'),
            ('7752', '215', '2023', '1699998', 'Mil Reais'),
            ('7752', '864', '2022', '1701647', 'Mil Reais'),
            ('7752', '864', '2023', '1567148', 'Mil Reais'),
            ('7752', '1982', '2022', '3143', 'Mil unidades'),
            ('7752', '1982', '2023', '3245', 'Mil unidades'),
        })

    def test_simbolos_nao_numericos_viram_tentativa_e_traco_vira_zero(self):
        original = json.loads((FIXTURES / 'sidra-4709-93.json').read_text(encoding='utf-8'))
        for simbolo in ('X', '...', '..', '-'):
            with self.subTest(simbolo=simbolo):
                resposta = json.loads(json.dumps(original))
                resposta[0]['resultados'][0]['series'][0]['serie'] = {'2022': simbolo}
                self.respostas['sidra-4709-93'] = resposta
                self.saida.unlink(missing_ok=True)
                resultado = self.cli('sidra', '--local', 'BR', '--tabela', '4709', '--variavel', '93')
                if simbolo == '-':
                    self.assertEqual(resultado['dados'][0]['valor'], '0')
                    self.assertIn('zero', resultado['dados'][0]['obs'])
                else:
                    self.assertEqual(resultado['dados'], [])
                    self.assertEqual(resultado['tentativas'][0]['resultado'], 'sem dado')

    def test_macro_consulta_selic_do_dia_e_preserva_decimais(self):
        from datetime import datetime
        hoje = datetime.now().strftime('%d/%m/%Y')
        self.respostas['sgs-432'] = [{'data': hoje, 'valor': '13.750'}]
        resultado = self.cli('macro', '--grupo', 'precos')
        self.assertEqual(len(resultado['dados']), 3)
        selic = next(d for d in resultado['dados'] if '432' in d['link'])
        self.assertEqual(selic['valor'], '13,750')
        self.assertEqual(selic['periodo'], hoje)
        self.assertIn('dataInicial=' + hoje.replace('/', '%2F'), selic['link'])
        self.assertNotIn('/ultimos/', selic['link'])
        self.assertFalse(any(d['periodo'] > hoje for d in resultado['dados'] if '432' in d['link']))

    def test_indisponibilidade_e_timeout_registram_falha_sem_dado(self):
        for erro in ('erro', 'demora'):
            with self.subTest(erro=erro):
                self.respostas['sgs-1'] = erro
                self.saida.unlink(missing_ok=True)
                resultado = self.cli('sgs', '--serie', '1', '--timeout', '2')
                self.assertEqual(resultado['dados'], [])
                self.assertEqual(resultado['tentativas'][0]['resultado'], 'falhou')

    def test_decimal_da_api_e_lido_corretamente_na_calculadora(self):
        self.respostas['sgs-1'] = [{'data': '10/12/2026', 'valor': '5.2500'}]
        resultado = self.cli('sgs', '--serie', '1')
        dado = resultado['dados'][0]
        self.assertEqual(dado['valor'], '5,2500')
        self.saida.write_text(json.dumps({'dados': [{**dado, 'id': 'D01'}]}), encoding='utf-8')
        conta = {'contas': [{'dado': 'Câmbio', 'formula': 'a', 'unidade': dado['unidade'],
                            'entradas': {'a': {'valor': dado['valor'], 'unidade': dado['unidade'],
                                              'origem': 'dados.json#D01'}}}]}
        entrada = self.pasta / 'contas.json'
        entrada.write_text(json.dumps(conta), encoding='utf-8')
        saida = self.pasta / 'resultado.json'
        r = subprocess.run([sys.executable, '-B', str(RAIZ / 'scripts/calcular.py'), str(entrada),
                            '--dados', str(self.saida), '--coleta', str(self.coleta), '--saida', str(saida)],
                           capture_output=True, encoding='utf-8')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(json.loads(saida.read_text(encoding='utf-8'))['resultados'][0]['valor_num'], '5.2500')

    def test_cache_e_repeticao_preservam_linhas_indice_e_privacidade(self):
        cache = self.pasta / 'cache-explicito'
        arquivos_antes = {p for p in RAIZ.rglob('*') if p.is_file()}
        r1 = self.cli('populacao', '--local', 'MUN:4106902', '--cache', str(cache))
        r2 = self.cli('populacao', '--local', 'MUN:4106902', '--cache', str(cache))
        self.assertEqual(len(r1['dados']), len(r2['dados']))
        self.assertEqual(len(json.loads((self.coleta / 'indice.json').read_text())), 2)
        self.assertTrue(list(cache.glob('*.json')))
        self.assertEqual(arquivos_antes, {p for p in RAIZ.rglob('*') if p.is_file()})
        for pedido in self.pedidos:
            self.assertNotIn(self.pasta.name, pedido)
            self.assertNotIn('empresa-ficticia', pedido)

    def test_buscas_locais_sem_acento_e_sem_enviar_texto_na_url(self):
        for receita, termo, esperado in (('localidade', 'curítiba', '4106902'),
                                         ('cnae', 'COMERCIO', '47.11-3'),
                                         ('tabelas', 'POPULACAO', '6579')):
            with self.subTest(receita=receita):
                r = self.cli(receita, '--buscar', termo, '--cache', str(self.pasta / 'cache'), gravar=False)
                self.assertIn(esperado, r.stdout)
                self.assertFalse(any(termo in p for p in self.pedidos))

    def test_idade_renda_pib_e_expectativas_tem_unidade_e_periodo(self):
        for receita, extra in (('idade', []), ('renda', []), ('pib', []), ('macro', ['--grupo', 'expectativas'])):
            with self.subTest(receita=receita):
                self.saida.unlink(missing_ok=True)
                r = self.cli(receita, '--local', 'MUN:4106902', *extra)
                self.assertTrue(r['dados'], r['tentativas'])
                self.assertTrue(all(d['periodo'] and d['unidade'] for d in r['dados']))
                if receita == 'macro':
                    self.assertTrue(all(d['tipo_valor'] == 'estimativa' for d in r['dados']))
                    self.assertTrue(all('baseCalculo%20eq%200' in d['link'] for d in r['dados']))
                    self.assertTrue(all(" and Data eq '" in parse_qs(urlsplit(d['link']).query)['$filter'][0]
                                        for d in r['dados']))

    def test_uso_invalido_nao_escreve(self):
        self.cli('populacao', '--local', 'nome de cliente', codigo=2)
        self.assertFalse(self.saida.exists())

    def test_locais_do_mesmo_nivel_se_agrupam_e_cache_da_busca_tem_padrao_externo(self):
        self.cli('populacao', '--local', 'UF:SC,UF:PR,UF:RS,BR')
        self.assertTrue(any('N3%5B42%2C41%2C43%5D%7CN1%5Ball%5D' in p for p in self.pedidos))
        r = self.cli('localidade', '--buscar', 'Curitiba', gravar=False)
        self.assertIn('4106902', r.stdout)


if __name__ == '__main__':
    unittest.main()
