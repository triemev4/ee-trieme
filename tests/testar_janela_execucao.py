"""O prazo de uma ação tem de acomodar o lote na escala informada."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

import testar_modalidade as tm
sys.path.insert(0,str(tm.RAIZ/'scripts'))
from conferir_decisao import conferir
from janela_execucao import conferir_janela

JANELA = dict(inicio='2026-12-17', fim='2026-12-20', por_dia=4, volume=12,
              dias=[1,2,3,4,5], folgas=[])


class Calendario(unittest.TestCase):
    def test_lote_na_quinta_e_na_sexta(self):
        with self.assertRaisesRegex(ValueError, 'cabem 8 de 12'):
            conferir_janela(JANELA)
        self.assertEqual(conferir_janela(dict(JANELA, fim='2026-12-21'))['dias_necessarios'],3)
        self.assertEqual(conferir_janela(dict(JANELA, volume=7))['saldo'],1)
        self.assertEqual(conferir_janela(dict(JANELA, dias=[4,5,6]))['saldo'],0)
        with self.assertRaisesRegex(ValueError, 'cabem 4 de 12'):
            conferir_janela(dict(JANELA,folgas=['2026-12-18']))

    def test_dados_invalidos_nao_ampliam_capacidade(self):
        for ajuste in [dict(fim='2026-12-01'),dict(por_dia=0),dict(volume=True),
                       dict(dias=[1,2,3,4,5,8]),dict(folgas=''),dict(feriados=[]),
                       dict(volume=2.5),dict(dias=[4,4,4]),dict(inicio='dia 17')]:
            with self.subTest(ajuste=ajuste),self.assertRaises(ValueError):
                conferir_janela(dict(JANELA,**ajuste))

    def test_normal_bloqueia_so_a_promessa_impossivel(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'_fonte'
            (p/'leituras').mkdir(parents=True)
            f=Path(t)/'ficha.md'
            f.write_text('A coordenação tem quatro horários por dia.',encoding='utf8')
            md='''## P1 · Como atender os pedidos?
### Resposta
Oferecer os horários em aberto.
### O que sustenta
A confirmação da coordenação.
### A conta
Três dias de trabalho.
### A hipótese mais fraca
Adesão dos interessados.
### O que faria a recomendação mudar
Abertura de outro turno.
### Onde as leituras discordam
Sem divergência.
### Para o deck
Alternativa: abrir nova turma.
Origem: ficha.md | coordenação tem quatro horários por dia
Destaque: Ligue para os interessados antes de anunciar.
Rever se: as vagas ficarem ocupadas
Janela: '''
            for j,erro in [(JANELA,True),(dict(JANELA,volume=8),False),('texto quebrado',True)]:
                (p/'leituras/decisao.md').write_text(md+json.dumps(j),encoding='utf8')
                r=conferir(p,5,f)
                self.assertEqual(bool(r['erros']),erro,r)

    def test_pocket_recusa_lote_e_preserva_aceite_anterior(self):
        c=tm.Modalidades()
        c.setUp()
        self.addCleanup(c.doCleanups)
        f=c.iniciar_pocket()
        c.mercado_oferta(f)
        c.aprovar(f,tm.OFERTA)
        c.plano(f,janela=JANELA)
        r=c.cli('validar',f,tm.PLANO,1)
        self.assertFalse(r['aprovavel'])
        self.assertIn('cabem 8 de 12',str(r['motivos']))
        c.cli('aprovar',f,tm.PLANO,1,'--por','Consultor','--data',tm.DATA,codigo=1)
        c.plano(f,janela=dict(JANELA,volume=8))
        c.aprovar(f,tm.PLANO,2)
        r=c.cli('consolidar',f)
        self.assertNotIn('por_dia',Path(r['html']).read_text(encoding='utf8'))
