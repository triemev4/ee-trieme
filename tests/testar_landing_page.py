"""Validação pública do registro e inspeção da LP com dados fictícios."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
CONFERENCIA = {
    "versao": 1, "modalidade_ee": "pocket", "tipo": "conferencia", "status": "concluida",
    "contrato": "Matriz, item 3: conferência de LP existente",
    "pagina": {"url": "https://example.invalid/oferta"},
    "data": "2026-11-30", "alcance": "Celular, 390 × 844, oferta e CTA",
    "oferta": "Reposição para mercados", "cta": "Solicitar orçamento",
    "evidencia": "Captura da primeira dobra", "primeira_correcao": "Exibir a quantidade mínima",
    "observacao": {
        "origem": "inspecao_tecnica", "tarefa": "Descobrir se a oferta atende uma compra de 20 caixas",
        "friccao": "Quantidade mínima ausente", "consequencia": "Comprador precisa perguntar",
        "mudanca": "Informar a quantidade antes do CTA",
    },
}

OFERTA = b"""<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1">
<style>@media (max-width: 500px) { .desktop { display: none } }</style></head>
<body><a class="desktop" href="/errado">Pedir orcamento</a><a href="/orcamento"
aria-label="Pedir orcamento">Contato</a><form method="post" action="/transacao"><button>Enviar</button></form>
<script>fetch('/transacao', {method: 'POST'}).catch(() => {});</script></body></html>"""


def cli(script, *args):
    return subprocess.run([sys.executable, "-B", str(SCRIPTS / script), *map(str, args)],
                          capture_output=True, encoding="utf-8", timeout=90)


class RegistroLP(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(prefix="ee-registro-lp-")
        self.addCleanup(tmp.cleanup)
        self.pasta = Path(tmp.name)
        self.registro = self.pasta / "registro.json"

    def validar(self, dados):
        self.registro.write_text(json.dumps(dados), encoding="utf-8")
        return cli("conferir_landing_page.py", "validar-registro", self.registro)

    def confirmar_status(self, dados, esperado):
        resultado = self.validar(dados)
        self.assertEqual(resultado.returncode, esperado, resultado.stdout + resultado.stderr)
        self.assertEqual(bool(json.loads(resultado.stdout)["erros"]), bool(esperado))

    def test_conferencia_exige_pagina_e_diferencia_origem_da_observacao(self):
        for modalidade, origem in (("pocket", "inspecao_tecnica"), ("normal", "teste_com_comprador")):
            with self.subTest(modalidade=modalidade):
                registro = {**CONFERENCIA, "modalidade_ee": modalidade,
                            "observacao": {**CONFERENCIA["observacao"], "origem": origem}}
                self.confirmar_status(registro, 0)
                self.confirmar_status({**registro, "pagina": {"revisao": "v1"}}, 1)
                self.confirmar_status({**registro, "pagina": {"url": "arquivo-sem-link"}}, 1)
                self.confirmar_status({**registro, "observacao": {"origem": origem}}, 1)
                self.confirmar_status({**registro, "observacao": {**registro["observacao"], "origem": "simulacao"}}, 1)

    def test_revisao_pendente_por_falta_de_acesso(self):
        dados = {"versao": 1, "modalidade_ee": "pocket", "tipo": "conferencia",
                 "status": "pendente", "contrato": "Item 3", "limitacao": "Site devolveu HTTP 403"}
        self.confirmar_status(dados, 0)
        self.confirmar_status({**dados, "status": "concluida"}, 1)
        self.confirmar_status({**dados, "limitacao": " "}, 1)

    def test_captura_pode_identificar_a_pagina_se_o_arquivo_existir(self):
        dados = {**CONFERENCIA, "pagina": {"captura": "390-dobra.png", "revisao": "30/11"}}
        self.confirmar_status(dados, 1)
        (self.pasta / "390-dobra.png").write_bytes(b"captura ficticia")
        self.confirmar_status(dados, 0)

    def test_briefing_e_producao_exigem_a_peca_e_a_referencia_contratual(self):
        for modalidade, tipo in (("pocket", "briefing"), ("normal", "producao")):
            with self.subTest(modalidade=modalidade, tipo=tipo):
                dado = {"versao": 1, "modalidade_ee": modalidade, "tipo": tipo, "status": "concluida",
                        "arquivo": f"{tipo}.html"}
                self.confirmar_status(dado, 1)
                dado["contrato"] = f"Matriz: {tipo}"
                self.confirmar_status(dado, 1)
                (self.pasta / dado["arquivo"]).write_text("<p>Peça fictícia</p>", encoding="utf-8")
                self.confirmar_status(dado, 0)


class NavegadorLP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import Error, sync_playwright
        except ImportError:
            raise unittest.SkipTest("Playwright opcional indisponível")
        with sync_playwright() as playwright:
            for canal in ("msedge", "chrome"):
                try:
                    browser = playwright.chromium.launch(channel=canal)
                except Error:
                    continue
                cls.canal = canal
                browser.close()
                break
            else:
                raise unittest.SkipTest("Edge e Chrome indisponíveis")

    def setUp(self):
        tmp = TemporaryDirectory(prefix="ee-navegador-lp-")
        self.addCleanup(tmp.cleanup)
        self.pasta = Path(tmp.name)
        self.saida = self.pasta / "inspecao"
        self.pedidos = []
        pedidos = self.pedidos

        class Site(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                pedidos.append(("GET", self.path))
                self.send_response(403 if self.path == "/restrito" else 200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(OFERTA)

            def do_POST(self):
                pedidos.append(("POST", self.path))
                self.send_response(204)
                self.end_headers()

        servidor = ThreadingHTTPServer(("127.0.0.1", 0), Site)
        porta = servidor.server_address[1]
        self.base = f"http://127.0.0.1:{porta}"
        thread = Thread(target=servidor.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(servidor.server_close)
        self.addCleanup(thread.join)
        self.addCleanup(servidor.shutdown)

    def inspecionar(self, *args):
        resultado = cli("inspecionar_lp.py", *args, "--saida", self.saida,
                        "--navegador", self.canal, "--timeout", "4")
        self.assertEqual(resultado.returncode, 0, resultado.stdout + resultado.stderr)
        relatorio = self.saida / "inspecao.json"
        self.assertTrue(relatorio.is_file(), resultado.stdout + resultado.stderr)
        return json.loads(relatorio.read_text(encoding="utf-8"))

    def existente(self, caminho, esperado="/orcamento"):
        return self.inspecionar("--url", self.base + caminho, "--cta-texto", "Pedir orcamento",
                                "--cta-destino", self.base + esperado)

    def test_inspeciona_cta_no_celular_por_nome_acessivel_sem_abrir_destino(self):
        dado = self.existente("/oferta")
        self.assertEqual(dado["origem"], "inspecao_tecnica")
        self.assertEqual(dado["url"], self.base + "/oferta")
        self.assertEqual(dado["status"], "observada")
        self.assertEqual(dado["viewport"]["width"], 390)
        self.assertTrue(dado["viewport"]["is_mobile"])
        self.assertEqual(dado["cta"]["encontrados"], 1)
        self.assertTrue(dado["cta"]["na_primeira_dobra"])
        self.assertTrue(dado["cta"]["href_confere"])
        self.assertTrue((self.saida / dado["captura"]).is_file())
        self.assertNotIn(("GET", "/orcamento"), self.pedidos)
        self.assertNotIn(("POST", "/transacao"), self.pedidos)

    def test_destino_divergente_consta_nas_evidencias(self):
        dado = self.existente("/oferta", "/outra-oferta")
        self.assertFalse(dado["cta"]["href_confere"])
        self.assertEqual(dado["cta"]["alvos"][0]["destino_observado"], self.base + "/orcamento")

    def test_falta_de_acesso_vira_limite_documentado(self):
        dado = self.existente("/restrito")
        self.assertEqual(dado["status"], "pendente")
        self.assertIn("403", dado["limitacao"])
        self.assertNotIn("cta", dado)

    def test_formulario_local_valida_e_exibe_confirmacao_sem_enviar_dados(self):
        html, copy = self.pasta / "oferta.html", self.pasta / "copy.json"
        html.write_text(f"""<!doctype html><html lang="pt"><body>
<a href="#contato">Orcamento</a>
<form id="contato"><label for="email">E-mail</label><input id="email" type="email" required>
<button>Enviar</button></form><p id="ok" hidden>Confirmacao demonstrativa</p>
<script>
const url = "{self.base}/transacao";
document.querySelector('input').addEventListener('input', e =>
    fetch(url, {{method: 'POST', body: e.target.value}}).catch(() => {{}}));
document.querySelector('form').addEventListener('submit', e => {{
    e.preventDefault();
    document.querySelector('#ok').hidden = false;
    fetch(url, {{method: 'POST', body: e.target.email.value}}).catch(() => {{}});
}});
</script></body></html>""", encoding="utf-8")
        copy.write_text(json.dumps({"versao": 1, "cta": {"texto": "Orcamento", "destino": "#contato"},
                                    "textos": [{"id": "confirma", "texto": "Confirmacao demonstrativa",
                                                "estado": "interacao"}]}), encoding="utf-8")
        dado = self.inspecionar(html, "--copy", copy, "--larguras", "390")
        self.assertEqual(dado["origem"], "inspecao_tecnica")
        form = dado["larguras"][0]["formulario"]
        self.assertTrue(form["vazio"]["invalido"])
        self.assertTrue(form["email_invalido_barrado"])
        self.assertEqual(form["valido"]["interacao_visivel"], ["confirma"])
        self.assertTrue((self.saida / form["capturas"]["confirmacao"]).is_file())
        self.assertNotIn(("POST", "/transacao"), self.pedidos)


if __name__ == "__main__":
    unittest.main()
