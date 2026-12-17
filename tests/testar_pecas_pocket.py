"""Peças optativas ligadas às revisões aceitas da Pocket."""
from pathlib import Path
import sys
import unittest
import testar_modalidade as tm
sys.path.insert(0, str(tm.RAIZ/'scripts'))
import fluxo_pocket as fp
from pecas_pocket import planejar_pecas


class Pecas(unittest.TestCase):
    def test_so_resumo(self):
        self.assertEqual(planejar_pecas(dict(itens=[dict(item='Diagnóstico')]),{}),[])

    def test_dois_encontros_contratados(self):
        c=tm.Modalidades()
        c.setUp()
        self.addCleanup(c.doCleanups)
        itens = ['Resumo executivo']+[dict(item=t,peca=t,responsavel='Consultor',prazo='2026-12-03')
            for t in ('mercado-marketing','mercado-marketing-docx','planejamento-ofertas','fluxo-campanhas')]
        f=c.iniciar_pocket(itens=itens)
        c.revisar(f,tm.MERCADO,dict(decisao='Priorizar as oficinas',publico='Oficinas independentes',
            quem_decide='Dono',objecao='Tempo de entrega',evidencia='Ata da reunião de novembro',
            alcance='Só as lojas entrevistadas',condicao_revisao='Se a preferência se inverter',
            alternativa='Expandir para lojas de bairro',comparacao='Consulta pública a duas lojas em novembro',
            captura='Contato no site',descoberta='Prazo ausente na vitrine afasta consultas urgentes'))
        c.cli('previa',f,'mercado-marketing',codigo=1)
        c.cli('previa',f,'fluxo-campanhas',codigo=1)
        c.aprovar(f,tm.MERCADO)
        c.oferta(f)
        ficha_anterior=f.read_bytes()
        previa=c.cli('previa',f,'mercado-marketing')
        self.assertEqual(f.read_bytes(),ficha_anterior)
        self.assertEqual(len(previa['arquivos']),2)
        self.assertIn(tm.MERCADO,previa['revisoes'])
        self.assertEqual(previa,c.cli('previa',f,'mercado-marketing'))
        html=next(Path(x) for x in previa['arquivos'] if x.endswith('.html'))
        self.assertFalse(html.is_relative_to(fp.Ficha(f).entregaveis))
        self.assertIn('Prévia para revisão',html.read_text(encoding='utf-8'))
        self.assertNotIn('SENTINELA',html.read_text(encoding='utf-8'))
        c.cli('previa',f,'fluxo-campanhas',codigo=1)
        c.aprovar(f,tm.OFERTA)
        c.plano(f,canal='Telefone',verba='Sem mídia paga',capacidade='Dois retornos ao dia',
                 meta='Retomar todos os pedidos do turno',fluxo='Primeiro contato → retorno → agendamento')
        c.aprovar(f,tm.PLANO)
        fluxo=c.cli('previa',f,'fluxo-campanhas')
        self.assertEqual(len(fluxo['arquivos']),1)
        self.assertEqual(set(fluxo['revisoes']),{tm.OFERTA,tm.PLANO})
        html_fluxo=Path(fluxo['arquivos'][0]).read_text(encoding='utf-8')
        self.assertIn('agendamento',html_fluxo)
        self.assertNotIn('SENTINELA',html_fluxo)
        r=c.cli('consolidar',f)
        self.assertEqual(c.cli('consolidar',f)['revisao'],r['revisao'])
        self.assertEqual(len(r['pecas']),4)
        for arquivo in map(Path,r['pecas']):
            self.assertTrue(arquivo.exists())
            if arquivo.suffix=='.html':
                s=arquivo.read_text(encoding='utf-8')
                self.assertNotIn('SENTINELA',s)
                self.assertNotIn('Prévia para revisão',s)
                self.assertIn('class="decisao-principal"',s)
                self.assertIn('ee-v4-pele',s)
                if 'Marketing' in arquivo.name:
                    self.assertIn('Consulta pública',s)
                    self.assertNotIn('Reposição em 48 horas',s)
                if 'Fluxo' in arquivo.name:
                    self.assertIn('agendamento',s)
        self.assertFalse(fp.verificar_resumo(r['html'],f)[0])
        Path(r['pecas'][0]).write_bytes(b'alterado')
        self.assertTrue(fp.verificar_resumo(r['html'],f)[0])

    def test_upgrade_nao_sobrescreve_ajuste_externo_de_resumo(self):
        c=tm.Modalidades()
        c.setUp()
        self.addCleanup(c.doCleanups)
        f=c.iniciar_pocket(docx=True)
        c.mercado_oferta(f)
        c.aprovar(f,tm.OFERTA)
        c.plano(f)
        c.aprovar(f,tm.PLANO)
        r=c.cli('consolidar',f)
        c.aprovar(f,tm.FINAL)
        for chave in ('html','docx'):
            with self.subTest(chave=chave):
                arquivo=Path(r[chave])
                antigo=arquivo.read_bytes()
                manual=antigo+b'nota manual importante'
                arquivo.write_bytes(manual)
                try:
                    c.cli('consolidar',f,'--consultor','Nova assinatura',codigo=1)
                    self.assertEqual(arquivo.read_bytes(),manual)
                finally:
                    arquivo.write_bytes(antigo)
        self.assertEqual(c.cli('consolidar',f,'--consultor','Nova assinatura')['revisao'],2)

    def test_previa_somente_quando_contratada(self):
        c=tm.Modalidades()
        c.setUp()
        self.addCleanup(c.doCleanups)
        f=c.iniciar_pocket()
        c.mercado_oferta(f)
        c.cli("previa",f,"mercado-marketing",codigo=1)
        self.assertEqual(list(fp.Ficha(f).entregaveis.iterdir()), [])

    def test_papeis_na_matriz_sao_explicitos(self):
        from pecas_pocket import papel
        with self.assertRaises(ValueError):
            papel(dict(peca='mercado-marketing-html-docx'))
        self.assertEqual(papel(dict(peca='resumo-docx')),'resumo')
        self.assertEqual(papel(dict(peca='fluxo-campanhas-docx')),'fluxo-campanhas')

    def test_nova_matriz_reabre_evidencia_ausente(self):
        c=tm.Modalidades()
        c.setUp()
        self.addCleanup(c.doCleanups)
        f=c.iniciar_pocket()
        c.mercado_oferta(f)
        c.aprovar(f,tm.OFERTA)
        c.plano(f)
        c.aprovar(f,tm.PLANO)
        c.contrato(f,resolucao="Aditivo",itens=[dict(item="Diagnóstico",peca="mercado-marketing",responsavel="Consultor",prazo="2026-12-03")])
        c.cli("consolidar",f,codigo=1)

    def test_dependencias(self):
        m=dict(itens=[dict(peca='mercado-marketing'),dict(peca='fluxo-campanhas')])
        a={k:dict(revisao=1,hash=k) for k in (tm.MERCADO,tm.OFERTA,tm.PLANO)}
        p=planejar_pecas(m,a)
        a[tm.OFERTA]=dict(revisao=2,hash='outra')
        r=planejar_pecas(m,a)
        self.assertEqual(p[0],r[0])
        self.assertNotEqual(p[1],r[1])
