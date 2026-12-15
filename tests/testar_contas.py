"""Verifica a CLI real da calculadora com insumos e fichas fictícios."""

import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "calcular.py"
sys.path.insert(0, str(SCRIPT.parent))
from verificar_entrega import faixa_da_ficha, ler_numeros_fonte

CABECALHO = """
# Cliente fictício

## Números-fonte

| id | dado | valor | unidade | período | dono do número | fonte e data | situação | decisivo | usado em |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
"""


class ContasTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.pasta = Path(tmp.name)
        self.ficha = self.pasta / "Ficha.md"
        self.ficha.write_text(CABECALHO, encoding="utf-8")

    def csv(self, nome, *linhas):
        caminho = self.pasta / nome
        with caminho.open("w", encoding="utf-8", newline="") as arquivo:
            csv.writer(arquivo, delimiter=";").writerows(linhas)
        return caminho

    def json(self, nome, conteudo):
        caminho = self.pasta / nome
        caminho.write_text(json.dumps(conteudo, ensure_ascii=False), encoding="utf-8")
        return caminho

    def cli(self, *args, codigo=0):
        saida = self.pasta / "saida.json"
        saida.unlink(missing_ok=True)
        processo = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), *map(str, args),
             "--ficha", str(self.ficha), "--saida", str(saida), "--data", "30/11/2026"],
            capture_output=True, encoding="utf-8", errors="replace", check=False,
        )
        mensagem = processo.stdout + processo.stderr
        self.assertEqual(processo.returncode, codigo, mensagem)
        if codigo == 0:
            return json.loads(saida.read_text(encoding="utf-8"))
        return mensagem

    def numeros(self, resultado):
        return {linha["dado"]: linha["valor"] for linha in resultado["resultados"]}

    def test_raiz_da_a_taxa_composta_e_recusa_indice_invalido(self):
        from decimal import Decimal
        from calcular import ErroConta, avaliar
        valor = avaliar("(raiz(b / a, 3) - 1) * 100", {"a": Decimal(200), "b": Decimal(300)})
        self.assertAlmostEqual(float(valor), ((300 / 200) ** (1 / 3) - 1) * 100, places=10)
        self.assertEqual(avaliar("raiz(a, 2)", {"a": Decimal(81)}), Decimal(9))
        for formula in ("raiz(a, 0)", "raiz(a, 1.5)", "raiz(a)", "raiz(-a, 2)", "a ** 2"):
            with self.subTest(formula=formula), self.assertRaises(ErroConta):
                avaliar(formula, {"a": Decimal(81)})

    def test_conta_de_dado_direto_publica_cobre_sem_estimativa(self):
        dados = self.json('dados-pesquisa.json', {'dados': [{'id': 'D01', 'valor': '56,72', 'unidade': 'R$'}]})
        conta = {"dado": "Medida direta", "unidade": "R$", "formula": "a",
                 "entradas": {"a": {"valor": "56,72", "unidade": "R$", "origem": "dados-pesquisa.json#D01"}},
                 "cobre": ["medida.recorte"]}
        caminho = self.json('contas.json', {'contas': [conta]})
        resultado, = self.cli(caminho, '--dados', dados)['resultados']
        self.assertEqual(resultado['cobre'], ['medida.recorte'])
        self.assertNotIn('estimativa', resultado)
        conta['entradas']['a']['origem'] = 'premissa: consultor, 30/11/2026'
        self.json('contas.json', {'contas': [conta]})
        self.assertIn('dado direto', self.cli(caminho, codigo=1))

    def test_cobre_direto_exige_usar_a_entrada_e_preservar_sua_unidade(self):
        dados = self.json('dados-pesquisa.json', {'dados': [
            {'id': 'D01', 'valor': '56,72', 'unidade': 'R$ por mês'}]})
        conta = {"dado": "Medida direta", "unidade": "R$ POR MES", "formula": "a",
                 "entradas": {"a": {"valor": "56,72", "unidade": "R$ por mes", "origem": "dados-pesquisa.json#D01"}},
                 "cobre": ["medida.recorte"]}
        caminho = self.json('contas.json', {'contas': [conta]})
        self.assertEqual(self.cli(caminho, '--dados', dados)['resultados'][0]['cobre'], ['medida.recorte'])
        for formula, entrada, unidade in [('42', 'R$ por mês', 'R$ por mês'),
                                          ('a', 'R$ por mês', 'R$ por caixa'),
                                          ('a', 'R$ por caixa', 'R$ por caixa')]:
            with self.subTest(formula=formula, entrada=entrada, unidade=unidade):
                conta.update(formula=formula, unidade=unidade)
                conta['entradas']['a']['unidade'] = entrada
                self.json('contas.json', {'contas': [conta]})
                self.assertIn('dado direto', self.cli(caminho, '--dados', dados, codigo=1))

    def estimativa(self, degrau=3):
        return {'dado': 'Mercado fictício', 'formula': 'a', 'unidade': 'R$', 'decisivo': 'sim',
                'usado_em': 'S2', 'estimativa': {'degrau': degrau, 'teste': 'Conferir uma amostra de compras',
                                               'substitui_quando': 'Chegar gasto observado',
                                               'cobre': ['dinheiro.mercado_recorte']},
                'entradas': {'a': {'valor': '20', 'unidade': 'R$',
                                  'origem': 'premissa: consultoria (proposta), 30/11/2026',
                                  'fundamento': 'Referência pública de uma praça vizinha', 'piso': '10', 'teto': '30'}}}

    def test_premissa_proposta_fica_a_vista_e_so_conferido_confirma(self):
        conta = self.estimativa()
        for estado in ('proposta', 'proposto'):
            with self.subTest(estado=estado):
                conta['entradas']['a']['origem'] = f'premissa: consultoria ({estado}), 30/11/2026'
                r = self.cli(self.json('contas.json', {'contas': [conta]}))['resultados'][0]
                self.assertEqual(r['premissas_propostas'], ['a'])
                self.assertEqual(r['estimativa']['rotulo'], 'estimativa V4')
                self.assertIn('estimativa V4 (degrau 3)', self.ficha_texto())
                self.assertIn('[premissa proposta: a]', self.ficha_texto())
        conta['entradas']['a']['conferido'] = 'Consultor fictício, 30/11/2026'
        r = self.cli(self.json('contas.json', {'contas': [conta]}))['resultados'][0]
        self.assertFalse(r.get('premissas_propostas'))
        self.assertNotIn('[premissa proposta:', r['fonte'])
        self.assertNotIn('[premissa proposta:', self.ficha_texto())

    def test_conta_com_premissa_proposta_sem_bloco_continua_calculando(self):
        conta = self.estimativa()
        del conta['estimativa']
        conta['entradas']['a'].pop('fundamento')
        conta['entradas']['a'].pop('piso')
        conta['entradas']['a'].pop('teto')
        r = self.cli(self.json('contas.json', {'contas': [conta]}))['resultados'][0]
        self.assertEqual(r['valor_num'], '20')
        self.assertEqual(r['premissas_propostas'], ['a'])
        self.assertNotIn('estimativa', r)

    def test_faixa_de_estimativa_recalculada_na_ficha_com_e_sem_premissa_proposta(self):
        conta = self.estimativa()
        conta['formula'] = 'a*1000'
        caminho = self.json('contas.json', {'contas': [conta]})
        self.cli(caminho)
        vigente, = ler_numeros_fonte(self.ficha)
        esperado = ('R$ 10.000,00', 'R$ 30.000,00')
        self.assertIn('[premissa proposta: a]', vigente['fonte e data'])
        self.assertEqual(faixa_da_ficha(vigente), esperado)

        conta['entradas']['a']['conferido'] = 'Equipe de consultoria, 30/11/2026'
        self.cli(self.json('contas.json', {'contas': [conta]}))
        conta['entradas']['a']['valor'] = '25'
        self.cli(self.json('contas.json', {'contas': [conta]}))
        antiga, nova = ler_numeros_fonte(self.ficha)
        self.assertEqual((antiga['situacao'], nova['situacao']), ('substituído', 'vigente'))
        self.assertIn('substituído por N02', antiga['fonte e data'])
        self.assertIn('substitui N01', nova['fonte e data'])
        self.assertEqual(faixa_da_ficha(antiga), esperado)
        self.assertEqual(faixa_da_ficha(nova), esperado)

        conta['entradas']['a'].pop('conferido')
        self.cli(self.json('contas.json', {'contas': [conta]}))
        vigente = next(d for d in ler_numeros_fonte(self.ficha) if d['situacao'] == 'vigente')
        self.assertIn('[premissa proposta: a] · substitui N01', vigente['fonte e data'])
        self.assertEqual(faixa_da_ficha(vigente), esperado)

    def test_leitor_delimita_as_pontas_em_celulas_com_texto_adicional(self):
        for piso, teto in (('R$ 10.000,00', 'R$ 30.000,00'), ('-R$ 1,20 mil', 'R$ 2,80 mil'),
                           ('-2,50%', '3,10%'), ('30', '150')):
            for sufixo in ('', ' · nota da consultoria', ' [premissa proposta: a]', ' (anotação da consulta)'):
                with self.subTest(piso=piso, teto=teto, sufixo=sufixo):
                    fonte = f'Cálculo · estimativa V4 (degrau 3) · faixa: de {piso} a {teto}{sufixo}'
                    self.assertEqual(faixa_da_ficha({'fonte e data': fonte}), (piso, teto))

    def test_estimativa_valida_metodo_estado_fundamento_e_faixa(self):
        casos = []
        c = self.estimativa(2)
        casos.append((c, 'degrau 2 não aceita premissa: use o degrau 3'))
        for campo in ('teste', 'substitui_quando'):
            c = self.estimativa()
            c['estimativa'].pop(campo)
            casos.append((c, 'estimativa de degrau 3 precisa de'))
            c = self.estimativa()
            c['estimativa'][campo] = None
            casos.append((c, 'estimativa de degrau 3 precisa de'))
        c = self.estimativa()
        c['entradas']['a']['origem'] = 'premissa: consultoria, 30/11/2026'
        casos.append((c, 'diga o estado da premissa: (proposta)'))
        c = self.estimativa()
        c['entradas']['a'].pop('fundamento')
        casos.append((c, 'premissa proposta sem `fundamento`'))
        c = self.estimativa()
        c['entradas']['a']['fundamento'] = None
        casos.append((c, 'premissa proposta sem `fundamento`'))
        for campo in ('piso', 'teto'):
            c = self.estimativa()
            c['entradas']['a'].pop(campo)
            casos.append((c, 'premissa proposta sem faixa'))
        c = self.estimativa()
        c['formula'] = 'a+b+c'
        c['entradas'].update(b=deepcopy(c['entradas']['a']), c=deepcopy(c['entradas']['a']))
        casos.append((c, 'mais de 2 premissas propostas'))
        for conta, mensagem in casos:
            with self.subTest(mensagem=mensagem):
                self.assertIn(mensagem, self.cli(self.json('contas.json', {'contas': [conta]}), codigo=1))

    def test_faixa_de_divisao_inclui_cantos_mistos(self):
        conta = self.estimativa()
        conta['formula'] = 'a/b'
        conta['unidade'] = 'razão'
        conta['entradas']['b'] = {'valor': '4', 'unidade': 'R$', 'origem': 'premissa: consultor, 30/11/2026',
                                  'piso': '2', 'teto': '5'}
        del conta['estimativa']
        r = self.cli(self.json('contas.json', {'contas': [conta]}))['resultados'][0]
        self.assertEqual(r['valor_num'], '5')
        self.assertEqual((r['faixa']['piso_num'], r['faixa']['teto_num']), ('2', '15'))
        self.assertIn('de 2 a 15', r['valor_faixa'])
        self.assertIn('faixa: de 2 a 15', r['fonte'])

    def test_faixa_invalida_e_quinta_entrada_sao_recusadas(self):
        for piso, teto in [('21', '30'), ('10', '19')]:
            c = self.estimativa()
            del c['estimativa']
            c['entradas']['a'].update(piso=piso, teto=teto)
            texto = self.cli(self.json('contas.json', {'contas': [c]}), codigo=1)
            self.assertIn("entrada 'a'", texto)
            self.assertIn('piso', texto)
        c = self.estimativa()
        del c['estimativa']
        c['entradas'] = {nome: deepcopy(c['entradas']['a']) for nome in 'abcde'}
        c['formula'] = 'a+b+c+d+e'
        self.assertIn('4 entradas com faixa', self.cli(self.json('contas.json', {'contas': [c]}), codigo=1))

    def test_conta_antiga_preserva_resultado_e_campos(self):
        c = self.estimativa()
        del c['estimativa']
        c['entradas']['a'] = {'valor': '20', 'unidade': 'R$', 'origem': 'premissa: consultor, 30/11/2026'}
        r = self.cli(self.json('contas.json', {'contas': [c]}))['resultados'][0]
        self.assertEqual(r['valor_num'], '20')
        self.assertEqual(r['fonte'], 'Cálculo: a; a = R$ 20,00 (premissa: consultor, 30/11/2026) · 30/11/2026')
        self.assertFalse({'faixa', 'estimativa', 'premissas_propostas'} & r.keys())
        c['entradas']['a']['conferido'] = 'Consultor fictício, 30/11/2026'
        r = self.cli(self.json('contas.json', {'contas': [c]}))['resultados'][0]
        self.assertEqual(set(r['entradas']['a']), {'valor', 'unidade', 'origem'})

    def test_dado_api_exige_valor_no_texto_reaberto(self):
        sys.path.insert(0, str(SCRIPT.parent))
        import coletar_fontes as coletor
        coleta = self.pasta / 'coleta'
        coleta.mkdir()
        url = 'https://example.invalid/base-publica'
        arquivos = coletor.gravar(coleta, 'fonte', url, 'Fonte de teste', '', '2026-11-30', '',
                                  'Valor observado | 25,50 | reais', 25000)
        registro = {'url': url, 'status': 'ok', 'arquivo': arquivos[0], 'partes': arquivos}
        registro['procurar'] = coletor.aplicar_procurar(coleta, registro, [{'id': 'D01', 'termo': '25,50'}])
        self.json('coleta/indice.json', [registro])
        dados = self.json('dados-pesquisa.json', {'dados': [{'id': 'D01', 'valor': '25,50', 'via': 'api',
                                                          'link': url, 'prova': 'normal'}]})
        conta = {'dado': 'Observação de teste', 'formula': 'a', 'unidade': 'R$',
                 'entradas': {'a': {'valor': '25,50', 'unidade': 'R$', 'origem': 'dados-pesquisa.json#D01'}}}
        entrada = self.json('contas.json', {'contas': [conta]})
        self.assertEqual(self.cli(entrada, '--dados', dados, '--coleta', coleta)['resultados'][0]['valor_num'], '25.50')
        (coleta / arquivos[0]).write_text('Texto alterado, valor removido.', encoding='utf-8')
        self.assertIn('não tem mais o valor', self.cli(entrada, '--dados', dados, '--coleta', coleta, codigo=1))

    def ficha_texto(self):
        return self.ficha.read_text(encoding="utf-8")

    def test_foto_do_funil_descreve_distribuicao(self):
        for leads, total in [(1, "4"), (5, "8")]:
            with self.subTest(leads=leads):
                etapas = ["Lead"] * leads + ["Proposta"] * 3
                crm = self.csv("crm.csv", ("ID", "Etapa"), *enumerate(etapas, 1))
                resultado = self.cli("--funil", crm)
                self.assertFalse(any("conversão" in ln["dado"] for ln in resultado["resultados"]))
                self.assertEqual([ln["quantidade"] for ln in resultado["linhas"]], [str(leads), "3"])
                self.assertEqual(resultado["total_exportado"], total)
                self.assertIn(f"| Funil · total exportado | {total} |", self.ficha_texto())
                self.assertIn("| Funil · Proposta | 3 |", self.ficha_texto())
                self.assertNotIn("conversao_da_anterior", resultado["linhas"][1])
                self.assertNotIn("conversão", self.ficha_texto())

    def test_contagens_resumidas_sem_passagens_sao_descritivas(self):
        crm = self.csv("crm.csv", ("Etapa", "Quantidade"), ("Lead", "20"), ("Proposta", "8"), ("Total", "28"))
        resultado = self.cli("--funil", crm)
        self.assertFalse(any("conversão" in ln["dado"] for ln in resultado["resultados"]))
        self.assertEqual(resultado["total_exportado"], "28")
        self.assertEqual([ln["quantidade"] for ln in resultado["linhas"]], ["20", "8"])

    def test_historico_com_ids_repetidos_nao_vira_foto(self):
        historico = self.csv("historico.csv", ("ID da oportunidade", "Etapa"),
                             ("A", "Lead"), ("A", "Proposta"), ("B", "Lead"))
        mensagem = self.cli("--funil", historico, codigo=1)
        self.assertIn("IDs repetidos", mensagem)
        self.assertEqual(self.ficha_texto(), CABECALHO)

    def crm_com_status(self, fora=False, invertido=False):
        linhas = [
            ("ID", "Etapa", "Status"),
            (1, "Lead", "Aberto"),
            (2, "Proposta", "Aberto"),
            (3, "Proposta", "Perdido"),
            (4, "Proposta", "Perdido"),
        ]
        if fora:
            linhas.append((5, "Perdido", "Perdido"))
        if invertido:
            linhas = [(ident, status, etapa) for ident, etapa, status in linhas]
        return self.csv("crm.csv", *linhas)

    def test_status_informa_desfecho_e_nao_substitui_etapa(self):
        for invertido in [False, True]:
            with self.subTest(invertido=invertido):
                resultado = self.cli("--funil", self.crm_com_status(invertido=invertido))
                proposta = resultado["linhas"][1]
                self.assertEqual((proposta["etapa"], proposta["quantidade"]), ("Proposta", "3"))
                self.assertEqual(proposta.get("abertas"), "1")
                self.assertEqual(proposta.get("desfechos"), {"Aberto": "1", "Perdido": "2"})
                self.assertIn("| Funil · Proposta (abertas) | 1 |", self.ficha_texto())
        crm = self.csv("sem-status.csv", ("Etapa",), ("Lead",), ("Proposta",))
        resultado = self.cli("--funil", crm, "--rotulo", "Foto sem desfecho")
        self.assertNotIn("abertas", resultado["linhas"][1])
        self.assertNotIn("desfechos", resultado["linhas"][1])
        self.assertNotIn("Foto sem desfecho · Proposta (abertas)", self.ficha_texto())

    def test_ordem_conserva_fora_do_recorte_e_acumulado_preserva_contagens(self):
        crm = self.crm_com_status(fora=True)
        for args in [(), ("--acumulado",)]:
            with self.subTest(acumulado=bool(args)):
                resultado = self.cli("--funil", crm, "--ordem", "Lead,Proposta", *args)
                self.assertEqual(resultado.get("total_exportado"), "5")
                self.assertEqual(resultado["total_selecionado"], "4")
                self.assertEqual(resultado["fora_da_ordem"], [{"etapa": "Perdido", "quantidade": "1", "quantidade_fmt": "1"}])
                self.assertEqual([ln["quantidade"] for ln in resultado["linhas"]], ["1", "3"])
                acumulado = [ln.get("na_etapa_ou_adiante") for ln in resultado["linhas"]]
                self.assertEqual(acumulado, ["4", "3"] if args else [None, None])
                self.assertEqual(self.numeros(resultado)["Funil · fora da ordem · Perdido"], "1")
                self.assertIn("| Funil · total selecionado | 4 |", self.ficha_texto())
                if args:
                    self.assertEqual(self.numeros(resultado)["Funil · Lead (na etapa ou adiante)"], "4")
                    self.assertIn("4", resultado["populacao_acumulado"])

    def test_acumulado_exige_ordem_e_preserva_ficha_quando_falha(self):
        original = self.ficha_texto()
        mensagem = self.cli("--funil", self.crm_com_status(), "--acumulado", codigo=1)
        self.assertIn("--ordem", mensagem)
        self.assertEqual(self.ficha_texto(), original)

    def test_foto_preserva_numero_homonimo_de_outra_fonte(self):
        outra_fonte = "| N01 | Funil · Proposta | 3 | itens | | CRM | outra-exportacao.csv, contagem por etapa | vigente | sim | S4 |"
        self.ficha.write_text(CABECALHO + outra_fonte + "\n", encoding="utf-8")
        resultado = self.cli("--funil", self.crm_com_status())
        proposta = next(ln for ln in resultado["resultados"] if ln["dado"] == "Funil · Proposta")
        self.assertNotEqual(proposta["id"], "N01")
        self.assertIn(outra_fonte, self.ficha_texto())

    def test_perdas_continuam_contadas_por_motivo(self):
        crm = self.csv("perdas.csv", ("Motivo de perda", "Status"), ("Preço", "Perdido"),
                       ("Preço", "Perdido"), ("Prazo", "Perdido"), ("", "Perdido"))
        resultado = self.cli("--motivos", crm)
        self.assertEqual(self.numeros(resultado)["Motivo de perda · Preço (quantidade)"], "2")
        self.assertEqual(self.numeros(resultado)["Motivo de perda · total"], "3")

    def test_conversao_observada_usa_mesma_safra_com_entradas_rastreadas(self):
        historico = self.csv("safra.csv", ("ID", "Entrou em lead", "Entrou em proposta"),
                             *((n, "2026-10-01", "2026-10-10" if n <= 8 else "") for n in range(1, 21)))
        with historico.open(encoding="utf-8", newline="") as arquivo:
            safra = list(csv.DictReader(arquivo, delimiter=";"))
        ids_lead = {r["ID"] for r in safra if "2026-10-01" <= r["Entrou em lead"] <= "2026-10-31"}
        ids_avanco = {r["ID"] for r in safra if r["ID"] in ids_lead
                      and r["Entrou em lead"] < r["Entrou em proposta"] <= "2026-10-31"}
        self.ficha.write_text(CABECALHO +
            f"| N01 | Entraram em Lead | {len(ids_lead)} | oportunidades | out/2026 | CRM | safra.csv, IDs que entraram em Lead | vigente | não | S4 |\n"
            f"| N02 | Avançaram para Proposta | {len(ids_avanco)} | oportunidades | out/2026 | CRM | safra.csv, IDs da safra com avanço até 31/10 | vigente | não | S4 |\n",
            encoding="utf-8")
        contas = self.json("contas.json", {"contas": [{
            "dado": "Conversão observada Lead → Proposta", "formula": "avancaram / safra * 100", "unidade": "%",
            "periodo": "out/2026", "entradas": {
                "avancaram": {"valor": 8, "unidade": "oportunidades", "origem": "N02"},
                "safra": {"valor": 20, "unidade": "oportunidades", "origem": "N01"},
            },
        }]})
        resultado = self.cli(contas)
        self.assertEqual(self.numeros(resultado)["Conversão observada Lead → Proposta"], "40,0%")
        self.assertRegex(self.ficha_texto(), r"40,0%.*N02.*N01")

    def campanhas_mistas(self, mesmo_canal=False):
        return self.csv("midia.csv", ("Campanha", "Canal", "Gasto", "Resultados", "Tipo de resultado"),
                        ("A", "Meta", 100, 10, "lead"),
                        ("B", "Meta" if mesmo_canal else "Google", 100, 1, "compra atribuída"))

    def eventos(self, resultado):
        return {(canal["canal"], evento["tipo_resultado"]): evento
                for canal in resultado["por_canal"] for evento in canal.get("por_evento", [])}

    def test_midia_separa_eventos_em_canais_iguais_e_diferentes(self):
        for mesmo_canal in [False, True]:
            with self.subTest(mesmo_canal=mesmo_canal):
                resultado = self.cli("--midia", self.campanhas_mistas(mesmo_canal), "--por-campanha")
                numeros = self.numeros(resultado)
                eventos = self.eventos(resultado)
                self.assertEqual(numeros["Mídia · gasto total"], "R$ 200,00")
                self.assertNotIn("Mídia · resultados totais", numeros)
                self.assertNotIn("Mídia · custo por resultado total", numeros)
                self.assertNotIn("R$ 18,18", self.ficha_texto())
                self.assertIn(("Meta", "lead"), eventos)
                self.assertEqual(eventos[("Meta", "lead")]["custo_por_resultado_fmt"], "R$ 10,00")
                canal_compra = "Meta" if mesmo_canal else "Google"
                self.assertEqual(eventos[(canal_compra, "compra atribuída")]["custo_por_resultado_fmt"], "R$ 100,00")
                self.assertIn("| Mídia · Meta · custo por lead | R$ 10,00 |", self.ficha_texto())
                self.assertIn(f"| Mídia · {canal_compra} · custo por compra atribuída | R$ 100,00 |", self.ficha_texto())
                if mesmo_canal:
                    meta = resultado["por_canal"][0]
                    self.assertEqual(meta["gasto_fmt"], "R$ 200,00")
                    self.assertNotIn("custo_por_resultado_fmt", meta)

    def test_midia_sem_tipo_aceita_unidade_documentada_e_sinaliza_canal_ambiguo(self):
        midia = self.csv("midia.csv", ("Campanha", "Canal", "Gasto", "Resultados"),
                         ("A", "Meta", 100, 10), ("B", "Meta", 100, 1), ("C", "Google", 100, 2))
        resultado = self.cli("--midia", midia, "--unidade-resultado-canal", "Google=compra atribuída", "--por-campanha")
        self.assertEqual(resultado["gasto_total"], "R$ 300,00")
        canais = {c["canal"]: c for c in resultado["por_canal"]}
        self.assertEqual(canais["Meta"]["gasto_fmt"], "R$ 200,00")
        self.assertEqual(canais["Meta"]["por_evento"], [])
        self.assertNotIn("resultados_fmt", canais["Meta"])
        self.assertEqual(self.eventos(resultado)[("Google", "compra atribuída")]["custo_por_resultado_fmt"], "R$ 50,00")
        self.assertTrue(any("Meta" in aviso and "tipo" in aviso for aviso in resultado["avisos"]))
        self.assertNotIn("Mídia · Meta · custo por", self.ficha_texto())

    def test_midia_consolida_compras_comparaveis(self):
        midia = self.csv("midia.csv", ("Campanha", "Gasto", "Resultados", "Tipo de resultado", "Definição do evento", "Janela de atribuição"),
                         ("A", 100, 10, "compra atribuída", "pedido pago único", "7 dias clique"),
                         ("B", 50, 5, "compra atribuída", "pedido pago único", "7 dias clique"))
        resultado = self.cli("--midia", midia, "--canal", "Meta")
        eventos = self.eventos(resultado)
        self.assertIn(("Meta", "compra atribuída"), eventos)
        evento = eventos[("Meta", "compra atribuída")]
        self.assertEqual((evento["gasto_fmt"], evento["resultados_fmt"], evento["custo_por_resultado_fmt"]), ("R$ 150,00", "15", "R$ 10,00"))
        self.assertIn("| Mídia · Meta · custo por compra atribuída", self.ficha_texto())

    def test_janelas_diferentes_impedem_consolidacao_do_mesmo_evento(self):
        midia = self.csv("midia.csv", ("Campanha", "Gasto", "Resultados", "Tipo de resultado", "Janela de atribuição"),
                         ("A", 100, 10, "lead", "7 dias clique"),
                         ("B", 100, 1, "lead", "1 dia clique"))
        resultado = self.cli("--midia", midia, "--canal", "Meta")
        por_evento = resultado["por_canal"][0].get("por_evento", [])
        self.assertEqual(sorted(e["resultados_fmt"] for e in por_evento), ["1", "10"])
        self.assertNotIn("custo_por_resultado_fmt", resultado["por_canal"][0])

    def test_canais_so_consolidam_eventos_equivalentes_apos_confirmacao(self):
        midia = self.csv("midia.csv", ("Campanha", "Canal", "Gasto", "Resultados", "Tipo de resultado"),
                         ("A", "Meta", 100, 10, "compra atribuída"),
                         ("B", "Google", 50, 5, "compra atribuída"))
        resultado = self.cli("--midia", midia)
        self.assertEqual(resultado.get("por_evento"), [])
        resultado = self.cli("--midia", midia, "--consolidar-canais")
        compra = resultado["por_evento"][0]
        self.assertEqual((compra["resultados_fmt"], compra["custo_por_resultado_fmt"]), ("15", "R$ 10,00"))

    def test_vazio_nao_vira_zero_e_invalida_denominador_do_recorte(self):
        midia = self.csv("midia.csv", ("Campanha", "Gasto", "Resultados"), ("A", 100, ""), ("B", 50, 0))
        resultado = self.cli("--midia", midia, "--canal", "Meta", "--unidade-resultado", "compra atribuída", "--por-campanha")
        campanhas = {c["campanha"]: c for c in resultado["por_campanha"]}
        self.assertIsNone(campanhas["A"].get("resultados_fmt"))
        self.assertEqual(campanhas["B"].get("resultados_fmt"), "0")
        eventos = self.eventos(resultado)
        self.assertIn(("Meta", "compra atribuída"), eventos)
        evento = eventos[("Meta", "compra atribuída")]
        self.assertIsNone(evento.get("resultados_fmt"))
        self.assertIsNone(evento.get("custo_por_resultado_fmt"))
        self.assertEqual(evento["resultados_observados_fmt"], "0")

    def test_gasto_repetido_comprovado_so_entra_uma_vez(self):
        for atribuido in [False, True]:
            with self.subTest(atribuido=atribuido):
                midia = self.csv("midia.csv", ("Campanha", "Gasto", "Resultados", "Tipo de resultado", "Escopo de gasto", "Gasto do evento"),
                                 ("A", 100, 10, "lead", "campanha", 60 if atribuido else ""),
                                 ("A", 100, 1, "compra atribuída", "campanha", 40 if atribuido else ""))
                resultado = self.cli("--midia", midia, "--canal", "Meta", "--por-campanha")
                self.assertEqual(resultado["gasto_total"], "R$ 100,00")
                self.assertEqual(len(resultado["por_campanha"]), 1)
                self.assertEqual(resultado["por_campanha"][0]["gasto_fmt"], "R$ 100,00")
                lead = self.eventos(resultado)[("Meta", "lead")]
                self.assertEqual(lead.get("custo_por_resultado_fmt"), "R$ 6,00" if atribuido else None)
                compra = self.eventos(resultado)[("Meta", "compra atribuída")]
                self.assertEqual(compra.get("custo_por_resultado_fmt"), "R$ 40,00" if atribuido else None)

    def test_gasto_identico_por_evento_exige_confirmacao_do_denominador(self):
        midia = self.csv("midia.csv", ("Campanha", "Gasto", "Resultados", "Tipo de resultado"),
                         ("A", 100, 10, "lead"), ("A", 100, 1, "compra atribuída"))
        resultado = self.cli("--midia", midia, "--canal", "Meta")
        self.assertEqual(resultado["gasto_total"], "R$ 200,00")
        for evento in self.eventos(resultado).values():
            self.assertIsNone(evento["custo_por_resultado_fmt"])
        self.assertTrue(any("gasto" in aviso and "repetido" in aviso for aviso in resultado["avisos"]))
        self.assertNotIn("Mídia · Meta · % do investimento", self.numeros(resultado))

    def test_legados_incompativeis_sao_identificados_pela_origem_e_retirados_sem_apagar_id(self):
        outra_fonte = "| N12 | Funil · conversão Lead → Proposta | 31,0% | % | nov/2026 | CRM | histórico-verificado.csv, IDs com avanço | vigente | sim | S4 |"
        self.ficha.write_text(CABECALHO +
            "| N08 | Foto · conversão Lead → Proposta | 300,0% | % | nov/2026 | CRM | Cálculo: q1 / q0 * 100; q0 = 1 (crm.csv, contagem por etapa); q1 = 3 (crm.csv, contagem por etapa) · 29/11/2026 | vigente | sim | S4 · tela 6 |\n"
            "| N09 | Campanhas · resultados totais | 11 | resultados | nov/2026 | Meta | Cálculo: v; v = 11 (midia.csv, colunas de gasto e resultados) · 29/11/2026 | vigente | sim | S3 · forecast |\n"
            "| N10 | Campanhas · custo por resultado total | R$ 18,18 | R$ | nov/2026 | Meta | Cálculo: g / r; g = R$ 200,00 (midia.csv, colunas de gasto e resultados) · 29/11/2026 | vigente | sim | S3 · forecast |\n"
            "| N11 | Campanhas · Meta · custo por resultado | R$ 18,18 | R$ | nov/2026 | Meta | Cálculo: g / r; g = R$ 200,00 (midia.csv, colunas de gasto e resultados) · 29/11/2026 | vigente | sim | S3 · tela 6 |\n"
            + outra_fonte + "\n",
            encoding="utf-8")
        funil_args = ("--funil", self.crm_com_status())
        midia_args = ("--midia", self.campanhas_mistas(mesmo_canal=True))
        funil = self.cli(*funil_args)
        midia = self.cli(*midia_args)
        self.assertTrue(any("N08" in aviso and "S4 · tela 6" in aviso for aviso in funil["avisos"]))
        for id_antigo in ["N09", "N10", "N11"]:
            self.assertTrue(any(id_antigo in aviso and "S3" in aviso for aviso in midia["avisos"]))
        for id_antigo in ["N08", "N09", "N10", "N11"]:
            self.assertRegex(self.ficha_texto(), rf"(?m)^\| {id_antigo} \|.*\| substituído \|")
        self.assertIn(outra_fonte, self.ficha_texto())
        primeira = self.ficha_texto()
        novo_funil = self.cli(*funil_args)
        nova_midia = self.cli(*midia_args)
        self.assertEqual(self.ficha_texto(), primeira)
        for antes, depois in [(funil, novo_funil), (midia, nova_midia)]:
            self.assertEqual([r["id"] for r in antes["resultados"]], [r["id"] for r in depois["resultados"]])
            self.assertEqual(antes["avisos"], depois["avisos"])

    def teto(self, contribuicao, reserva, investimento):
        return self.json("teto.json", {
            campo: {"valor": valor, "unidade": "R$", "origem": "premissa: consultoria (confirmada), 30/11/2026"}
            for campo, valor in [("contribuicao_antes_da_midia", contribuicao), ("reserva_por_pedido", reserva),
                                 ("investimento_adicional", investimento)]
        })

    def test_teto_de_aquisicao_e_primeiros_pedidos_incrementais(self):
        for investimento, pedidos in [(3000, "100"), (3001, "101")]:
            with self.subTest(investimento=investimento):
                resultado = self.cli("--teto-aquisicao", self.teto(50, 20, investimento))
                numeros = self.numeros(resultado)
                self.assertEqual(numeros["Teto de aquisição por primeiro pedido"], "R$ 30,00")
                self.assertEqual(numeros["Primeiros pedidos incrementais necessários"], pedidos)
                self.assertIn(f"| Primeiros pedidos incrementais necessários | {pedidos} |", self.ficha_texto())
                self.assertIn("increment", resultado["condicao_de_uso"])

    def test_teto_sem_margem_ou_reserva_sustentada_nao_recomenda_escala(self):
        resultado = self.cli("--teto-aquisicao", self.teto(20, 20, 3000))
        self.assertEqual(self.numeros(resultado)["Teto de aquisição por primeiro pedido"], "R$ 0,00")
        self.assertNotIn("Primeiros pedidos incrementais necessários", self.numeros(resultado))
        self.assertTrue(any("teto" in aviso and "positivo" in aviso for aviso in resultado["avisos"]))
        mensagem = self.cli("--teto-aquisicao", self.teto(50, None, 3000), codigo=1)
        self.assertIn("reserva_por_pedido", mensagem)
        self.assertNotIn("Primeiros pedidos incrementais necessários", self.ficha_texto())

    def test_recalculo_com_teto_zero_retira_meta_de_pedidos_anterior(self):
        positivo = self.cli("--teto-aquisicao", self.teto(50, 20, 3000))
        pedidos = next(ln for ln in positivo["resultados"] if ln["unidade"] == "primeiros pedidos incrementais")
        resultado = self.cli("--teto-aquisicao", self.teto(20, 20, 3000))
        self.assertTrue(any(pedidos["id"] in aviso for aviso in resultado["avisos"]))
        self.assertRegex(self.ficha_texto(), rf"(?m)^\| {pedidos['id']} \|.*\| substituído \|")


if __name__ == "__main__":
    unittest.main(verbosity=2)
