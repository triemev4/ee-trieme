"""Contrato da leva 6 (decisão 0056): o que vem do campo.

Parte A: toda tela diz o que o cliente não sabia. Cada parte nova acrescenta suas classes neste arquivo.
Os testes leem só os arquivos do pacote; nada de rede, de modelo ou de dado de cliente.
"""
import contextlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest import mock

RAIZ = Path(__file__).resolve().parents[1]
BASE = 'skills/estruturacao-estrategica/base-de-todo-encontro.md'
ESCRITAS = {2: 'skills/pesquisa-mercado/escrita-do-deck.md',
            3: 'skills/diagnostico-marketing/escrita-do-deck.md',
            4: 'skills/diagnostico-comercial/escrita-do-deck.md'}
REDATOR = 'agents/redator-deck.md'
AVALIADORES = {2: ('agents/avaliador-pesquisa.md', 'D16', 19),
               3: ('agents/avaliador-marketing.md', 'D15', 15),
               4: ('agents/avaliador-comercial.md', 'D15', 16)}
REGISTRO = 'novo-para-o-cliente.md'

# Títulos de seção de antes da leva: os arquivos que scripts e guias leem por seção não ganham nem perdem título.
TITULOS_DA_BASE = [
    '# Base de todo encontro', '## B0 · Insumos primeiro, pela data', '## B1 · Nada de presumir',
    '## B2 · Número com dono, unidade e fonte', '## B3 · Amarrado ao cliente (Semanas 2 a 5)',
    '## B4 · O esqueleto é o teto', '## B5 · Uma ideia por tela, para quem não é de marketing',
    '## B6 · Títulos que se explicam', '## B7 · A trava e a restrição principal',
    '## B8 · Próximos passos e Mapa de Ações', '## B9 · Fechamento e rotina pós-encontro',
    '## B10 · Premissas do projeto', '## B11 · Mercado', '## B12 · Antes de entregar',
    '## B13 · Dados faltantes', '## Horizontes de Crescimento', '## Onde cada semana aplica a base']
TITULOS_DAS_ESCRITAS = {
    2: ['# Escrita e montagem do deck · Semana 2', '## 1. O que ler', '## 2. Contas e escada da estimativa',
        '## 3. Ideia central e títulos', '## 4. Escrever o conteúdo', '## 5. Antes de devolver', '## 6. Montagem'],
    3: ['# Escrita e montagem do deck · Semana 3', '## 1. O que ler', '## 2. Forecast pela base disponível',
        '## 3. Escrever o conteúdo', '## 4. Antes de devolver', '## 5. Montagem'],
    4: ['# Escrita e montagem do deck · Semana 4', '## 1. O que ler', '## 2. Contas com fórmula própria',
        '## 3. Escrever o conteúdo', '## 4. Antes de devolver', '## 5. Montagem']}
TITULOS_DOS_AVALIADORES = {
    2: ['## Lista de defeitos', '## Os 6 critérios', '## Medida', '## Saída'],
    3: ['## Lista de defeitos', '## Os 5 critérios', '## Saída'],
    4: ['## Lista de defeitos', '## Os 5 critérios', '## Saída']}


def ler(relativo):
    return (RAIZ / relativo).read_text(encoding='utf-8')


def titulos(relativo):
    return [linha for linha in ler(relativo).splitlines() if re.match(r'^#{1,6} ', linha)]


def secao(texto, titulo):
    """Corpo da seção `## <titulo>` (regex) até o próximo `## `."""
    achado = re.search(rf'^## {titulo}[^\n]*\n(.*?)(?=^## |\Z)', texto, re.M | re.S)
    assert achado, f'seção não encontrada: {titulo}'
    return achado.group(1)


def linha_do_defeito(texto, defeito):
    achadas = [l for l in texto.splitlines() if l.startswith(f'| {defeito} |')]
    assert len(achadas) == 1, f'defeito {defeito}: {len(achadas)} linhas'
    return achadas[0]


def ids_de_defeito(texto):
    return [m.group(1) for m in re.finditer(r'^\| (D\d+) \|', texto, re.M)]


class ParteATodaTelaEnsina(unittest.TestCase):
    def test_a_base_traz_a_regra_dentro_de_b3(self):
        b3 = secao(ler(BASE), 'B3')
        self.assertIn('O que o cliente não sabia', b3)
        self.assertIn('Semanas 2 a 4', b3)
        for trecho in ('dado de mercado', 'concorrente', 'canal', 'conta', 'B4', 'Ponte', 'Capa', 'Próximos passos'):
            with self.subTest(trecho=trecho):
                self.assertIn(trecho, b3)

    def test_as_tres_escritas_mandam_gravar_o_registro_com_as_tres_colunas(self):
        for semana, arquivo in ESCRITAS.items():
            with self.subTest(semana=semana):
                escrever = secao(ler(arquivo), r'\d\. Escrever o conteúdo')
                self.assertIn(REGISTRO, escrever)
                self.assertIn('Tela | O que o cliente não sabia | De onde veio', escrever)
                self.assertIn('nada novo', escrever)
                self.assertIn('_fonte/leituras/', escrever)

    def test_as_tres_escritas_mandam_reler_a_tabela_antes_de_devolver(self):
        for semana, arquivo in ESCRITAS.items():
            with self.subTest(semana=semana):
                antes = secao(ler(arquivo), r'\d\. Antes de devolver')
                self.assertIn(REGISTRO, antes)
                self.assertIn('nada novo', antes)

    def test_o_redator_sabe_da_regra_e_do_registro(self):
        texto = ler(REDATOR)
        vale = texto.split('O que vale em todo texto')[1]
        self.assertIn(REGISTRO, vale)
        self.assertIn('B3', vale)

    def test_os_avaliadores_cobram_no_defeito_indicado_e_leem_o_arquivo(self):
        for semana, (arquivo, defeito, _) in AVALIADORES.items():
            with self.subTest(semana=semana):
                texto = ler(arquivo)
                linha = linha_do_defeito(texto, defeito)
                self.assertIn(REGISTRO, linha)
                self.assertIn('nada novo', linha)
                leitura = next(l for l in texto.splitlines() if 'uso.md' in l and 'decisao.md' in l)
                self.assertIn(REGISTRO, leitura)

    def test_defeitos_e_titulos_dos_arquivos_tocados_nao_mudaram(self):
        self.assertEqual(titulos(BASE), TITULOS_DA_BASE)
        for semana, arquivo in ESCRITAS.items():
            self.assertEqual(titulos(arquivo), TITULOS_DAS_ESCRITAS[semana], arquivo)
        for semana, (arquivo, _, total) in AVALIADORES.items():
            self.assertEqual(titulos(arquivo), TITULOS_DOS_AVALIADORES[semana], arquivo)
            self.assertEqual(ids_de_defeito(ler(arquivo)), [f'D{n}' for n in range(1, total + 1)], arquivo)
        self.assertEqual(titulos(REDATOR), [])


LENTES = {3: RAIZ / 'skills/diagnostico-marketing/lentes.json', 4: RAIZ / 'skills/diagnostico-comercial/lentes.json'}


class ParteAArquivoNovoNaPastaDeLeituras(unittest.TestCase):
    """O arquivo novo mora ao lado do uso.md; os comandos do leituras_semana.py não podem notá-lo."""

    def montar(self, area, numero):
        cliente = Path(area).resolve() / 'EE/Clientes/1. Cliente Exemplo'
        texto = cliente / '0. Inputs e Transcrições/_texto'
        pasta_semana = cliente / ('3. Diagnóstico de Marketing' if numero == 3 else '4. Diagnóstico Comercial')
        for pasta in (texto, cliente / '2. Pesquisa de Mercado/_fonte', pasta_semana):
            pasta.mkdir(parents=True, exist_ok=True)
        ficha = cliente / 'Cliente Exemplo.md'
        ficha.write_text('---\ncliente: Cliente Exemplo\n---\n\n## Meta\nexemplo\n', encoding='utf-8')
        (texto / 'indice.md').write_text('# Índice\n', encoding='utf-8')
        (texto / 'kickoff.txt').write_text('Transcrição de exemplo.\n', encoding='utf-8')
        (cliente / '2. Pesquisa de Mercado/_fonte/telas.md').write_text('# Telas\n', encoding='utf-8')
        return pasta_semana, ficha

    def cli(self, *args):
        ambiente = dict(os.environ, PYTHONUTF8='0')
        ambiente.pop('PYTHONIOENCODING', None)
        r = subprocess.run([sys.executable, '-B', str(RAIZ / 'scripts/leituras_semana.py'), *map(str, args)],
                           capture_output=True, env=ambiente, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout.decode('utf-8') + r.stderr.decode('utf-8'))
        return r.stdout.decode('utf-8')

    def preparar_leituras(self, pasta_semana, ficha, numero):
        """Uma leitura válida por lente que o índice liga, a decisão completa e o uso.md com destino para cada item."""
        self.cli('indice', '--numero', numero, '--semana', pasta_semana, '--ficha', ficha)
        leituras = pasta_semana / '_fonte/leituras'
        config = json.loads(LENTES[numero].read_text(encoding='utf-8'))
        lentes = [l['id'] for l in json.loads((leituras / 'indice.json').read_text(encoding='utf-8'))['lentes']]
        self.assertTrue(lentes)
        linhas_de_uso = []
        for lente in lentes:
            partes = []
            for titulo in config['titulos']:
                corpo = 'Observação (N01).'
                if titulo == config['secao_itens']:
                    corpo += f'\n- [{lente}-1] item · N01 · muda X'
                partes.append(f'## {titulo}\n{corpo}\n')
            (leituras / f'leitura-{lente}.md').write_text('\n'.join(partes), encoding='utf-8')
            linhas_de_uso.append(f'| {lente}-1 | {lente} | tela 03 | |')
        blocos = []
        for pergunta in config['perguntas']:
            sub = '\n\n'.join(f'### {t}\nTexto (N01).' for t in ('Resposta', 'Para o deck'))
            blocos.append(f'## {pergunta["id"]} · Pergunta de exemplo?\n\n{sub}')
        (leituras / 'decisao.md').write_text('# Decisão\n\n' + '\n\n'.join(blocos) + '\n', encoding='utf-8')
        (leituras / 'uso.md').write_text('| Item | Lente | Destino | Motivo |\n|---|---|---|---|\n'
                                         + '\n'.join(linhas_de_uso) + '\n', encoding='utf-8')
        return leituras

    def rodar_tudo(self, pasta_semana, ficha, numero):
        saidas = [self.cli('indice', '--numero', numero, '--semana', pasta_semana, '--ficha', ficha),
                  self.cli('estado', '--numero', numero, '--semana', pasta_semana, '--deck'),
                  self.cli('pacote', '--numero', numero, '--semana', pasta_semana, '--ficha', ficha)]
        leituras = pasta_semana / '_fonte/leituras'
        gerados = {n: (leituras / n).read_text(encoding='utf-8') for n in ('indice.json', 'estado.json')}
        pacote = json.loads((leituras / 'pacote-redator.json').read_text(encoding='utf-8'))
        partes = [Path(p).read_text(encoding='utf-8') for p in pacote['partes']]
        return saidas, gerados, partes

    def test_os_comandos_dao_o_mesmo_resultado_com_o_arquivo_novo(self):
        for numero in (3, 4):
            with self.subTest(semana=numero), TemporaryDirectory() as sem, TemporaryDirectory() as com:
                resultados = []
                for area, com_registro in ((sem, False), (com, True)):
                    pasta_semana, ficha = self.montar(area, numero)
                    leituras = self.preparar_leituras(pasta_semana, ficha, numero)
                    registro = leituras / REGISTRO
                    if com_registro:
                        registro.write_text('| Tela | O que o cliente não sabia | De onde veio |\n|---|---|---|\n'
                                            '| 03 | nada novo (tela de validação) | |\n', encoding='utf-8')
                    saidas, gerados, partes = self.rodar_tudo(pasta_semana, ficha, numero)
                    self.assertEqual(registro.is_file(), com_registro)
                    estado = json.loads(gerados['estado.json'])
                    self.assertEqual(estado['veredito'], 'completa', estado['motivos'])
                    # os caminhos mudam com a área temporária; o resto tem de ser igual
                    resultados.append([t.replace(Path(area).resolve().as_posix(), '<area>').replace('\\', '/')
                                       for t in [*saidas, *gerados.values(), *partes]])
                self.assertEqual(resultados[0], resultados[1])


class ParteBUmaIdeiaUmaCasa(unittest.TestCase):
    def test_a_base_traz_a_regra_dentro_de_b5(self):
        b5 = secao(ler(BASE), 'B5')
        self.assertIn('Uma ideia, uma casa', b5)
        for trecho in ('numa tela', 'linha', 'Decisão pendente', 'fechamento', 'Número repetido', 'explicação'):
            with self.subTest(trecho=trecho):
                self.assertIn(trecho, b5)

    def test_so_o_avaliador_da_pesquisa_cobra_a_explicacao_repetida(self):
        d2 = linha_do_defeito(ler(AVALIADORES[2][0]), 'D2')
        self.assertIn('mesma explicação', d2)
        self.assertIn('três telas ou mais', d2)
        self.assertIn('B5', d2)
        for semana in (3, 4):
            with self.subTest(semana=semana):
                self.assertNotIn('mesma explicação', ler(AVALIADORES[semana][0]))


sys.path.insert(0, str(RAIZ / 'scripts'))
import conferir_visual as cv  # noqa: E402  (só biblioteca padrão; o navegador só abre dentro de medir)


def tela(i, palavras, nome=None, altura=720, pequenas=(), estouros=()):
    return {'i': i, 'nome': nome if nome is not None else f'Tela {i}', 'topo': (i - 1) * altura, 'altura': altura,
            'palavras': palavras, 'pequenas': list(pequenas), 'estouros': list(estouros)}


def deck(*palavras_por_tela):
    return {'secoes': [tela(i, n) for i, n in enumerate(palavras_por_tela, 1)], 'larguraDoc': 1280,
            'alturaDoc': 720 * len(palavras_por_tela)}


def avisos_do_deck(achados):
    return [a for a in achados if a[1] is None and a[2].startswith('deck com')]


class ParteBSomaDoDeck(unittest.TestCase):
    def test_a_constante_e_o_comentario_de_campo(self):
        self.assertEqual(cv.PALAVRAS_POR_MINUTO, 70)
        fonte = (RAIZ / 'scripts/conferir_visual.py').read_text(encoding='utf-8')
        linha = next(l for l in fonte.splitlines() if l.startswith('PALAVRAS_POR_MINUTO'))
        self.assertIn('uma gravação só', linha)
        self.assertIn('Duração real', linha)

    def test_deck_abaixo_do_limite_nao_avisa(self):
        self.assertEqual(avisos_do_deck(cv.achados(deck(*[300] * 10))), [])
        self.assertEqual(avisos_do_deck(cv.achados(deck(*[300] * 21))), [])  # 6300 palavras: 90 min, no limite

    def test_deck_acima_do_limite_avisa_com_n_m_e_d(self):
        achados = cv.achados(deck(*[350] * 20))
        self.assertEqual(achados, [('AVISO', None,
                                    'deck com 7000 palavras, cerca de 100 min de reunião para 90 min de encontro '
                                    '(estimativa: 70 palavras de tela por minuto); leve detalhe para o DOCX ou corte tela')])

    def test_o_minuto_e_arredondado_e_so_o_arredondado_passa_do_limite(self):
        self.assertEqual(avisos_do_deck(cv.achados(deck(6334))), [])  # 90,49 min: arredonda para 90
        aviso = avisos_do_deck(cv.achados(deck(6335)))                 # 90,5 min: arredonda para 91
        self.assertEqual(len(aviso), 1)
        self.assertIn('cerca de 91 min', aviso[0][2])

    def test_a_duracao_do_encontro_muda_o_limite(self):
        dados = deck(*[300] * 15)  # 4500 palavras, 64 min
        self.assertEqual(avisos_do_deck(cv.achados(dados)), [])
        self.assertEqual(avisos_do_deck(cv.achados(dados, duracao_min=64)), [])
        aviso = avisos_do_deck(cv.achados(dados, duracao_min=60))
        self.assertEqual(len(aviso), 1)
        self.assertIn('deck com 4500 palavras, cerca de 64 min de reunião para 60 min de encontro', aviso[0][2])

    def test_a_opcao_duracao_min_vale_90_por_padrao(self):
        self.assertEqual(cv.montar_parser().parse_args(['deck.html']).duracao_min, 90)
        self.assertEqual(cv.montar_parser().parse_args(['deck.html', '--duracao-min', '60']).duracao_min, 60)

    def test_o_aviso_do_deck_nao_altera_os_avisos_por_tela(self):
        pequenas = [{'tipo': 'texto', 'px': 12, 'erro': 11.5, 'n': 2, 'ex': 'nota', 'onde': 'p.nota'}]
        dados = {'secoes': [tela(1, 351, pequenas=pequenas), tela(2, 100, altura=1300), *[tela(i, 350) for i in range(3, 22)]],
                 'larguraDoc': 1280, 'alturaDoc': 15000}
        completo = cv.achados(dados)
        so_telas = cv.achados(dados, duracao_min=10 ** 6)
        self.assertEqual(len(avisos_do_deck(completo)), 1)
        self.assertEqual([a for a in completo if a not in avisos_do_deck(completo)], so_telas)
        self.assertEqual(sorted({a[1] for a in so_telas if a[1] is not None}), [1, 2])
        self.assertTrue(any('texto demais, 351 palavras' in a[2] for a in so_telas))
        self.assertTrue(any('tela alta, 1300 px' in a[2] for a in so_telas))
        self.assertTrue(any('texto corrido abaixo de 14 px' in a[2] for a in so_telas))

    def executar(self, dados, *opcoes):
        class Falso:
            def close(self): pass
            def stop(self): pass
            def screenshot(self, **_): pass
        with TemporaryDirectory() as pasta:
            html = Path(pasta) / 'deck.html'
            html.write_text('<html></html>', encoding='utf-8')
            saida = io.StringIO()
            with mock.patch.object(cv, 'medir', lambda *a, **k: (dados, Falso(), Falso(), Falso())), \
                    mock.patch.object(sys, 'argv', ['conferir_visual.py', str(html), '--saida', str(Path(pasta) / 'png'), *opcoes]), \
                    contextlib.redirect_stdout(saida):
                codigo = cv.main()
        return codigo, saida.getvalue()

    def test_o_aviso_do_deck_nao_vira_erro_nem_muda_o_codigo_de_saida(self):
        codigo, saida = self.executar(deck(*[350] * 20))
        self.assertEqual(codigo, 0)
        self.assertIn('  AVISO  deck com 7000 palavras, cerca de 100 min', saida)
        self.assertNotIn('ERRO', saida)
        codigo, saida = self.executar(deck(*[350] * 20), '--duracao-min', '120')
        self.assertEqual(codigo, 0)
        self.assertNotIn('deck com', saida)
        com_erro = deck(*[350] * 20)
        com_erro['secoes'][0]['estouros'] = [{'tipo': 'tela', 'onde': 'p', 'texto': 'x', 'dx': 9}]
        codigo, saida = self.executar(com_erro)
        self.assertEqual(codigo, 1)
        self.assertIn('deck com 7000 palavras', saida)

    def test_medidas_traz_a_linha_total_depois_das_telas(self):
        _, saida = self.executar(deck(300, 250, 200), '--medidas')
        linhas = saida.splitlines()
        indices = [n for n, l in enumerate(linhas) if l.strip().startswith('TOTAL')]
        self.assertEqual(len(indices), 1)
        telas = [n for n, l in enumerate(linhas) if l.strip().startswith('tela ')]
        self.assertTrue(telas and max(telas) < indices[0])
        total = linhas[indices[0]]
        for trecho in ('3 telas', '750 palavras', '11 min', 'estimativa'):
            with self.subTest(trecho=trecho):
                self.assertIn(trecho, total)
        _, sem_medidas = self.executar(deck(300, 250, 200))
        self.assertNotIn('TOTAL', sem_medidas)


ESTILO = 'padrao/estilo-de-escrita.md'
PESQUISADOR = 'agents/pesquisador-mercado.md'
TITULOS_DO_ESTILO = ['# Estilo de escrita', '## Princípio: simplicidade sofisticada', '## Regra-mãe de fonte',
                     '## Regras de estilo', '## Textos que evitar', '## Tom', '## Números e formatação',
                     '## Revisão final']
TITULOS_DO_PESQUISADOR = []


def item_numerado(texto, numero, titulo):
    achadas = [l for l in texto.splitlines() if l.startswith(f'{numero}. **{titulo}')]
    assert len(achadas) == 1, f'item {numero} {titulo}: {len(achadas)} linhas'
    return achadas[0]


class ParteCFonteQueNaoVale(unittest.TestCase):
    def test_o_item_6_da_regra_mae_traz_a_ordem_e_o_que_nao_vale(self):
        item = item_numerado(secao(ler(ESTILO), 'Regra-mãe de fonte'), 6, 'Dado de mercado')
        ordem = ('base pública oficial', 'associação ou órgão do setor', 'consultoria reconhecida',
                 'imprensa econômica com dado nacional', 'estimativa V4 com a conta à vista')
        posicoes = [item.index(trecho) for trecho in ordem]
        self.assertEqual(posicoes, sorted(posicoes))
        for trecho in ('blog sem autor', 'resumo de busca', 'resposta de IA', 'página que não abre',
                       'repete o número de outra sem dizer de onde tirou'):
            with self.subTest(trecho=trecho):
                self.assertIn(trecho, item)
        self.assertRegex(item, r'cita outra: a fonte é a original')
        self.assertRegex(item, r'abr[ae] e confira')

    def test_instituicao_desconhecida_diz_o_que_e_na_primeira_vez(self):
        regras = secao(ler(ESTILO), 'Regras de estilo')
        item = next(l for l in regras.splitlines() if l.startswith('- Termo técnico ou sigla'))
        self.assertIn('primeira', item)
        self.assertIn('"a <nome>, <o que é>"', item)
        self.assertRegex(item, r'[Ii]nstituição ou fonte')

    def test_os_titulos_do_estilo_e_do_pesquisador_nao_mudaram(self):
        self.assertEqual(titulos(ESTILO), TITULOS_DO_ESTILO)
        self.assertEqual(titulos(PESQUISADOR), TITULOS_DO_PESQUISADOR)

    def test_o_pesquisador_registra_a_fonte_recusada_com_um_tipo_que_ja_existe(self):
        texto = ler(PESQUISADOR)
        self.assertIn('fonte recusada', texto)
        self.assertIn('estilo-de-escrita.md', texto)
        frase = next(l for l in texto.splitlines() if 'fonte recusada' in l)
        self.assertIn('`pagina`', frase)
        self.assertIn('`sem dado`', frase)
        self.assertIn('origem do número', frase)
        tipos = re.search(r'Tipos de tentativa: (.*?)\. Resultados:', texto, re.S).group(1)
        self.assertIn('`pagina`', tipos)

    def test_o_criterio_6_do_avaliador_cita_a_regra_mae_na_nota_7(self):
        texto = ler(AVALIADORES[2][0])
        criterio = re.search(r'\*\*6\. Profundidade\.\*\*(.*?)O que é fixo', texto, re.S).group(1)
        nota7 = next(l for l in criterio.splitlines() if l.startswith('- 7:'))
        self.assertIn('regra-mãe', nota7)
        self.assertIn('recusa', nota7)
        self.assertIn('número principal', nota7)

    def test_a_tentativa_de_fonte_recusada_passa_pela_regua_do_placar(self):
        import pesquisa_camadas as pc
        url = 'https://blog.example.org/mercado-de-defumados'
        with TemporaryDirectory() as pasta:
            fonte = Path(pasta)
            (fonte / 'coleta/dinheiro').mkdir(parents=True)
            (fonte / 'coleta/dinheiro/indice.json').write_text(json.dumps([{'url': url, 'achou': False}]), encoding='utf-8')
            tentativa = {'camada': 'dinheiro', 'item': 'mercado_recorte', 'tipo': 'pagina', 'o_que': url,
                         'resultado': 'sem dado', 'detalhe': 'fonte recusada: blog sem autor'}
            validas = pc.tentativas_validas(fonte, [tentativa], ['dinheiro'])
        self.assertEqual(list(validas), ['dinheiro.mercado_recorte'])
        self.assertEqual(validas['dinheiro.mercado_recorte'][0]['detalhe'], 'fonte recusada: blog sem autor')


if __name__ == '__main__':
    unittest.main()
