"""Os valores do gráfico sobrevivem sem navegador e no documento."""
import json
from pathlib import Path
import tempfile
import unittest
import sys
from zipfile import ZipFile

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ/'scripts'))
from preencher_molde import montar
from extrair_telas import extrair
from html_para_docx import converter
from visual_ee_v4 import aplicar_visual

FIGURA = dict(tela='tela-01', tipo='funil', fonte='Agenda fictícia, outubro',
               dados=dict(etapas=[dict(nome='Pedidos',v=923),dict(nome='Vendas',v=203)]))


class Tema(unittest.TestCase):
    def test_molde_ate_word(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t)
            imagem = 'semana-3-print-teste.png'
            (p/imagem).write_bytes((RAIZ/'moldes'/imagem).read_bytes())
            raiz = json.loads((RAIZ/'moldes/semana-3.textos.json').read_text(encoding='utf-8-sig'))
            raiz['figuras'] = [FIGURA, dict(tipo='linha', tela='tela-03', fonte='Livro mensal',
                dados=dict(x=['Abril','Maio','Junho'], corte=1, casas=2,
                           series=[dict(nome='Receita', v=[120,140,151.25])]))]
            (p/'input.json').write_text(json.dumps(raiz),encoding='utf-8')
            html, avisos = montar(RAIZ/'moldes/semana-3.html',p/'input.json')
            self.assertFalse(any('figuras' in s for s in avisos))
            self.assertEqual(html.count('id="ee-v4-pele"'),1)
            self.assertEqual(html, aplicar_visual(html))
            self.assertIn('IBM Plex Sans', html)
            self.assertIn('data-viz="funil"',html)
            (p/'a.html').write_text(html,encoding='utf-8')
            converter(p/'a.html',p/'a.docx',dict(nome='Teste',cargo='Teste',foto=None))
            with ZipFile(p/'a.docx') as z:
                xml = z.read('word/document.xml').decode()
            for s in ('Agenda fictícia, outubro','923','203','Pedidos','Livro mensal','Junho (projeção)', '151,25'):
                self.assertIn(s,str(extrair(html)))
                self.assertIn(s,xml)
            self.assertIn('IBM Plex Sans',xml)
            self.assertLess(xml.index('Achados que mudam a decisão'), xml.index('Como ler'))
            self.assertLess(xml.index('Como ler'), xml.index('Ponte entre encontros'))

    def test_pesquisa_barras_ate_word(self):
        import testar_telas_de_camada as t
        c = t.TelasDeCamada()
        c.setUp()
        self.addCleanup(c.doCleanups)
        c.conteudo["figuras"] = [dict(tela="tela-03",tipo="barras",fonte="Registros mensais",
                                      dados=dict(itens=[["Abril",912],["Maio",431]])),
                                 dict(tela="tela-01",tipo="colunas",fonte="Planejamento mensal",
                                      dados=dict(itens=[["Abril",910],["Maio",721]], meta=1000, metaRotulo="Piso"))]
        html = t.GERADOR.gerar_html(c.conteudo)
        self.assertIn('data-viz="barras"',html)
        doc = c.semana/'teste.docx'
        t.GERADOR.gerar_docx(c.conteudo,doc,t.GERADOR.CONSULTOR_NEUTRO)
        c.verificar(html)
        with ZipFile(doc) as z:
            xml = z.read('word/document.xml').decode()
        for s in ('Registros mensais','912','431','Piso','1.000','721','Planejamento mensal'):
            self.assertIn(s,str(extrair(html)))
            self.assertIn(s,xml)

    def test_sem_fonte_tela_ou_dados(self):
        modelo = '<html><head></head><body><section data-tela-ee="tela-01"></section></body></html>'
        for campo,v in [('tipo','banana'),('tela','tela-04'),('fonte',''),('dados',{}),('dados',{'etapas':[dict(nome='X',v=float('nan'))]})]:
            with self.assertRaises(ValueError):
                aplicar_visual(modelo,[dict(FIGURA,**{campo:v})])

    def test_colunas_meta_e_linha_projetada(self):
        from visual_ee_v4 import dados_figura
        from ee_v4 import resumo
        colunas = dict(itens=[["Abril", 120], ["Maio", 140]], meta=160, metaRotulo="Piso")
        linha = dict(x=["Abril", "Maio", "Junho"], corte=1,
                     series=[dict(nome="Receita", v=[120, 140, 151.25])], casas=2)
        for tipo, dados, palavras in [
            ("colunas", colunas, ["Piso", "160", "Maio", "140"]),
            ("linha", linha, ["Receita", "Junho", "projeção", "151,25"]),
        ]:
            d, fonte = dados_figura(dict(tipo=tipo, dados=dados, fonte="Livro mensal"))
            txt = " ".join(resumo(d))
            for palavra in palavras:
                self.assertIn(palavra, txt)
            self.assertIn("Livro mensal", fonte)
        for tipo, dados in [("linha", dict(linha, corte=6)), ("linha", dict(linha, series=[])),
                            ("colunas", dict(colunas, meta=-1))]:
            with self.assertRaises(ValueError):
                dados_figura(dict(tipo=tipo, dados=dados, fonte="Livro mensal"))
