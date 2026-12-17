"""Cenários sem dado de cliente. Exercitam as rotas da primeira revisão."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / 'scripts'))
import testar_modalidade as tm
import testar_pesquisa_camadas as tc
import fluxo_pocket as fp
import leituras_semana as ls
import pesquisa_camadas as pc
from preparar_entrega import portao_pesquisa


class PrimeiraEntrega(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.fonte = Path(area.name) / '_fonte'
        self.pasta = self.fonte / 'leituras'
        self.pasta.mkdir(parents=True)

    def json(self, nome, dados):
        (self.fonte / nome).write_text(json.dumps(dados, ensure_ascii=False), encoding='utf-8')

    def test_pergunta_chega_a_quem_pesquisa_sem_expor_o_relato(self):
        c = tc.PesquisaCamadas()
        c.setUp()
        self.addCleanup(c.doCleanups)
        q = dict(id='Q1', pergunta='A marca Oficina Teste perde vendas?', origem='Fala reservada 04:22',
                 camadas=['preco'], iniciativa=True, alternativa='Diferença de prazo',
                 dado_que_decide='Prazo na mesma faixa de preço', impacto='Mudar a promessa')
        c.entrada['perguntas_de_decisao'] = [q]
        plano = c.planejar()
        tarefa = next(a['tarefa'] for a in plano['camadas'] if a['id'] == 'preco')
        self.assertIn(q['dado_que_decide'], tarefa)
        self.assertNotIn(q['origem'], tarefa)
        self.assertNotIn('Oficina Teste', tarefa)
        c.entrada['camadas_fora'] = [{'id':'preco','motivo':'não se aplica'}]
        self.assertIn('Q1', c.planejar(codigo=1))

    def test_sem_rede_mesmo_se_comando_da_entrega_disser_online(self):
        from preparar_entrega import modo_fontes
        self.assertEqual(modo_fontes(self.fonte,'online'),'online')
        self.json('plano-pesquisa.json', {'congelada':True})
        self.assertEqual(modo_fontes(self.fonte,'online'),'congeladas')

    def test_prova_sem_trecho_ou_com_recusa_nao_confirma(self):
        from conferir_decisao import erro_origem
        for d in [dict(via='coletor',prova='normal'),dict(via='webfetch',prova='fraca',conferido='não')]:
            self.json('dados-pesquisa.json',dict(dados=[dict(id='D01',valor='3',fonte='Teste',**d)]))
            self.assertTrue(erro_origem('D01',self.fonte,self.fonte.parent/'ficha.md'))

    def test_trecho_literal_preserva_sinal_unidade_e_numero_inteiro(self):
        from conferir_decisao import erro_origem
        ficha = self.fonte.parent/'ficha.md'
        (ficha.parent/'margens.csv').write_text('linha A, margem -12%\nlinha B, margem 150\n', encoding='utf-8')
        for citacao in ('linha A, margem 12%', 'linha A, margem -12', 'linha B, margem 15'):
            with self.subTest(citacao=citacao):
                self.assertTrue(erro_origem('margens.csv | '+citacao, self.fonte, ficha))
        self.assertFalse(erro_origem('margens.csv | linha A, margem -12%', self.fonte, ficha))

    def test_busca_numerica_distingue_margem_positiva_de_negativa(self):
        from coletar_fontes import procurar_termo
        for texto, termo, esperado in [
                ('Margem -12%', '12%', False), ('Margem 12%', '-12%', False),
                ('Margem −12%', '+12%', False), ('Margem −12%', '-12%', True),
                ('Margem -12%', '−12%', True), ('Margem +12%', '12%', True),
                ('Resultado -R$ 2,5 mil', '2500', False), ('Resultado R$ -2,5 mil', '-2500', True),
                ('Resultado,-12%', '12%', False), ('Data 2026-12-17', '12', True)]:
            with self.subTest(texto=texto, termo=termo):
                self.assertEqual(procurar_termo(texto, {'termo':termo})['achou'], esperado)
        api = 'valor brasileiro −12 | unidade %'
        self.assertFalse(procurar_termo(api, {'termo':'12%'}, api=True)['achou'])
        self.assertTrue(procurar_termo(api, {'termo':'-12%'}, api=True)['achou'])

    def test_dado_web_exige_trecho_e_valor_na_mesma_coleta(self):
        from conferir_decisao import erro_origem
        ficha = self.fonte.parent/'ficha.md'
        link = 'https://catalogo.example.org/entrega'
        dado = dict(id='D03', valor='4', via='coletor', fonte='Catálogo', camada='prazo',
                    prova='normal', link=link, trecho='Entrega em 4 dias')
        self.json('dados-pesquisa.json', {'dados':[dado]})
        self.assertTrue(erro_origem('D03', self.fonte, ficha))
        (self.fonte/'coleta').mkdir()
        self.json('coleta/indice.json', [dict(url=link, status='ok', arquivo='prazo.txt')])
        texto = self.fonte/'coleta'/'prazo.txt'
        texto.write_text('Entrega em 4 dias, com 2 rotas.', encoding='utf-8')
        self.assertFalse(erro_origem('D03', self.fonte, ficha))
        for troca in (dict(valor='2'), dict(link=''), dict(trecho='Retirada em 4 dias'),
                      dict(via='webfetch', prova='fraca', conferido='a confirmar')):
            with self.subTest(troca=troca):
                self.json('dados-pesquisa.json', {'dados':[dict(dado, **troca)]})
                self.assertTrue(erro_origem('D03', self.fonte, ficha))

    def test_dado_de_texto_ou_percentual_precisa_bater_com_o_trecho_salvo(self):
        from conferir_decisao import erro_origem
        ficha = self.fonte.parent/'ficha.md'
        link = 'https://catalogo.example.org/rota'
        dado = dict(id='D06', via='coletor', fonte='Catálogo', camada='prazo', prova='normal', link=link)
        (self.fonte/'coleta').mkdir()
        self.json('coleta/indice.json', [dict(url=link, status='ok', arquivo='rota.txt')])
        texto = self.fonte/'coleta'/'rota.txt'
        texto.write_text('Entrega em 3 dias. Margem −12%. Queda de 152,7% no período.', encoding='utf-8')
        for valor, trecho, esperado in [
                ('90 dias', 'Entrega em 3 dias', False), ('3 dias', 'Entrega em 3 dias', True),
                ('12%', 'Margem −12%', False), ('-12%', 'Margem −12%', True),
                ('7%', '7% no período', False), ('152,7%', '152,7% no período', True)]:
            with self.subTest(valor=valor, trecho=trecho):
                self.json('dados-pesquisa.json', {'dados':[dict(dado, valor=valor, trecho=trecho)]})
                self.assertEqual(not erro_origem('D06', self.fonte, ficha), esperado)
        texto.unlink()
        self.assertTrue(erro_origem('D06', self.fonte, ficha))

    def test_ficha_sem_valor_ou_com_id_ambiguo_nao_e_prova(self):
        from conferir_decisao import erro_origem
        from testar_contas import CABECALHO
        ficha = self.fonte.parent/'ficha.md'
        linha = '| N04 | Preço | 12 | R$ | ano | equipe | Catálogo | vigente | não | S2 |\n'
        for corpo in (linha.replace('12', ''), linha+linha.replace('12', '14')):
            with self.subTest(corpo=corpo):
                ficha.write_text(CABECALHO+corpo, encoding='utf-8')
                self.assertTrue(erro_origem('N04', self.fonte, ficha))
        ficha.write_text(CABECALHO+linha, encoding='utf-8')
        self.assertFalse(erro_origem('N04', self.fonte, ficha))

    def test_s2_repete_meta(self):
        self.json('leituras/indice.json', {'especialidades': []})
        (self.pasta/'decisao.md').write_text('## Q1 · Por quê?\nQuer vender mais.', encoding='utf-8')
        self.assertTrue(pc.motivos_leituras(self.fonte, {'perguntas_de_decisao':[{'id':'Q1'}]}, True))

    def test_raso_critico_bloqueia_so_decisao(self):
        self.json('placar-pesquisa.json', {'veredito':'raso', 'motivos':['decisao.md ausente para Q1']})
        self.assertTrue(portao_pesquisa(self.fonte, [])[0])

    def test_estrategia_sem_prova_reprovada(self):
        texto = '## M1 · Promessa?\n### Resposta\nVender.\n### Para o deck\nVender.'
        self.assertTrue(ls.motivos_da_decisao(texto, ['M1']))

    def test_pocket_sem_prova_nao_pode_ser_aceita(self):
        c = tm.Modalidades()
        c.setUp()
        self.addCleanup(c.doCleanups)
        ficha = c.iniciar_pocket()
        c.revisar(ficha, fp.MERCADO, {k: 'Quer vender mais' for k in fp.CAMPOS[fp.MERCADO]})
        r = c.cli('validar', ficha, fp.MERCADO, 1)
        self.assertFalse(r['aprovavel'])
        self.assertTrue(r['motivos'])
        c.cli('aprovar', ficha, fp.MERCADO, 1, '--por', 'Teste', '--data',tm.DATA, codigo=1)

    def test_recorte_novo_nao_herda_conferencia(self):
        c = tc.PesquisaCamadas()
        c.setUp()
        self.addCleanup(c.doCleanups)
        c.plano_curto({'medida':[('preco','preco')]})
        c.autor('medida', dados=[c.dado('preco','200','pessoas',conferido='consultor')])
        c.juntar()
        antigo = c.ler('dados-pesquisa.json')['dados'][0]
        c.autor('medida', dados=[c.dado('preco','200','domicílios')])
        c.juntar()
        atual = c.ler('dados-pesquisa.json')['dados'][0]
        self.assertNotEqual(atual['id'], antigo['id'])
        self.assertFalse(atual.get('conferido'))

    def test_juncao_separa_pracas_e_respeita_recusa_explicita(self):
        c = tc.PesquisaCamadas()
        c.setUp()
        self.addCleanup(c.doCleanups)
        c.plano_curto({'medida':[('preco','preco')]})
        norte = c.dado('preco', '28', 'R$', localidade='Norte', indicador='Frete')
        c.autor('medida', dados=[dict(norte, conferido='consultor')])
        c.juntar()
        c.autor('medida', dados=[dict(norte, conferido=False), dict(norte, localidade='Sul')])
        dados = c.juntar()['dados']
        self.assertEqual([d['localidade'] for d in dados], ['Norte', 'Sul'])
        self.assertFalse(any(d.get('conferido') for d in dados))

    def test_juncao_nao_herda_aceite_de_outra_fonte_ou_tipo_de_valor(self):
        c = tc.PesquisaCamadas()
        c.setUp()
        self.addCleanup(c.doCleanups)
        c.plano_curto({'medida':[('preco','preco')]})
        dado = c.dado('preco', '28', 'R$', tipo_valor='pago')
        for troca in (dict(fonte='Outro catálogo'), dict(tipo_valor='teto')):
            with self.subTest(troca=troca):
                c.autor('medida', dados=[dict(dado, conferido='consultor')])
                c.juntar()
                c.autor('medida', dados=[dict(dado, **troca)])
                self.assertFalse(c.juntar()['dados'][0].get('conferido'))

    def test_primeira_versao_chega_ao_deck_com_prova_real(self):
        from conferir_decisao import conferir
        self.json('plano-pesquisa.json', {'perguntas_de_decisao':[{'id':'Q1'}]})
        self.json('leituras/indice.json', {'especialidades':[]})
        self.json('dados-pesquisa.json', {'dados':[dict(id='D03', valor='2', prova='fraca', via='webfetch')]})
        md = """## Q1 · Como disputar a conta?
### Resposta
Testar prazo antes do desconto.
### O que sustenta
D03, entrega anunciada em dois dias.
### A conta
Não se aplica, falta frequência.
### A hipótese mais fraca
A urgência explica a perda.
### O que faria a recomendação mudar
Mais perdas por preço no mesmo prazo.
### Onde os especialistas discordam
Há acordo sobre o recorte.
### Para o deck
Alternativa: testar desconto
Origem: D03
Destaque: O prazo pode valer mais que o desconto
Rever se: o preço decidir perdas com prazo igual
"""
        decisao = self.pasta/'decisao.md'
        decisao.write_text(md,encoding='utf-8')
        ficha = self.fonte.parent/'ficha.md'
        ficha.write_text('## Meta\nVender mais',encoding='utf-8')
        self.assertIn('D03', str(conferir(self.fonte, 2, ficha)['erros']))
        self.json('dados-pesquisa.json', {'dados':[dict(id='D03', valor='2', prova='normal',via='coletor',fonte='Catálogo local',trecho='2 dias para entrega')]})
        self.assertEqual(conferir(self.fonte, 2, ficha)['erros'], [])
        self.assertTrue(conferir(self.fonte, 2, ficha, '## Tela 1\nVender mais')['erros'])
        self.assertFalse(conferir(self.fonte, 2, ficha, '## Tela 1\nO prazo pode valer mais que o desconto')['erros'])
        for frase in ('Não aumente a verba em 10%', 'Aumente a verba em 100', 'Aumente a verba em 10'):
            decisao.write_text(md.replace('O prazo pode valer mais que o desconto','Aumente a verba em 10%'),encoding='utf-8')
            self.assertTrue(conferir(self.fonte,2,ficha,'## Tela 1 · '+frase)['erros'])
        self.json('plano-pesquisa.json',dict(investigacao=True,perguntas_de_decisao=[dict(id='Q1',iniciativa=True),dict(id='Q2')]))
        decisao.write_text(md.split('Alternativa:')[0]+'Outra frase\n'+md.replace('Q1','Q2'),encoding='utf-8')
        self.assertTrue(conferir(self.fonte,2,ficha)['erros'])
        self.json('plano-pesquisa.json', {'perguntas_de_decisao':[{'id':'Q1'}]})
        decisao.write_text(md.replace('Origem: D03','Origem: D56'),encoding='utf-8')
        self.assertTrue(conferir(self.fonte, 2, ficha)['erros'])
        decisao.write_text(md.replace('Origem: D03','Origem: hipótese\nMedida: motivo de perda\nResponsável: gestor\nPrazo: em dez dias').replace('O prazo pode','Hipótese de teste, o prazo pode'),encoding='utf-8')
        self.assertFalse(conferir(self.fonte, 2, ficha)['erros'])

    def test_alcada_condiciona_a_acao_no_rascunho_e_na_tela(self):
        from conferir_decisao import conferir
        ficha = self.fonte.parent/'ficha.md'
        (ficha.parent/'regra.txt').write_text('Frete grátis exige autorização.', encoding='utf-8')
        condicao = 'Só após autorização da direção'
        acao = 'teste frete grátis na rota curta'
        destaque = condicao + ', ' + acao
        md = """## P1 · Como reter pedidos?
### Resposta
Verificar se a isenção é possível.
### O que sustenta
A regra de frete exige autorização da direção.
### A conta
Falta apurar o custo por rota.
### A hipótese mais fraca
A entrega pesa mais que a disponibilidade.
### O que faria a recomendação mudar
O prazo pesa mais no abandono.
### Onde as leituras discordam
Não houve divergência.
### Para o deck
Alternativa: oferecer retirada
Origem: regra.txt | Frete grátis exige autorização
Condição: {condicao}
Destaque: {destaque}
Rever se: o prazo decidir a compra
"""
        decisao = self.pasta/'decisao.md'
        decisao.write_text(md.format(condicao=condicao, destaque=acao), encoding='utf-8')
        self.assertTrue(conferir(self.fonte, 5, ficha)['erros'])
        decisao.write_text(md.format(condicao=condicao, destaque=destaque), encoding='utf-8')
        self.assertFalse(conferir(self.fonte, 5, ficha, '## Tela 3 · '+destaque)['erros'])
        self.assertTrue(conferir(self.fonte, 5, ficha, '## Tela 3 · '+acao+'\n'+condicao)['erros'])

    def test_origem_decorativa_nao_substitui_prova(self):
        from conferir_decisao import conferir
        self.json('dados-pesquisa.json', {'dados':[dict(id='D07', valor='8', via='coletor',
                   fonte='Catálogo', trecho='Prazo de 8 dias', prova='normal')]})
        ficha = self.fonte.parent/'ficha.md'
        md = """## P1 · Ampliar a equipe?
### Resposta
Avaliar capacidade de entrega.
### O que sustenta
D17, prazo de 8 dias.
### A conta
Falta medir custo por rota.
### A hipótese mais fraca
O prazo explica as perdas.
### O que faria a recomendação mudar
O preço pesa mais.
### Onde as leituras discordam
Sem divergência sobre o prazo.
### Para o deck
Alternativa: rever preços
Origem: D07
Destaque: Verifique a capacidade de entrega
Rever se: o preço decidir a compra
"""
        decisao = self.pasta/'decisao.md'
        decisao.write_text(md, encoding='utf-8')
        self.assertTrue(conferir(self.fonte, 5, ficha)['erros'])
        decisao.write_text(md.replace('D17', 'D07'), encoding='utf-8')
        self.assertFalse(conferir(self.fonte, 5, ficha)['erros'])

    def test_complemento_so_com_saldo_conhecido_e_sem_repetir(self):
        from conferir_decisao import encaminhar
        q = {'id':'Q1','iniciativa':True,'camadas':['preco'],'dado_que_decide':'Prazo de entrega'}
        c = {'id':'preco', 'estado':'prevista', 'executor':'agente',
             'orcamento':{'buscas':4,'aberturas':4,'coletas':4}}
        self.json('plano-pesquisa.json',{'camadas':[c],'perguntas_de_decisao':[q]})
        self.assertEqual(encaminhar(self.fonte,'Q1','preco',False)['destino'],'acervo')
        (self.fonte/'camadas').mkdir()
        self.json('camadas/preco.agente.json',{'consultas':{'buscas':3,'aberturas':1,'coletas':1}})
        self.assertEqual(encaminhar(self.fonte,'Q1','preco',True)['destino'],'acervo')
        self.assertEqual(encaminhar(self.fonte,'Q1','preco',False)['buscas'],1)
        self.assertEqual(encaminhar(self.fonte,'Q1','preco',False)['destino'],'acervo')
