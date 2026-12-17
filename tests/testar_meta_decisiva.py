"""Decisões de receita em casos fictícios."""
import sys
from pathlib import Path
import unittest
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import calcular as c
from recorte_mercado import preservar_conferido
from testar_contas import CABECALHO


class Metas(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        p = Path(tmp.name)/'ficha.md'
        p.write_text(CABECALHO + '| N01 | Frequência | 18 | compras | ano | equipe | Cálculo · faixa: de 12 a 25 [premissa proposta: frequencia] | vigente | não | S2 |\n', encoding='utf-8')
        self.ficha_caminho = p
        self.ficha = c.Ficha(p)
        self.origens = c.Origens(self.ficha, None, None, p.parent)

    def test_proposta_indireta_nao_se_torna_certeza(self):
        conta = dict(dado='Volume', unidade='compras', formula='x*2', decisivo='sim',
                     entradas={'x':dict(valor='18',unidade='compras',origem='N01')})
        with self.assertRaisesRegex(c.ErroConta, 'N01'):
            c.calcular_conta(conta, self.origens)
        conta['decisivo'] = 'não'
        r = c.calcular_conta(conta, self.origens)
        self.assertEqual(r['extras']['valor_faixa'],'de 24 a 50')
        self.assertIn('premissa proposta',r['fonte'])

    def test_meta_recusa_aceite_negado_em_premissa_ou_fonte(self):
        import json
        entrada = dict(valor=20, unidade='R$', origem='premissa: equipe (proposta), 01/01/2026')
        conta = dict(dado='Frete', unidade='R$', formula='x', entradas={'x':entrada})
        for estado in ('não', 'pendente', '   ', False):
            with self.subTest(estado=estado):
                entrada['conferido'] = estado
                self.assertEqual(c.calcular_conta(conta, self.origens)['extras']['premissas_propostas'], ['x'])
        del entrada['conferido']
        entrada['origem'] = 'dados-pesquisa.json#D03'
        dados = self.ficha_caminho.parent/'dados-pesquisa.json'
        dados.write_text(json.dumps(dict(dados=[dict(id='D03', valor=20, via='webfetch',
                                                      prova='fraca', conferido='não')])), encoding='utf-8')
        with self.assertRaisesRegex(c.ErroConta, 'D03'):
            c.calcular_conta(conta, self.origens)

    def test_fundamento_novo_perde_aceite(self):
        antigo = dict(valor=23,unidade='kg',origem='premissa',fundamento='limite do estoque',conferido='sim')
        for k, novo in [('fundamento','consulta externa'),('unidade','toneladas')]:
            atual = {a:b for a,b in antigo.items() if a!='conferido'}
            atual[k] = novo
            preservar_conferido([dict(dado='A',entradas={'x':atual})],[dict(dado='A',entradas={'x':antigo})])
            self.assertNotIn('conferido',atual)

    def test_meta_recorte_respeita_periodo_e_decisao_mais_recente(self):
        entrada = dict(valor=30, unidade='R$', origem='premissa: equipe (proposta), 01/01/2026')
        antiga = dict(dado='Receita', periodo='2025', entradas={'x':dict(entrada, conferido='sim')})
        for periodo, alteracao in [('2026', {}), ('2025', {'conferido':False}), ('2025', {'conferido':'não'})]:
            with self.subTest(periodo=periodo, alteracao=alteracao):
                nova = dict(dado='Receita', periodo=periodo, entradas={'x':dict(entrada, **alteracao)})
                preservar_conferido([nova], [antiga])
                self.assertEqual(nova['entradas']['x'].get('conferido'), alteracao.get('conferido'))

    def test_ritmo_abaixo_do_minimo(self):
        base = dict(base=1000, meta=3501, meses=4, ritmo=6, ticket_recorrente=100, permanencia=1)
        r = c.conferir_meta(base)
        self.assertEqual((r['total_ativo_minimo'],r['ritmo_minimo'],r['saldo']),(26,7,-101))
        self.assertEqual(c.conferir_meta(dict(base,meta=3400))['ritmo_minimo'],6)
        self.assertEqual(c.conferir_meta(dict(base,meta=900))['ritmo_minimo'],0)
        self.assertEqual(c.conferir_meta(dict(base,permanencia=0.5))['ritmo_minimo'],14)
        for k, v in [('meses',0), ('meses',2.5), ('permanencia',95), ('ticket_recorrente',0)]:
            with self.assertRaises(c.ErroConta):
                c.conferir_meta(dict(base,**{k:v}))

    def test_base_incompativel(self):
        for x,y in [('quantidade','reais'), ('ano','mês'), ('primeira compra','recorrente')]:
            conta = dict(dado='Efeito estimado', unidade='un', formula='x*y',
                         entradas={k:dict(valor='3',unidade='un',origem='premissa: equipe, 01/01/2026',base=b)
                                   for k,b in (('x',x),('y',y))}, comparar=[['x','y']])
            with self.assertRaisesRegex(c.ErroConta, 'bases'):
                c.calcular_conta(conta, self.origens)

    def test_meta_nao_aceita_conclusao_editada_com_hash_de_entrada_intacto(self):
        import json
        from conferir_decisao import validar_projecoes
        from manifesto_entrega import sha256
        valores = dict(base=1000, meta=3501, meses=4, ritmo=6, ticket_recorrente=100, permanencia=1)
        unidades = dict(base='R$',meta='R$',meses='meses',ritmo='contas/mês',ticket_recorrente='R$',permanencia='fração')
        conta = dict(id='N04', dado='Meta', formula='meta.ritmo_minimo', unidade='contas/mês',
                     afirma_atingir=False, decisivo='sim',
                     entradas={k:dict(origem='premissa: equipe, 01/01/2026', valor=v, unidade=unidades[k])
                               for k,v in valores.items()})
        fonte = self.ficha_caminho.parent
        (fonte/'contas.json').write_text(json.dumps([conta]), encoding='utf-8')
        resultados, erros = c.executar_contas([conta], None, self.origens)
        self.assertFalse(erros)
        dados = dict(resultados=resultados, hash_contas=sha256(fonte/'contas.json'))
        correto = resultados[0]['conclusao_meta']
        for frase in (correto, 'O plano basta para a meta.', ''):
            with self.subTest(frase=frase):
                resultados[0]['conclusao_meta'] = frase
                (fonte/'contas.resultado.json').write_text(json.dumps(dados), encoding='utf-8')
                self.assertEqual(bool(validar_projecoes(fonte, ['N04'], frase, frase)), frase != correto)

    def test_conta_usa_projecao_e_recusa_piso_falso(self):
        valores = dict(base=1000, meta=3501, meses=4, ritmo=6, ticket_recorrente=100, permanencia=1)
        unidades = dict(base='R$',meta='R$',meses='meses',ritmo='contas/mês',ticket_recorrente='R$',permanencia='fração')
        conta = dict(dado='Ritmo necessário',formula='meta.ritmo_minimo',unidade='contas/mês',
                     entradas={k:dict(origem='premissa: equipe, 01/01/2026', valor=v, unidade=unidades[k])
                               for k,v in valores.items()})
        with self.assertRaisesRegex(c.ErroConta,'afirma_atingir'):
            c.calcular_conta(dict(conta,decisivo='sim'),self.origens)
        conta['afirma_atingir'] = False
        r = c.calcular_conta(conta,self.origens)
        self.assertEqual(r['valor_num'],7)
        self.assertEqual(r['extras']['projecao']['saldo'],'-101')
        from conferir_decisao import validar_projecoes
        fonte = self.ficha_caminho.parent
        dados = dict(id='N02',decisivo='sim',**r['extras'])
        import json
        (fonte/'contas.resultado.json').write_text(json.dumps(dict(resultados=[dados])),encoding='utf-8')
        mentira = '6 contas por mês bastam para atingir a meta'
        self.assertTrue(validar_projecoes(fonte,['N02'],mentira,mentira))
        texto = dados['conclusao_meta']
        self.assertIn('101',texto)
        self.assertIn('7',texto)
        self.assertFalse(validar_projecoes(fonte,['N02'],texto,'## Tela 4 · '+texto))
        self.assertTrue(validar_projecoes(fonte,['N02'],texto,mentira))
        with self.assertRaisesRegex(c.ErroConta,'abaixo'):
            c.calcular_conta(dict(conta,afirma_atingir=True),self.origens)
        for field in ('ritmo_minimo','total_ativo_minimo'):
            with self.assertRaises(c.ErroConta):
                c.avaliar_conta(dict(conta,formula='meta.'+field,unidade='R$'),valores,dict(unidades,ritmo='R$'))
