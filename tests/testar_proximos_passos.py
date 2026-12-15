"""Última tela das Semanas 2 a 4: o selo "Comece aqui" na extração e a regra B8 do verificador."""
from pathlib import Path
import json
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from testar_distribuicao import RAIZ, carregar, ler_json, sintetizar

sys.path.insert(0, str(RAIZ / 'scripts'))
from extrair_telas import extrair, formatar
from verificar_entrega import conferir_ultima_tela, secoes, visivel

SELO = 'Comece aqui'
ACOES = ('Primeira ação de teste', 'Segunda ação de teste', 'Terceira ação de teste')
GERADOR_S2 = carregar('gerador_proximos_passos', RAIZ / 'skills/pesquisa-mercado/gerador/gerar_pesquisa.py')


def lista_de_acoes(marcas):
    return [{'acao': ACOES[i], 'dono': 'Cliente Exemplo (proposto)', 'prazo': 'Primeira semana',
             'comece_aqui': marca} for i, marca in enumerate(marcas)]


class ProximosPassos(unittest.TestCase):
    def setUp(self):
        area = TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.pasta = Path(area.name)
        for imagem in (RAIZ / 'moldes').glob('*.png'):
            shutil.copy(imagem, self.pasta / imagem.name)

    def deck_do_molde(self, semana, marcas):
        """HTML da semana 3 ou 4 pelo gerador do plugin, com as ações da última tela trocadas."""
        textos = ler_json(RAIZ / f'moldes/semana-{semana}.textos.json')
        textos['tela-14']['acoes'] = lista_de_acoes(marcas)
        entrada = self.pasta / f'textos-{semana}.json'
        entrada.write_text(json.dumps(textos, ensure_ascii=False), encoding='utf-8')
        saida = self.pasta / f'semana-{semana}-{"".join("1" if m else "0" for m in marcas)}.html'
        r = subprocess.run([sys.executable, '-X', 'utf8', '-B', str(RAIZ / 'scripts/preencher_molde.py'),
                            str(RAIZ / f'moldes/semana-{semana}.html'), str(entrada), str(saida)],
                           capture_output=True, encoding='utf-8', timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return saida.read_text(encoding='utf-8')

    def deck_da_semana_2(self, marcas):
        """HTML da Semana 2 pelo gerador da pesquisa, com as ações da tela Próximos passos trocadas."""
        conteudo = sintetizar(ler_json(RAIZ / 'skills/pesquisa-mercado/gerador/modelo-pesquisa.json'))
        conteudo.update(cliente='Cliente Exemplo', slug='cliente-exemplo')
        tela = next(t for t in conteudo['telas'] if t.get('eyebrow') == 'Próximos passos')
        bloco = next(b for b in tela['blocos'] if b['t'] == 'proximos_passos')
        bloco['acoes'] = lista_de_acoes(marcas)
        return GERADOR_S2.gerar_html(conteudo)

    def deck_da_semana_2_com_marcas(self, marcas):
        """O gerador da Semana 2 recusa prioridade errada. Para provar o verificador, gera o deck válido e
        reescreve, só na última tela, a classe de cada ação (.ac ou .ac prio) conforme as marcas."""
        html = self.deck_da_semana_2([True, False, False])
        corte = html.rindex('<section')
        ordem = iter(marcas)
        cauda = re.sub(r'<div class="ac(?: prio)?">', lambda _: '<div class="ac prio">' if next(ordem) else '<div class="ac">',
                       html[corte:])
        return html[:corte] + cauda

    def erros_b8(self, semana, html):
        erros, _ = conferir_ultima_tela(semana, secoes(html), visivel(html))
        return erros

    # ---- extração: o selo só aparece na ação prioritária ----

    def linhas_da_ultima_tela(self, html):
        telas = extrair(html)
        return telas[-1]['linhas']

    def conferir_extracao(self, semana):
        linhas = self.linhas_da_ultima_tela(self.deck_do_molde(semana, [True, False, False]))
        self.assertEqual(linhas.count(SELO), 1, linhas)
        for acao in ACOES:
            self.assertIn(acao, linhas)
        # o selo fica logo depois da primeira ação e antes da segunda
        pos = linhas.index(SELO)
        self.assertLess(linhas.index(ACOES[0]), pos)
        self.assertLess(pos, linhas.index(ACOES[1]))

    def test_extracao_da_semana_3_mostra_o_selo_so_na_prioritaria(self):
        self.conferir_extracao(3)

    def test_extracao_da_semana_4_mostra_o_selo_so_na_prioritaria(self):
        self.conferir_extracao(4)

    def test_extracao_sem_acao_prioritaria_nao_imprime_selo(self):
        for semana in (3, 4):
            with self.subTest(semana=semana):
                linhas = self.linhas_da_ultima_tela(self.deck_do_molde(semana, [False, False, False]))
                self.assertNotIn(SELO, linhas)
                for acao in ACOES:
                    self.assertIn(acao, linhas)

    def test_extracao_formatada_traz_o_selo_uma_vez(self):
        texto = formatar(extrair(self.deck_do_molde(3, [True, False, False])))
        self.assertEqual(texto.count(SELO), 1)

    # ---- B8 do verificador: uma prioridade só, na primeira posição ----

    def conferir_b8(self, gerar, semana):
        valido = self.erros_b8(semana, gerar([True, False, False]))
        self.assertEqual(valido, [])
        duas = self.erros_b8(semana, gerar([True, True, False]))
        self.assertTrue(any('exatamente um' in e and 'achados: 2' in e for e in duas), duas)
        tres = self.erros_b8(semana, gerar([True, True, True]))
        self.assertTrue(any('exatamente um' in e and 'achados: 3' in e for e in tres), tres)
        segunda = self.erros_b8(semana, gerar([False, True, False]))
        self.assertTrue(any('precisa ser a primeira ação' in e for e in segunda), segunda)
        nenhuma = self.erros_b8(semana, gerar([False, False, False]))
        self.assertTrue(any('exatamente um' in e and 'achados: 0' in e for e in nenhuma), nenhuma)

    def test_b8_na_semana_3(self):
        self.conferir_b8(lambda marcas: self.deck_do_molde(3, marcas), 3)

    def test_b8_na_semana_4(self):
        self.conferir_b8(lambda marcas: self.deck_do_molde(4, marcas), 4)

    def test_b8_na_semana_2(self):
        self.conferir_b8(self.deck_da_semana_2_com_marcas, 2)

    def test_gerador_da_semana_2_recusa_prioridade_errada(self):
        for marcas in ([True, True, False], [False, True, False], [False, False, False]):
            with self.subTest(marcas=marcas):
                with self.assertRaisesRegex(ValueError, 'exatamente uma prioridade'):
                    self.deck_da_semana_2(marcas)


if __name__ == '__main__':
    unittest.main()
