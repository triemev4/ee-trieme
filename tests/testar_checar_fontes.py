"""Conferência de fontes (B2): site que recusa acesso automático vira conferência à mão, sem reprovar."""
from contextlib import redirect_stdout
from io import BytesIO, StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / 'scripts'))

import checar_fontes

BIBLIOTECA = 'https://www.facebook.com/ads/library/?id=123'
SITE_COMUM = 'https://exemplo.com.br/pagina'


class SinalDaFonte(unittest.TestCase):
    def test_nao_aprova_a_variacao_invertida(self):
        for n, texto in [('12%', 'Margem -12%'), ('-12%', 'Margem 12%'),
                         ('12%', 'Margem − 12%'), ('12,50', 'Resultado -R$ 12,50')]:
            self.assertFalse(checar_fontes.acha(n, texto), (n, texto))
        self.assertTrue(checar_fontes.acha('-12%', 'Margem −12 por cento'))
        self.assertTrue(checar_fontes.acha('1.250', 'Chegou a 1 250 contas'))

    def test_numero_legado_nao_apaga_o_sinal(self):
        for com_ficha in (True,False):
            tela, _ = checar_fontes.numeros_da_tela('Margem −12%',com_ficha)
            self.assertEqual(tela, [('−12%','−12%')])


class DecisaoPorHostECodigo(unittest.TestCase):
    def test_host_da_lista_com_codigo_de_recusa_pede_conferencia_a_mao(self):
        for url in ('https://facebook.com/ads/library', 'https://www.facebook.com/ads/library',
                    'https://m.instagram.com/perfil', 'https://www.linkedin.com/company/exemplo'):
            for codigo in (400, 401, 403, 429):
                with self.subTest(url=url, codigo=codigo):
                    self.assertTrue(checar_fontes.recusa_acesso_automatico(url, codigo))

    def test_host_da_lista_com_outro_codigo_continua_erro(self):
        for codigo in (404, 410, 500, 502, 503):
            with self.subTest(codigo=codigo):
                self.assertFalse(checar_fontes.recusa_acesso_automatico(BIBLIOTECA, codigo))

    def test_host_fora_da_lista_continua_erro(self):
        for url in (SITE_COMUM, 'https://notfacebook.com/x', 'https://facebook.com.exemplo.com/x',
                    'https://exemplo.com.br/?origem=facebook.com'):
            with self.subTest(url=url):
                self.assertFalse(checar_fontes.recusa_acesso_automatico(url, 400))

    def test_sem_codigo_continua_erro(self):
        self.assertFalse(checar_fontes.recusa_acesso_automatico(BIBLIOTECA, None))


class ConferirComLinkQueRecusaRobo(unittest.TestCase):
    def setUp(self):
        area = TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.html = Path(area.name) / 'entrega.html'

    def tela(self, corpo, *links):
        rodape = ''.join(f'<a href="{u}">Fonte</a> ' for u in links)
        return (f'<section><div class="eyebrow">03 · Criativos</div><p>{corpo}</p>'
                f'<div class="fonte-rodape">{rodape}</div></section>')

    def conferir(self, html, respostas):
        """respostas: {url: código HTTP de erro, ou texto da página}. Nenhuma chamada de rede."""
        def baixar(url):
            resposta = respostas[url]
            if isinstance(resposta, int):
                erro = HTTPError(url, resposta, 'Recusado', {}, BytesIO(b''))
                self.addCleanup(erro.close)
                raise erro
            return resposta.encode('utf-8')

        self.html.write_text(html, encoding='utf-8')
        with patch.object(checar_fontes, 'baixar', side_effect=baixar), redirect_stdout(StringIO()) as saida:
            resultado = checar_fontes.conferir(self.html, 'online')
        return resultado, saida.getvalue()

    def test_400_na_biblioteca_da_meta_vira_aviso_e_nao_reprova(self):
        resultado, saida = self.conferir(self.tela('Anúncios ativos do concorrente.', BIBLIOTECA), {BIBLIOTECA: 400})
        self.assertEqual(resultado['status'], 'aprovada', resultado)
        self.assertEqual(resultado['erros'], [])
        aviso = next(a for a in resultado['avisos'] if BIBLIOTECA in a)
        self.assertIn('navegador', aviso)
        self.assertIn('data', aviso)
        self.assertIn('Criativos', aviso)
        self.assertIn(BIBLIOTECA, saida)

    def test_subdominio_da_lista_com_403_vira_aviso(self):
        resultado, _ = self.conferir(self.tela('Perfil público.', 'https://m.instagram.com/exemplo/'),
                                     {'https://m.instagram.com/exemplo/': 403})
        self.assertEqual(resultado['status'], 'aprovada', resultado)
        self.assertTrue(any('navegador' in a for a in resultado['avisos']), resultado['avisos'])

    def test_404_no_mesmo_host_continua_reprovando(self):
        resultado, _ = self.conferir(self.tela('Anúncios.', BIBLIOTECA), {BIBLIOTECA: 404})
        self.assertEqual(resultado['status'], 'reprovada')
        self.assertTrue(any(BIBLIOTECA in e and 'não abre' in e for e in resultado['erros']), resultado['erros'])

    def test_host_fora_da_lista_com_400_continua_reprovando(self):
        resultado, _ = self.conferir(self.tela('Anúncios.', SITE_COMUM), {SITE_COMUM: 400})
        self.assertEqual(resultado['status'], 'reprovada')
        self.assertTrue(any(SITE_COMUM in e and 'não abre' in e for e in resultado['erros']), resultado['erros'])

    def test_numero_da_tela_com_so_um_link_que_recusa_vira_aviso(self):
        resultado, _ = self.conferir(self.tela('Alcance de 12,5% no período.', BIBLIOTECA), {BIBLIOTECA: 400})
        self.assertEqual(resultado['status'], 'aprovada', resultado)
        aviso = next(a for a in resultado['avisos'] if '12,5' in a)
        self.assertIn('navegador', aviso)

    def test_numero_da_tela_com_link_que_recusa_e_link_que_nao_abre_reprova(self):
        resultado, _ = self.conferir(self.tela('Alcance de 12,5% no período.', BIBLIOTECA, SITE_COMUM),
                                     {BIBLIOTECA: 400, SITE_COMUM: 404})
        self.assertEqual(resultado['status'], 'reprovada')
        self.assertTrue(any('12,5' in e for e in resultado['erros']), resultado['erros'])

    def test_numero_da_tela_com_link_que_abre_continua_conferido_na_pagina(self):
        html = self.tela('Alcance de 12,5% no período.', BIBLIOTECA, SITE_COMUM)
        ok, _ = self.conferir(html, {BIBLIOTECA: 400, SITE_COMUM: '<p>Alcance de 12,5% no período</p>'})
        self.assertEqual(ok['status'], 'aprovada', ok)
        falta, _ = self.conferir(html, {BIBLIOTECA: 400, SITE_COMUM: '<p>Sem número nenhum</p>'})
        self.assertEqual(falta['status'], 'reprovada')
        self.assertTrue(any('12,5' in e for e in falta['erros']), falta['erros'])


if __name__ == '__main__':
    unittest.main()
