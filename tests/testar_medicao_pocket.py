"""Comportamento dos relatórios com fichas e caminhos das duas modalidades."""
import sys
import json
import subprocess
import tempfile
import unittest
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
sys.path.insert(0, str(RAIZ / "hooks"))

import ee_gatilhos
import medir_uso
import monitor_uso


class MedicaoPocket(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.raiz = Path(area.name)
        self.pocket = self.cliente("1. Loja Fictícia", "pocket")
        self.normal = self.cliente("2. Oficina Fictícia", "normal")

    def cliente(self, pasta, modalidade):
        cliente = self.raiz / "Clientes" / pasta
        cliente.mkdir(parents=True)
        ficha = cliente / f"{pasta.split('. ', 1)[1]}.md"
        ficha.write_text(f"---\ncliente: {ficha.stem}\nmodalidade_ee: {modalidade}\netapa: Em preparo\n---\n\n"
                         "## Status\n\n- [ ] pocket-oferta · Oferta e posicionamento\n",
                         encoding="utf-8")
        return cliente

    def test_atribuicao_pelo_arquivo_editado(self):
        textos = [("Clientes/1. Loja Fictícia/Pocket/_fonte/pocket-mercado/r001.json", "Write"),
                  ("Clientes/1. Loja Fictícia/Pocket/_fonte/pocket-oferta/r001.json", "Write"),
                  ("Clientes/1. Loja Fictícia/Pocket/_fonte/pocket-oferta/r002.json", "Write"),
                  ("Clientes/2. Oficina Fictícia/3. Diagnóstico de Marketing/deck.html", "Write")]
        mexidos = medir_uso.clientes_mexidos(textos, [self.pocket, self.normal])
        self.assertEqual(medir_uso.etapa_pela_pasta(mexidos[self.pocket]), "Pocket · Oferta e posicionamento")
        self.assertEqual(medir_uso.etapa_pela_pasta(mexidos[self.normal]), "Diagnóstico de Marketing")

    def test_status_da_ficha_e_painel(self):
        ficha = medir_uso.achar_ficha(self.pocket).read_text(encoding="utf-8")
        self.assertEqual(medir_uso.etapa_pelo_status(ficha), "Pocket · Oferta e posicionamento")
        resumo = ee_gatilhos.resumo_cliente(self.pocket, date(2026, 11, 30))
        self.assertIn("Pocket", resumo["linha"])

    def test_status_pocket_mede_a_etapa_que_pode_avancar(self):
        ficha = ("---\nmodalidade_ee: pocket\netapa: pocket-acompanhamento\n---\n\n"
                 "## Status\n\n- [ ] pocket-lp · Landing page · acesso pendente\n"
                 "- [ ] pocket-acompanhamento · Plano de acompanhamento\n")
        self.assertEqual(medir_uso.etapa_pelo_status(ficha), "Pocket · Plano de acompanhamento")

    def test_relatorio_so_cobra_medicao_das_etapas_aplicaveis(self):
        clientes = {c["pasta"]: c for c in monitor_uso.carregar(self.raiz)}
        pocket = monitor_uso.tempo_do_cliente(clientes[self.pocket.name])
        normal = monitor_uso.tempo_do_cliente(clientes[self.normal.name])
        self.assertIn("pocket-oferta", pocket)
        self.assertEqual(pocket["pocket-oferta"]["situacao"], monitor_uso.NAO_MEDIDO)
        self.assertNotIn("marketing", pocket)
        self.assertIn("marketing", normal)
        self.assertNotIn("pocket-oferta", normal)

    def test_lp_fora_do_contrato_fica_inaplicavel_no_relatorio(self):
        ficha = medir_uso.achar_ficha(self.pocket)
        ficha.write_text(ficha.read_text(encoding="utf-8") + "- [x] pocket-lp · Landing page · inaplicavel\n",
                         encoding="utf-8")
        cliente = next(c for c in monitor_uso.carregar(self.raiz) if c["pasta"] == self.pocket.name)
        tempo = monitor_uso.tempo_do_cliente(cliente)
        self.assertEqual(tempo["pocket-lp"]["situacao"], "inaplicável")
        self.assertEqual(tempo["pocket-lp"]["faltando"], [])

    def test_rotulo_novo_e_antigo_da_etapa_de_lp_contam_na_mesma_etapa(self):
        self.assertEqual(medir_uso.ETAPAS_POCKET["pocket-lp"], "Pocket · Conferência da página")
        for rotulo in ("Pocket · Conferência da página", "Pocket · Landing page", "pocket-lp"):
            with self.subTest(rotulo=rotulo):
                self.assertEqual(monitor_uso.chave_da_etapa(rotulo), "pocket-lp")

    def test_gatilho_distingue_resumo_pocket_de_deck_e_peca_lp(self):
        pasta = self.pocket / "Pocket" / "Entregaveis"
        pasta.mkdir(parents=True)
        resumo = pasta / "Resumo Executivo Pocket - Loja Fictícia.html"
        lp = pasta / "landing-page-loja-ficticia.html"
        resumo.touch()
        lp.touch()
        self.assertEqual(ee_gatilhos.e_entrega(self.raiz, resumo), (self.pocket, "pocket-final"))
        self.assertNotIn(lp, ee_gatilhos.htmls_novos(self.raiz, 0, {}))
        self.assertIn(resumo, ee_gatilhos.htmls_novos(self.raiz, 0, {}))

    def test_verificador_comum_usa_perfil_pocket_e_emite_resultado_estruturado(self):
        ficha = medir_uso.achar_ficha(self.pocket)
        saida = self.raiz / "verificacao.json"
        r = subprocess.run([sys.executable, "-X", "utf8", "-B", str(RAIZ / "scripts/verificar_entrega.py"),
                            str(self.pocket / "resumo.html"), "--etapa", "pocket-final", "--ficha", str(ficha),
                            "--resultado-json", str(saida)], capture_output=True, text=True, encoding="utf-8")
        self.assertTrue(saida.is_file(), r.stdout + r.stderr)
        resultado = json.loads(saida.read_text(encoding="utf-8"))
        self.assertEqual(r.returncode, 1)
        self.assertEqual(resultado["etapas"]["basica"]["status"], "reprovada")
        self.assertTrue(resultado["erros"])

    def test_preparador_semanal_preserva_a_pasta_pocket(self):
        ficha = medir_uso.achar_ficha(self.pocket)
        entrada = RAIZ / "moldes" / "semana-4.textos.json"
        pasta = self.pocket / "Pocket" / "Entregaveis"
        pasta.mkdir(parents=True)
        destino = pasta / "diagnostico-comercial-teste.html"
        r = subprocess.run([sys.executable, "-X", "utf8", "-B", str(RAIZ / "scripts/preparar_entrega.py"),
                            str(entrada), str(destino), "--semana", "4", "--ficha", str(ficha),
                            "--modo", "rascunho", "--cliente", "Loja Fictícia"], capture_output=True,
                           text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("perfil Pocket", r.stderr)
        self.assertEqual(list(pasta.iterdir()), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
