"""Contagem de coisas inteiras se escreve sem casa decimal: o verificador avisa "12,0 distribuidores"."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / 'scripts'))
from verificar_entrega import avisos_de_contagem, secoes


def deck(*telas):
    """Um deck mínimo: cada tela é (eyebrow, corpo em HTML)."""
    return '<html><body>' + ''.join(
        f'<section><div class="eyebrow">{eyebrow}</div>{corpo}</section>' for eyebrow, corpo in telas) + '</body></html>'


def avisos(corpo, eyebrow='03 · Canais'):
    return avisos_de_contagem(secoes(deck((eyebrow, corpo))))


class ContagemSemCasaDecimal(unittest.TestCase):
    def test_contagem_com_casa_decimal_avisa_com_a_tela_e_o_trecho(self):
        for trecho in ('12,0 distribuidores', '25,0 pedidos', '1.200,0 pedidos'):
            with self.subTest(trecho=trecho):
                achados = avisos(f'<p>A rede tem {trecho} por ano.</p>')
                self.assertEqual(len(achados), 1, achados)
                self.assertIn('03 · Canais', achados[0])
                self.assertIn(trecho, achados[0])

    def test_numero_sem_casa_decimal_nao_avisa(self):
        self.assertEqual(avisos('<p>A rede tem 12 distribuidores e 25 pedidos por ano.</p>'), [])

    def test_valor_em_reais_nao_avisa(self):
        for texto in ('R$ 9,0 milhões', 'R$ 9,0 distribuidores', 'R$9,0 pedidos', 'US$ 3,0 pedidos'):
            with self.subTest(texto=texto):
                self.assertEqual(avisos(f'<p>O ticket é {texto}.</p>'), [])

    def test_percentual_e_unidade_de_medida_ou_grandeza_nao_avisam(self):
        for texto in ('2,0%', '2,0 %', '1,0 mil', '9,0 milhão', '9,0 milhões', '4,0 bilhão', '4,0 bilhões',
                      '3,0 kg', '7,0 g', '8,0 t', '5,0 km', '9,0 m', '2,0 h', '6,0 s', '10,0 ms', '2,0 Mil'):
            with self.subTest(texto=texto):
                self.assertEqual(avisos(f'<p>O valor é de {texto} no período.</p>'), [])

    def test_decimal_de_verdade_e_numero_sem_palavra_nao_avisam(self):
        for texto in ('12,05 distribuidores', '12,5 distribuidores', 'A nota média é 7,0.', 'Total: 7,0'):
            with self.subTest(texto=texto):
                self.assertEqual(avisos(f'<p>{texto}</p>'), [])

    def test_numero_em_tag_de_destaque_seguido_de_palavra_avisa(self):
        achados = avisos('<p><b>12,0</b> distribuidores ativos</p>')
        self.assertEqual(len(achados), 1, achados)
        self.assertIn('12,0 distribuidores', achados[0])

    def test_celulas_vizinhas_da_tabela_nao_se_juntam(self):
        self.assertEqual(avisos('<table><tr><td>7,0</td><td>Distribuidores</td></tr></table>'), [])

    def test_aviso_vem_por_tela(self):
        achados = avisos_de_contagem(secoes(deck(
            ('01 · Rede', '<p>12,0 distribuidores</p>'),
            ('02 · Pedidos', '<p>25 pedidos</p>'),
            ('03 · Vendas', '<p>25,0 pedidos por ano e 3,0 contratos</p>'))))
        self.assertEqual(len(achados), 2, achados)
        self.assertIn('01 · Rede', achados[0])
        self.assertIn('03 · Vendas', achados[1])
        self.assertIn('25,0 pedidos', achados[1])
        self.assertIn('3,0 contratos', achados[1])

    def test_texto_fora_da_tela_visivel_nao_conta(self):
        html = ('<html><head><style>.x{width:12,0 px}</style></head><body><section><div class="eyebrow">Tela</div>'
                '<!-- 12,0 distribuidores --><script>var a = "12,0 distribuidores";</script></section></body></html>')
        self.assertEqual(avisos_de_contagem(secoes(html)), [])


class AvisoNoVerificador(unittest.TestCase):
    def test_verificador_avisa_e_nao_reprova_por_causa_da_contagem(self):
        with TemporaryDirectory() as area:
            pasta = Path(area)
            for imagem in (RAIZ / 'moldes').glob('*.png'):
                shutil.copy(imagem, pasta / imagem.name)
            textos = json.loads((RAIZ / 'moldes/semana-3.textos.json').read_text(encoding='utf-8'))
            textos['tela-14']['titulo'] = 'A rede tem 12,0 distribuidores e o plano começa pelo evento de orçamento'
            (pasta / 'textos.json').write_text(json.dumps(textos, ensure_ascii=False), encoding='utf-8')
            html = pasta / 'semana-3.html'
            r = subprocess.run([sys.executable, '-X', 'utf8', '-B', str(RAIZ / 'scripts/preencher_molde.py'),
                                str(RAIZ / 'moldes/semana-3.html'), str(pasta / 'textos.json'), str(html)],
                               capture_output=True, encoding='utf-8', timeout=60)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            r = subprocess.run([sys.executable, '-X', 'utf8', '-B', str(RAIZ / 'scripts/verificar_entrega.py'),
                                str(html), '--semana', '3', '--cliente', 'Cliente Exemplo'],
                               capture_output=True, encoding='utf-8', timeout=60)
            linhas = [l for l in r.stdout.splitlines() if 'casa decimal' in l]
            self.assertEqual(len(linhas), 1, r.stdout)
            self.assertTrue(linhas[0].lstrip().startswith('AVISO'), linhas[0])
            self.assertIn('12,0 distribuidores', linhas[0])
            self.assertIn('Próximos passos', linhas[0])
            self.assertFalse(any('casa decimal' in l for l in r.stdout.splitlines() if l.lstrip().startswith('ERRO')))


if __name__ == '__main__':
    unittest.main()
