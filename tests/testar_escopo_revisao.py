import sys
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from escopo_revisao import fases_afetadas, escopo
from manifesto_entrega import RAIZ_PACOTE, capturar


class Escopo(unittest.TestCase):
    def test_revisao_reaproveita_uma_entrega_e_detecta_fonte_alterada(self):
        with tempfile.TemporaryDirectory() as tmp:
            cliente = Path(tmp) / 'Cliente Fictício'
            semana = cliente / '3. Diagnóstico'
            fonte = semana / '_fonte'
            fonte.mkdir(parents=True)
            ficha = cliente / 'Ficha.md'
            ficha.write_text('Margem de 25%', encoding='utf-8')
            html = semana / 'Deck.html'
            html.write_text('<h1>Título anterior</h1>', encoding='utf-8')
            entrada = fonte / 'textos.json'
            entrada.write_text('{}', encoding='utf-8')
            foto = cliente / 'foto do consultor.jpg'
            foto.write_bytes(b'foto-exemplo')
            contexto = {'entrada': str(entrada), 'ficha': str(ficha), 'foto': str(foto)}
            fotografia = capturar(html, contexto)
            manifesto = dict(versao=1, revisao='base-1', modo='final', concluido=True,
                             contexto=contexto, conclusao_tecnica='aprovada', entrega=str(html),
                             pacote={'raiz': str(RAIZ_PACOTE)}, saidas={str(html): fotografia['arquivos'][str(html)]},
                             configuracao={'semana': 3, 'cliente': cliente.name, 'fontes': 'congeladas'},
                             etapas={'basica': {'status': 'aprovada', 'erros': [], 'avisos': []}}, snapshot=fotografia)
            arquivo = fonte / 'manifesto-entrega.json'
            arquivo.write_text(json.dumps(manifesto), encoding='utf-8')

            def pedido(mudanca):
                r = subprocess.run([sys.executable, '-B', str(RAIZ_PACOTE/'scripts/escopo_revisao.py'),
                                    str(html), mudanca, '--vigente', '--ficha', str(ficha)],
                                   check=True, capture_output=True, encoding='utf-8')
                return json.loads(r.stdout)

            titulo = pedido('titulo')
            self.assertEqual(titulo['fases'], ['edicao', 'montagem', 'verificacao'])
            self.assertEqual(titulo['revisao_base'], 'base-1')
            self.assertIn('congeladas', titulo['preparacao'])
            self.assertIn(str(foto), titulo['preparacao'])
            self.assertIn('--foto', titulo['preparacao'])
            self.assertEqual(pedido('margem')['fases'], ['contas', 'decisao', 'redacao', 'montagem', 'verificacao'])
            ficha.write_text('Margem de 18%', encoding='utf-8')
            self.assertIn('coleta', pedido('titulo')['fases'])
            self.assertIsNone(pedido('titulo')['preparacao'])

    def test_titulo_preserva_coleta(self):
        self.assertEqual(fases_afetadas({'titulo'}),['edicao','montagem','verificacao'])
        self.assertEqual(fases_afetadas({'tema'}),['montagem','verificacao'])

    def test_margem_refaz_economia(self):
        self.assertEqual(fases_afetadas({'margem'}),['contas','decisao','redacao','montagem','verificacao'])
        self.assertIn('fluxo',fases_afetadas({'oferta'}))
        self.assertIn('analise',fases_afetadas({'incerto'}))

    def test_fonte_alterada_nao_reusa(self):
        base={'arquivos':{'f':'abc'}}
        for modo in ('fonte','validade'):
            r=escopo({'titulo'},base,{'arquivos':{'f':'xyz'}} if modo=='fonte' else base,modo=='fonte')
            self.assertIn('coleta',r)
        self.assertNotIn('coleta',escopo({'titulo'},base,base,True))
