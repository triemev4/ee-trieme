"""Exercita o fluxo público por CLI usando somente clientes inteiramente fictícios."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile


RAIZ = Path(__file__).resolve().parents[1]
MERCADO = "pocket-mercado"
OFERTA = "pocket-oferta"
LP = "pocket-lp"
PLANO = "pocket-acompanhamento"
FINAL = "pocket-final"
DATA = "2026-11-30"


class Modalidades(unittest.TestCase):
    def setUp(self):
        temporario = tempfile.TemporaryDirectory()
        self.addCleanup(temporario.cleanup)
        self.raiz = Path(temporario.name) / "EE"
        self.clientes = self.raiz / "Clientes"
        self.clientes.mkdir(parents=True)
        (self.raiz / "CLAUDE.md").write_text("# EE fictícia\n", encoding="utf-8")
        self.indice = self.clientes / "Clientes.md"
        self.indice.write_text(
            "# Clientes\n\n| N | Cliente | Formato | Etapa | Próxima data | Ficha |\n"
            "|---|---|---|---|---|---|\n", encoding="utf-8",
        )

    def cli(self, *args, codigo=0):
        resultado = subprocess.run(
            [sys.executable, "-B", str(RAIZ / "scripts/fluxo_pocket.py"), *map(str, args)],
            capture_output=True, text=True, encoding="utf-8", check=False,
        )
        self.assertEqual(resultado.returncode, codigo, resultado.stdout + resultado.stderr)
        return json.loads(resultado.stdout)

    def json_entrada(self, dados):
        arquivo = self.raiz.parent / "entrada.json"
        arquivo.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
        return arquivo

    def cadastrar(self, modalidade, nome):
        saida = self.cli("cadastrar", self.raiz, nome, "--modalidade", modalidade, "--confirmada", "--data", DATA)
        return Path(saida["ficha"])

    def contrato(self, ficha, lp="fora-do-escopo", docx=False, modalidade="pocket", **extras):
        return self.cli("contrato", ficha, self.json_entrada({
            "modalidade_ee": modalidade, "fonte": "Contrato fictício assinado, cláusula 2",
            "lp": lp, "docx": docx, "data": DATA, "dono": "Closer", "prazo": "2026-12-01",
            "itens": ["Resumo executivo", *(["DOCX"] if docx else []), *([lp] if lp != "fora-do-escopo" else [])],
            **extras,
        }))

    def iniciar_pocket(self, lp="fora-do-escopo", docx=False, **contrato):
        ficha = self.cadastrar("pocket", "Oficina Nuvem")
        self.contrato(ficha, lp, docx, **contrato)
        self.cli("kickoff", ficha, self.json_entrada({
            "data": DATA, "fonte": "Kickoff fictício, 02:30", "formato": "Inside Sales",
            "foco": "Pequenas oficinas", "objetivo": "Mais pedidos com capacidade disponível",
            "responsavel": "Direção", "evento_critico": "Feira em 15/12", "evidencia": "Call 04:12",
        }))
        return ficha

    def revisar(self, ficha, etapa, cliente, **extras):
        return self.cli("revisar", ficha, etapa, self.json_entrada({
            "cliente": cliente, "interno": {"roteiro": "SENTINELA-ROTEIRO-INTERNO"},
            **extras,
        }))

    def aprovar(self, ficha, etapa, revisao=1):
        self.cli("validar", ficha, etapa, revisao)
        return self.cli("aprovar", ficha, etapa, revisao, "--por", "Consultor fictício", "--data", DATA)

    def mercado_oferta(self, ficha):
        self.revisar(ficha, MERCADO, {
            "decisao": "Priorizar pequenas oficinas", "publico": "Oficinas independentes",
            "quem_decide": "Dono da oficina", "objecao": "Prazo de entrega",
            "evidencia": "Dois pedidos fictícios em novembro, enviados pela Direção",
            "alcance": "Indício de demanda nesta carteira", "condicao_revisao": "Conferir os próximos pedidos",
        })
        self.aprovar(ficha, MERCADO)
        return self.oferta(ficha)

    def oferta(self, ficha, oferta="Reposição em 48 horas"):
        return self.revisar(ficha, OFERTA, {
            "oferta": oferta, "publico": "Oficinas independentes",
            "promessa": "Consultar disponibilidade antes de fechar", "diferencial": "Estoque local",
            "argumento": "Reduzir espera da reposição", "evidencia": "Direção, lista de estoque em 30/11",
            "alcance": "Somente itens da lista", "hipotese": "Prazo pesa mais que preço",
            "teste": "Comparar motivos dos últimos ganhos e perdidos",
            "medida": "Motivo registrado em cada negociação", "criterio": "Separar prazo e preço",
            "responsavel": "Comercial", "prazo": "10/12",
        })

    def plano(self, ficha, **extras):
        return self.revisar(ficha, PLANO, {
            "prioridade": "Ouvir compradores elegíveis", "acao": "Registrar motivo das perdas",
            "responsavel": "Comercial", "prazo": "15/12", "cadencia": "Conferência semanal",
            "sinal": "Reunião qualificada realizada", "fonte_medida": "CRM, campo de presença",
            "criterio_revisao": "Se o prazo predominar, testar a oferta nos próximos contatos",
            **extras,
        })

    def test_confirma_cada_cadastro_e_reabre_os_dois_sem_misturar_formato(self):
        saida = self.cli("cadastrar", self.raiz, "Oficina Nuvem", "--modalidade", "pocket")
        self.assertEqual(saida["acao"], "confirmar-modalidade")
        self.assertEqual(list(self.clientes.iterdir()), [self.indice])
        pocket = self.iniciar_pocket()
        normal = self.cadastrar("normal", "Roda Clara")
        self.assertIn("modalidade_ee: normal", normal.read_text(encoding="utf-8"))
        self.assertTrue((normal.parent / "1. Kick-Off/_fonte/conteudo.json").is_file())
        self.assertFalse((normal.parent / "Pocket").exists())
        self.assertIn("formato: Inside Sales", pocket.read_text(encoding="utf-8"))
        self.assertNotIn("3 criativos", pocket.read_text(encoding="utf-8"))
        self.assertFalse((pocket.parent / "4. Diagnóstico Comercial").exists())
        self.assertEqual(self.cli("status", pocket)["proxima_etapa"], MERCADO)
        self.assertEqual(self.cli("status", normal)["proxima_etapa"], "passagem-venda")
        self.assertEqual(self.cli("rota", normal, "diagnostico-marketing")["acao"], "normal")

    def test_cadastros_concorrentes_preservam_numeros_e_indice(self):
        processos = [
            subprocess.Popen([sys.executable, "-B", str(RAIZ / "scripts/fluxo_pocket.py"),
                              "cadastrar", str(self.raiz), f"Oficina {i}", "--modalidade", modalidade, "--confirmada"],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")
            for i, modalidade in enumerate(("normal", "pocket") * 3)
        ]
        for processo in processos:
            stdout, stderr = processo.communicate()
            self.assertEqual(processo.returncode, 0, stdout + stderr)
        numeros = sorted(int(p.name.split(".")[0]) for p in self.clientes.iterdir() if p.is_dir())
        self.assertEqual(numeros, [1, 2, 3, 4, 5, 6])
        self.assertEqual(self.indice.read_text(encoding="utf-8").count("[Ficha]"), 6)

    def test_legado_consulta_sem_editar_e_preserva_fontes_quando_confirma(self):
        ficha = self.clientes / "Legado.md"
        original = (
            "---\ncliente: Legado\netapa: Semana 3\nformato: Inside Sales\n---\n"
            "## Status\n- [x] Semana 2 feita\n- [ ] Semana 3 · Diagnóstico de Marketing\n"
            "## Contrato\nLinha já conferida\n## Números-fonte\nNF-001 | 52\n"
        )
        ficha.write_text(original, encoding="utf-8")
        arquivo = ficha.parent / "Entrega S2.html"
        arquivo.write_text("Material antigo", encoding="utf-8")
        self.assertEqual(self.cli("status", ficha)["proxima_etapa"], "diagnostico-marketing")
        self.assertEqual(self.cli("rota", ficha, "diagnostico-marketing")["acao"], "confirmar-modalidade")
        self.assertEqual(ficha.read_text(encoding="utf-8"), original)
        self.cli("definir-modalidade", ficha, "normal", "--confirmada")
        self.assertEqual(ficha.read_text(encoding="utf-8").replace("modalidade_ee: normal\n", ""), original)
        self.assertEqual(arquivo.read_text(encoding="utf-8"), "Material antigo")
        self.assertEqual(self.cli("rota", ficha, "diagnostico-marketing")["acao"], "normal")
        self.cli("definir-modalidade", ficha, "pocket", "--confirmada", codigo=1)

    def test_comando_direto_rota_pocket_sem_gerar_pastas_da_normal(self):
        ficha = self.iniciar_pocket()
        for comando, fase in {
            "/ee-trieme:landing-page": LP, "diagnostico-marketing": OFERTA, "plano-final": PLANO,
            "diagnostico-comercial": PLANO, "mesa-cliente": MERCADO, "ensaio-cliente": MERCADO,
            "kick-off": "pocket-kickoff", "pesquisa-mercado": MERCADO, "encerramento": "pocket-encerramento",
        }.items():
            with self.subTest(comando=comando):
                rota = self.cli("rota", ficha, comando)
                self.assertEqual(rota["etapa"], fase)
                self.assertEqual(rota["modalidade_ee"], "pocket")
        self.assertEqual(sorted(p.name for p in ficha.parent.glob("[1-5].*")), [])
        self.assertEqual(list((ficha.parent / "Pocket" / "Entregaveis").iterdir()), [])

    def test_contrato_divergente_devolve_ao_closer_sem_habilitar_producao(self):
        ficha = self.cadastrar("pocket", "Oficina Nuvem")
        self.assertEqual(self.contrato(ficha, modalidade="normal", lp="producao")["acao"], "consultar-closer")
        self.assertEqual(self.cli("status", ficha)["proxima_etapa"], "passagem-venda")
        self.assertIn("Closer", ficha.read_text(encoding="utf-8"))
        self.assertEqual(self.contrato(ficha, lp="producao")["acao"], "consultar-closer")
        saida = self.contrato(ficha, lp="producao", resolucao="Aditivo fictício de 30/11, linha 2")
        self.assertEqual(saida["proxima_etapa"], "pocket-kickoff")

    def test_plano_final_reabre_para_consolidar_depois_do_acompanhamento(self):
        ficha = self.iniciar_pocket()
        self.mercado_oferta(ficha)
        self.aprovar(ficha, OFERTA)
        self.plano(ficha)
        self.aprovar(ficha, PLANO)

        rota = self.cli("rota", ficha, "/ee-trieme:plano-final")
        self.assertEqual(rota["etapa"], FINAL)
        self.assertEqual(rota["proxima_etapa"], FINAL)

    def test_retoma_apos_mercado_e_mudanca_de_oferta_sinaliza_dependencias(self):
        ficha = self.iniciar_pocket()
        self.mercado_oferta(ficha)
        self.assertEqual(self.cli("status", ficha)["proxima_etapa"], OFERTA)
        self.aprovar(ficha, OFERTA)
        self.assertEqual(self.cli("status", ficha)["proxima_etapa"], PLANO)
        self.plano(ficha)
        self.aprovar(ficha, PLANO)
        self.oferta(ficha, "Reposição agendada")
        self.aprovar(ficha, OFERTA, 2)
        etapas = self.cli("status", ficha)["etapas"]
        self.assertEqual(etapas[MERCADO]["status"], "aprovado")
        self.assertEqual(etapas[LP]["status"], "inaplicavel")
        self.assertEqual(etapas[PLANO]["status"], "revisao-necessaria")
        self.assertTrue((ficha.parent / "Pocket/_fonte/pocket-oferta/r001.json").is_file())

    def test_conferencia_lp_valida_evidencia_e_nao_promove_inspecao_sem_acesso(self):
        ficha = self.iniciar_pocket("conferencia")
        self.mercado_oferta(ficha)
        self.aprovar(ficha, OFERTA)
        registro = {
            "versao": 1, "modalidade_ee": "pocket", "tipo": "conferencia", "status": "pendente",
            "contrato": "Contrato fictício assinado, cláusula 2", "limitacao": "Página restrita; solicitar captura",
        }
        self.revisar(ficha, LP, {}, registro_lp=registro)
        self.cli("validar", ficha, LP, 1)
        self.cli("aprovar", ficha, LP, 1, "--por", "Consultor", "--data", DATA, codigo=1)
        self.plano(ficha, condicao_lp="A ação de registro pode ocorrer; correção da página espera acesso")
        self.aprovar(ficha, PLANO)
        self.cli("consolidar", ficha, codigo=1)
        registro.update({
            "status": "concluida", "pagina": {"url": "https://example.com/oficina", "revisao": "r1"},
            "data": DATA, "alcance": "Versão móvel, sem enviar formulário",
            "oferta": "Reposição em 48 horas", "cta": "Pedir orçamento",
            "evidencia": "CTA fora da primeira tela na captura 390 × 844",
            "primeira_correcao": "Exibir Pedir orçamento logo após a promessa",
            "observacao": {"origem": "inspecao_tecnica", "tarefa": "Descobrir como pedir orçamento",
                           "friccao": "CTA abaixo de três blocos", "consequencia": "Atraso para localizar a ação",
                           "mudanca": "Levar CTA ao topo"},
        })
        self.revisar(ficha, LP, {}, registro_lp=registro)
        self.aprovar(ficha, LP, 2)
        self.assertEqual(self.cli("status", ficha)["etapas"][LP]["status"], "aprovado")

    def test_briefing_contratado_tem_peca_e_aceite_proprios(self):
        ficha = self.iniciar_pocket("briefing")
        self.mercado_oferta(ficha)
        self.aprovar(ficha, OFERTA)
        self.revisar(ficha, LP, {
            "objetivo": "Receber pedidos qualificados", "publico": "Oficinas independentes",
            "oferta": "Reposição em 48 horas", "cta": "Pedir orçamento", "prova": "Lista de estoque",
            "objecao": "Disponibilidade real", "medicao": "Pedidos com identificação da oferta",
            "criterio_aceite": "Comprador consegue identificar preço sob consulta e pedir orçamento",
        })
        saida = self.aprovar(ficha, LP)
        arquivo = ficha.parent / "Pocket/Entregaveis/Briefing LP Pocket - Oficina Nuvem.html"
        self.assertIn("Pedir orçamento", arquivo.read_text(encoding="utf-8"))
        self.assertIn("Comprador consegue", arquivo.read_text(encoding="utf-8"))
        self.assertEqual(saida["etapas"][LP]["status"], "aprovado")
        self.plano(ficha)
        self.aprovar(ficha, PLANO)
        arquivo.write_text("<p>Peça editada sem aceite</p>", encoding="utf-8")
        self.cli("consolidar", ficha, codigo=1)

    def preparar_producao_lp(self):
        ficha = self.iniciar_pocket("producao", resolucao="Aditivo fictício de 30/11, linha 2")
        self.mercado_oferta(ficha)
        self.aprovar(ficha, OFERTA)
        entrega = ficha.parent / "Pocket/Entregaveis"
        html = entrega / "landing-page-oficina.html"
        html.write_text(
            '<html lang="pt-BR"><head><meta name="viewport" content="width=device-width">'
            '<link rel="stylesheet" href="pagina.css"></head><body>'
            '<h1>Reposição em 48 horas</h1><a href="#orcamento">Pedir orçamento</a>'
            '<section id="orcamento">Consulte a disponibilidade</section></body></html>', encoding="utf-8",
        )
        css = entrega / "pagina.css"
        css.write_text("body { color: #111; }", encoding="utf-8")
        registro = {
            "versao": 1, "modalidade_ee": "pocket", "tipo": "producao", "status": "concluida",
            "contrato": "Contrato fictício assinado, cláusula 2",
            "arquivo": html.relative_to(ficha.parent).as_posix(),
        }
        return ficha, html, css, registro

    def gerar_comprovante_lp(self, ficha, html):
        copy = self.json_entrada({
            "versao": 1, "cta": {"texto": "Pedir orçamento", "destino": "#orcamento"},
            "textos": [{"id": "oferta", "texto": "Reposição em 48 horas"}],
        })
        comprovante = ficha.parent / "Pocket/_fonte/conferencia.json"
        copy_local = comprovante.with_name("copy.json")
        copy_local.write_bytes(copy.read_bytes())
        resultado = subprocess.run(
            [sys.executable, "-B", str(RAIZ / "scripts/conferir_landing_page.py"), "verificar", str(html),
             "--copy", str(copy_local), "--comprovante", str(comprovante)],
            capture_output=True, text=True, encoding="utf-8", check=False,
        )
        self.assertEqual(resultado.returncode, 0, resultado.stdout + resultado.stderr)
        return {"arquivo": comprovante.relative_to(ficha.parent).as_posix(),
                "sha256": json.loads(resultado.stdout)["comprovante_sha256"]}

    def test_producao_pocket_exige_comprovante_da_peca_registrada(self):
        ficha, html, _, registro = self.preparar_producao_lp()
        self.revisar(ficha, LP, {}, registro_lp=registro)
        self.cli("validar", ficha, LP, 1, codigo=1)
        outra_peca = html.with_name("outra-revisao.html")
        outra_peca.write_bytes(html.read_bytes())
        registro["comprovante"] = self.gerar_comprovante_lp(ficha, outra_peca)
        self.revisar(ficha, LP, {}, registro_lp=registro)
        self.cli("validar", ficha, LP, 2, codigo=1)

    def test_producao_pocket_reconfere_recurso_da_lp_no_aceite_e_na_consolidacao(self):
        ficha, html, css, registro = self.preparar_producao_lp()
        registro["comprovante"] = self.gerar_comprovante_lp(ficha, html)
        self.revisar(ficha, LP, {}, registro_lp=registro)
        self.cli("validar", ficha, LP, 1)
        css_original = css.read_bytes()
        css.write_text("body { color: #333; }", encoding="utf-8")
        self.cli("aprovar", ficha, LP, 1, "--por", "Consultor fictício", "--data", DATA, codigo=1)
        css.write_bytes(css_original)
        self.aprovar(ficha, LP)
        self.plano(ficha)
        self.aprovar(ficha, PLANO)
        css.write_text("body { color: #333; }", encoding="utf-8")
        self.cli("consolidar", ficha, codigo=1)
        css.write_bytes(css_original)
        self.cli("consolidar", ficha)

    def test_consolidacao_recupera_falha_e_exclui_roteiro_do_html_e_docx(self):
        ficha = self.iniciar_pocket(docx=True)
        self.mercado_oferta(ficha)
        self.aprovar(ficha, OFERTA)
        self.plano(ficha)
        self.aprovar(ficha, PLANO)
        pasta = ficha.parent / "Pocket/Entregaveis"
        pasta.rename(pasta.with_name("temporario"))
        pasta.write_text("Indisponível", encoding="utf-8")
        self.cli("consolidar", ficha, codigo=1)
        self.assertEqual(self.cli("status", ficha)["proxima_etapa"], FINAL)
        pasta.unlink()
        pasta.with_name("temporario").rename(pasta)
        primeira = self.cli("consolidar", ficha)
        segunda = self.cli("consolidar", ficha)
        self.assertEqual(primeira["revisao"], segunda["revisao"])
        self.assertEqual(primeira["revisao"], 1)
        html, docx = Path(segunda["html"]), Path(segunda["docx"])
        self.assertIn("Registrar motivo das perdas", html.read_text(encoding="utf-8"))
        self.assertNotIn("SENTINELA-ROTEIRO-INTERNO", html.read_text(encoding="utf-8"))
        with ZipFile(docx) as z:
            xml = z.read("word/document.xml").decode()
            self.assertIn("Registrar motivo das perdas", xml)
            self.assertNotIn("SENTINELA-ROTEIRO-INTERNO", xml)
        self.assertEqual(self.cli("verificar", ficha, html)["erros"], [])
        self.aprovar(ficha, FINAL)
        self.assertEqual(self.cli("status", ficha)["proxima_etapa"], "pocket-encerramento")
        self.assertEqual(len(list(pasta.glob("*.html"))), 1)
        self.assertEqual(len(list(pasta.glob("*.docx"))), 1)
        html.write_text("<html>mudou depois do aceite</html>", encoding="utf-8")
        self.cli("verificar", ficha, html, codigo=1)

    def test_fechamento_simulado_nao_registra_envio_real_e_calcula_dia_31(self):
        ficha = self.iniciar_pocket()
        self.mercado_oferta(ficha)
        self.aprovar(ficha, OFERTA)
        self.plano(ficha)
        self.aprovar(ficha, PLANO)
        self.cli("consolidar", ficha)
        self.cli("aprovar", ficha, FINAL, 1, "--por", "Consultor fictício", "--data", DATA)
        dados = {
            "modo": "simulacao", "data": DATA, "data_marco": "2026-12-03",
            "por": "Consultor fictício", "executar": "em-negociacao",
            "mensagem": "Resumo revisado na simulação.", "retrospectiva": "Conservar a condição da oferta.",
            "itens": [{"item": "Resumo executivo", "status": "simulado"}],
        }
        saida = self.cli("encerrar", ficha, self.json_entrada(dados))
        self.assertEqual(saida["dia_31"], "2027-01-03")
        self.assertIn("simulação", saida["etapa"])
        self.assertNotIn("enviado em", ficha.read_text(encoding="utf-8"))
        self.assertTrue(Path(saida["comprovante"]).is_file())
        self.cli("encerrar", ficha, self.json_entrada({**dados, "modo": "real"}), codigo=1)

    def test_revisao_aprovada_nao_pode_ser_revalidada_com_hash_diferente(self):
        ficha = self.iniciar_pocket()
        self.mercado_oferta(ficha)
        arquivo = ficha.parent / "Pocket/_fonte/pocket-mercado/r001.json"
        dado = json.loads(arquivo.read_text(encoding="utf-8"))
        dado["cliente"]["decisao"] = "Outro mercado"
        arquivo.write_text(json.dumps(dado), encoding="utf-8")
        self.cli("validar", ficha, MERCADO, 1, codigo=1)

    def test_retomada_valida_o_resumo_cuja_gravacao_foi_interrompida(self):
        ficha = self.iniciar_pocket()
        self.mercado_oferta(ficha)
        self.aprovar(ficha, OFERTA)
        self.plano(ficha)
        self.aprovar(ficha, PLANO)
        self.cli("consolidar", ficha)
        documento = ficha.read_text(encoding="utf-8")
        ficha.write_text(documento.replace('"status": "validado"', '"status": "rascunho"', 1), encoding="utf-8")
        saida = self.cli("consolidar", ficha)
        self.assertEqual(saida["revisao"], 1)
        self.assertEqual(saida["etapas"][FINAL]["status"], "validado")

    def test_aditivo_preserva_docx_antigo_somente_no_historico(self):
        ficha = self.iniciar_pocket(docx=True)
        documento = ficha.read_text(encoding="utf-8")
        ficha.write_text(documento.replace(
            "| Resumo executivo |  |  |  | Consultor |  | 2026-12-01 | a fazer |",
            "| Resumo executivo |  |  |  | Consultor |  | 2026-12-01 | revisado |",
        ), encoding="utf-8")
        self.mercado_oferta(ficha)
        self.aprovar(ficha, OFERTA)
        self.plano(ficha)
        self.aprovar(ficha, PLANO)
        antes = self.cli("consolidar", ficha)
        docx = Path(antes["docx"])
        self.assertTrue(docx.is_file())
        self.contrato(ficha, docx=False, resolucao="Aditivo fictício dispensa DOCX.")
        depois = self.cli("consolidar", ficha)
        self.assertEqual(depois["revisao"], 2)
        self.assertIsNone(depois["docx"])
        self.assertFalse(docx.exists())
        self.assertIn("| Consultor |  | 2026-12-01 | revisado |", ficha.read_text(encoding="utf-8"))
        self.assertTrue((ficha.parent / "Pocket/_fonte/pocket-final/r001" / docx.name).is_file())
        docx.write_text("Cópia desatualizada", encoding="utf-8")
        self.cli("verificar", ficha, depois["html"], codigo=1)

    def test_envio_real_vincula_arquivo_ao_resumo_aprovado(self):
        ficha = self.iniciar_pocket()
        self.contrato(ficha, resolucao="Nome da linha identificado na cláusula de entrega.",
                      itens=[{"item": "Documento síntese", "responsavel": "Consultor", "prazo": "2026-12-03",
                              "peca": "resumo-html", "etapa": FINAL}])
        self.mercado_oferta(ficha)
        self.aprovar(ficha, OFERTA)
        self.plano(ficha)
        self.aprovar(ficha, PLANO)
        html = Path(self.cli("consolidar", ficha)["html"])
        self.cli("aprovar", ficha, FINAL, 1, "--por", "Consultor fictício", "--data", DATA)
        evidencia = ficha.parent / "Registro do envio.md"
        evidencia.write_text("Comprovante inteiramente fictício", encoding="utf-8")
        errado = ficha.parent / "Resumo sem revisão.html"
        errado.write_text("<p>Outro arquivo</p>", encoding="utf-8")
        item = {"item": "Documento síntese", "status": "enviado", "data": DATA,
                "arquivo": errado.relative_to(ficha.parent).as_posix(), "evidencia_envio": evidencia.name}
        dados = {
            "modo": "real", "data": DATA, "data_marco": DATA, "por": "Consultor fictício",
            "executar": "nao-contratado", "mensagem": "Seguem as decisões.", "evidencia_mensagem": evidencia.name,
            "retrospectiva": "Aprendizado local", "itens": [item],
        }
        self.cli("encerrar", ficha, self.json_entrada(dados), codigo=1)
        item["arquivo"] = html.relative_to(ficha.parent).as_posix()
        saida = self.cli("encerrar", ficha, self.json_entrada(dados))
        self.assertIn("EE concluída em", saida["etapa"])
        self.assertIn("enviado em 30/11/2026", ficha.read_text(encoding="utf-8"))

    def test_envio_real_vincula_conferencia_de_lp_ao_resumo_aprovado(self):
        ficha = self.iniciar_pocket("conferencia", docx=True)
        self.contrato(ficha, "conferencia", docx=True, itens=[
            {"item": "Conferência de LP", "etapa": LP, "peca": "lp",
             "responsavel": "Consultor", "prazo": "2026-12-01"},
            "Resumo executivo", "DOCX",
        ])
        self.mercado_oferta(ficha)
        self.aprovar(ficha, OFERTA)
        registro = {
            "versao": 1, "modalidade_ee": "pocket", "tipo": "conferencia", "status": "concluida",
            "contrato": "Contrato fictício assinado, cláusula 2",
            "pagina": {"url": "https://example.com/oficina", "revisao": "r1"},
            "data": DATA, "alcance": "Versão móvel, sem enviar formulário",
            "oferta": "Reposição em 48 horas", "cta": "Pedir orçamento",
            "evidencia": "CTA abaixo da primeira tela",
            "primeira_correcao": "Levar o CTA ao topo",
            "observacao": {"origem": "inspecao_tecnica", "tarefa": "Identificar como pedir orçamento",
                           "friccao": "CTA abaixo de três blocos", "consequencia": "Atraso para localizar a ação",
                           "mudanca": "Levar CTA ao topo"},
        }
        self.revisar(ficha, LP, {}, registro_lp=registro)
        self.aprovar(ficha, LP)
        self.plano(ficha)
        self.aprovar(ficha, PLANO)
        resumo = self.cli("consolidar", ficha)
        self.aprovar(ficha, FINAL)
        evidencia = ficha.parent / "Comprovante do envio.md"
        evidencia.write_text("Registro inteiramente fictício do envio", encoding="utf-8")
        outro = ficha.parent / "Arquivo sem conferência.md"
        outro.write_text("Material sem a conferência de LP", encoding="utf-8")
        html = Path(resumo["html"]).relative_to(ficha.parent).as_posix()
        docx = Path(resumo["docx"]).relative_to(ficha.parent).as_posix()
        dados = {
            "modo": "real", "data": DATA, "data_marco": DATA, "por": "Consultor fictício",
            "executar": "nao-contratado", "mensagem": "Seguem as decisões.", "evidencia_mensagem": evidencia.name,
            "retrospectiva": "Aprendizado local",
            "itens": [{"item": nome, "status": "enviado", "data": DATA, "arquivo": arquivo,
                       "evidencia_envio": evidencia.name}
                      for nome, arquivo in (("Conferência de LP", outro.name), ("Resumo executivo", html), ("DOCX", docx))],
        }
        self.cli("encerrar", ficha, self.json_entrada(dados), codigo=1)
        self.assertEqual(self.cli("status", ficha)["proxima_etapa"], "pocket-encerramento")
        dados["itens"][0]["arquivo"] = docx
        saida = self.cli("encerrar", ficha, self.json_entrada(dados))
        self.assertIn("EE concluída em", saida["etapa"])


if __name__ == "__main__":
    unittest.main()
