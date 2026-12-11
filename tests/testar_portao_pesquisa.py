"""Provas de integração da conferência e da preparação da Pesquisa de Mercado."""
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from types import SimpleNamespace
import unittest
from unittest.mock import patch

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

    def preparar(self, modo='final', semana=2):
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
             patch.object(checar_fontes, 'conferir', return_value={'status': 'aprovada', 'erros': [], 'avisos': []}), \
             redirect_stdout(StringIO()):
            preparar_entrega.preparar(a)
        return json.loads((self.fonte / 'manifesto-entrega.json').read_text(encoding='utf-8'))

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

    def test_fontes_aceitam_a_unidade_mil_reais_do_ibge(self):
        coleta = self.fonte / 'coleta'
        url = 'https://dados.example.org/receita'
        self.json(coleta / 'indice.json', [{'url': url, 'status': 'ok', 'arquivo': 'fonte.txt',
                                           'api': {'tipo': 'sidra'}}])
        trecho = 'IBGE | tabela 1418 | período 2023 | valor cru 4561 | valor brasileiro 4561 | unidade Mil Reais'
        (coleta / 'fonte.txt').write_text(trecho, encoding='utf-8')
        for modo in ('online', 'congeladas'):
            for texto, status in (('R$ 4.561 mil', 'aprovada'), ('R$ 987', 'reprovada'),
                                  ('1.418', 'reprovada')):
                with self.subTest(modo=modo, texto=texto), redirect_stdout(StringIO()), \
                     patch('dados_publicos.reconsultar_texto', return_value=trecho):
                    self.html.write_text(f'<section><p>{texto}</p>'
                                         f'<div class="fonte-rodape"><a href="{url}">Fonte</a></div></section>',
                                         encoding='utf-8')
                    self.assertEqual(checar_fontes.conferir(self.html, modo, coleta, numeros_ficha=[])['status'],
                                     status)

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
