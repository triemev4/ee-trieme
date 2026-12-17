import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
OPCAO_INVALIDA = "--opção-inválida"
COMANDO_INVALIDO = "opção-inválida"
# Texto esperado na ajuda e argumentos que chegam a um erro de uso.
CASOS = {
    "conferir_decisao": ("Confere a investigação", ("--semana","s","--ficha","f","--numero","2",OPCAO_INVALIDA)),
    "escopo_revisao": ("uma correção exige", ("a.html","tema",OPCAO_INVALIDA)),
    "calcular": ("Nenhum número do deck sai de cabeça", (OPCAO_INVALIDA,)),
    "checar_fontes": ("Confere fontes online", ("deck.html", OPCAO_INVALIDA)),
    "coletar_auditoria": ("Google Meu Negócio", ("--site", "https://example.org", "--saida", "saida", OPCAO_INVALIDA)),
    "coletar_fontes": ("pasta de saída", ("https://example.org", "--saida", "saida", OPCAO_INVALIDA)),
    "conferir_landing_page": ("Validação do registro da conferência", (COMANDO_INVALIDO,)),
    "conferir_pesquisa": ("Conferências da Semana 2", None),
    "conferir_visual": ("Conferência visual do deck", ("deck.html", OPCAO_INVALIDA)),
    "dados_publicos": ("substituídas por EE_IBGE_BASE", (COMANDO_INVALIDO,)),
    "desenhar_processo": ("sem transformar hipótese em fato", ("processo.json", "--svg", "saida.svg", OPCAO_INVALIDA)),
    "extrair_insumos": ("Inputs e Transcrições", ("insumos", OPCAO_INVALIDA)),
    "extrair_telas": ("arquivo .md de saída", ("deck.html", OPCAO_INVALIDA)),
    "fatiar_transcricao": ("Limpa a transcrição", ("transcricao.txt", OPCAO_INVALIDA)),
    "fluxo_pocket": ("registro das revisões Pocket", (COMANDO_INVALIDO,)),
    "html_para_docx": ("abertura após a capa", ("deck.html", OPCAO_INVALIDA)),
    "inspecionar_lp": ("Inspeção da página existente", (OPCAO_INVALIDA,)),
    "leituras_semana": ("leituras por lente", (COMANDO_INVALIDO,)),
    "ler_ficha":("Mostra só as seções", ("ficha.md", OPCAO_INVALIDA)),
    "medir_uso": ("Mede o uso de uma sessão", ("historico", "raiz", OPCAO_INVALIDA)),
    "monitor_uso": ("só lê", (COMANDO_INVALIDO,)),
    "pesquisa_camadas": ("reúne autores e mede profundidade", (COMANDO_INVALIDO,)),
    "preencher_molde": ("valida em memória", (OPCAO_INVALIDA,)),
    "preparar_entrega": ("Nunca executa avaliação por modelo", ("--ficha", "ficha.md", "--semana", "2", OPCAO_INVALIDA)),
    "recorte_mercado": ("gera as contas de mercado", (COMANDO_INVALIDO,)),
    "relatorio_uso": ("Relatório de uso", ("raiz", OPCAO_INVALIDA)),
    "verificar_entrega": ("separados por vírgula", ("deck.html", "--semana", "2", OPCAO_INVALIDA)),
}
# conferir_pesquisa usa um único argumento e envia a mensagem de uso à saída padrão.
# A ajuda de checar_fontes não tem acentos, exercitados pelo erro de uso.
SEM_TEXTO_ACENTUADO = {}


class SaidaUtf8(unittest.TestCase):
    def test_scripts_com_ponto_de_entrada(self):
        scripts = {caminho.stem for caminho in SCRIPTS.glob("*.py")
                   if '__name__ == "__main__"' in caminho.read_text(encoding="utf-8")
                   or "__name__ == '__main__'" in caminho.read_text(encoding="utf-8")}
        self.assertEqual(scripts, CASOS.keys() | SEM_TEXTO_ACENTUADO.keys())
        ambiente = dict(os.environ, PYTHONUTF8="0", PYTHONCOERCECLOCALE="0", LC_ALL="C")
        ambiente.pop("PYTHONIOENCODING", None)

        for script, (frase, argumentos_erro) in CASOS.items():
            comando = [sys.executable, "-B", str(SCRIPTS / f"{script}.py")]
            argumentos_ajuda = () if script == "conferir_pesquisa" else ("--help",)
            with self.subTest(script=script, saida="ajuda"):
                ajuda = subprocess.run([*comando, *argumentos_ajuda], capture_output=True,
                                       env=ambiente, timeout=30)
                self.assertIn(frase, ajuda.stdout.decode("utf-8"))
                ajuda.stderr.decode("utf-8")
            if argumentos_erro is not None:
                with self.subTest(script=script, saida="erro de uso"):
                    erro = subprocess.run([*comando, *argumentos_erro], capture_output=True,
                                          env=ambiente, timeout=30)
                    self.assertNotEqual(erro.returncode, 0)
                    self.assertIn(COMANDO_INVALIDO, erro.stderr.decode("utf-8"))
                    erro.stdout.decode("utf-8")

    def test_sugestoes_recusadas_explicam_em_utf8_sem_consultar(self):
        ambiente = dict(os.environ, PYTHONUTF8="0", PYTHONCOERCECLOCALE="0", LC_ALL="C",
                        EE_SUGESTOES_BASE="http://127.0.0.1:9")
        ambiente.pop("PYTHONIOENCODING", None)
        with tempfile.TemporaryDirectory() as pasta:
            saida = Path(pasta) / "comprador.script.json"
            r = subprocess.run([sys.executable, "-B", str(SCRIPTS / "dados_publicos.py"), "sugestoes",
                                "--termo", "preço do açúcar da Fábrica Árvore", "--nao-enviar", "fabrica ARVORE",
                                "--coleta", str(Path(pasta) / "coleta"), "--saida", str(saida),
                                "--camada", "comprador", "--item", "busca"],
                               capture_output=True, env=ambiente, timeout=30)
            self.assertEqual(r.returncode, 2)
            self.assertIn("não pode sair da máquina", r.stderr.decode("utf-8"))
            self.assertIn("Fábrica Árvore", r.stderr.decode("utf-8"))
            self.assertFalse(saida.exists())


if __name__ == "__main__":
    unittest.main()
