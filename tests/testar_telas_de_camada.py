"""Contrato das telas de camada: pesquisa, geração, verificador e placar."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from docx import Document
from testar_distribuicao import RAIZ, carregar, ler_json, sintetizar

sys.path.insert(0, str(RAIZ / 'scripts'))
from conferir_pesquisa import conferir_conteudo, conferir_estrutura
from pesquisa_camadas import regua_deck
from verificar_entrega import conferir_sequencia, secoes


PASTA = RAIZ / 'skills/pesquisa-mercado/gerador'
GERADOR = carregar('gerador_telas_de_camada', PASTA / 'gerar_pesquisa.py')
MODELO = PASTA / 'modelo-pesquisa.json'
LUGARES = {
    'macro': ('01', 'A economia que mexe na venda'),
    'populacao': ('01', 'A praça'),
    'dinheiro': ('01', 'O mercado em dinheiro'),
    'referencias': ('01', 'O que está mudando'),
    'regulacao': ('01', 'A regra do setor'),
    'empresas': ('02', 'Onde estão os compradores'),
    'concorrentes': ('04', 'Substitutos'),
    'preco': ('04', 'Preços publicados'),
    'comprador': ('06', 'Como o comprador procura'),
}


class TelasDeCamada(unittest.TestCase):
    def setUp(self):
        area = TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.semana = Path(area.name)
        self.fonte = self.semana / '_fonte'
        self.fonte.mkdir()
        self.conteudo = sintetizar(ler_json(MODELO))
        self.conteudo['telas'] = [t for t in self.conteudo['telas'] if 'tela_de_camada' not in t]
        self.conteudo.update(cliente='Empresa Fictícia', slug='empresa-ficticia')
        for tela in self.conteudo['telas']:
            if tela['eyebrow'][:2].isdigit():
                tela.setdefault('amarra', {'pilar': 'Prioridade', 'dor': 'Foco', 'cliente_texto': 'Decisão'})
        elipses = next(b for t in self.conteudo['telas'] for b in t['blocos'] if b['t'] == 'elipses')
        elipses['camadas'][2][2] = 'Capacidade estimada em 12 meses'

    def inserir(self, camada, *, antes=False):
        secao, nome = LUGARES[camada]
        tela = {'eyebrow': f'{secao} · {nome}', 'tela_de_camada': camada,
                'h2': 'O recorte favorece a praça fictícia',
                'blocos': [{'t': 'lede', 'texto': 'O cadastro registra compradores na praça fictícia.'}],
                'e_dai': 'Priorize o primeiro teste nessa praça.',
                'fontes': [['Cadastro', 'Cadastro de teste', 'https://dados.example.org/a']]}
        telas = self.conteudo['telas']
        indice = next(i for i, t in enumerate(telas) if t.get('eyebrow', '').startswith(secao + ' · '))
        telas.insert(indice + (not antes), tela)
        return tela

    def aprovar_estrutura(self):
        self.assertEqual(conferir_estrutura(self.conteudo), [])
        GERADOR.validar_conteudo(self.conteudo)

    def reprovar(self, mensagem):
        erros = conferir_estrutura(self.conteudo)
        self.assertTrue(any(mensagem in erro for erro in erros), erros)
        with self.assertRaises(ValueError):
            GERADOR.validar_conteudo(self.conteudo)

    def verificar(self, html, *, codigo=0):
        deck = self.semana / 'pesquisa.html'
        deck.write_text(html, encoding='utf-8')
        (self.fonte / 'conteudo.json').write_text(json.dumps(self.conteudo), encoding='utf-8')
        (self.fonte / 'provas-cliente.md').write_text(
            '## Provas do cliente\n\n| ID | Fato | Origem | Decisiva | Destino |\n'
            '|---|---|---|---|---|\n\nSem provas: caso fictício\n', encoding='utf-8')
        r = subprocess.run([sys.executable, '-B', str(RAIZ / 'scripts/verificar_entrega.py'),
                            str(deck), '--semana', '2', '--cliente', 'Empresa Fictícia'],
                           capture_output=True, encoding='utf-8', timeout=25)
        self.assertEqual(r.returncode, codigo, r.stdout + r.stderr)
        return r.stdout

    def test_deck_sem_tela_de_camada_mantem_o_contrato(self):
        self.aprovar_estrutura()
        html = GERADOR.gerar_html(self.conteudo)
        self.assertNotIn('class="tela-camada"', html)
        self.assertEqual(conferir_sequencia(2, secoes(html))[0], [])
        self.verificar(html)

    def test_tela_valida_no_html_docx_verificador_e_regua(self):
        self.inserir('empresas')
        self.aprovar_estrutura()
        html = GERADOR.gerar_html(self.conteudo)
        self.assertIn('<section class="tela-camada" data-camada="empresas">', html)
        telas = secoes(html)
        tela = next(t for t in telas if 'data-camada="empresas"' in t)
        self.assertLess(tela.index('E daí?'), tela.index('fonte-rodape'))
        self.verificar(html)
        self.assertEqual(conferir_sequencia(2, telas)[0], [])
        self.assertTrue(any('repetem o número' in e for e in conferir_sequencia(3, telas)[0]))
        self.assertTrue(any('repetem o número' in e for e in
                            conferir_sequencia(2, secoes(html.replace('class="tela-camada"', 'class="outra"')))[0]))
        docx = self.semana / 'teste.docx'
        GERADOR.gerar_docx(self.conteudo, docx, GERADOR.CONSULTOR_NEUTRO)
        self.assertTrue(any('E daí?' in p.text for p in Document(docx).paragraphs))
        texto = self.semana / 'telas.md'
        texto.write_text('## Tela 1 · 02 · Onde estão os compradores\nCadastro de teste.\n', encoding='utf-8')
        regua = regua_deck(texto, self.conteudo, {})
        self.assertEqual(regua['telas_de_camada'], 1)
        self.assertEqual(regua['camadas_com_tela'], ['empresas'])

    def test_camadas_desconhecida_e_funcao_da_secao(self):
        tela = self.inserir('empresas')
        tela['tela_de_camada'] = 'outra'
        self.reprovar('camada desconhecida')
        tela['tela_de_camada'] = 'empresas'
        tela['eyebrow'] = '03 · Onde estão os compradores'
        self.reprovar('exige a seção 02')

    def test_tela_fora_da_secao(self):
        tela = self.inserir('empresas', antes=True)
        self.reprovar('depois da tela principal 02')
        self.conteudo['telas'].remove(tela)
        self.conteudo['telas'].append(tela)
        self.reprovar('depois da tela principal 02')

    def test_teto_por_secao_no_deck_e_por_camada(self):
        for camada in ('macro', 'populacao', 'dinheiro', 'empresas', 'concorrentes', 'preco', 'comprador'):
            self.inserir(camada)
        self.reprovar('até 2 telas de camada na seção 01')
        self.reprovar('até 6 telas de camada no deck')
        self.inserir('empresas')
        self.reprovar('uma tela por camada: empresas')

    def test_campos_obrigatorios_e_amarra(self):
        tela = self.inserir('empresas')
        original = deepcopy(tela)
        for campo, valor, mensagem in (
            ('h2', '', '.h2'), ('blocos', [], '.blocos'),
            ('e_dai', '', '.e_dai'), ('e_dai', 'Um. Dois. Três.', 'até 2 frases'),
            ('fontes', [['Cadastro', 'Cadastro interno', None]], 'fonte com URL'),
            ('amarra', {'pilar': 'Teste', 'dor': 'Teste', 'cliente_texto': 'Teste'}, 'não use amarra'),
            ('so_docx', True, 'visível no deck'),
        ):
            with self.subTest(campo=campo, valor=valor):
                tela.clear()
                tela.update(original, **{campo: valor})
                self.reprovar(mensagem)

    def test_placar_exige_dado_ou_estimativa_quando_existe(self):
        self.inserir('empresas')
        caminho = self.fonte / 'placar-pesquisa.json'
        for estado in ('lacuna com tentativa', 'dado', 'estimativa'):
            with self.subTest(estado=estado):
                caminho.write_text(json.dumps({'itens': {'empresas.onde_estao': {'estado': estado}}}), encoding='utf-8')
                erros, _ = conferir_conteudo(self.semana, self.conteudo)
                sem_dado = [e for e in erros if 'tela de camada sem dado: empresas' in e]
                self.assertEqual(bool(sem_dado), estado == 'lacuna com tentativa', erros)

    def test_modelo_tem_as_seis_telas_do_adendo(self):
        amostra = sintetizar(ler_json(MODELO))
        amostra.update(cliente='Empresa Fictícia', slug='empresa-ficticia')
        self.assertEqual([t['tela_de_camada'] for t in amostra['telas'] if 'tela_de_camada' in t],
                         ['populacao', 'dinheiro', 'empresas', 'concorrentes', 'preco', 'comprador'])
        GERADOR.validar_conteudo(amostra)


if __name__ == '__main__':
    unittest.main()
