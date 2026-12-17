"""Contrato da decisão 0055: a landing page é do time criativo e o módulo de LP não está no pacote."""
from pathlib import Path
import re
import unittest


RAIZ = Path(__file__).resolve().parents[1]
EXT_TEXTO = {".py", ".md", ".json", ".html", ".txt", ".cmd", ".toml", ".yml", ".yaml"}
# Montados em partes para este arquivo não citar o que proíbe.
FERRAMENTA = "st" + "itch"
APAGADOS = ("skills/landing" + "-page", f"skills/configurar-{FERRAMENTA}", f"agents/designer-lp-{FERRAMENTA}.md",
            f"docs/fontes-lp-{FERRAMENTA}.md")
CITACOES = re.compile("|".join((re.escape("ee-trieme:landing" + "-page"), re.escape(f"configurar-{FERRAMENTA}"),
                                re.escape(f"designer-lp-{FERRAMENTA}"), rf"\b{FERRAMENTA}\b")), re.IGNORECASE)
# Atributo de SVG (feTurbulence) nos moldes e referências: não é a ferramenta.
ATRIBUTO_SVG = re.compile(rf"""{FERRAMENTA}Tiles\s*=\s*["']?{FERRAMENTA}["']?""")


def arquivos_de_texto():
    for p in sorted(RAIZ.rglob("*")):
        partes = p.relative_to(RAIZ).parts
        if not p.is_file() or set(partes) & {".git", ".venv", "__pycache__"} or p.suffix not in EXT_TEXTO:
            continue
        if partes[:2] == ("docs", "decisoes"):
            continue
        yield p


class SemLandingPage(unittest.TestCase):
    def test_modulo_de_lp_foi_apagado(self):
        for caminho in APAGADOS:
            with self.subTest(caminho=caminho):
                self.assertFalse((RAIZ / caminho).exists())

    def test_pacote_nao_cita_o_modulo_nem_o_stitch(self):
        achados = []
        for p in arquivos_de_texto():
            for numero, linha in enumerate(p.read_text(encoding="utf-8-sig").splitlines(), 1):
                if CITACOES.search(ATRIBUTO_SVG.sub("", linha)):
                    achados.append(f"{p.relative_to(RAIZ).as_posix()}:{numero}")
        self.assertEqual(achados, [], "\n".join(achados))

    def test_entregaveis_e_ficha_dizem_que_a_lp_e_do_time_criativo(self):
        for arquivo in ("skills/plano-final/entregaveis.md", "modelos/ficha-cliente.md"):
            with self.subTest(arquivo=arquivo):
                linhas = [l for l in (RAIZ / arquivo).read_text(encoding="utf-8").splitlines()
                          if l.startswith("| Landing Page")]
                self.assertEqual(len(linhas), 1)
                self.assertIn("time criativo", linhas[0].casefold())
                self.assertNotIn("protótipo ou briefing", linhas[0])
        ficha = (RAIZ / "modelos/ficha-cliente.md").read_text(encoding="utf-8")
        self.assertNotIn("\n## Landing page\n", ficha)
        self.assertIn("| Time criativo |", ficha)

    def test_decisao_0055_registra_a_regra(self):
        decisao = RAIZ / "docs/decisoes/0055-landing-page-com-o-time-criativo.md"
        texto = decisao.read_text(encoding="utf-8")
        for trecho in ("time criativo", "pocket-lp", "conferencia", "fora-do-escopo", "Time criativo"):
            self.assertIn(trecho, texto)


if __name__ == "__main__":
    unittest.main()
