"""Plano, junção e profundidade pela CLI com dados fictícios."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest

RAIZ = Path(__file__).resolve().parents[1]
SCRIPT = RAIZ / 'scripts/pesquisa_camadas.py'
CAMADAS = RAIZ / 'skills/pesquisa-mercado/camadas.json'
sys.path.insert(0, str(RAIZ / 'scripts'))
from coletar_fontes import conferir_na_coleta
from verificar_entrega import CAMPO_PENDENTE


class PesquisaCamadas(unittest.TestCase):
    def test_guias_e_modelos_nao_prescrevem_campo_pendente_reprovado(self):
        ocorrencias = []
        for caminho in (RAIZ / 'skills').rglob('*'):
            if caminho.suffix in ('.md', '.json'):
                for numero, linha in enumerate(caminho.read_text(encoding='utf-8').splitlines(), 1):
                    if re.search(CAMPO_PENDENTE, linha, re.I):
                        ocorrencias.append(f'{caminho.relative_to(RAIZ)}:{numero}')
        self.assertFalse(ocorrencias, '\n'.join(ocorrencias))

    def setUp(self):
        area = TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.pasta = Path(area.name)
        self.semana = self.pasta / 'semana'
        self.fonte = self.semana / '_fonte'
        self.entrada = {'esquema_entrada': 1, 'tipo_comprador': 'B2B', 'produto': 'produtos de limpeza',
                        'locais': ['UF:PR'], 'local_de_comparacao': 'BR', 'consumo_final_importa': False,
                        'setor_regulado': False, 'cnaes_compradores': ['47.11-3'],
                        'cnaes_concorrentes': ['20.62-2'], 'concorrentes_citados': [], 'hipoteses': [],
                        'camadas_fora': []}

    def json(self, caminho, valor):
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_text(json.dumps(valor, ensure_ascii=False), encoding='utf-8')
        return caminho

    def cli(self, comando, *args, codigo=0):
        r = subprocess.run([sys.executable, '-B', str(SCRIPT), comando, *map(str, args)],
                           capture_output=True, encoding='utf-8', timeout=40)
        self.assertEqual(r.returncode, codigo, r.stdout + r.stderr)
        return r

    def planejar(self, camadas=CAMADAS, codigo=0):
        entrada = self.json(self.pasta / 'entrada.json', self.entrada)
        r = self.cli('planejar', entrada, '--camadas', camadas, '--semana', self.semana,
                     '--plugin', RAIZ, '--ficha', self.pasta / 'Ficha.md', codigo=codigo)
        if codigo:
            return r.stdout + r.stderr
        return json.loads((self.fonte / 'plano-pesquisa.json').read_text(encoding='utf-8'))

    def ler(self, nome):
        return json.loads((self.fonte / nome).read_text(encoding='utf-8'))

    def autor(self, camada, autor='agente', **campos):
        self.json(self.fonte / 'camadas' / f'{camada}.{autor}.json',
                  {'camada': camada, 'autor': autor, **campos})

    def dado(self, item, valor='140', unidade='R$', **campos):
        return {'item': item, 'dado': 'Medida de teste', 'valor': valor, 'unidade': unidade,
                'periodo': '2025', 'fonte': 'Entidade fictícia', 'tipo_fonte': 'setorial',
                'via': 'coletor', 'prova': 'normal', 'pendente': valor is None,
                'link': 'https://dados.example.org/medida', **campos}

    def fonte_coletada(self, camada, url, valor, nome='fonte.txt'):
        coleta = self.fonte / 'coleta' / camada
        self.json(coleta / 'indice.json', [{'url': url, 'status': 'ok', 'arquivo': nome,
                                           'procurar': [{'termo': valor, 'achou': True}]}])
        (coleta / nome).write_text(f'Valor auditado: {valor}.', encoding='utf-8')

    def juntar(self, codigo=0):
        r = self.cli('juntar', '--semana', self.semana, codigo=codigo)
        return r.stderr if codigo else self.ler('dados-pesquisa.json')

    def placar(self, *args):
        r = self.cli('placar', '--semana', self.semana, *args)
        self.assertLessEqual(len(r.stdout.splitlines()), 15)
        return self.ler('placar-pesquisa.json')

    def plano_curto(self, camadas, **minimos):
        self.json(self.fonte / 'plano-pesquisa.json', {
            'camadas': [{'id': camada, 'estado': 'prevista', 'nome': camada,
                         'itens': [{'id': item, 'tipo': tipo, 'obrigatorio': True} for item, tipo in itens]}
                        for camada, itens in camadas.items()],
            'minimos': {'cobertura_obrigatorios': 0.7, 'tentativas_para_lacuna': 3,
                        'uso_no_deck': 0.5, **minimos}})

    def test_plano_seleciona_perfil_e_fica_deterministico(self):
        plano = self.planejar()
        ids = {c['id'] for c in plano['camadas'] if c['estado'] == 'prevista'}
        self.assertIn('empresas', ids)
        self.assertNotIn('populacao', ids)
        self.assertNotIn('regulacao', ids)
        self.assertEqual(plano, self.planejar())
        self.entrada.update(tipo_comprador='B2C', setor_regulado=True)
        ids = {c['id'] for c in self.planejar()['camadas'] if c['estado'] == 'prevista'}
        self.assertIn('populacao', ids)
        self.assertIn('regulacao', ids)
        self.assertNotIn('empresas', ids)
        self.entrada.update(tipo_comprador='B2G', setor_regulado=False)
        ids = {c['id'] for c in self.planejar()['camadas'] if c['estado'] == 'prevista'}
        self.assertNotIn('empresas', ids)
        self.assertNotIn('populacao', ids)
        self.entrada.update(tipo_comprador='B2B', consumo_final_importa=True)
        self.assertIn('populacao', {c['id'] for c in self.planejar()['camadas']})

    def test_perguntas_de_decisao_sao_validadas_e_preservadas(self):
        pergunta = {'id': 'Q1', 'pergunta': 'O mercado comporta a meta?',
                    'origem': 'Ficha: meta', 'camadas': ['dinheiro', 'empresas']}
        self.entrada['perguntas_de_decisao'] = [pergunta]
        self.assertEqual(self.planejar()['perguntas_de_decisao'], [pergunta])
        for invalidas in ([], [pergunta] * 4, [{k: v for k, v in pergunta.items() if k != 'origem'}],
                          [{**pergunta, 'id': 'Q4'}], [{**pergunta, 'camadas': ['desconhecida']}],
                          [{**pergunta, 'camadas': []}]):
            self.entrada['perguntas_de_decisao'] = invalidas
            self.assertIn('pergunta', self.planejar(codigo=1).lower())
        del self.entrada['perguntas_de_decisao']
        self.assertTrue(any('pergunta' in aviso.lower() for aviso in self.planejar()['avisos']))

    def test_leituras_fatiam_sem_perder_dados_e_preservam_arquivos(self):
        self.entrada.update(locais_de_referencia=['UF:SC'], tipo_comprador='B2C',
                            perguntas_de_decisao=[{'id': 'Q1', 'pergunta': 'Cabe?', 'origem': 'Ficha',
                                                   'camadas': ['dinheiro']}])
        self.planejar()
        self.json(self.fonte / 'pesquisa-entrada.json', self.entrada)
        linhas = [
            {'id': 'D1', 'camada': 'dinheiro', 'item': 'por_regiao', 'valor': '100'},
            {'id': 'D2', 'camada': 'empresas', 'item': 'compradores_recorte', 'valor': 0},
            {'id': 'D3', 'camada': 'comprador', 'item': 'perfil', 'valor': None,
             'obs': 'Abertura parcial.', 'motivo': 'sem fonte'},
            {'id': 'D4', 'camada': 'populacao', 'item': 'idade', 'valor': '42'},
            {'id': 'D5', 'camada': 'preco', 'item': 'precos_publicados', 'valor': '10'},
            {'id': 'D6', 'camada': 'referencias', 'item': 'margem', 'valor': None},
            {'id': 'D7', 'camada': 'populacao', 'item': 'pib', 'valor': '500'},
            {'id': 'antigo', 'valor': 'legado'},
        ]
        self.json(self.fonte / 'dados-pesquisa.json', {'dados': linhas,
                  'hipoteses': [{'id': 'H1', 'camada': 'dinheiro', 'resultado': 'confirma', 'dados': ['D1'], 'leitura': 'Teste'}],
                  'contas_possiveis': [{'camada': 'dinheiro', 'item': 'por_regiao', 'dados': ['D1'], 'ideia': 'Somar'}]})
        pasta = self.fonte / 'leituras'
        pasta.mkdir()
        (pasta / 'leitura-tamanho.md').write_text('texto do agente', encoding='utf-8')
        self.cli('leituras', '--semana', self.semana)
        indice = json.loads((pasta / 'indice.json').read_text(encoding='utf-8'))
        self.assertEqual({e['id'] for e in indice['especialidades']}, {'tamanho', 'comprador', 'preco', 'praca', 'concorrencia'})
        self.assertIn('regras', indice['sem_dado'])
        def conteudo(ident):
            return (pasta / f'dados-{ident}.md').read_text(encoding='utf-8')
        self.assertIn('D1', conteudo('tamanho'))
        self.assertIn('D2', conteudo('tamanho'))
        self.assertIn('D3', conteudo('comprador'))
        self.assertIn('sem fonte', conteudo('comprador'))
        self.assertIn('D4', conteudo('comprador'))
        self.assertIn('D5', conteudo('concorrencia'))
        self.assertIn('D7', conteudo('preco'))
        self.assertIn('H1', conteudo('tamanho'))
        self.assertIn('Somar', conteudo('praca'))
        self.assertNotIn('antigo', conteudo('tamanho'))
        self.assertEqual(next(e for e in indice['especialidades'] if e['id'] == 'praca')['perguntas_de_decisao'], ['Q1'])
        antes = {p.name: p.read_bytes() for p in pasta.iterdir()}
        self.cli('leituras', '--semana', self.semana)
        self.assertEqual(antes, {p.name: p.read_bytes() for p in pasta.iterdir()})
        self.assertEqual((pasta / 'leitura-tamanho.md').read_text(encoding='utf-8'), 'texto do agente')
        self.entrada['locais_de_referencia'] = []
        self.json(self.fonte / 'pesquisa-entrada.json', self.entrada)
        self.cli('leituras', '--semana', self.semana)
        self.assertFalse((pasta / 'dados-praca.md').exists())

    def test_leituras_respeitam_o_perfil_de_uma_entrada_externa(self):
        self.entrada.update(tipo_comprador='B2C', locais_de_referencia=['UF:GO'])
        self.planejar()
        self.json(self.fonte / 'dados-pesquisa.json', {'dados': [
            {'id': 'D01', 'camada': 'populacao', 'item': 'idade', 'valor': '42'},
            {'id': 'D02', 'camada': 'populacao', 'item': 'praca_comparada', 'valor': '125'},
        ]})
        self.cli('leituras', '--semana', self.semana)
        indice = self.ler('leituras/indice.json')
        self.assertEqual({e['id'] for e in indice['especialidades']}, {'comprador', 'praca'})

    def test_fatia_de_praca_ve_o_recorte_e_toda_fatia_diz_os_locais(self):
        self.entrada.update(locais=['UF:PR', 'UF:SC'], locais_de_referencia=[])
        self.json(self.fonte / 'pesquisa-entrada.json', self.entrada)
        self.json(self.fonte / 'dados-pesquisa.json', {'dados': [
            {'id': 'D01', 'camada': 'empresas', 'item': 'compradores_recorte', 'valor': '80', 'unidade': 'empresas'},
            {'id': 'D02', 'camada': 'empresas', 'item': 'compradores_recorte', 'valor': '20', 'unidade': 'empresas'},
            {'id': 'D03', 'camada': 'empresas', 'item': 'compradores_comparacao', 'valor': '1000'},
            {'id': 'D04', 'camada': 'populacao', 'item': 'habitantes', 'valor': '5000'},
            {'id': 'D05', 'camada': 'preco', 'item': 'precos_publicados', 'valor': '10'},
        ]})
        self.cli('leituras', '--semana', self.semana)
        indice = self.ler('leituras/indice.json')
        praca = next(e for e in indice['especialidades'] if e['id'] == 'praca')
        self.assertEqual(praca['linhas'], 4)
        fatia = (self.fonte / 'leituras/dados-praca.md').read_text(encoding='utf-8')
        for ident in ('D01', 'D02', 'D03', 'D04'):
            self.assertIn(f'| {ident} |', fatia)
        cabecalho = 'Recorte do cliente: UF:PR, UF:SC · Local de comparação: BR · Locais de referência: nenhum'
        for especialidade in indice['especialidades']:
            with self.subTest(fatia=especialidade['id']):
                linhas = Path(especialidade['caminho']).read_text(encoding='utf-8').splitlines()
                self.assertEqual(linhas[2], cabecalho)
        self.assertEqual((indice['locais'], indice['local_de_comparacao'], indice['locais_de_referencia']),
                         (['UF:PR', 'UF:SC'], ['BR'], []))
        # Um local só e nenhum de referência: a praça não tem o que comparar.
        self.entrada.update(locais=['UF:PR'])
        self.json(self.fonte / 'pesquisa-entrada.json', self.entrada)
        self.cli('leituras', '--semana', self.semana)
        self.assertNotIn('praca', [e['id'] for e in self.ler('leituras/indice.json')['especialidades']])
        self.entrada.update(locais='UF:PR,UF:SC')
        self.json(self.fonte / 'pesquisa-entrada.json', self.entrada)
        self.cli('leituras', '--semana', self.semana)
        self.assertIn('praca', [e['id'] for e in self.ler('leituras/indice.json')['especialidades']])

    def test_leituras_reconhecem_valor_em_branco_e_preservam_o_recorte(self):
        nota = 'A tabela reúne ' + ', '.join(f'atividade {i}' for i in range(20)) + ' e atividades auxiliares.'
        self.json(self.fonte / 'dados-pesquisa.json', {'dados': [
            {'id': 'D01', 'camada': 'preco', 'item': 'precos_publicados', 'valor': '  ', 'motivo': 'indisponível'},
            {'id': 'D02', 'camada': 'dinheiro', 'item': 'mercado_recorte', 'valor': '10', 'obs': nota},
            {'id': 'D03', 'camada': 'dinheiro', 'item': 'mercado_comparacao', 'valor': '  ', 'motivo': 'sem abertura'},
        ]})
        self.cli('leituras', '--semana', self.semana)
        self.assertEqual([e['id'] for e in self.ler('leituras/indice.json')['especialidades']], ['tamanho'])
        fatia = (self.fonte / 'leituras/dados-tamanho.md').read_text(encoding='utf-8')
        self.assertIn('sem dado', fatia)
        self.assertIn(nota, fatia)

    def test_revisao_da_leitura_confere_titulos_e_limite_incluindo_ids(self):
        caminho = self.pasta / 'leitura-teste.md'
        titulos = ('Achados', 'Número principal', 'Confronto com o cliente', 'A conta que vale fazer',
                   'Dado que não pode ficar de fora', 'E daí', 'O que falta')
        # São 24 palavras nos títulos e 14 nas seções, incluindo os IDs.
        curto = '\n\n'.join(f'## {t}\nObservação (D01).' for t in titulos)

        def conferir(texto, codigo=0):
            caminho.write_text(texto, encoding='utf-8')
            return self.cli('leituras', '--semana', self.semana, '--conferir', caminho, codigo=codigo)

        for palavras in (500, 900):
            with self.subTest(palavras=palavras):
                resultado = conferir(curto + ' dado' * (palavras - 38))
                self.assertIn(f'{palavras} palavras', resultado.stdout)
        with self.subTest(palavras=901):
            rejeitada = conferir(curto + ' dado' * (901 - 38), codigo=1)
            self.assertIn('901 palavras incluindo títulos e IDs; limite de 900', rejeitada.stderr)
        self.assertIn('títulos', conferir(curto.replace('## E daí', '## Conclusão'), 1).stderr)

    def preparar_placar_leituras(self, *, indice=True, perguntas=()):
        self.plano_curto({'medida': [('preco', 'preco')]})
        plano = self.ler('plano-pesquisa.json')
        if perguntas:
            plano['perguntas_de_decisao'] = [{'id': ident, 'pergunta': 'Qual recorte?', 'origem': 'Ficha',
                                             'camadas': ['medida']} for ident in perguntas]
            self.json(self.fonte / 'plano-pesquisa.json', plano)
        self.autor('medida', dados=[self.dado('preco', 'R$ 72,54')])
        self.juntar()
        if indice:
            self.json(self.fonte / 'leituras/indice.json', {'especialidades': [{'id': 'preco'}], 'sem_dado': ['praca']})
        return self.telas('## Tela 1 · Preço de referência\nO preço é R$ 72,54.\n')

    def leitura_para_placar(self):
        titulos = ('Achados', 'Número principal', 'Confronto com o cliente', 'A conta que vale fazer',
                   'Dado que não pode ficar de fora', 'E daí', 'O que falta')
        leitura = self.fonte / 'leituras/leitura-preco.md'
        leitura.write_text('\n\n'.join(f'## {titulo}\nObservação (D01).' for titulo in titulos), encoding='utf-8')
        return leitura

    def test_placar_identifica_leitura_ausente_por_especialidade(self):
        self.preparar_placar_leituras()
        placar = self.placar()
        self.assertEqual(placar['veredito'], 'raso')
        self.assertEqual(placar['erros'], [])
        self.assertEqual(len(placar['motivos']), 1)
        self.assertIn('leitura ausente', placar['motivos'][0])
        self.assertIn('preco', placar['motivos'][0])

    def test_placar_usa_o_mesmo_conferidor_de_leituras_da_cli(self):
        telas = self.preparar_placar_leituras()
        leitura = self.leitura_para_placar()
        original = leitura.read_text(encoding='utf-8')
        for texto in (original + ' palavra' * 901, original.replace('## O que falta', '## Outra seção')):
            with self.subTest(texto=texto[-90:]):
                leitura.write_text(texto, encoding='utf-8')
                cli = self.cli('leituras', '--semana', self.semana, '--conferir', leitura, codigo=1)
                placar = self.placar('--telas', telas)
                self.assertEqual(placar['veredito'], 'raso')
                self.assertEqual(placar['erros'], [])
                self.assertEqual(len(placar['motivos']), 1)
                self.assertIn(cli.stderr.strip().removeprefix('Erro: '), placar['motivos'][0])
                self.assertIn('preco', placar['motivos'][0])

    def test_placar_identifica_decisao_ausente_por_pergunta(self):
        self.preparar_placar_leituras(perguntas=('Q1', 'Q2', 'Q3'))
        self.leitura_para_placar()
        placar = self.placar()
        self.assertEqual(placar['veredito'], 'raso')
        self.assertEqual(placar['erros'], [])
        self.assertEqual(len(placar['motivos']), 3)
        for ident, motivo in zip(('Q1', 'Q2', 'Q3'), placar['motivos']):
            self.assertIn('decisao.md ausente', motivo)
            self.assertIn(ident, motivo)

    def test_placar_identifica_bloco_de_decisao_ausente(self):
        self.preparar_placar_leituras(perguntas=('Q1', 'Q2', 'Q3'))
        self.leitura_para_placar()
        (self.fonte / 'leituras/decisao.md').write_text('## Q1 · Qual recorte?\n### Resposta\nDados insuficientes.\n'
                                                      '## Q20 · Outro dado\nTexto\n## Q3 · Falta resposta\n'
                                                      '### Resposta\n### A conta\n', encoding='utf-8')
        placar = self.placar()
        self.assertEqual(placar['veredito'], 'raso')
        self.assertEqual(placar['erros'], [])
        self.assertEqual(len(placar['motivos']), 2)
        for ident, motivo in zip(('Q2', 'Q3'), placar['motivos']):
            self.assertIn('sem bloco', motivo)
            self.assertIn(ident, motivo)

    def test_placar_preserva_medicao_quando_decisao_esta_ilegivel(self):
        self.preparar_placar_leituras(perguntas=('Q1', 'Q2'))
        self.leitura_para_placar()
        (self.fonte / 'leituras/decisao.md').write_bytes(b'\xff')
        placar = self.placar()
        self.assertEqual(placar['veredito'], 'raso')
        self.assertEqual(placar['erros'], [])
        self.assertEqual(placar['itens']['medida.preco']['estado'], 'dado')
        self.assertEqual(placar['motivos'], ['decisao.md ilegível para Q1', 'decisao.md ilegível para Q2'])

    def test_placar_preserva_medicao_quando_indice_esta_invalido(self):
        telas = self.preparar_placar_leituras()
        for texto in ('{', '{"especialidades": null}', '{"especialidades": [{}]}'):
            with self.subTest(texto=texto):
                (self.fonte / 'leituras/indice.json').write_text(texto, encoding='utf-8')
                placar = self.placar('--telas', telas)
                self.assertEqual(placar['veredito'], 'raso')
                self.assertEqual(placar['erros'], [])
                self.assertEqual(placar['deck']['itens_no_deck'], ['medida.preco'])
                self.assertEqual(len(placar['motivos']), 1)
                self.assertIn('indice.json', placar['motivos'][0])

    def test_placar_so_pede_uso_quando_recebe_telas_e_ha_leitura_valida(self):
        telas = self.preparar_placar_leituras()
        self.leitura_para_placar()
        self.assertEqual(self.placar()['motivos'], [])
        placar = self.placar('--telas', telas)
        self.assertEqual(placar['veredito'], 'raso')
        self.assertEqual(placar['erros'], [])
        self.assertEqual(len(placar['motivos']), 1)
        self.assertIn('uso.md ausente', placar['motivos'][0])

    def test_placar_sem_indice_preserva_a_medicao_da_pasta_antiga(self):
        telas = self.preparar_placar_leituras(indice=False)
        placar = self.placar('--telas', telas)
        self.assertEqual(placar['veredito'], 'apto')
        self.assertEqual(placar['motivos'], [])
        self.assertEqual(placar['deck']['itens_no_deck'], ['medida.preco'])
        (self.fonte / 'leituras').mkdir()
        self.leitura_para_placar()
        self.assertEqual(self.placar('--telas', telas), placar)

    def test_placar_de_leituras_completas_nao_acrescenta_motivos(self):
        telas = self.preparar_placar_leituras(perguntas=('Q1',))
        self.leitura_para_placar()
        (self.fonte / 'leituras/decisao.md').write_text('## Q1 · Qual recorte?\n### Resposta\nDados insuficientes.\n',
                                                      encoding='utf-8')
        (self.fonte / 'leituras/uso.md').write_text('| D01 | preco | Tela 1 | |\n', encoding='utf-8')
        placar = self.placar('--telas', telas)
        self.assertEqual(placar['veredito'], 'apto')
        self.assertEqual(placar['motivos'], [])

    def test_comparacao_requer_lista_e_expande_todas_as_receitas(self):
        def verificar(referencias):
            self.entrada.update(consumo_final_importa=True, locais_de_referencia=referencias)
            plano = self.planejar()
            return {c['id']: c for c in plano['camadas']}

        itens = {'populacao': 'praca_comparada', 'empresas': 'onde_estao', 'dinheiro': 'por_regiao'}
        for referencias in ([], ['UF:SC', 'UF:RS']):
            plano = verificar(referencias)
            for camada, ident in itens.items():
                self.assertEqual(ident in {i['id'] for i in plano[camada]['itens']}, bool(referencias))
        comandos = [c for c in plano['populacao']['comandos'] if '--item praca_comparada' in c]
        self.assertEqual(len(comandos), 3)
        self.assertTrue(all('--local UF:SC,UF:RS' in c for c in comandos))
        self.assertIn('locais_de_referencia', plano['dinheiro']['tarefa'])
        self.entrada['locais_de_referencia'] = ['UF:SC'] * 13
        self.assertIn('12 locais de referência', self.planejar(codigo=1))

    def test_dinheiro_planeja_as_parcelas_e_orienta_a_busca_de_produto(self):
        self.entrada.update(locais=['MUN:5208707'], locais_de_referencia=['UF:GO', 'UF:MG'],
                            cnaes_concorrentes=['31.01-2'], cnaes_compradores=['47.51-2'])
        dinheiro = next(c for c in self.planejar()['camadas'] if c['id'] == 'dinheiro')
        comandos = [shlex.split(comando) for comando in dinheiro['comandos']]
        dados = {(c[2], c[c.index('--item') + 1], c[c.index('--local') + 1], c[c.index('--cnae') + 1])
                 for c in comandos if '--cnae' in c}
        self.assertEqual(dados, {
            ('industria', 'mercado_comparacao', 'BR', '31.01-2'),
            ('industria', 'mercado_recorte', 'MUN:5208707', '31.01-2'),
            ('industria', 'por_regiao', 'UF:GO,UF:MG', '31.01-2'),
            ('comercio', 'gasto_medio', 'MUN:5208707,BR,UF:GO,UF:MG', '47.51-2'),
        })
        for comando in comandos:
            self.assertEqual(comando[-2:], ['--papel', 'parcela'])
        self.assertIn('produto --buscar', dinheiro['tarefa'])
        self.assertIn('produto --classe', dinheiro['tarefa'])
        self.entrada['locais_de_referencia'] = []
        dinheiro = next(c for c in self.planejar()['camadas'] if c['id'] == 'dinheiro')
        self.assertFalse(any('--item por_regiao' in c for c in dinheiro['comandos']))

    def test_exclusao_e_hipotese_validam_a_camada(self):
        self.entrada['camadas_fora'] = [{'id': 'preco', 'motivo': 'Referência fora do escopo'}]
        self.assertIn('fora: Referência fora do escopo', [c['estado'] for c in self.planejar()['camadas']])
        for camada in ('preco', 'inexistente', 'populacao'):
            self.entrada['hipoteses'] = [{'id': 'H01', 'camada': camada}]
            self.assertIn('camada inválida ou fora', self.planejar(codigo=1))
        self.entrada['hipoteses'] = []
        for camada, mensagem in [('preco', 'sem motivo'), ('inexistente', 'camada desconhecida')]:
            self.entrada['camadas_fora'] = [{'id': camada}]
            self.assertIn(mensagem, self.planejar(codigo=1))
        self.entrada['camadas_fora'] = [{'id': 'populacao'}]
        self.assertTrue(self.planejar()['avisos'])

    def test_orcamento_e_contexto_sao_por_camada(self):
        self.entrada['cliente'] = 'Nome reservado de teste'
        plano = self.planejar()
        somas = {'buscas': 0, 'aberturas': 0, 'coletas': 0}
        for camada in plano['camadas']:
            self.assertIn((self.pasta / 'Ficha.md').as_posix(), camada['tarefa'])
            self.assertIn('sem nome, número nem fala do cliente', camada['tarefa'])
            self.assertNotIn(self.entrada['cliente'], camada['tarefa'])
            if camada['id'] == 'concorrentes':
                self.assertEqual(camada['orcamento']['buscas_de_descoberta'], 6)
                valores = (24, 6, 24)
            else:
                valores = [camada['orcamento'][k] for k in somas]
            for k, n in zip(somas, valores):
                somas[k] += n
        self.assertEqual(plano['orcamento_total'], somas)

    def test_tarefa_do_comprador_traz_as_sugestoes_com_a_trava_e_sem_o_nome_do_cliente(self):
        nome = 'Padaria Aurora Fictícia'
        entrada = self.json(self.pasta / 'entrada.json', self.entrada)
        self.cli('planejar', entrada, '--camadas', CAMADAS, '--semana', self.semana, '--plugin', RAIZ,
                 '--ficha', self.pasta / f'{nome}.md')
        plano = self.ler('plano-pesquisa.json')
        camadas = {c['id']: c for c in plano['camadas'] if c['estado'] == 'prevista'}
        self.assertEqual([i['id'] for i in camadas['comprador']['itens'] if i['id'] == 'busca'], ['busca'])
        self.assertFalse(next(i for i in camadas['comprador']['itens'] if i['id'] == 'busca')['obrigatorio'])
        for ident, camada in camadas.items():
            if ident != 'comprador':
                self.assertNotIn('dados_publicos.py sugestoes', camada['tarefa'], ident)
        tarefa = camadas['comprador']['tarefa']
        comando = re.search(r'dados_publicos\.py\'? sugestoes (.*? --papel resposta)', tarefa)
        self.assertTrue(comando, tarefa)
        argumentos = shlex.split(comando[1])
        termos = [argumentos[i + 1] for i, a in enumerate(argumentos) if a == '--termo']
        self.assertEqual(termos, [f'<termo {n}>' for n in range(1, 7)])
        self.assertTrue(all(nome not in termo for termo in termos))
        self.assertEqual(argumentos[argumentos.index('--nao-enviar') + 1], nome)
        self.assertEqual(argumentos.count('--nao-enviar'), 1)
        self.assertEqual(argumentos[argumentos.index('--coleta') + 1], camadas['comprador']['coleta'])
        self.assertEqual(argumentos[argumentos.index('--saida') + 1], camadas['comprador']['saida_script'])
        self.assertEqual(argumentos[argumentos.index('--camada') + 1], 'comprador')
        self.assertEqual(argumentos[argumentos.index('--item') + 1], 'busca')
        for frase in ('item busca', 'de três a seis termos', 'sem o nome do cliente', 'Trends',
                      'Biblioteca de Anúncios', 'não gasta busca nem abertura', 'não mede volume'):
            self.assertIn(frase, tarefa)

    def test_juncao_referencia_tres_autores_sem_trocar_ids(self):
        self.plano_curto({'dinheiro': [('mercado', 'moeda')]})
        principal = self.dado('mercado', ref='local')
        self.autor('dinheiro', 'script', dados=[principal])
        self.autor('dinheiro', dados=[principal], hipoteses=[{'id': 'H01', 'dados': ['local']}],
                   contas_possiveis=[{'item': 'mercado', 'dados': ['local']}])
        primeira = self.juntar()
        self.assertEqual(len(primeira['dados']), 1)
        ident = primeira['dados'][0]['id']
        self.assertEqual(primeira['hipoteses'][0]['dados'], [ident])
        self.assertEqual(primeira['contas_possiveis'][0]['dados'], [ident])
        self.autor('dinheiro', 'agente-2', dados=[self.dado('mercado', '260', ref='local')])
        segunda = self.juntar()
        self.assertEqual([(d['id'], d['valor']) for d in segunda['dados']], [(ident, '140'), ('D02', '260')])
        self.assertEqual(segunda, self.juntar())

    def preparar_pesquisa_antiga(self):
        self.plano_curto({'preco': [('precos_publicados', 'preco')]})
        antigas = [
            {'id': 'D01', 'dado': 'Lojas no estado', 'valor': '473', 'unidade': 'lojas',
             'link': 'https://example.org/varejo', 'via': 'coletor'},
            {'id': 'D02', 'dado': 'Preço publicado', 'valor': 'R$ 10', 'unidade': 'R$',
             'link': 'https://example.org/catalogo', 'via': 'coletor'},
        ]
        self.json(self.fonte / 'dados-pesquisa.json', {
            'dados': antigas, 'gerado_em': '2025-11-30', 'setor': 'Varejo',
            'foco': {'local': 'UF:PR'}, 'anotacao': 'Registro anterior'})
        coleta = self.fonte / 'coleta'
        anterior = {'url': antigas[0]['link'], 'status': 'ok', 'arquivo': 'varejo.txt'}
        self.json(coleta / 'indice.json', [anterior])
        (coleta / 'varejo.txt').write_text('473 lojas no estado.', encoding='utf-8')
        nova = {**self.dado('precos_publicados', 'R$ 12'), 'dado': 'Preço atualizado'}
        self.autor('preco', dados=[nova])
        self.fonte_coletada('preco', nova['link'], 'R$ 12')
        return antigas, anterior, nova

    def test_juncao_acrescenta_camada_e_preserva_acervo_antigo(self):
        antigas, anterior, nova = self.preparar_pesquisa_antiga()
        registro_antigo = self.fonte / 'coleta/varejo.txt'
        bytes_antes = registro_antigo.read_bytes()
        modificado_antes = registro_antigo.stat().st_mtime_ns
        dados = self.juntar()['dados']
        self.assertEqual(dados[:2], antigas)
        self.assertEqual(dados[2], {**nova, 'id': 'D03', 'camada': 'preco', 'papel': 'resposta'})
        indice = self.ler('coleta/indice.json')
        self.assertEqual(indice[0], anterior)
        self.assertEqual(len(indice), 2)
        self.assertEqual(indice[1]['url'], nova['link'])
        self.assertTrue(conferir_na_coleta(nova['link'], 'R$ 12', '', self.fonte / 'coleta')[0])
        self.assertEqual(registro_antigo.read_bytes(), bytes_antes)
        self.assertEqual(registro_antigo.stat().st_mtime_ns, modificado_antes)

    def test_juncao_substitui_prova_quando_url_tambem_esta_na_camada(self):
        _, anterior, _ = self.preparar_pesquisa_antiga()
        self.fonte_coletada('preco', anterior['url'] + '#secao', '524')
        self.juntar()
        indice = self.ler('coleta/indice.json')
        self.assertEqual(len(indice), 1)
        self.assertEqual(indice[0]['url'], anterior['url'] + '#secao')
        self.assertTrue(conferir_na_coleta(indice[0]['url'], '524', '', self.fonte / 'coleta')[0])

    def test_coletor_e_dados_publicos_preservam_provas_no_mesmo_indice_da_camada(self):
        servidor_raiz = self.pasta / 'servidor'
        caminho = servidor_raiz / 'dados/serie/bcdata.sgs.1/dados/ultimos/1'
        self.json(caminho, [{'data': '10/12/2025', 'valor': '5.4321'}])
        atender = partial(SimpleHTTPRequestHandler, directory=servidor_raiz)
        with ThreadingHTTPServer(('127.0.0.1', 0), atender) as servidor:
            thread = Thread(target=servidor.serve_forever, daemon=True)
            thread.start()
            try:
                base = f'http://127.0.0.1:{servidor.server_port}'
                url_pagina = base + '/pagina.html'
                pagina = '<p>Valor conferido: 9.405.</p>' + (
                    '<p>O boletim fictício apresenta a contagem mensal de lojas por praça. '
                    'O setor reúne pontos de venda ativos ao final de cada mês.</p>' * 4)
                (servidor_raiz / 'pagina.html').write_text(pagina, encoding='utf-8')
                coleta = self.fonte / 'coleta/macro'
                coletor = [sys.executable, '-B', str(SCRIPT.with_name('coletar_fontes.py')),
                           url_pagina, '--saida', str(coleta)]
                r = subprocess.run(coletor, capture_output=True, encoding='utf-8', timeout=25)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                registro_pagina = self.ler('coleta/macro/indice.json')[0]
                self.assertEqual(registro_pagina['status'], 'ok', registro_pagina)

                args = [sys.executable, '-B', str(SCRIPT.with_name('dados_publicos.py')), 'sgs',
                        '--serie', '1', '--coleta', str(coleta),
                        '--saida', str(self.fonte / 'camadas/macro.script.json'), '--camada', 'macro']
                r = subprocess.run(args, env=dict(os.environ, EE_BCB_SGS_BASE=base),
                                   capture_output=True, encoding='utf-8', timeout=25)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                indice = self.ler('coleta/macro/indice.json')
                self.assertEqual(indice[0], registro_pagina)
                self.assertEqual(indice[1]['api']['tipo'], 'sgs')
                self.assertTrue(conferir_na_coleta(indice[1]['url'], '5,4321', '', coleta)[0])

                r = subprocess.run(coletor, capture_output=True, encoding='utf-8', timeout=25)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertEqual(self.ler('coleta/macro/indice.json'), indice)
            finally:
                servidor.shutdown()
                thread.join()

    def test_juncao_repetida_grava_os_mesmos_dados_e_indice(self):
        self.preparar_pesquisa_antiga()
        caminhos = [self.fonte / 'dados-pesquisa.json', self.fonte / 'coleta/indice.json']
        self.juntar()
        primeira = [c.read_bytes() for c in caminhos]
        self.juntar()
        self.assertEqual([c.read_bytes() for c in caminhos], primeira)
        self.assertEqual(len(self.ler('dados-pesquisa.json')['dados']), 3)
        self.assertEqual(len(self.ler('coleta/indice.json')), 2)

    def test_juncao_preserva_data_de_prova_combinada_ja_conferida(self):
        self.preparar_pesquisa_antiga()
        self.juntar()
        indice = self.ler('coleta/indice.json')
        indice[-1]['procurar'][0]['procurado_em'] = '2025-11-30 09:00'
        self.json(self.fonte / 'coleta/indice.json', indice)
        self.juntar()
        self.assertEqual(self.ler('coleta/indice.json'), indice)

    def test_juncao_preserva_as_chaves_legadas_do_topo(self):
        self.preparar_pesquisa_antiga()
        antes = self.ler('dados-pesquisa.json')
        depois = self.juntar()
        for chave in ('gerado_em', 'setor', 'foco', 'anotacao'):
            self.assertEqual(depois[chave], antes[chave])

    def test_planejar_na_pasta_antiga_preserva_pesquisa_e_indice(self):
        self.preparar_pesquisa_antiga()
        caminhos = [self.fonte / 'dados-pesquisa.json', self.fonte / 'coleta/indice.json']
        antes = [arquivo.read_bytes() for arquivo in caminhos]
        self.planejar()
        self.assertEqual([arquivo.read_bytes() for arquivo in caminhos], antes)

    def test_juncao_reaproveita_id_antigo_da_mesma_observacao(self):
        antigas, _, nova = self.preparar_pesquisa_antiga()
        repetida = {k: v for k, v in antigas[1].items() if k != 'id'}
        repetida.update(item='precos_publicados', prova='normal', pendente=False)
        self.autor('preco', dados=[repetida, nova])
        dados = self.juntar()['dados']
        self.assertEqual(len(dados), 3)
        self.assertEqual(dados[0], antigas[0])
        self.assertEqual(dados[1], {**repetida, 'id': 'D02', 'camada': 'preco', 'papel': 'resposta'})
        self.assertEqual(dados[2]['id'], 'D03')

    def test_juncao_separa_unidade_e_preco_conta_no_placar_e_no_deck(self):
        self.plano_curto({'preco': [('publicado', 'preco')]})
        telas = self.telas('## Tela 1 · Preço de referência\nA fonte informa R$ 47,25 por litro.\n')
        for valor, esperado in [('47,25', '47,25'), ('R$ 47,25', 'R$ 47,25'),
                                ('R$ 47,25 por litro', 'R$ 47,25')]:
            with self.subTest(valor=valor):
                self.autor('preco', dados=[self.dado('publicado', valor, 'R$ por litro')])
                dado, = self.juntar()['dados']
                self.assertEqual(dado['valor'], esperado)
                placar = self.placar('--telas', telas)
                self.assertEqual(placar['itens']['preco.publicado']['estado'], 'dado')
                self.assertEqual(placar['deck']['itens_no_deck'], ['preco.publicado'])

    def test_juncao_preserva_ids_de_valores_com_unidade_ja_gravados(self):
        self.plano_curto({'medida': [('contagem', 'contagem')]})
        cru = self.dado('contagem', '47,25 por mês', 'POR MES', ref='cru')
        limpo = self.dado('contagem', '47,25', 'POR MES', ref='limpo')
        antigo = {**cru, 'id': 'D11', 'camada': 'medida', 'conferido': 'Consultor'}
        del antigo['ref']
        self.json(self.fonte / 'dados-pesquisa.json', {'dados': [antigo]})
        self.autor('medida', dados=[cru, limpo])
        dados = self.juntar()['dados']
        self.assertEqual([d['id'] for d in dados], ['D11', 'D12'])
        self.assertEqual([d['valor'] for d in dados], ['47,25', '47,25'])
        self.assertEqual(dados[0]['conferido'], 'Consultor')
        self.assertEqual(self.juntar()['dados'], dados)
        self.json(self.fonte / 'dados-pesquisa.json', {'dados': [antigo]})
        self.autor('medida', dados=[limpo])
        self.assertEqual(self.juntar()['dados'][0]['id'], 'D11')
        antigo.pop('camada')
        self.json(self.fonte / 'dados-pesquisa.json', {'dados': [antigo]})
        dado, = self.juntar()['dados']
        self.assertEqual((dado['id'], dado['camada']), ('D11', 'medida'))

    def test_juncao_reserva_id_legado_para_correspondencia_literal_em_outra_camada(self):
        self.plano_curto({'primeira': [('x', 'contagem')], 'segunda': [('y', 'contagem')]})
        antiga = self.dado(None, '47,25 por mês', 'por mês', id='D11', conferido='Consultor')
        self.json(self.fonte / 'dados-pesquisa.json', {'dados': [antiga]})
        for camada, item, valor in [('primeira', 'x', '47,25'), ('segunda', 'y', '47,25 por mês')]:
            self.autor(camada, dados=[self.dado(item, valor, 'por mês', ref='observacao')],
                       contas_possiveis=[{'item': item, 'ideia': 'Usar a medida', 'dados': ['observacao']}])
        juncao = self.juntar()
        dados = {d['camada']: d for d in juncao['dados']}
        self.assertEqual(dados['segunda']['id'], 'D11')
        self.assertEqual(dados['segunda']['conferido'], 'Consultor')
        self.assertNotIn('conferido', dados['primeira'])
        self.assertEqual([c['dados'] for c in juncao['contas_possiveis']], [['D12'], ['D11']])

    def test_juncao_preserva_legado_quando_duas_camadas_podem_corresponder_ao_id(self):
        self.plano_curto({'primeira': [('x', 'contagem')], 'segunda': [('y', 'contagem')]})
        antiga = self.dado(None, '47,25 por mês', 'por mês', id='D11', conferido='Consultor')
        self.json(self.fonte / 'dados-pesquisa.json', {'dados': [antiga]})
        for camada, item in [('primeira', 'x'), ('segunda', 'y')]:
            self.autor(camada, dados=[self.dado(item, '47,25', 'por mês', ref='observacao')],
                       contas_possiveis=[{'item': item, 'ideia': 'Usar a medida', 'dados': ['observacao']}])
        juncao = self.juntar()
        antiga_depois, *novas = juncao['dados']
        self.assertEqual(antiga_depois, antiga)
        self.assertEqual([d['id'] for d in novas], ['D12', 'D13'])
        self.assertTrue(all('conferido' not in d for d in novas))
        self.assertEqual([c['dados'] for c in juncao['contas_possiveis']], [['D12'], ['D13']])
        self.assertEqual(self.juntar()['dados'], juncao['dados'])

    def test_juncao_distingue_equivalencias_ambiguas_na_mesma_camada_pelo_trecho(self):
        self.plano_curto({'medida': [('x', 'contagem')]})
        antiga = self.dado('x', '47,25 por mês', 'por mês', camada='medida', id='D11',
                           trecho='Recorte original', conferido='Consultor')
        for trecho, ids_esperados in [('Recorte distinto', ['D12', 'D13']), ('Recorte original', ['D12', 'D11'])]:
            with self.subTest(trecho=trecho):
                self.json(self.fonte / 'dados-pesquisa.json', {'dados': [antiga]})
                self.autor('medida', dados=[self.dado('x', '47,25 POR MÊS', 'por mês', ref='a', trecho='Outro recorte'),
                                           self.dado('x', '47,25 por mes', 'por mês', ref='b', trecho=trecho)],
                           contas_possiveis=[{'item': 'x', 'ideia': 'Comparar recortes', 'dados': ['a', 'b']}])
                juncao = self.juntar()
                self.assertEqual(juncao['contas_possiveis'][0]['dados'], ids_esperados)
                dados = {d['id']: d for d in juncao['dados']}
                self.assertEqual(dados['D11']['trecho'], 'Recorte original')
                self.assertEqual(dados['D11']['conferido'], 'Consultor')
                self.assertNotIn('conferido', dados['D12'])
                if trecho != 'Recorte original':
                    self.assertEqual(dados['D11'], antiga)
                self.assertEqual(self.juntar()['dados'], juncao['dados'])

    def test_juncao_avisa_por_linha_se_separou_ou_precisa_corrigir_valor(self):
        self.plano_curto({'medida': [('preco', 'preco'), ('perfil', 'texto')]})
        self.autor('medida', dados=[self.dado('preco', 'R$ 47,25 por litro', ''),
                                  self.dado('preco', 'R$ 52,70 por litro', 'R$ por unidade'),
                                  self.dado('preco', '40 a 52', ''),
                                  self.dado('perfil', '47 contratos por ano', 'texto')])
        r = self.cli('juntar', '--semana', self.semana)
        dados = self.ler('dados-pesquisa.json')['dados']
        self.assertEqual([(d['valor'], d['unidade']) for d in dados], [
            ('R$ 47,25', 'R$ por litro'), ('R$ 52,70 por litro', 'R$ por unidade'),
            ('40 a 52', ''), ('47 contratos por ano', 'texto')])
        for dado in dados[:3]:
            aviso = next(linha for linha in (r.stdout + r.stderr).splitlines() if dado['id'] in linha)
            self.assertIn('valor', aviso)
            self.assertIn('unidade', aviso)
        self.assertNotIn(dados[3]['id'], r.stdout + r.stderr)

    def test_placar_identifica_ate_cinco_valores_nao_numericos(self):
        self.plano_curto({'preco': [('publicado', 'preco')]})
        self.autor('preco', dados=[self.dado('publicado', f'A partir de R$ {n}', 'R$') for n in range(6)])
        dados = self.juntar()['dados']
        placar = self.placar()
        self.assertEqual(placar['camadas']['preco']['estado'], 'só lacuna')
        motivo = next(m for m in placar['motivos'] if m.startswith('camada preco'))
        self.assertIn('valor', motivo)
        for d in dados[:5]:
            self.assertIn(d['id'], motivo)
        self.assertNotIn(dados[5]['id'], motivo)

    def test_preco_separado_le_quantidade_na_unidade_e_preserva_unidade_informada(self):
        self.plano_curto({'preco': [('publicado', 'preco')]})
        self.autor('preco', dados=[self.dado('publicado', 'R$ 47,25 por 100 g', ''),
                                  self.dado('publicado', 'R$ 88,25 por litro', 'por litro'),
                                  self.dado('publicado', 'R$ 52,70 por litro', 'R$ por unidade'),
                                  self.dado('publicado', 'R$ 42,50', 'litros')])
        dados = self.juntar()['dados']
        self.assertEqual([(d['valor'], d['unidade']) for d in dados], [
            ('R$ 47,25', 'R$ por 100 g'), ('R$ 88,25', 'por litro'),
            ('R$ 52,70 por litro', 'R$ por unidade'), ('R$ 42,50', 'litros')])
        self.assertEqual(self.placar()['itens']['preco.publicado']['ids'], [d['id'] for d in dados[:2]])

    def test_detalhe_exibe_preco_normalizado_com_uma_unidade(self):
        self.plano_curto({'medida': [('preco', 'preco')]})
        self.autor('medida', dados=[self.dado('preco', 'R$ 47,25 por litro', 'R$ por litro')])
        self.juntar()
        conteudo = self.json(self.fonte / 'conteudo.json', {'telas': []})
        self.cli('detalhe', '--semana', self.semana, '--conteudo', conteudo)
        blocos = self.ler('conteudo.json')['telas'][0]['blocos']
        tabela = next(b for b in blocos if b.get('cab', [])[:2] == ['Dado', 'Valor'])
        self.assertEqual(tabela['linhas'][0][1], 'R$ 47,25 por litro')

    def test_calcular_reabre_a_prova_literal_do_preco_separado(self):
        self.plano_curto({'medida': [('preco', 'preco')]})
        cru = 'R$ 47,25 por litro'
        origem = self.dado('preco', cru, 'R$ por litro', ref='a')
        self.autor('medida', dados=[origem])
        self.fonte_coletada('medida', origem['link'], cru)
        indice = self.ler('coleta/medida/indice.json')
        indice[0]['procurar'].append({'termo': '47,25', 'achou': True})
        self.json(self.fonte / 'coleta/medida/indice.json', indice)
        linha, = self.juntar()['dados']
        contas = self.json(self.fonte / 'contas.json', {'contas': [{
            'dado': 'Preço conferido', 'formula': 'a', 'unidade': 'R$ por litro',
            'entradas': {'a': {'valor': '47,25', 'unidade': 'R$ por litro',
                               'origem': f"dados-pesquisa.json#{linha['id']}"}}}]})
        dados = self.fonte / 'dados-pesquisa.json'
        comando = [sys.executable, '-B', str(RAIZ / 'scripts/calcular.py'), str(contas), '--dados', str(dados)]
        r = subprocess.run(comando, capture_output=True, encoding='utf-8', timeout=40)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('conferido na coleta', str(self.ler('contas.resultado.json')))
        linha['valor'] = 'R$ 61,45'
        self.json(dados, {'dados': [linha]})
        calculo = self.ler('contas.json')
        calculo['contas'][0]['entradas']['a']['valor'] = '61,45'
        self.json(contas, calculo)
        r = subprocess.run(comando, capture_output=True, encoding='utf-8', timeout=40)
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('trecho não foi achado', r.stdout + r.stderr)
        linha['valor'] = 'R$ 47,25'
        self.json(dados, {'dados': [linha]})
        calculo['contas'][0]['entradas']['a']['valor'] = '47,25'
        self.json(contas, calculo)
        registro, = self.ler('coleta/indice.json')
        caminho = self.fonte / 'coleta' / registro['arquivo']
        caminho.write_text(caminho.read_text(encoding='utf-8').replace(cru, 'R$ 47,25 por caixa'), encoding='utf-8')
        r = subprocess.run(comando, capture_output=True, encoding='utf-8', timeout=40)
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('não tem mais o valor', r.stdout + r.stderr)

    def test_calcular_reabre_rotulo_da_unidade_ligado_ao_trecho_do_preco(self):
        self.plano_curto({'medida': [('preco', 'preco')]})
        termo = 'Preço do litro: R$ 47,25'
        outro = 'Tarifa do litro: R$ 47,25'
        trecho = f'Produto A. {termo}'
        origem = self.dado('preco', 'R$ 47,25 por litro', 'R$ por litro', trecho=trecho)
        self.autor('medida', dados=[origem])
        self.fonte_coletada('medida', origem['link'], termo)
        indice = self.ler('coleta/medida/indice.json')
        indice[0]['procurar'].append({'termo': outro, 'achou': True})
        self.json(self.fonte / 'coleta/medida/indice.json', indice)
        (self.fonte / 'coleta/medida/fonte.txt').write_text(f'{trecho}\n{outro}\n', encoding='utf-8')
        linha, = self.juntar()['dados']
        contas = self.json(self.fonte / 'contas.json', {'contas': [{
            'dado': 'Preço conferido', 'formula': 'a', 'unidade': 'R$ por litro',
            'entradas': {'a': {'valor': '47,25', 'unidade': 'R$ por litro',
                               'origem': f"dados-pesquisa.json#{linha['id']}"}}}]})
        comando = [sys.executable, '-B', str(RAIZ / 'scripts/calcular.py'), str(contas),
                   '--dados', str(self.fonte / 'dados-pesquisa.json')]
        r = subprocess.run(comando, capture_output=True, encoding='utf-8', timeout=40)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        registro, = self.ler('coleta/indice.json')
        caminho = self.fonte / 'coleta' / registro['arquivo']
        texto = caminho.read_text(encoding='utf-8').replace(trecho, 'Produto A. Preço do litro: R$ 53,25')
        texto += f'\nProduto B. {termo}\n'
        caminho.write_text(texto, encoding='utf-8')
        r = subprocess.run(comando, capture_output=True, encoding='utf-8', timeout=40)
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('não tem mais o valor', r.stdout + r.stderr)

    def test_placar_conta_linhas_antigas_sem_dar_cobertura(self):
        antigas, _, _ = self.preparar_pesquisa_antiga()
        antigas[1]['item'] = 'precos_publicados'
        self.json(self.fonte / 'dados-pesquisa.json', {'dados': antigas})
        self.juntar()
        placar = self.placar()
        self.assertEqual(placar['veredito'], 'apto')
        self.assertEqual(placar['linhas_com_valor'], 3)
        self.assertEqual(placar['obrigatorios_por_estado']['dado'], 1)
        self.assertEqual(placar['itens']['preco.precos_publicados']['ids'], ['D03'])

    def test_placar_avisa_consultas_acima_do_teto_sem_bloquear(self):
        self.plano_curto({'concorrentes': [('x', 'moeda')]})
        plano = self.ler('plano-pesquisa.json')
        plano['camadas'][0]['orcamento'] = {
            'buscas_de_descoberta': 6, 'buscas_por_candidato': 3, 'candidatos': 6,
            'aberturas_por_candidato': 1, 'coletas_por_candidato': 4,
        }
        self.json(self.fonte / 'plano-pesquisa.json', plano)
        for buscas in (24, 25):
            with self.subTest(buscas=buscas):
                self.autor('concorrentes', dados=[self.dado('x')],
                           consultas={'buscas': buscas, 'aberturas': 6, 'coletas': 24, 'api': 3})
                self.juntar()
                placar = self.placar()
                self.assertEqual(placar['veredito'], 'apto')
                self.assertEqual(placar['erros'], [])
                self.assertEqual(placar['avisos'],
                                 ['camada concorrentes: 25 buscas declaradas, orçamento de 24'] if buscas == 25 else [])

    def test_placar_considera_reserva_da_camada_de_script_na_segunda_passada(self):
        self.plano_curto({'publica': [('x', 'moeda')]})
        plano = self.ler('plano-pesquisa.json')
        plano['camadas'][0].update(executor='script', orcamento_reserva={'buscas': 2})
        self.json(self.fonte / 'plano-pesquisa.json', plano)
        self.autor('publica', 'script', consultas={'api': 1})
        for buscas in (2, 3):
            with self.subTest(buscas=buscas):
                self.autor('publica', 'agente-2', dados=[self.dado('x')], consultas={'buscas': buscas})
                self.juntar()
                r = self.placar()
                self.assertEqual(r['veredito'], 'apto')
                self.assertEqual(r['avisos'],
                                 ['camada publica: 3 buscas declaradas, orçamento de 2'] if buscas == 3 else [])

    def test_dado_gravado_antes_do_limite_sobrevive_a_segunda_passada(self):
        self.plano_curto({'preco': [('primeiro', 'preco'), ('segundo', 'preco')]})
        self.autor('preco', dados=[self.dado('primeiro', 'R$ 50')])
        primeira, = self.juntar()['dados']
        antes = self.placar()
        self.assertEqual(antes['itens']['preco.primeiro']['estado'], 'dado')
        self.assertEqual(antes['itens']['preco.segundo']['estado'], 'lacuna sem tentativa')
        self.autor('preco', 'agente-2', dados=[self.dado('segundo', 'R$ 65')])
        self.assertEqual(self.juntar()['dados'][0], primeira)
        self.assertEqual(self.placar()['veredito'], 'apto')

    def test_detalhe_le_arquivo_misto_e_preserva_telas_existentes(self):
        self.preparar_pesquisa_antiga()
        telas = [{'eyebrow': '01 · Análise', 'h2': 'Mercado de teste'}]
        caminho = self.json(self.fonte / 'conteudo.json', {'telas': telas})
        self.juntar()
        self.cli('detalhe', '--semana', self.semana, '--conteudo', caminho)
        resultado = self.ler('conteudo.json')['telas']
        self.assertEqual(resultado[:1], telas)
        self.assertIn('D03 · Preço atualizado', str(resultado[1]['blocos']))
        self.assertEqual(len(self.ler('dados-pesquisa.json')['dados']), 3)

    def test_juncao_valida_linhas_antes_de_escrever(self):
        self.plano_curto({'dinheiro': [('mercado', 'moeda')]})
        for campos, trecho in [({'pendente': True}, 'pendente'), ({'valor': None}, 'pendente'),
                               ({'via': 'manual'}, 'via'), ({'via': 'webfetch'}, 'prova fraca'),
                               ({'item': None}, 'item'), ({'item': 'outro'}, 'item'),
                               ({'papel': 'outro'}, 'papel')]:
            with self.subTest(campos=campos):
                self.autor('dinheiro', dados=[{**self.dado('mercado'), **campos}])
                self.assertIn(trecho, self.juntar(codigo=1))
                self.assertFalse((self.fonte / 'dados-pesquisa.json').exists())

    def test_juncao_preserva_prova_de_urls_distintas_e_url_repetida(self):
        urls = ['https://dados.example.org/medida', 'https://outro.example.org/medida']
        self.plano_curto({k: [('item', 'contagem')] for k in ['a', 'b', 'c']})
        for camada, url, valor in zip('abc', [*urls, urls[0]], ['140', '280', '360']):
            self.fonte_coletada(camada, url, valor)
        self.juntar()
        indice = self.ler('coleta/indice.json')
        self.assertEqual(len(indice), 2)
        for url, valor in zip([*urls, urls[0]], ['140', '280', '360']):
            self.assertTrue(conferir_na_coleta(url, valor, '', self.fonte / 'coleta')[0])

    def test_placar_classifica_quatro_estados_e_exige_tentativa_real(self):
        self.plano_curto({'mercado': [('observado', 'moeda'), ('estimado', 'moeda'),
                                      ('com', 'moeda'), ('sem', 'moeda')]})
        self.fonte_coletada('mercado', 'https://example.org/checado', '140')
        tentativas = [{'tipo': 'busca', 'o_que': t, 'resultado': 'sem dado'} for t in ['termo a', 'termo b']]
        for item, url in [('com', 'https://example.org/checado'), ('sem', 'https://example.org/faltando')]:
            self.autor('mercado', 'script' if item == 'com' else 'agente',
                       tentativas=[dict(t, item=item) for t in tentativas] +
                       [{'item': item, 'tipo': 'pagina', 'o_que': url, 'resultado': 'sem dado'},
                        {'item': item, 'tipo': 'api', 'o_que': 'consulta do agente', 'resultado': 'sem dado'}]
                       if item == 'sem' else [dict(t, item=item) for t in tentativas] +
                       [{'item': item, 'tipo': 'pagina', 'o_que': url, 'resultado': 'sem dado'}],
                       dados=[self.dado('observado'), self.dado('estimado', papel='parcela'),
                              self.dado('sem', unidade='empresas')])
        self.juntar()
        contas = self.json(self.fonte / 'contas.resultado.json', {'resultados': [
            {'id': 'N03', 'valor': 'R$ 210', 'unidade': 'R$',
             'estimativa': {'degrau': 2, 'cobre': ['mercado.estimado', 'mercado.invalido']}}]})
        r = self.placar('--contas', contas)
        self.assertEqual({k: v['estado'] for k, v in r['itens'].items()},
                         {'mercado.observado': 'dado', 'mercado.estimado': 'estimativa',
                          'mercado.com': 'lacuna com tentativa', 'mercado.sem': 'lacuna sem tentativa'})
        self.assertEqual(r['veredito'], 'erro')
        self.assertTrue(any('mercado.invalido' in e for e in r['erros']))
        self.assertTrue(any('lacuna sem tentativa em mercado.sem' in e for e in r['erros']))

    def test_placar_explica_parcelas_sem_conta_que_cubra_a_camada(self):
        self.plano_curto({'dinheiro': [('recorte', 'moeda'), ('comparacao', 'moeda')]})
        self.autor('dinheiro', dados=[self.dado('recorte', str(n), papel='parcela') for n in range(6)])
        dados = self.juntar()['dados']
        placar = self.placar()
        self.assertEqual(placar['camadas']['dinheiro']['estado'], 'só lacuna')
        motivo = next(m for m in placar['motivos'] if m.startswith('camada dinheiro'))
        for parte in ('6 parcelas com valor', 'dinheiro.recorte', 'dinheiro.comparacao', 'Nenhuma conta'):
            self.assertIn(parte, motivo)
        for dado in dados[:5]:
            self.assertIn(dado['id'], motivo)
        self.assertNotIn(dados[5]['id'], motivo)
        for cobertura, estado in [({'estimativa': {'degrau': 2, 'cobre': ['dinheiro.recorte']}}, 'estimativa'),
                                   ({'cobre': ['dinheiro.recorte']}, 'dado')]:
            with self.subTest(estado=estado):
                contas = self.json(self.fonte / 'contas.resultado.json', {'resultados': [
                    {'id': 'N04', 'valor': 'R$ 390', 'unidade': 'R$', **cobertura}]})
                placar = self.placar('--contas', contas)
                self.assertEqual(placar['itens']['dinheiro.recorte']['estado'], estado)
                self.assertEqual(placar['itens']['dinheiro.recorte']['ids'], ['N04'])
                self.assertEqual(placar['camadas']['dinheiro']['estado'], 'com dado ou estimativa')
                self.assertFalse(any(m.startswith('camada dinheiro') for m in placar['motivos']))

    def test_placar_diz_se_ha_parcelas_e_respostas_com_valor_ilegivel(self):
        self.plano_curto({'medida': [('total', 'moeda')]})
        linhas = [self.dado('total', f'a partir de {n}') for n in range(6)]
        linhas += [self.dado('total', str(n), papel='parcela') for n in range(6)]
        self.autor('medida', dados=linhas)
        dados = self.juntar()['dados']
        motivo = next(m for m in self.placar()['motivos'] if m.startswith('camada medida'))
        ids = re.findall(r'\bD\d+\b', motivo)
        self.assertIn('não leu o valor', motivo)
        self.assertIn('6 parcelas com valor', motivo)
        self.assertIn(dados[0]['id'], ids)
        self.assertIn(dados[6]['id'], ids)
        self.assertLessEqual(len(ids), 5)

    def test_detalhe_exibe_conta_direta_com_a_fonte(self):
        self.plano_curto({'medida': [('total', 'moeda')]})
        self.juntar()
        self.json(self.fonte / 'contas.resultado.json', {'resultados': [
            {'id': 'N04', 'dado': 'Total observado', 'valor': 'R$ 390', 'unidade': 'R$', 'formula': 'a',
             'cobre': ['medida.total'], 'fonte': 'Cálculo · cadastro público',
             'entradas': {'a': {'valor': '390', 'unidade': 'R$', 'origem': 'arquivo.txt · página 1'}}}]})
        conteudo = self.json(self.fonte / 'conteudo.json', {'telas': []})
        self.cli('detalhe', '--semana', self.semana, '--conteudo', conteudo)
        blocos = self.ler('conteudo.json')['telas'][0]['blocos']
        tabela, = [b for b in blocos if 'Conta direta' in b.get('cab', [])]
        linha = ' '.join(tabela['linhas'][0])
        for esperado in ('N04', 'Total observado', 'R$ 390', 'cadastro público', 'arquivo.txt'):
            self.assertIn(esperado, linha)

    def test_placar_raso_por_cobertura_camada_ou_deck(self):
        self.plano_curto({'a': [('x', 'moeda')], 'b': [('x', 'moeda')]}, cobertura_obrigatorios=0.5)
        tentativas = [{'tipo': tipo, 'o_que': o_que, 'resultado': 'sem dado', 'item': 'x'}
                      for tipo, o_que in [('busca', 'a'), ('busca', 'b'), ('fonte', 'relatório')]]
        self.autor('a', dados=[self.dado('x')])
        self.autor('b', tentativas=tentativas)
        self.juntar()
        r = self.placar()
        self.assertEqual(r['veredito'], 'raso')
        self.assertTrue(any('camada' in m for m in r['motivos']))
        self.plano_curto({'a': [('x', 'moeda'), ('y', 'moeda')]})
        self.autor('a', dados=[self.dado('x')], tentativas=[dict(t, item='y') for t in tentativas])
        (self.fonte / 'camadas/b.agente.json').unlink()
        self.juntar()
        self.assertTrue(any('cobertura' in m for m in self.placar()['motivos']))
        self.autor('a', dados=[self.dado('x'), self.dado('y', '280')])
        self.juntar()
        self.assertEqual(self.placar()['veredito'], 'apto')
        self.assertEqual(self.placar('--telas', self.telas('## Tela 1 · 01 · Análise\nNenhum dado externo.'))['veredito'], 'raso')

    def telas(self, texto):
        self.fonte.mkdir(parents=True, exist_ok=True)
        caminho = self.fonte / 'telas.md'
        caminho.write_text(texto, encoding='utf-8')
        return caminho

    def test_regua_legada_e_detalhe_excluido_da_cobertura(self):
        self.json(self.fonte / 'dados-pesquisa.json', {'dados': [self.dado('x'), self.dado('y', None)]})
        telas = self.telas('## Tela 1 · 01 · Análise\nR$ 140 a verificar\nRODAPÉ: [Fonte](https://dados.example.org/x)\n'
                           '## Tela 2 · 02 · Comparação\nR$ 500, sem dado\n'
                           '## Tela 3 · Detalhe · Dados de mercado por camada\nR$ 280')
        r = self.placar('--telas', telas)
        self.assertEqual(r['veredito'], 'sem plano')
        self.assertEqual((r['linhas_com_valor'], r['linhas_em_branco']), (1, 1))
        self.assertEqual(r['deck']['sites_diferentes'], 1)
        self.assertEqual(r['deck']['telas_sem_fonte'], ['02 · Comparação'])
        self.assertEqual(r['deck']['avisos_falta_dado'], 2)
        self.plano_curto({'a': [('x', 'moeda'), ('y', 'moeda')]})
        self.autor('a', dados=[self.dado('x'), self.dado('y', '280')])
        self.juntar()
        conteudo = self.json(self.fonte / 'conteudo.json', {'telas': [
            {'eyebrow': '01 · Análise'}, {'eyebrow': '02 · Comparação'},
            {'eyebrow': 'Detalhe · Dados de mercado por camada', 'so_docx': True}]})
        r = self.placar('--telas', telas, '--conteudo', conteudo)
        self.assertEqual(r['deck']['itens_no_deck'], ['a.x'])
        self.assertEqual(r['deck']['uso_no_deck'], 0.5)

    def preparar_tres_itens(self):
        self.plano_curto({'a': [('x', 'moeda'), ('y', 'moeda'), ('z', 'moeda')]})
        self.autor('a', dados=[self.dado('x', '140'), self.dado('y', '280'), self.dado('z', '420')])
        self.juntar()
        return self.json(self.fonte / 'conteudo.json', {'telas': [
            {'eyebrow': '01 · Análise', 'h2': 'O preço de referência', 'blocos': [
                {'t': 'cell', 'texto': 'Preço de R$ 140 no varejo.'},
                {'t': 'cell', 'texto': 'Fonte: cadastro', '_nota': 'R$ 280 em nota de quem escreve'}]},
            {'eyebrow': '02 · Comparação', '_dados_da_pesquisa': 'R$ 420', 'h2': 'Sem número'},
            {'eyebrow': 'Detalhe · Setor', 'so_docx': True, 'h2': 'R$ 280 e R$ 420 no detalhe'}]})

    def test_previa_lista_o_que_ficou_fora_sem_mudar_o_veredito(self):
        conteudo = self.preparar_tres_itens()
        oficial = self.placar()
        self.assertEqual(oficial['veredito'], 'apto')
        guardado = (self.fonte / 'placar-pesquisa.json').read_bytes()
        r = self.cli('placar', '--semana', self.semana, '--previa', '--conteudo', conteudo)
        self.assertLessEqual(len(r.stdout.splitlines()), 15)
        self.assertIn('a.y', r.stdout)
        self.assertEqual((self.fonte / 'placar-pesquisa.json').read_bytes(), guardado)
        previa = self.ler('placar-previa.json')
        self.assertTrue(previa['deck']['previa'])
        self.assertEqual(previa['deck']['itens_no_deck'], ['a.x'])
        self.assertEqual([i['item'] for i in previa['deck']['itens_fora_do_deck']], ['a.y', 'a.z'])
        self.assertEqual(previa['deck']['itens_fora_do_deck'][0]['ids'], ['D02'])
        # Uso de 1 em 3 fica abaixo do mínimo, mas a prévia não muda o veredito.
        self.assertEqual(previa['veredito'], oficial['veredito'])
        self.assertNotIn('uso no deck abaixo do mínimo', previa['motivos'])
        self.cli('placar', '--semana', self.semana, '--previa', codigo=2)
        self.cli('placar', '--semana', self.semana, '--previa', '--conteudo', conteudo,
                 '--telas', self.telas('## Tela 1 · 01 · Análise\nR$ 140\n'), codigo=2)

    def test_placar_com_telas_tambem_lista_o_que_ficou_fora(self):
        conteudo = self.preparar_tres_itens()
        telas = self.telas('## Tela 1 · 01 · Análise\nR$ 140 e R$ 420.\n## Tela 2 · Detalhe · Setor\nR$ 280\n')
        r = self.placar('--telas', telas, '--conteudo', conteudo)
        self.assertEqual(r['deck']['itens_no_deck'], ['a.x', 'a.z'])
        self.assertEqual(r['deck']['itens_fora_do_deck'], [{'item': 'a.y', 'ids': ['D02']}])
        self.assertNotIn('previa', r['deck'])
        self.assertEqual(r['veredito'], 'apto')

    def test_textos_da_parte_a_mantem_o_contrato(self):
        pasta = RAIZ / 'skills/pesquisa-mercado'
        escrita = (pasta / 'escrita-do-deck.md').read_text(encoding='utf-8')
        self.assertIn('pesquisa_camadas.py" placar --semana "<semana>" --previa --conteudo', escrita)
        self.assertIn('A conta que vale fazer', escrita)
        self.assertIn('1 em cada', escrita)
        self.assertIn('itens_fora_do_deck', escrita)
        esqueleto = (RAIZ / 'skills/estruturacao-estrategica/esqueleto/semana-2-pesquisa-mercado.md').read_text(
            encoding='utf-8')
        for frase in (
                '`macro` · A economia que mexe na venda: cada indicador com o valor de hoje, para onde vai '
                '(a expectativa, quando coletada) e o que muda para o cliente.',
                '`dinheiro` · O mercado em dinheiro: a curva de vários anos, pelas regras de "Como aparece no deck" '
                'de `recorte-do-mercado.md`.',
                '`referencias` · O que está mudando: a mudança que mexe na venda ganha a tela; não fica só como '
                'linha do SWOT.',
                '`empresas` · Onde estão os compradores: os compradores e o recorte por parte, com número em cada linha.'):
            with self.subTest(frase=frase[:20]):
                self.assertIn(frase, esqueleto)
        guia = (pasta / 'SKILL.md').read_text(encoding='utf-8')
        self.assertEqual(re.findall(r'^## (\d+b?)\. ', guia, flags=re.M),
                         ['1', '2', '3', '4', '4b', '5', '6', '7', '8', '9', '10', '11'])
        self.assertIn('limite de 900 palavras', guia)
        self.assertNotIn('600 palavras', guia)
        analista = (RAIZ / 'agents/analista-mercado.md').read_text(encoding='utf-8')
        self.assertIn('Mire 500 palavras, com limite de 900', analista)
        avaliador = (RAIZ / 'agents/avaliador-pesquisa.md').read_text(encoding='utf-8')
        self.assertIn('vaga de tela de camada', avaliador)

    def test_placar_preserva_erro_de_arquivo_e_aceita_deck_sem_semana(self):
        caminho = self.telas('## Tela 1 · 01 · Análise\nR$ 140\n')
        self.cli('placar', '--telas', caminho)
        (self.fonte / 'dados-pesquisa.json').write_text('{', encoding='utf-8')
        r = self.placar()
        self.assertEqual(r['veredito'], 'erro')
        self.assertIn('dados-pesquisa.json', r['erros'][0])

    def test_deck_conta_urls_do_rodape_e_percentual_com_sinal(self):
        self.plano_curto({'a': [('x', 'percentual')]})
        self.autor('a', dados=[self.dado('x', '13,5', unidade='%')])
        self.juntar()
        caminho = self.telas('## Tela 1 · 01 · Análise\nTaxa de 13,5%. [Ficha](https://example.org/ficha)\n')
        r = self.placar('--telas', caminho)
        self.assertEqual(r['deck']['itens_no_deck'], ['a.x'])
        self.assertIsNone(r['deck']['telas_sem_fonte'])
        self.assertIsNone(r['deck']['sites_diferentes'])
        self.assertIn('links', r['deck']['nota_fontes'])

    def test_regua_conta_texto_por_link_e_mantem_numero_por_valor(self):
        self.plano_curto({'a': [('perfil', 'texto'), ('preco', 'moeda'),
                              ('perfil_sem_fonte', 'texto'), ('misto', 'texto')]})
        url = 'https://dados.example.org/medida'
        repetida = 'O mesmo texto aparece sem a fonte correspondente.'
        self.autor('a', dados=[
            self.dado('perfil', 'Revendem para o comércio local por encomenda', 'texto'),
            self.dado('preco', 'R$ 255'),
            {**self.dado('perfil_sem_fonte', repetida, 'texto'), 'link': 'https://example.org/outra-fonte'},
            self.dado('misto', 'Uma leitura do cadastro', 'texto'),
            self.dado('misto', 'R$ 139'),
        ])
        self.juntar()
        conteudo = self.json(self.fonte / 'conteudo.json', {'telas': [
            {'eyebrow': '01 · Análise', 'fontes': [['Cadastro', 'Catálogo', url]]},
            {'eyebrow': '02 · Comparação'},
        ]})
        caminho = self.telas('## Tela 1 · 01 · Análise\nAtendimento a lojas sob pedido. R$ 139.\n'
                             f'## Tela 2 · 02 · Comparação\n{repetida}\n')
        deck = self.placar('--telas', caminho, '--conteudo', conteudo)['deck']
        self.assertEqual(deck['itens_no_deck'], ['a.perfil', 'a.misto'])
        self.assertEqual(deck['itens_no_deck_por_link'], ['a.perfil'])
        self.assertEqual(deck['telas_sem_fonte'], ['02 · Comparação'])
        self.assertEqual(deck['sites_diferentes'], 1)
        self.assertIn('link', deck['nota_uso_no_deck'])

    def uso(self, linhas, texto, link=None):
        """Resultado da régua do deck para um item com as linhas dadas e uma tela com o texto dado."""
        from pesquisa_camadas import regua_deck
        rodape = f'\nRODAPÉ: [Fonte]({link})' if link else ''
        caminho = self.telas(f'## Tela 1 · 01 · Análise\n{texto}{rodape}\n')
        return regua_deck(caminho, {}, {'a.x': linhas})

    def conta(self, linhas, texto, link=None):
        return self.uso(linhas, texto, link)['itens_no_deck'] == ['a.x']

    def test_regua_reconhece_o_numero_escrito_em_outra_escala(self):
        mil_reais = [{'valor': '8876961', 'unidade': 'Mil Reais'}]
        casos = (
            (mil_reais, 'Mercado de R$ 8,9 bilhões em 2024', True),
            (mil_reais, 'Mercado de R$ 8,88 bilhões', True),
            (mil_reais, 'Mercado de R$ 8,9 bi', True),
            (mil_reais, 'Mercado de R$ 8,9bilhões', True),
            (mil_reais, 'MERCADO DE R$ 8,9 BILHÕES', True),
            (mil_reais, 'Mercado de R$ 8,9 milhões', False),
            (mil_reais, 'Mercado de R$ 8,9 mil', False),
            (mil_reais, 'Cada praça tem 8,9 lojas', False),
            (mil_reais, 'Mercado de R$ 8,9', False),
            (mil_reais, 'Mercado de R$ 18,9 bilhões', False),
            (mil_reais, 'Mercado de R$ 8,87 bilhões', False),
            (mil_reais, 'Mercado de R$ 8,9 a 14,9 bilhões', False),
            ([{'valor': '14.899.675', 'unidade': 'Mil Reais'}], 'Teto de R$ 14,9 bilhões', True),
            ([{'valor': '14.899.675', 'unidade': 'Mil Reais'}], 'Teto de R$ 14,9 milhões', False),
            ([{'valor': '7000000', 'unidade': 'Unidades'}], 'Cerca de 7 milhões de lojas', True),
            ([{'valor': '7000000', 'unidade': 'Unidades'}], 'Cerca de 7,0 milhões de lojas', True),
            ([{'valor': '7000000', 'unidade': 'Unidades'}], 'Cerca de 7,00 mi de lojas', True),
            ([{'valor': '7000000', 'unidade': 'Unidades'}], 'Cerca de 7 mil lojas', False),
            ([{'valor': '7000000', 'unidade': 'Unidades'}], 'Cerca de 7 bilhões de lojas', False),
            ([{'valor': '13048', 'unidade': 'Unidades'}], 'São 13,05 mil lojas', True),
            ([{'valor': '13048', 'unidade': 'Unidades'}], 'São 13,0 mil lojas', True),
            ([{'valor': '13048', 'unidade': 'Unidades'}], 'São 13 mil lojas', False),
            ([{'valor': '13048', 'unidade': 'Unidades'}], 'São 13.048 lojas', True),
            ([{'valor': '13048', 'unidade': 'Unidades'}], 'São 13048 lojas', True),
            ([{'valor': '2500', 'unidade': 'Milhões de reais'}], 'Fatura R$ 2,5 bilhões', True),
            ([{'valor': '2500', 'unidade': 'Milhões de reais'}], 'Fatura R$ 2,50 bi', True),
            ([{'valor': '2500', 'unidade': 'Milhões de reais'}], 'Fatura R$ 2,5 milhões', False),
            ([{'valor': '2500000000000', 'unidade': 'R$'}], 'Soma R$ 2,5 trilhões', True),
            ([{'valor': '2500000000000', 'unidade': 'R$'}], 'Soma R$ 2,5 tri', True),
            ([{'valor': '2500000000000', 'unidade': 'R$'}], 'Soma R$ 2,5 bilhões', False),
            ([{'valor': '140', 'unidade': 'R$'}], 'Custa R$ 1,4 mil', False),
            ([{'valor': '140', 'unidade': 'R$'}], 'Custa R$ 0,14 mil', True),
        )
        for linhas, texto, esperado in casos:
            with self.subTest(valor=linhas[0]['valor'], unidade=linhas[0]['unidade'], texto=texto):
                self.assertEqual(self.conta(linhas, texto), esperado)

    def test_regua_aplica_a_escala_a_cada_ponta_da_faixa(self):
        faixa = [{'valor': '11.000.000', 'unidade': 'Mil Reais',
                  'faixa': {'piso': '8.876.961', 'teto': '14.899.675'}}]
        self.assertTrue(self.conta(faixa, 'Entre R$ 8,9 bilhões e R$ 14,9 bilhões'))
        self.assertFalse(self.conta(faixa, 'Entre R$ 8,9 e R$ 14,9 bilhões'))
        self.assertFalse(self.conta(faixa, 'Até R$ 14,9 bilhões'))
        self.assertTrue(self.conta(faixa, 'Mercado de R$ 11 bilhões'))
        percentuais = [{'valor': '20,00', 'unidade': '%', 'faixa': {'piso': '17,24', 'teto': '24,94'}}]
        self.assertTrue(self.conta(percentuais, 'Entre 17,2% e 24,9%'))
        self.assertFalse(self.conta(percentuais, 'Entre 17,2% e 24,9'))

    def test_regua_reconhece_percentual_arredondado_com_o_sinal(self):
        casos = (
            ([{'valor': '24,94', 'unidade': '%'}], 'Participação de 24,9%', True),
            ([{'valor': '24,94', 'unidade': '%'}], 'Participação de 24,9 %', True),
            ([{'valor': '24,94', 'unidade': '%'}], 'Participação de 24,9 por cento', True),
            ([{'valor': '24,94', 'unidade': '%'}], 'Participação de 24,94%', True),
            ([{'valor': '24,94', 'unidade': '%'}], 'Participação de 24,9', False),
            ([{'valor': '24,94', 'unidade': '%'}], 'Participação de 25%', False),
            ([{'valor': '24,94', 'unidade': '%'}], 'Participação de 24,8%', False),
            ([{'valor': '24,94', 'unidade': '%'}], 'Participação de 124,9%', False),
            ([{'valor': '24,94%', 'unidade': '%'}], 'Participação de 24,9%', True),
            ([{'valor': '13,25', 'unidade': '% a.a.'}], 'Juros de 13,3% ao ano', True),
            ([{'valor': '24,94', 'unidade': 'Unidades'}], 'Participação de 24,9%', False),
        )
        for linhas, texto, esperado in casos:
            with self.subTest(valor=linhas[0]['valor'], texto=texto):
                self.assertEqual(self.conta(linhas, texto), esperado)

    def test_regua_conta_pelo_link_toda_linha_cujo_valor_nao_e_numero(self):
        url = 'https://dados.example.org/regra'
        norma = [{'valor': 'Decreto 9.013/2017, art. 2º', 'unidade': 'norma', 'link': url}]
        parecer = [{'valor': 'Parecer 119 do órgão', 'unidade': 'parecer jurídico', 'link': url}]
        texto = 'Texto da tela sem a regra citada.'
        for linhas in (norma, parecer, [{**norma[0], 'unidade': 'texto'}]):
            with self.subTest(unidade=linhas[0]['unidade']):
                deck = self.uso(linhas, texto, url)
                self.assertEqual(deck['itens_no_deck'], ['a.x'])
                self.assertEqual(deck['itens_no_deck_por_link'], ['a.x'])
                self.assertEqual(deck['itens_fora_do_deck'], [])
                self.assertFalse(self.conta(linhas, texto, 'https://dados.example.org/outra'))
                self.assertFalse(self.conta(linhas, texto))
        self.assertFalse(self.conta([{**norma[0], 'link': None}], texto, url))
        # Número com o link no deck e o valor ausente continua fora, qualquer que seja a unidade.
        self.assertFalse(self.conta([{'valor': '140', 'unidade': 'R$', 'link': url}], texto, url))
        self.assertFalse(self.conta([{'valor': '140', 'unidade': 'norma', 'link': url}], texto, url))
        # Texto que aparece na tela continua contando pelo valor, com ou sem o link.
        deck = self.uso(norma, 'Vale o Decreto 9.013/2017, art. 2º.')
        self.assertEqual((deck['itens_no_deck'], deck['itens_no_deck_por_link']), (['a.x'], []))

    def test_regua_nova_vale_para_a_previa_e_para_o_placar_com_telas(self):
        url = 'https://dados.example.org/regra'
        self.plano_curto({'a': [('mercado', 'moeda'), ('regra', 'texto'), ('taxa', 'percentual'),
                                ('fora', 'moeda')]})
        self.autor('a', dados=[self.dado('mercado', '8876961', 'Mil Reais'),
                               self.dado('regra', 'Decreto 9.013/2017, art. 2º', 'norma', link=url),
                               self.dado('taxa', '24,94', '%'),
                               self.dado('fora', '3200000', 'Mil Reais')])
        self.juntar()
        conteudo = self.json(self.fonte / 'conteudo.json', {'telas': [
            {'eyebrow': '01 · Análise', 'h2': 'Um mercado de R$ 8,9 bilhões',
             'blocos': [{'t': 'cell', 'texto': 'Participação de 24,9%'}],
             'fontes': [['Regra', 'Decreto', url]]}]})
        r = self.cli('placar', '--semana', self.semana, '--previa', '--conteudo', conteudo)
        self.assertLessEqual(len(r.stdout.splitlines()), 15)
        previa = self.ler('placar-previa.json')['deck']
        self.assertEqual(previa['itens_no_deck'], ['a.mercado', 'a.regra', 'a.taxa'])
        self.assertEqual([i['item'] for i in previa['itens_fora_do_deck']], ['a.fora'])
        telas = self.telas('## Tela 1 · 01 · Análise · Um mercado de R$ 8,9 bilhões\n'
                           f'Participação de 24,9%\nRODAPÉ: [Regra]({url})\n')
        deck = self.placar('--telas', telas, '--conteudo', conteudo)['deck']
        self.assertEqual(deck['itens_no_deck'], ['a.mercado', 'a.regra', 'a.taxa'])
        self.assertEqual(deck['itens_no_deck_por_link'], ['a.regra'])
        self.assertEqual([i['item'] for i in deck['itens_fora_do_deck']], ['a.fora'])

    def test_deck_usa_faixa_da_estimativa_quando_as_pontas_estao_na_mesma_tela(self):
        self.plano_curto({'a': [('x', 'moeda')]})
        contas = self.json(self.fonte / 'contas.resultado.json', {'resultados': [
            {'id': 'N03', 'valor': 'R$ 210', 'unidade': 'R$',
             'faixa': {'piso': 'R$ 140', 'teto': 'R$ 280'},
             'estimativa': {'degrau': 3, 'cobre': ['a.x']}}]})
        caminho = self.telas('## Tela 1 · 01 · Análise\nR$ 140\n## Tela 2 · 02 · Comparação\nR$ 280\n')
        r = self.placar('--telas', caminho, '--contas', contas)
        self.assertEqual(r['deck']['itens_no_deck'], [])
        caminho = self.telas('## Tela 1 · 01 · Análise\nEstimativa V4 de R$ 140 a R$ 280.\n')
        r = self.placar('--telas', caminho, '--contas', contas)
        self.assertEqual(r['deck']['itens_no_deck'], ['a.x'])

    def test_juncao_nao_reutiliza_id_de_dado_removido(self):
        self.plano_curto({'a': [('x', 'numero')]})
        fixo = self.dado('x', '140')
        self.autor('a', dados=[fixo, self.dado('x', '240')])
        original = self.juntar()['dados']
        self.autor('a', dados=[fixo])
        self.assertEqual(self.juntar()['dados'], original[:1])
        self.autor('a', dados=[fixo, self.dado('x', '340')])
        atual = self.juntar()['dados']
        self.assertEqual(atual[0], original[0])
        self.assertEqual(atual[1]['id'], 'D03')

    def test_regua_usa_celulas_extraidas_e_ignora_numeros_da_secao_e_da_fonte(self):
        from extrair_telas import extrair, formatar
        from pesquisa_camadas import regua_deck
        html = ('<section><div class="eyebrow">01 · Comparação</div><h2>Praças</h2>'
                '<table><tr><td>Praça A</td><td>584</td><td>778</td></tr></table>'
                '<div class="fonte-rodape"><b>Fonte</b> · Banco Central, série 432'
                '<a href="https://dados.example.org/">Consulta</a></div></section>')
        texto = formatar(extrair(html))
        dados = {f'a.{v}': [{'valor': v}] for v in ('584', '778', '432', '01')}
        regua = regua_deck(self.telas(texto), {}, dados)
        self.assertEqual(regua['itens_no_deck'], ['a.584', 'a.778'], texto)
        self.assertIn('Praça A | 584 | 778', texto)
        texto = ('## Tela 1 · 01 · Comparação\nPraça A | 584 | 778\n'
                 'Links: https://dados.example.org/\nBanco Central, série 432\n')
        regua = regua_deck(self.telas(texto), {}, dados)
        self.assertEqual(regua['itens_no_deck'], ['a.584', 'a.778'], texto)


    def test_detalhe_monta_tabelas_e_docx_sem_alterar_o_deck(self):
        from docx import Document
        from testar_distribuicao import sintetizar
        gerador = RAIZ / 'skills/pesquisa-mercado/gerador'
        c = sintetizar(json.loads((gerador / 'modelo-pesquisa.json').read_text(encoding='utf-8')))
        c.update(cliente='Empresa Exemplo', slug='empresa-exemplo')
        caminho = self.json(self.fonte / 'conteudo.json', c)
        self.plano_curto({'populacao': [('praca_comparada', 'numero')],
                          'b': [('x', 'texto'), ('estimado', 'moeda'), ('lacuna', 'texto')]})
        plano = self.ler('plano-pesquisa.json')
        plano['camadas'][1]['hipoteses'] = [{'id': 'H01', 'afirmacao': 'Afirmação de teste',
                                             'origem': 'Entrevista fictícia'}]
        self.json(self.fonte / 'plano-pesquisa.json', plano)
        a = {**self.dado('praca_comparada', '140', 'pessoas'), 'dado': 'População — Município Exemplo',
             'link': 'https://dados.example.org/fonte de pesquisa',
             'trecho': 'IBGE | tabela 1 | variável 1 | localidade 4106902 (Município Exemplo) | período 2025',
             'fonte': 'IBGE — Censo'}
        self.autor('populacao', 'script', dados=[a])
        self.autor('b', dados=[self.dado('x', 'Bares & Restaurantes <Amostra>', 'texto', ref='fonte'),
                               self.dado('lacuna', None, motivo='Consultar cadastro local')],
                   tentativas=[{'item': 'lacuna', 'tipo': 'busca', 'o_que': 'termo fictício',
                                'resultado': 'sem dado'}],
                   hipoteses=[{'id': 'H01', 'resultado': 'parcial', 'dados': ['fonte'], 'leitura': 'Explicação fictícia'}])
        self.json(self.fonte / 'contas.resultado.json', {'resultados': [
            {'id': 'N01', 'dado': 'Mercado fictício', 'valor': 'R$ 20', 'valor_faixa': 'R$ 10 a R$ 30',
             'unidade': 'R$', 'formula': 'n * p',
             'entradas': {'p': {'valor': 'R$ 10', 'origem': 'Premissa de teste'}},
             'estimativa': {'degrau': 3, 'cobre': ['b.estimado'], 'substitui_quando': 'Cadastro atualizado'}}]})
        self.juntar()
        self.placar()
        self.cli('detalhe', '--semana', self.semana, '--conteudo', caminho)
        primeira = caminho.read_bytes()
        d = self.ler('conteudo.json')
        tela = next(t for t in d['telas'] if t.get('eyebrow') == 'Detalhe · Dados de mercado por camada')
        i = d['telas'].index(tela)
        self.assertTrue(tela['so_docx'])
        self.assertIn('https://dados.example.org/fonte%20de%20pesquisa', [f[2] for f in tela['fontes']])
        self.assertIn('Pontos de melhoria', d['telas'][i + 1]['eyebrow'])
        self.assertEqual(d['telas'][:i] + d['telas'][i + 1:], c['telas'])
        self.cli('detalhe', '--semana', self.semana, '--conteudo', caminho)
        self.assertEqual(caminho.read_bytes(), primeira)
        for args in (['--validar'], [str(self.semana), '--consultor', 'Equipe Exemplo', '--cargo', 'Consultoria']):
            r = subprocess.run([sys.executable, '-B', str(gerador / 'gerar_pesquisa.py'), str(caminho), *args],
                               capture_output=True, encoding='utf-8', timeout=30)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        doc, = (Document(p) for p in self.semana.glob('*.docx'))
        par = ' '.join(p.text for p in doc.paragraphs)
        self.assertIn('Dados de mercado por camada', par)
        self.assertIn('populacao', par)
        celulas = [celula.text for tabela in doc.tables for linha in tabela.rows for celula in linha.cells]
        self.assertIn('HIPÓTESE', celulas)
        self.assertIn('Município Exemplo', celulas)
        self.assertIn('Bares & Restaurantes <Amostra>', celulas)
        self.assertNotIn('Bares &amp; Restaurantes', ' '.join(celulas))
        self.assertIn('Afirmação de teste', celulas)
        self.assertIn('Entrevista fictícia', celulas)
        self.assertIn('Explicação fictícia', ' '.join(celulas))
        self.assertIn('R$ 10 a R$ 30', celulas)
        self.assertIn('n * p', celulas)
        self.assertIn('Cadastro atualizado', celulas)
        self.assertIn('Consultar cadastro local', celulas)
        self.assertIn('termo fictício', ' '.join(celulas))

    def test_conferencia_avisa_de_secao_ausente_so_quando_ha_dado(self):
        from conferir_pesquisa import conferir_conteudo
        conteudo = {'telas': []}
        _, antes = conferir_conteudo(self.semana, conteudo)
        self.assertFalse(any('falta a seção' in a for a in antes))
        self.json(self.fonte / 'placar-pesquisa.json', {'itens': {
            'dinheiro.mercado_comparacao': {'estado': 'dado', 'ids': ['D01']}}})
        _, depois = conferir_conteudo(self.semana, conteudo)
        self.assertTrue(any('falta a seção' in a and 'Setor' in a for a in depois), depois)
        conteudo['telas'].append({'eyebrow': 'Detalhe · Setor', 'so_docx': True})
        _, preenchido = conferir_conteudo(self.semana, conteudo)
        self.assertFalse(any('falta a seção' in a and 'Setor' in a for a in preenchido))

    def test_concorrentes_lado_a_lado_nos_guias_no_modelo_e_no_avaliador(self):
        esqueleto = (RAIZ / 'skills/estruturacao-estrategica/esqueleto/semana-2-pesquisa-mercado.md').read_text(
            encoding='utf-8')
        pasta = RAIZ / 'skills/pesquisa-mercado'
        concorrentes = (pasta / 'concorrentes.md').read_text(encoding='utf-8')
        escrita = (pasta / 'escrita-do-deck.md').read_text(encoding='utf-8')
        for nome, texto in (('esqueleto', esqueleto), ('concorrentes.md', concorrentes),
                            ('escrita-do-deck.md', escrita)):
            with self.subTest(guia=nome):
                self.assertIn('Disputa o mesmo comprador', texto)
                self.assertIn('até quatro colunas de concorrente', texto)
        self.assertIn('o mais parecido com o cliente', esqueleto)
        self.assertIn('onde o cliente ganha e onde perde', esqueleto)
        self.assertIn('até sete linhas', esqueleto)
        self.assertIn('não achado', esqueleto)
        # A regra antiga (pertinência como porta de entrada) não sobrevive em nenhum arquivo do pacote.
        antigas = ('Colunas só para atores confirmados', 'Só entram colunas dos atores identificados',
                   'Somente nomes com identidade e pertinência demonstradas')
        restos = []
        for caminho in RAIZ.rglob('*'):
            partes = caminho.relative_to(RAIZ).parts
            if caminho.suffix not in ('.md', '.json', '.py') or partes[0] in ('tests', '.git'):
                continue
            texto = caminho.read_text(encoding='utf-8')
            restos.extend(f'{"/".join(partes)}: {frase}' for frase in antigas if frase in texto)
        self.assertEqual(restos, [])
        modelo = json.loads((pasta / 'gerador/modelo-pesquisa.json').read_text(encoding='utf-8'))
        tela = next(t for t in modelo['telas'] if t.get('eyebrow') == '04 · Concorrentes')
        tabela = next(b for b in tela['blocos'] if b['t'] == 'tabela')
        self.assertEqual(len(tabela['cab']), 6)
        self.assertEqual(tabela['cab'][0], 'Critério')
        self.assertIn('o mais parecido com o cliente', tabela['cab'][2])
        criterios = [linha[0] for linha in tabela['linhas']]
        self.assertEqual(criterios[0], 'Disputa o mesmo comprador?')
        self.assertTrue({'Porte', 'Reputação e presença digital'} <= set(criterios))
        self.assertTrue(all(len(linha) == len(tabela['cab']) for linha in tabela['linhas']))
        for campo in ('_dados_da_pesquisa', '_concorrentes'):
            with self.subTest(nota=campo):
                self.assertIn('até quatro colunas de concorrente', tela[campo])
        avaliador = (RAIZ / 'agents/avaliador-pesquisa.md').read_text(encoding='utf-8')
        self.assertIn('fica fora da matriz', avaliador)
        self.assertIn('o mais parecido com o cliente fica só no detalhe', avaliador)

    def test_guias_trazem_as_sugestoes_de_busca_como_medida_qualitativa(self):
        esqueleto = (RAIZ / 'skills/estruturacao-estrategica/esqueleto/semana-2-pesquisa-mercado.md').read_text(
            encoding='utf-8')
        self.assertIn('`comprador` · Como o comprador procura: os termos que o comprador completa na busca, '
                      'agrupados por intenção (preço, fornecedor, confiança, comparação)', esqueleto)
        self.assertIn('sugestão não é volume', esqueleto)
        pesquisador = (RAIZ / 'agents/pesquisador-mercado.md').read_text(encoding='utf-8')
        trecho = next(linha for linha in pesquisador.splitlines() if '`comprador.busca`' in linha)
        for frase in ('`sugestoes`', '`api`', 'sem o nome do cliente', 'Trends', 'não mede volume'):
            self.assertIn(frase, trecho)
        modelo = json.loads((RAIZ / 'skills/pesquisa-mercado/gerador/modelo-pesquisa.json').read_text(
            encoding='utf-8'))
        tela = next(t for t in modelo['telas'] if t.get('tela_de_camada') == 'comprador')
        for frase in ('sugestões de busca', 'por intenção', 'não é volume'):
            self.assertIn(frase, tela['_dados_da_pesquisa'])
        camadas = json.loads(CAMADAS.read_text(encoding='utf-8'))
        busca = next(i for c in camadas['camadas'] if c['id'] == 'comprador' for i in c['itens']
                     if i['id'] == 'busca')
        self.assertFalse(busca['obrigatorio'])

    def test_modelo_traz_as_quatro_secoes_do_indice(self):
        gerador = RAIZ / 'skills/pesquisa-mercado/gerador'
        modelo = json.loads((gerador / 'modelo-pesquisa.json').read_text(encoding='utf-8'))
        por_titulo = {t['eyebrow']: t for t in modelo['telas']}
        for nome, camada in {'Setor': 'dinheiro', 'Público e jornada de compra': 'comprador',
                             'Tendências': 'referencias', 'Preço e margem': 'preco'}.items():
            with self.subTest(nome=nome):
                tela = por_titulo['Detalhe · ' + nome]
                self.assertTrue(tela.get('so_docx'))
                self.assertIn(camada, tela['_dados_da_pesquisa'])


if __name__ == '__main__':
    unittest.main()
