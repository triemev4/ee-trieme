"""Nomes públicos dos decks e documentos das cinco semanas."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from testar_distribuicao import RAIZ, carregar, ler_json, sintetizar

SCRIPTS = RAIZ / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import checar_fontes
import conferir_pesquisa
import preparar_entrega

GATILHOS = carregar('gatilhos_nomes', RAIZ / 'hooks/ee_gatilhos.py')
NOMES = ('Kickoff', 'PesquisadeMercado', 'DiagnosticodeMarketing', 'DiagnosticoComercial', 'PED')
CLIENTE = 'Clínica São José & Núcleo 4'
PREFIXO_CLIENTE = 'V4TriemeeCo_ClinicaSaoJoseNucleo4_'


class NomesDeEntrega(unittest.TestCase):
    def setUp(self):
        area = TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.raiz = Path(area.name)
        self.cliente = self.raiz / 'Clientes' / CLIENTE
        self.cliente.mkdir(parents=True)
        self.ficha = self.cliente / 'Ficha fictícia.md'
        self.ficha.write_text('# Empresa fictícia\n', encoding='utf-8')

    def dados_de_modelo(self, modelo):
        dados = sintetizar(ler_json(modelo))
        if 'cliente' in dados:
            dados.update(cliente=CLIENTE, slug='nome-que-nao-vai-para-o-deck')
        return dados

    def json_de_modelo(self, modelo, destino):
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(json.dumps(self.dados_de_modelo(modelo), ensure_ascii=False), encoding='utf-8')
        return destino

    def test_regra_dos_cinco_nomes(self):
        from nome_entrega import nome_da_entrega
        for semana, rotulo in enumerate(NOMES, 1):
            for extensao in ('html', 'docx'):
                with self.subTest(semana=semana, extensao=extensao):
                    self.assertEqual(nome_da_entrega(CLIENTE, semana, extensao),
                                     f'{PREFIXO_CLIENTE}{rotulo}.{extensao}')

    def test_siglas_e_maiusculas_existentes_ficam_no_nome(self):
        from nome_entrega import nome_da_entrega, pesquisa_na_pasta
        for cliente, pesquisa, legado in (
            ('ACME Sul', 'ACMESul', 'AcmeSul'),
            ('varejo do norte', 'VarejoDoNorte', 'VarejoDoNorte'),
            ('eCom sul', 'eComSul', 'EcomSul'),
            ('Loja 24', 'Loja24', 'Loja24'),
        ):
            for semana, rotulo in enumerate(NOMES, 1):
                for extensao in ('html', 'docx'):
                    with self.subTest(cliente=cliente, semana=semana, extensao=extensao):
                        esperado = pesquisa if semana == 2 else legado
                        self.assertEqual(nome_da_entrega(cliente, semana, extensao),
                                         f'V4TriemeeCo_{esperado}_{rotulo}.{extensao}')
        anterior = self.cliente / 'V4TriemeeCo_AcmeSul_PesquisadeMercado.html'
        anterior.write_text('<p>Pesquisa já gravada</p>', encoding='utf-8')
        self.assertEqual(pesquisa_na_pasta(self.cliente), anterior)

    def test_geradores_sem_procedimento_intermediario(self):
        for semana, rel, modelo, script, extras in (
            (1, 'kick-off', 'modelo-conteudo.json', 'gerar_kickoff.py', ['--docx']),
            (2, 'pesquisa-mercado', 'modelo-pesquisa.json', 'gerar_pesquisa.py', []),
        ):
            with self.subTest(semana=semana):
                gerador = RAIZ / 'skills' / rel / 'gerador'
                pasta = self.cliente / f'{semana}. Semana Fictícia'
                entrada = self.json_de_modelo(gerador / modelo, pasta / '_fonte/conteudo.json')
                r = subprocess.run([sys.executable, '-B', str(gerador / script), str(entrada), str(pasta), *extras,
                                    '--consultor', 'Equipe Fictícia', '--cargo', 'Consultoria'],
                                   encoding='utf-8', capture_output=True, timeout=30)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                for e in ('html', 'docx'):
                    self.assertTrue((pasta / f'{PREFIXO_CLIENTE}{NOMES[semana - 1]}.{e}').is_file())

    def test_preparacao_nomeia_o_html_e_o_docx_a_partir_da_pasta(self):
        etapas = {k: {'status': 'aprovada', 'erros': [], 'avisos': []} for k in ('basica', 'visual')}
        fontes = {'status': 'aprovada', 'erros': [], 'avisos': []}
        for semana, rotulo in enumerate(NOMES[1:], 2):
            with self.subTest(semana=semana):
                pasta = self.cliente / f'{semana}. Semana Fictícia'
                if semana == 2:
                    modelo = RAIZ / 'skills/pesquisa-mercado/gerador/modelo-pesquisa.json'
                else:
                    modelo = RAIZ / f'moldes/semana-{semana}.textos.json'
                entrada = self.json_de_modelo(modelo, pasta / '_fonte/conteudo.json')
                imagem = RAIZ / f'moldes/semana-{semana}-print-teste.png'
                if imagem.is_file():
                    (entrada.parent / imagem.name).write_bytes(imagem.read_bytes())
                a = SimpleNamespace(saida=pasta, entrada=entrada, ficha=self.ficha, detalhe=None, coleta=None,
                                    foto=None, modo='final', semana=semana, cliente=CLIENTE,
                                    fontes='congeladas', consultor='Equipe Fictícia', cargo='Consultoria')
                with patch.object(preparar_entrega, 'rodar_verificador', return_value={'etapas': etapas}), \
                     patch.object(checar_fontes, 'conferir', return_value=fontes), redirect_stdout(StringIO()):
                    manifesto = preparar_entrega.preparar(a)
                self.assertEqual(manifesto['conclusao_tecnica'], 'aprovada', manifesto['erros'])
                for e in ('html', 'docx'):
                    self.assertTrue((pasta / f'{PREFIXO_CLIENTE}{rotulo}.{e}').is_file())
                self.assertEqual(Path(manifesto['entrega']).name, f'{PREFIXO_CLIENTE}{rotulo}.html')

    def test_conferencia_prefere_nome_padrao_e_aceita_entrega_antiga(self):
        pasta = self.cliente / '2. Pesquisa de Mercado'
        pasta.mkdir()
        legado = pasta / 'pesquisa-mercado-ficticio.html'
        novo = pasta / f'{PREFIXO_CLIENTE}PesquisadeMercado.html'
        detalhe = pasta / 'detalhe-ficticio.html'
        detalhe.write_text('<p>Detalhe interno</p>', encoding='utf-8')
        legado.write_text('<p>Origem legada</p>', encoding='utf-8')
        self.assertEqual(GATILHOS.e_entrega(self.raiz, legado), (self.cliente, 2))
        with patch.object(conferir_pesquisa, 'conferir', return_value=([], [])) as conferir, redirect_stdout(StringIO()):
            self.assertEqual(conferir_pesquisa.main([str(pasta)]), 0)
            self.assertIn('Origem legada', conferir.call_args.args[1])
            novo.write_text('<p>Origem atual</p>', encoding='utf-8')
            self.assertEqual(conferir_pesquisa.main([str(pasta)]), 0)
            self.assertIn('Origem atual', conferir.call_args.args[1])
        self.assertEqual(GATILHOS.e_entrega(self.raiz, novo), (self.cliente, 2))


if __name__ == '__main__':
    unittest.main()
