"""Provas de integração da conferência e da preparação da Pesquisa de Mercado."""
from contextlib import redirect_stdout
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, unquote, urlsplit

RAIZ = Path(__file__).resolve().parents[1]
SCRIPTS = RAIZ / 'scripts'
sys.path.insert(0, str(SCRIPTS))

import checar_fontes
import conferir_pesquisa
import preparar_entrega
from coletar_fontes import conferir_na_coleta
from testar_distribuicao import sintetizar


class PortaoPesquisa(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.pasta = Path(tmp.name)
        self.fonte = self.pasta / '_fonte'
        self.fonte.mkdir()
        self.ficha = self.pasta / 'Ficha.md'
        self.html = self.pasta / 'pesquisa-mercado-teste.html'

    def json(self, caminho, valor):
        caminho.parent.mkdir(exist_ok=True, parents=True)
        caminho.write_text(json.dumps(valor, ensure_ascii=False), encoding='utf-8')
        return caminho

    def gravar_ficha(self, fonte, usado='S2'):
        self.ficha.write_text(
            '# Ficha fictícia\n\n## Números-fonte\n\n'
            '| ID | Dado | Valor | Unidade | Fonte e data | Situação | Decisivo | Usado em |\n'
            '| --- | --- | --- | --- | --- | --- | --- | --- |\n'
            f'| N01 | Mercado anual | R$ 6.321 | R$ | {fonte} | vigente | sim | {usado} |\n',
            encoding='utf-8')

    def test_mercado_observado_em_reais_nao_e_preco_comparavel(self):
        (self.fonte / 'ideia-central.md').write_text('Preço comparável: nenhum\n', encoding='utf-8')
        c = {'telas': [{'eyebrow': '02 · Tamanho do mercado', 'blocos': [
            {'t': 'elipses', 'camadas': [['TAM', 'mercado', 'R$ 6.321']]}]}]}
        linha = {'id': 'D01', 'valor': 'R$ 6.321', 'unidade': 'R$', 'tipo_valor': 'observado'}
        for adicionais, espera in [({'camada': 'dinheiro', 'item': 'mercado_comparacao'}, False),
                                    ({'camada': 'preco', 'item': 'precos_publicados'}, True), ({}, True)]:
            self.json(self.fonte / 'dados-pesquisa.json', {'dados': [dict(linha, **adicionais)]})
            erros, _ = conferir_pesquisa.conferir_conteudo(self.pasta, c)
            self.assertEqual(any('Preço comparável' in e for e in erros), espera, erros)

    def test_avisa_de_lacuna_que_tem_dado_no_placar(self):
        c = {'telas': [{'eyebrow': '02 · Tamanho do mercado',
                        'tam_compradores': {'valor': 'Lacuna, sem dado'}}]}
        _, antes = conferir_pesquisa.conferir_conteudo(self.pasta, c)
        self.json(self.fonte / 'placar-pesquisa.json', {'itens': {
            'empresas.compradores_comparacao': {'estado': 'dado', 'ids': ['D07']}}})
        _, depois = conferir_pesquisa.conferir_conteudo(self.pasta, c)
        self.assertFalse(any('D07' in a for a in antes))
        self.assertTrue(any('tam_compradores' in a and 'D07' in a and 'lacuna' in a for a in depois), depois)

    def verificar(self, corpo, semana=2):
        self.html.write_text(f'<html><body><section>{corpo}</section></body></html>', encoding='utf-8')
        arq = self.fonte / 'verificacao.json'
        subprocess.run([sys.executable, '-B', str(SCRIPTS / 'verificar_entrega.py'), str(self.html),
                        '--ficha', str(self.ficha), '--semana', str(semana), '--resultado-json', str(arq)],
                       capture_output=True, timeout=25)
        return json.loads(arq.read_text(encoding='utf-8'))

    def test_verificador_aceita_duas_pontas_com_rotulo(self):
        self.gravar_ficha('Cálculo · estimativa V4 (degrau 3) · faixa: de R$ 4.321 a R$ 7.321')
        valores = '<p>De R$ 4.321 a R$ 7.321 por ano.</p>'
        sem_rotulo = self.verificar(valores)
        self.assertTrue(any('estimativa sem rótulo na tela: N01' in e for e in sem_rotulo['erros']))
        com_rotulo = self.verificar('<p>Estimativa V4</p>' + valores)
        self.assertFalse(any('estimativa sem rótulo' in e for e in com_rotulo['erros']))
        self.assertFalse(any('número decisivo vigente da ficha não aparece' in a for a in com_rotulo['avisos']))
        outro = self.verificar('<p>R$ 6.321</p>', semana=3)
        self.assertFalse(any('estimativa sem rótulo' in e for e in outro['erros']))

    def preparar(self, modo='final', semana=2, conferir_fontes=None):
        if semana == 2:
            modelo = RAIZ / 'skills/pesquisa-mercado/gerador/modelo-pesquisa.json'
        else:
            modelo = RAIZ / f'moldes/semana-{semana}.textos.json'
            imagem = RAIZ / f'moldes/semana-{semana}-print-teste.png'
            (self.fonte / imagem.name).write_bytes(imagem.read_bytes())
        dados = sintetizar(json.loads(modelo.read_text(encoding='utf-8')))
        if semana == 2:
            dados.update(cliente='Empresa Exemplo', slug='empresa-exemplo')
        entrada = self.json(self.fonte / 'conteudo.json', dados)
        a = SimpleNamespace(saida=self.html, entrada=entrada, ficha=self.ficha, detalhe=None, coleta=None,
                            foto=None, modo=modo, semana=semana, cliente='Empresa Exemplo',
                            fontes='congeladas', consultor='Equipe Exemplo', cargo='Consultoria')
        etapas = {k: {'status': 'aprovada', 'erros': [], 'avisos': []} for k in ('basica', 'visual')}
        with patch.object(preparar_entrega, 'rodar_verificador', return_value={'etapas': etapas}), \
             patch.object(checar_fontes, 'conferir', side_effect=conferir_fontes,
                          return_value={'status': 'aprovada', 'erros': [], 'avisos': []}), \
             redirect_stdout(StringIO()):
            preparar_entrega.preparar(a)
        return json.loads((self.fonte / 'manifesto-entrega.json').read_text(encoding='utf-8'))

    def test_estimativa_recalculada_conta_como_decisiva_e_isenta_as_pontas_na_fonte(self):
        coleta = self.fonte / 'coleta'
        url = 'https://example.org/mercado'
        self.json(coleta / 'indice.json', [{'url': url, 'status': 'ok', 'arquivo': 'fonte.txt'}])
        (coleta / 'fonte.txt').write_text('O ano registrou 1.234 lojas.', encoding='utf-8')
        texto = ('<div class="eyebrow">01 · Mercado</div>'
                 '<p>Estimativa V4 de R$ 10.000,00 a R$ 30.000,00. O ano registrou 1.234 lojas.</p>'
                 f'<div class="fonte-rodape"><a href="{url}">Fonte</a></div>')
        deck = self.pasta / 'deck-de-faixa.html'
        deck.write_text(f'<section>{texto}</section>', encoding='utf-8')
        conferir = checar_fontes.conferir

        def conferir_com_deck_de_faixa(_, modo, _coleta, **opcoes):
            return conferir(deck, modo, coleta, **opcoes)

        base = 'Cálculo · estimativa V4 (degrau 3) · faixa: de R$ 10.000,00 a R$ 30.000,00'
        for sufixo in ('', ' · substitui N00', ' [premissa proposta: a]',
                       ' [premissa proposta: a] · substitui N00'):
            with self.subTest(sufixo=sufixo):
                self.gravar_ficha(base + sufixo)
                basica = self.verificar(texto)
                self.assertFalse(any('número decisivo vigente da ficha não aparece' in a
                                     for a in basica['avisos']), basica['avisos'])
                sem_rotulo = self.verificar(texto.replace('Estimativa V4 de', 'A conta vai de'))
                self.assertTrue(any('estimativa sem rótulo' in e for e in sem_rotulo['erros']))
                final = self.preparar(conferir_fontes=conferir_com_deck_de_faixa)
                fonte = final['etapas']['fontes']
                self.assertEqual(fonte['status'], 'aprovada', fonte['erros'])
                self.assertEqual(any('premissa proposta ainda não confirmada' in e
                                     for e in final['etapas']['basica']['erros']),
                                 'premissa proposta' in sufixo)

    def test_portao_atinge_basica_so_no_final_da_semana_2(self):
        self.gravar_ficha('Cálculo · estimativa V4 (degrau 3) [premissa proposta: frequencia]')
        self.json(self.fonte / 'placar-pesquisa.json', {'veredito': 'apto', 'erros': []})
        final = self.preparar()
        self.assertEqual(final['etapas']['basica']['status'], 'reprovada', final['erros'])
        self.assertIn('número decisivo N01 depende de premissa proposta', final['etapas']['basica']['erros'][0])
        self.assertEqual(self.preparar(modo='rascunho')['etapas']['basica']['status'], 'aprovada')
        self.assertEqual(self.preparar(semana=3)['etapas']['basica']['status'], 'aprovada')
        self.gravar_ficha('Cálculo · estimativa V4 (degrau 3) · confirmação da equipe')
        self.assertEqual(self.preparar()['etapas']['basica']['status'], 'aprovada')

    def test_portao_reprova_erros_e_avisa_raso_ou_ausencia(self):
        self.gravar_ficha('Fonte auditada')
        caminho = self.fonte / 'placar-pesquisa.json'
        self.assertIn('pesquisa sem placar de profundidade', self.preparar()['etapas']['basica']['avisos'])
        self.json(caminho, {'veredito': 'raso', 'erros': [], 'motivos': ['cobertura reduzida']})
        basica = self.preparar()['etapas']['basica']
        self.assertEqual(basica['status'], 'aprovada')
        self.assertTrue(any('cobertura reduzida' in aviso for aviso in basica['avisos']))
        self.json(caminho, {'veredito': 'erro', 'erros': ['lacuna sem tentativa em dinheiro.tam']})
        basica = self.preparar()['etapas']['basica']
        self.assertEqual(basica['status'], 'reprovada')
        self.assertTrue(any('lacuna sem tentativa' in erro for erro in basica['erros']))

    def test_fontes_reconstroem_a_api_e_isentam_so_numeros_da_ficha(self):
        periodo = '01/10/2026'

        class Fonte(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_GET(self):
                corpo = json.dumps([{'data': periodo, 'valor': '7.65'}]).encode()
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(corpo)

        servidor = ThreadingHTTPServer(('127.0.0.1', 0), Fonte)
        Thread(target=servidor.serve_forever, daemon=True).start()
        self.addCleanup(servidor.server_close)
        self.addCleanup(servidor.shutdown)
        url = f'http://127.0.0.1:{servidor.server_port}/dados/serie/bcdata.sgs.13522/dados/ultimos/1?formato=json'
        coleta = self.fonte / 'coleta'
        trecho = f'Banco Central | série 13522 | IPCA acumulado em 12 meses | período {periodo}'
        trecho += ' | valor cru 7.65 | valor brasileiro 7,65 | unidade %'
        self.json(coleta / 'indice.json', [{
            'url': url, 'arquivo': 'fonte.txt', 'status': 'ok',
            'api': {'tipo': 'sgs', 'serie': '13522', 'nome': 'IPCA acumulado em 12 meses', 'unidade': '%'},
            'procurar': [{'termo': '7,65', 'achou': True, 'trecho': trecho}]}])
        (coleta / 'fonte.txt').write_text(trecho, encoding='utf-8')

        def escrever(corpo):
            self.html.write_text('<section><div class="eyebrow">Análise</div>'
                                 f'<p>{corpo}</p><div class="fonte-rodape"><a href="{url}">Fonte</a></div>'
                                 '</section>', encoding='utf-8')

        for modo in ('online', 'congeladas'):
            with self.subTest(modo=modo), redirect_stdout(StringIO()):
                escrever('Taxa de 7,65%.')
                self.assertEqual(checar_fontes.conferir(self.html, modo, coleta)['status'], 'aprovada')
                escrever('Taxa de 70,65%.')
                self.assertEqual(checar_fontes.conferir(self.html, modo, coleta)['status'], 'reprovada')
                escrever('Taxa de 7,65%, venda de R$ 2.321 e estimativa de R$ 4.321 a R$ 6.321.')
                self.assertEqual(checar_fontes.conferir(self.html, modo, coleta)['status'], 'reprovada')
                numeros = ['R$ 2.321', 'R$ 4.321', 'R$ 6.321']
                self.assertEqual(checar_fontes.conferir(self.html, modo, coleta, numeros_ficha=numeros)['status'],
                                 'aprovada')
                escrever('Taxa de 7,65%, venda de R$ 2.321 e estimativa de R$ 4.321 a R$ 6.322.')
                self.assertEqual(checar_fontes.conferir(self.html, modo, coleta, numeros_ficha=numeros)['status'],
                                 'reprovada')
                escrever('Taxa de 7,65%, venda de R$ 2.321 e estimativa de R$ 4,32 milhões a R$ 6,32 milhões.')
                escalados = ['R$ 2.321', 'R$ 4,32 milhões', 'R$ 6,32 milhões']
                self.assertEqual(checar_fontes.conferir(self.html, modo, coleta, numeros_ficha=escalados)['status'],
                                 'aprovada')
                escrever('Taxa de 7,65%, venda de R$ 2.321 e estimativa de R$ 4,32 milhões a R$ 6,32 bilhões.')
                self.assertEqual(checar_fontes.conferir(self.html, modo, coleta, numeros_ficha=escalados)['status'],
                                 'reprovada')
        escrever('Taxa de 7,65%.')
        with patch.object(checar_fontes, 'baixar', side_effect=AssertionError('usou o leitor de HTML')), redirect_stdout(StringIO()):
            self.assertEqual(checar_fontes.conferir(self.html, 'online', coleta)['status'], 'aprovada')

    def test_fontes_mantem_as_cobrancas_anteriores_e_avisam_dos_numeros_adicionais(self):
        coleta = self.fonte / 'coleta'
        url = 'https://example.org/lojas'
        self.json(coleta / 'indice.json', [{'url': url, 'status': 'ok', 'arquivo': 'fonte.txt'}])
        fonte = coleta / 'fonte.txt'
        fonte.write_text('O setor tem 1.200 lojas no estado.', encoding='utf-8')

        def resultado(corpo, **opcoes):
            self.html.write_text(f'<section><div class="eyebrow">01 · Mercado</div><p>{corpo}</p>'
                                 f'<div class="fonte-rodape"><a href="{url}">Fonte</a></div>'
                                 '</section>', encoding='utf-8')
            with redirect_stdout(StringIO()):
                return checar_fontes.conferir(self.html, 'congeladas', coleta, **opcoes)

        texto = 'São 1.200 lojas. O preço é R$ 50 e a demanda cresce 3 milhões.'
        legado = resultado(texto)
        atual = resultado(texto, numeros_ficha=[])
        self.assertEqual(legado['status'], 'aprovada')
        self.assertEqual(atual['status'], 'aprovada', atual['erros'])
        novos_avisos = '\n'.join(a for a in atual['avisos'] if a not in legado['avisos'])
        self.assertIn('01 · Mercado', novos_avisos)
        self.assertIn('R$ 50', novos_avisos)
        self.assertIn('3 milhões', novos_avisos)
        self.assertEqual(resultado(texto, numeros_ficha=['50', '3.000.000'])['avisos'], legado['avisos'])

        invalido = resultado(texto.replace('1.200', '1.201'), numeros_ficha=[])
        self.assertEqual(invalido['status'], 'reprovada')
        erros = '\n'.join(invalido['erros'])
        self.assertIn('1.201', erros)
        self.assertNotIn('3 milhões', erros)
        self.assertNotIn('R$ 50', erros)

        moeda = 'São 1.200 lojas, um mercado de R$ 14,90 bilhões e alta de 7,65%.'
        ficha = ['R$ 14.900.000.000,00', '7,65%']
        self.assertEqual(resultado(moeda, numeros_ficha=ficha)['avisos'], legado['avisos'])
        self.assertEqual(resultado(moeda, numeros_ficha=ficha)['status'], 'aprovada')
        sem_percentual = resultado(moeda, numeros_ficha=[ficha[0], '7,65'])
        self.assertEqual(sem_percentual['status'], 'reprovada')
        self.assertIn('7,65%', '\n'.join(sem_percentual['erros']))

        fonte.write_text('O setor tem 1.200 lojas. O preço é R$ 50 e a demanda cresce 3 milhões.', encoding='utf-8')
        self.assertEqual(resultado(texto, numeros_ficha=[])['avisos'], legado['avisos'])

    def test_fontes_aceitam_a_unidade_mil_reais_do_ibge(self):
        coleta = self.fonte / 'coleta'
        url = 'https://dados.example.org/receita'
        self.json(coleta / 'indice.json', [{'url': url, 'status': 'ok', 'arquivo': 'fonte.txt',
                                           'api': {'tipo': 'sidra'}}])
        trecho = 'IBGE | tabela 1418 | período 2023 | valor cru 4561 | valor brasileiro 4561 | unidade Mil Reais'
        (coleta / 'fonte.txt').write_text(trecho, encoding='utf-8')
        for modo in ('online', 'congeladas'):
            for texto, status, avisa in (('R$ 4.561 mil', 'aprovada', False),
                                         ('R$ 987,00', 'reprovada', False),
                                         ('R$ 987', 'aprovada', True),
                                         ('1.418', 'reprovada', False)):
                with self.subTest(modo=modo, texto=texto), redirect_stdout(StringIO()), \
                     patch('dados_publicos.reconsultar_texto', return_value=trecho):
                    self.html.write_text(f'<section><p>{texto}</p>'
                                         f'<div class="fonte-rodape"><a href="{url}">Fonte</a></div></section>',
                                         encoding='utf-8')
                    resultado = checar_fontes.conferir(self.html, modo, coleta, numeros_ficha=[])
                    self.assertEqual(resultado['status'], status)
                    self.assertEqual(any('número adicional' in aviso for aviso in resultado['avisos']), avisa)

    def conferir_periodo_fixo(self, argumentos, responder, valores, troca_de_valores=False):
        estado = 'coleta'

        class Fonte(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_GET(self):
                corpo = json.dumps(responder(urlsplit(self.path), estado)).encode()
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(corpo)

        coleta = self.fonte / 'coleta'
        saida = self.fonte / 'camada.script.json'
        indice = coleta / 'indice.json'
        with ThreadingHTTPServer(('127.0.0.1', 0), Fonte) as servidor:
            thread = Thread(target=servidor.serve_forever, daemon=True)
            thread.start()
            try:
                base = f'http://127.0.0.1:{servidor.server_port}'
                env = dict(os.environ, EE_IBGE_BASE=base, EE_BCB_SGS_BASE=base, EE_BCB_OLINDA_BASE=base)
                comando = [sys.executable, '-B', str(SCRIPTS / 'dados_publicos.py'), *argumentos,
                           '--coleta', str(coleta), '--saida', str(saida)]
                for _ in range(2):
                    r = subprocess.run(comando, env=env, capture_output=True, encoding='utf-8', timeout=25)
                    self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                dados = json.loads(saida.read_text(encoding='utf-8'))['dados']
                self.assertEqual([d['valor'] for d in dados], valores)
                registros = json.loads(indice.read_text(encoding='utf-8'))
                self.assertEqual(len(registros), 1)
                self.assertEqual({d['link'] for d in dados}, {registros[0]['url']})
                numeros = ' e '.join(valores)
                self.html.write_text(f'<section><div class="eyebrow">01 · Mercado</div><p>{numeros}</p>'
                                     f'<div class="fonte-rodape"><a href="{dados[0]["link"]}">Fonte</a></div>'
                                     '</section>', encoding='utf-8')
                with redirect_stdout(StringIO()):
                    estado = 'publicação nova'
                    resultado = checar_fontes.conferir(self.html, 'online', coleta)
                    self.assertEqual(resultado['status'], 'aprovada', resultado['erros'])
                    estado = 'correção do período'
                    resultado = checar_fontes.conferir(self.html, 'online', coleta)
                    self.assertEqual(resultado['status'], 'reprovada')
                    self.assertTrue(any('a página mudou desde a coleta' in erro for erro in resultado['erros']))
                    if troca_de_valores:
                        estado = 'valores trocados'
                        resultado = checar_fontes.conferir(self.html, 'online', coleta)
                        self.assertEqual(resultado['status'], 'reprovada', resultado)
                        self.assertTrue(any('a página mudou desde a coleta' in erro for erro in resultado['erros']))
                    self.assertEqual(checar_fontes.conferir(self.html, 'congeladas', coleta)['status'], 'aprovada')
            finally:
                servidor.shutdown()
                thread.join()

    def test_sgs_reabre_as_duas_observacoes_do_intervalo_coletado(self):
        antiga = [{'data': '09/12/2026', 'valor': '5.43'}, {'data': '10/12/2026', 'valor': '5.45'}]

        def responder(url, estado):
            consulta = parse_qs(url.query)
            fixo = consulta.get('dataInicial') == ['09/12/2026'] and consulta.get('dataFinal') == ['10/12/2026']
            if estado == 'coleta' or (fixo and estado == 'publicação nova'):
                return antiga
            if fixo and estado == 'valores trocados':
                return [{**antiga[0], 'valor': antiga[1]['valor']},
                        {**antiga[1], 'valor': antiga[0]['valor']}]
            if fixo:
                return [antiga[0], {**antiga[1], 'valor': '7.11'}]
            return [antiga[1], {'data': '11/12/2026', 'valor': '7.13'}]

        self.conferir_periodo_fixo(['sgs', '--serie', '1', '--ultimos', '2'], responder, ['5,43', '5,45'],
                                   troca_de_valores=True)

    def test_ibge_reabre_os_periodos_da_coleta_de_um_e_de_tres_anos(self):
        for quantidade in (1, 3):
            with self.subTest(quantidade=quantidade):
                self.fonte = self.pasta / f'ibge-{quantidade}'
                antiga = dict(list({'2021': '1111.01', '2022': '2222.02', '2023': '3333.03'}.items())[-quantidade:])

                def responder(url, estado):
                    if url.path.endswith('/metadados'):
                        return {'nome': 'Receita', 'pesquisa': 'Pesquisa de exemplo'}
                    fixo = unquote(url.path).split('/')[6] == '|'.join(antiga)
                    observacoes = antiga
                    if fixo and estado == 'correção do período':
                        observacoes = {**antiga, '2023': '4444.04'}
                    elif fixo and estado == 'valores trocados':
                        observacoes = {**antiga, '2022': antiga['2023'], '2023': antiga['2022']}
                    elif not fixo and estado != 'coleta':
                        observacoes = {**dict(list(antiga.items())[1:]), '2024': '5555.05'}
                    return [{'id': '37', 'variavel': 'Produto interno bruto', 'unidade': 'Reais',
                             'resultados': [{'series': [{'localidade': {'id': '41', 'nome': 'Paraná'},
                                                        'serie': observacoes}]}]}]

                self.conferir_periodo_fixo(['sidra', '--tabela', '5938', '--variavel', '37', '--local', 'UF:PR',
                                            f'--periodo=-{quantidade}'],
                                           responder, [v.replace('.', ',') for v in antiga.values()],
                                           troca_de_valores=quantidade == 3)

    def test_focus_reabre_a_data_da_pesquisa_coletada(self):
        ano = str(datetime.now().year)
        antiga = {'Indicador': 'IPCA', 'DataReferencia': ano, 'Data': '2026-12-04',
                  'baseCalculo': 0, 'Mediana': '4.32'}

        def responder(url, estado):
            filtro = parse_qs(url.query)['$filter'][0]
            if not filtro.startswith(f"Indicador eq 'IPCA' and DataReferencia eq '{ano}' and baseCalculo eq 0"):
                return {'value': []}
            fixa = "and Data eq '2026-12-04'" in filtro
            if estado == 'coleta' or (fixa and estado == 'publicação nova'):
                return {'value': [antiga]}
            if fixa:
                return {'value': [{**antiga, 'Mediana': '4.35'}]}
            return {'value': [{**antiga, 'Data': '2026-12-11', 'Mediana': '4.37'}]}

        self.conferir_periodo_fixo(['macro', '--grupo', 'expectativas'], responder, ['4,32'])

    def test_reconfirma_o_valor_de_api_sem_confundir_com_periodo(self):
        coleta = self.fonte / 'coleta'
        url = 'https://dados.example.org/quantidade'
        indice = [{'url': url, 'status': 'ok', 'arquivo': 'fonte.txt', 'api': {'tipo': 'sidra'},
                   'procurar': [{'termo': '2023', 'id': 'D01', 'achou': True}]}]
        self.json(coleta / 'indice.json', indice)
        trecho = 'IBGE | tabela 1 | período 2023 | valor cru 95 | valor brasileiro 95 | unidade Unidades'
        (coleta / 'fonte.txt').write_text(trecho, encoding='utf-8')
        self.html.write_text('<section><p>Contagem anual</p>'
                             f'<div class="fonte-rodape"><a href="{url}">Fonte</a></div></section>',
                             encoding='utf-8')
        for modo in ('online', 'congeladas'):
            with self.subTest(modo=modo), redirect_stdout(StringIO()), \
                 patch('dados_publicos.reconsultar_texto', return_value=trecho):
                self.assertEqual(checar_fontes.conferir(self.html, modo, coleta)['status'], 'reprovada')
        self.assertFalse(conferir_na_coleta(url, '2023', 'D01', coleta)[0])


if __name__ == '__main__':
    unittest.main()
