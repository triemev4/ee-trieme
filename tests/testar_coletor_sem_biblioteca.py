"""O coletor detecta dependências antes de abrir URLs ou tocar no índice."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest


COLETOR = Path(__file__).resolve().parents[1] / 'scripts/coletar_fontes.py'


class ColetorSemBiblioteca(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.pasta = Path(tmp.name)
        self.indice = self.pasta / 'indice.json'
        self.pedidos = []
        pedidos = self.pedidos

        class Servidor(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_GET(self):
                pedidos.append(self.path)
                pagina = ('<html><body><main><p>Preço de referência R$ 31,90 por unidade.</p>'
                          + '<p>Linha da tabela de preços na página de teste.</p>' * 16
                          + '</main></body></html>')
                self.send_response(200)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.end_headers()
                self.wfile.write(pagina.encode('utf-8'))

        servidor = ThreadingHTTPServer(('127.0.0.1', 0), Servidor)
        self.addCleanup(servidor.server_close)
        self.addCleanup(servidor.shutdown)
        Thread(target=servidor.serve_forever, daemon=True).start()
        self.url = f'http://127.0.0.1:{servidor.server_port}/preco'
        self.procurar = self.pasta / 'procurar.json'
        self.procurar.write_text(json.dumps({self.url: ['31,90']}), encoding='utf-8')

    def cli(self, *modulos_ausentes):
        codigo = ('import runpy, sys; '
                  + ''.join(f'sys.modules[{modulo!r}] = None; ' for modulo in modulos_ausentes)
                  + 'sys.argv.pop(0); runpy.run_path(sys.argv[0], run_name="__main__")')
        return subprocess.run([sys.executable, '-E', '-c', codigo, str(COLETOR), self.url,
                               '--saida', str(self.pasta), '--procurar', str(self.procurar)],
                              capture_output=True, encoding='utf-8', timeout=15)

    def test_falta_de_biblioteca_para_antes_da_rede_e_preserva_o_indice(self):
        anterior = b'[]\n'
        self.indice.write_bytes(anterior)
        for modulo, pacote in [('bs4', 'beautifulsoup4'), ('pypdf', 'pypdf')]:
            with self.subTest(modulo=modulo):
                resultado = self.cli(modulo)
                self.assertNotEqual(resultado.returncode, 0, resultado.stdout)
                self.assertEqual(resultado.stdout, '')
                self.assertEqual(len(resultado.stderr.splitlines()), 1)
                for trecho in (pacote, '-I', '-s', 'instalar'):
                    self.assertIn(trecho, resultado.stderr)
                self.assertEqual(self.pedidos, [])
                self.assertEqual(self.indice.read_bytes(), anterior)

    def test_com_bibliotecas_coleta_pagina_e_acha_o_termo(self):
        resultado = self.cli()
        self.assertEqual(resultado.returncode, 0, resultado.stdout + resultado.stderr)
        self.assertEqual(self.pedidos, ['/preco'])
        linha, = json.loads(self.indice.read_text(encoding='utf-8'))
        self.assertEqual(linha['status'], 'ok')
        achado, = linha['procurar']
        self.assertTrue(achado['achou'])
        self.assertIn('31,90 por unidade', achado['trecho'])


if __name__ == '__main__':
    unittest.main()
