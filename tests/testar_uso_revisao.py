import sys
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from relatorio_uso import resumir_revisoes


class Uso(unittest.TestCase):
    def setUp(self):
        self.e=dict(sessao='abc',etapa='S3',revisao=1,fase='redacao',motivo='primeira',
                    inicio='2026-02-01T12:00:00Z',fim='2026-02-01T12:02:00Z',
                    modelo='x',commit='abc',hash_insumos='abc',saida=200)

    def test_sessao_mista_nao_duplica(self):
        r=resumir_revisoes([self.e,dict(self.e,etapa='S4')])
        self.assertTrue(all(e['mista'] and e['saida'] is None for e in r))
        self.assertTrue(all(e['ativo_s'] is None for e in r))

    def test_relatorio_une_participantes_sem_repetir_o_total(self):
        from relatorio_uso import relatorio_md
        r = {'Sessão':'s01', 'Observação':'','Modelo':'teste','Total':100,'Saída':21,
             'Ativa (min)':2,'Duração (min)':3}
        texto = relatorio_md([dict(r,Cliente=c,Etapa=e) for c,e in [('A','S2'),('B','S3')]],[])
        self.assertIn('Mista · A + B',texto)
        self.assertNotIn('| A | S2 |',texto)
        self.assertNotIn('| B | S3 |',texto)

    def test_revisao_de_texto_nao_e_nova_coleta(self):
        r=resumir_revisoes([self.e,dict(self.e,saida=230),dict(self.e,revisao=2,motivo='texto',
            fase='edicao',inicio=self.e['fim'],fim='2026-02-01T12:03:00Z',saida=15),
            dict(self.e,sessao='def',fase='espera',saida=0)])
        self.assertEqual([e['saida'] for e in r],[230,15,0])
        self.assertEqual([e['ativo_s'] for e in r],[120,60,0])
        self.assertEqual(r[-1]['espera_s'],120)

    def test_cli_mede_da_primeira_versao_ao_aceite_sem_repetir_mensagem(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            cliente = raiz / 'Clientes' / 'Empresa Fictícia'
            cliente.mkdir(parents=True)
            historico = raiz / 'sessao-completa.jsonl'
            linhas = []
            for id_, minuto, saida in [('m1', 0, 20), ('m1', 1, 24), ('m2', 3, 6)]:
                linhas.append(json.dumps({'type': 'assistant', 'timestamp': f'2026-02-01T12:0{minuto}:00Z',
                                          'message': {'id': id_, 'model': 'modelo-teste', 'usage': {
                                              'input_tokens': 10, 'output_tokens': saida, 'cache_read_input_tokens': 2}}}))
            historico.write_text('\n'.join(linhas), encoding='utf-8')
            scripts = Path(__file__).resolve().parents[1] / 'scripts'

            def marcar(fase, revisao, inicio, fim, uso=False):
                args = ['--historico', str(historico)] if uso else []
                subprocess.run([sys.executable, '-B', str(scripts/'medir_uso.py'), 'revisao', str(cliente),
                                '--sessao', historico.stem, '--etapa', 'S3', '--revisao', revisao, '--ciclo', 'piloto',
                                '--fase', fase, '--inicio', f'2026-02-01T12:0{inicio}:00Z',
                                '--fim', f'2026-02-01T12:0{fim}:00Z', '--motivo', 'texto' if revisao == '2' else 'primeira',
                                '--commit', 'abc', '--hash-insumos', 'hash-teste', *args],
                               check=True, capture_output=True, encoding='utf-8')

            marcar('redacao', '1', 0, 2, True)
            marcar('primeira', '1', 2, 2)
            marcar('espera', '1', 2, 3)
            marcar('edicao', '2', 3, 4, True)
            marcar('edicao', '2', 3, 4, True)
            marcar('aceite', '2', 4, 4)
            from medir_uso import eventos_revisao
            r = resumir_revisoes(eventos_revisao(raiz))
            self.assertEqual([e['saida'] for e in r], [24, None, None, 6, None])
            self.assertEqual([e['chamadas'] for e in r], [1, None, None, 1, None])
            relatorio = subprocess.run([sys.executable, '-B', str(scripts/'relatorio_uso.py'), str(raiz)],
                                       check=True, capture_output=True, encoding='utf-8').stdout
            self.assertIn('Trajetória até o aceite', relatorio)
            self.assertIn('| Empresa Fictícia | piloto | aceite | 120 | 240 | 180 | 60 | 2 | 20 | 30 | 4 | 0 |', relatorio)
