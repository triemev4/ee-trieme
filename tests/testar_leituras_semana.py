"""Leituras por lente das Semanas 3 e 4: configuração, script e contrato entre guias e agentes."""
from copy import deepcopy
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import unittest

RAIZ = Path(__file__).resolve().parents[1]
SCRIPT = RAIZ / 'scripts/leituras_semana.py'
CONFIGS = {3: RAIZ / 'skills/diagnostico-marketing/lentes.json',
           4: RAIZ / 'skills/diagnostico-comercial/lentes.json'}
METODOS = {3: RAIZ / 'skills/diagnostico-marketing/metodo-marketing.md',
           4: RAIZ / 'skills/diagnostico-comercial/metodo-comercial.md'}
sys.path.insert(0, str(RAIZ / 'scripts'))
import leituras_semana as ls


def config_bruta(numero):
    return json.loads(CONFIGS[numero].read_text(encoding='utf-8'))


class ConfiguracaoDasLentes(unittest.TestCase):
    def test_configuracoes_das_duas_semanas_sao_validas(self):
        for numero, padrao in ((3, r'^M[1-9]$'), (4, r'^C[1-9]$')):
            with self.subTest(semana=numero):
                config = ls.ler_config(numero)
                ls.validar_config(config, numero)
                self.assertEqual(config['semana'], numero)
                for pergunta in config['perguntas']:
                    self.assertRegex(pergunta['id'], padrao)

    def test_telas_das_perguntas_existem_no_molde(self):
        for numero in (3, 4):
            molde = json.loads((RAIZ / f'moldes/semana-{numero}.textos.json').read_text(encoding='utf-8'))
            for pergunta in config_bruta(numero)['perguntas']:
                for tela in pergunta['telas']:
                    with self.subTest(semana=numero, pergunta=pergunta['id'], tela=tela):
                        self.assertRegex(tela, r'^tela-\d\d$')
                        self.assertIn(tela, molde)

    def test_configuracao_invalida_e_recusada(self):
        def esquema(c):
            c['esquema_lentes'] = 2

        def id_repetido(c):
            c['lentes'][1]['id'] = c['lentes'][0]['id']

        def pergunta_inexistente(c):
            c['lentes'][0]['perguntas'].append('M9')

        def pergunta_sem_lente(c):
            c['perguntas'].append({'id': 'M9', 'pergunta': 'Pergunta solta?', 'telas': ['tela-03']})

        def secao_fora(c):
            c['secao_itens'] = 'Seção que não existe'

        def limite_zero(c):
            c['limite_palavras'] = 0

        for mudar in (esquema, id_repetido, pergunta_inexistente, pergunta_sem_lente, secao_fora, limite_zero):
            with self.subTest(caso=mudar.__name__):
                config = deepcopy(config_bruta(3))
                mudar(config)
                with self.assertRaisesRegex(ValueError, 'lentes.json inválido'):
                    ls.validar_config(config, 3)

    def test_as_duas_semanas_usam_os_mesmos_titulos(self):
        c3, c4 = config_bruta(3), config_bruta(4)
        self.assertEqual(c3['titulos'], c4['titulos'])
        self.assertEqual(c3['secao_itens'], c4['secao_itens'])

    def test_caminhos_do_plugin_nas_lentes_existem(self):
        for numero in (3, 4):
            config = config_bruta(numero)
            padroes = list(config['comuns'])
            for lente in config['lentes']:
                padroes += lente['exige'] + lente['insumos']
            for padrao in padroes:
                if padrao.startswith('{plugin}/'):
                    with self.subTest(semana=numero, padrao=padrao):
                        self.assertTrue((RAIZ / padrao[len('{plugin}/'):]).is_file())

    def test_metodos_existem_e_seus_links_resolvem(self):
        for numero, metodo in METODOS.items():
            with self.subTest(semana=numero):
                self.assertTrue(metodo.is_file())
                texto = metodo.read_text(encoding='utf-8')
                self.assertGreater(len(texto.splitlines()), 20)
                for alvo in re.findall(r'\]\(([^)]+)\)', texto):
                    if re.match(r'^[a-z]+://', alvo) or alvo.startswith('#'):
                        continue
                    self.assertTrue((metodo.parent / alvo.split('#')[0]).resolve().is_file(), alvo)


if __name__ == '__main__':
    unittest.main()
