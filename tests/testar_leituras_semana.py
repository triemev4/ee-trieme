"""Leituras por lente das Semanas 3 e 4: configuração, script e contrato entre guias e agentes."""
from copy import deepcopy
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

RAIZ = Path(__file__).resolve().parents[1]
SCRIPT = RAIZ / 'scripts/leituras_semana.py'
CONFIGS = {3: RAIZ / 'skills/diagnostico-marketing/lentes.json',
           4: RAIZ / 'skills/diagnostico-comercial/lentes.json'}
METODOS = {3: RAIZ / 'skills/diagnostico-marketing/metodo-marketing.md',
           4: RAIZ / 'skills/diagnostico-comercial/metodo-comercial.md'}
sys.path.insert(0, str(RAIZ / 'scripts'))
import leituras_semana as ls


def config_bruta(numero):
    return json.loads(CONFIGS[numero].read_text(encoding='utf-8'))


class ConfiguracaoDasLentes(unittest.TestCase):
    def test_configuracoes_das_duas_semanas_sao_validas(self):
        for numero, padrao in ((3, r'^M[1-9]$'), (4, r'^C[1-9]$')):
            with self.subTest(semana=numero):
                config = ls.ler_config(numero)
                ls.validar_config(config, numero)
                self.assertEqual(config['semana'], numero)
                for pergunta in config['perguntas']:
                    self.assertRegex(pergunta['id'], padrao)

    def test_telas_das_perguntas_existem_no_molde(self):
        for numero in (3, 4):
            molde = json.loads((RAIZ / f'moldes/semana-{numero}.textos.json').read_text(encoding='utf-8'))
            for pergunta in config_bruta(numero)['perguntas']:
                for tela in pergunta['telas']:
                    with self.subTest(semana=numero, pergunta=pergunta['id'], tela=tela):
                        self.assertRegex(tela, r'^tela-\d\d$')
                        self.assertIn(tela, molde)

    def test_configuracao_invalida_e_recusada(self):
        def esquema(c):
            c['esquema_lentes'] = 2

        def id_repetido(c):
            c['lentes'][1]['id'] = c['lentes'][0]['id']

        def pergunta_inexistente(c):
            c['lentes'][0]['perguntas'].append('M9')

        def pergunta_sem_lente(c):
            c['perguntas'].append({'id': 'M9', 'pergunta': 'Pergunta solta?', 'telas': ['tela-03']})

        def secao_fora(c):
            c['secao_itens'] = 'Seção que não existe'

        def limite_zero(c):
            c['limite_palavras'] = 0

        for mudar in (esquema, id_repetido, pergunta_inexistente, pergunta_sem_lente, secao_fora, limite_zero):
            with self.subTest(caso=mudar.__name__):
                config = deepcopy(config_bruta(3))
                mudar(config)
                with self.assertRaisesRegex(ValueError, 'lentes.json inválido'):
                    ls.validar_config(config, 3)

    def test_as_duas_semanas_usam_os_mesmos_titulos(self):
        c3, c4 = config_bruta(3), config_bruta(4)
        self.assertEqual(c3['titulos'], c4['titulos'])
        self.assertEqual(c3['secao_itens'], c4['secao_itens'])

    def test_caminhos_do_plugin_nas_lentes_existem(self):
        for numero in (3, 4):
            config = config_bruta(numero)
            padroes = list(config['comuns'])
            for lente in config['lentes']:
                padroes += lente['exige'] + lente['insumos']
            for padrao in padroes:
                if padrao.startswith('{plugin}/'):
                    with self.subTest(semana=numero, padrao=padrao):
                        self.assertTrue((RAIZ / padrao[len('{plugin}/'):]).is_file())

    def test_metodos_existem_e_seus_links_resolvem(self):
        for numero, metodo in METODOS.items():
            with self.subTest(semana=numero):
                self.assertTrue(metodo.is_file())
                texto = metodo.read_text(encoding='utf-8')
                self.assertGreater(len(texto.splitlines()), 20)
                for alvo in re.findall(r'\]\(([^)]+)\)', texto):
                    if re.match(r'^[a-z]+://', alvo) or alvo.startswith('#'):
                        continue
                    self.assertTrue((metodo.parent / alvo.split('#')[0]).resolve().is_file(), alvo)


class ComArvore(unittest.TestCase):
    """Árvore mínima de um cliente, com acento e espaço nos nomes das pastas."""

    def setUp(self):
        area = TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.cliente = Path(area.name).resolve() / 'EE/Clientes/1. Cliente Exemplo'
        self.ficha = self.cliente / 'Cliente Exemplo.md'
        self.texto = self.cliente / '0. Inputs e Transcrições/_texto'
        self.s3 = self.cliente / '3. Diagnóstico de Marketing'
        self.s4 = self.cliente / '4. Diagnóstico Comercial'
        for pasta in (self.texto, self.cliente / '2. Pesquisa de Mercado/_fonte', self.s3, self.s4):
            pasta.mkdir(parents=True, exist_ok=True)
        self.ficha.write_text('---\ncliente: Cliente Exemplo\n---\n\n## Meta\nexemplo\n', encoding='utf-8')
        (self.texto / 'indice.md').write_text('# Índice\n', encoding='utf-8')
        (self.texto / 'kickoff.txt').write_text('Transcrição de exemplo.\n', encoding='utf-8')
        (self.cliente / '2. Pesquisa de Mercado/_fonte/telas.md').write_text('# Telas\n', encoding='utf-8')

    def semana(self, numero):
        return self.s3 if numero == 3 else self.s4

    def leituras(self, numero):
        return self.semana(numero) / '_fonte/leituras'

    def cli(self, *args, codigo=0):
        ambiente = dict(os.environ, PYTHONUTF8='0')
        ambiente.pop('PYTHONIOENCODING', None)
        r = subprocess.run([sys.executable, '-B', str(SCRIPT), *map(str, args)], capture_output=True,
                           env=ambiente, timeout=60)
        saida, erro = r.stdout.decode('utf-8'), r.stderr.decode('utf-8')
        self.assertEqual(r.returncode, codigo, saida + erro)
        return saida, erro

    def gravar(self, texto, nome='leitura-meta.md', numero=3):
        caminho = self.leituras(numero) / nome
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_text(texto, encoding='utf-8')
        return caminho

    def conferir(self, caminho, *extra, codigo=0, numero=3):
        return self.cli('conferir', '--numero', numero, caminho, *extra, codigo=codigo)

    def indice(self, numero, codigo=0):
        saida, _ = self.cli('indice', '--numero', numero, '--semana', self.semana(numero),
                            '--ficha', self.ficha, codigo=codigo)
        dados = json.loads((self.leituras(numero) / 'indice.json').read_text(encoding='utf-8'))
        return saida, dados


class Indice(ComArvore):
    def test_indice_lista_lentes_com_insumo_e_as_que_ficaram_sem(self):
        saida, dados = self.indice(3)
        self.assertEqual([l['id'] for l in dados['lentes']], ['meta'])
        self.assertEqual([l['id'] for l in dados['sem_dado']], ['comprador', 'midia', 'concorrencia'])
        for item in dados['sem_dado']:
            self.assertTrue(item['faltou'])
            for padrao in item['faltou']:
                self.assertTrue(padrao.startswith('<semana>/'), padrao)
        self.assertEqual(saida.strip(), 'Leituras da Semana 3: com insumo 1, sem insumo 3.')
        auditoria = self.s3 / '_fonte/auditoria/auditoria.md'
        auditoria.parent.mkdir(parents=True)
        auditoria.write_text('# Auditoria\n', encoding='utf-8')
        saida, dados = self.indice(3)
        self.assertEqual([l['id'] for l in dados['lentes']], ['meta', 'comprador'])
        self.assertEqual(saida.strip(), 'Leituras da Semana 3: com insumo 2, sem insumo 2.')

    def test_indice_resolve_caminhos_absolutos_e_so_lista_o_que_existe(self):
        _, dados = self.indice(3)
        for lente in dados['lentes']:
            for caminho in lente['insumos']:
                self.assertNotIn('\\', caminho)
                self.assertTrue(Path(caminho).is_absolute(), caminho)
                self.assertTrue(Path(caminho).is_file(), caminho)
        meta = dados['lentes'][0]
        self.assertIn(self.ficha.as_posix(), meta['insumos'])
        self.assertIn((RAIZ / 'skills/diagnostico-marketing/metodo-marketing.md').as_posix(), meta['insumos'])
        self.assertTrue(meta['saida'].endswith('_fonte/leituras/leitura-meta.md'))
        self.assertTrue(dados['decisao'].endswith('_fonte/leituras/decisao.md'))
        self.assertTrue(dados['uso'].endswith('_fonte/leituras/uso.md'))

    def test_indice_liga_as_perguntas_as_lentes_com_insumo(self):
        _, dados = self.indice(3)
        perguntas = {p['id']: p for p in dados['perguntas']}
        self.assertEqual(perguntas['M1']['lentes'], ['meta'])
        self.assertEqual(perguntas['M3']['lentes'], [])
        originais = {p['id']: p['telas'] for p in config_bruta(3)['perguntas']}
        self.assertEqual({pid: p['telas'] for pid, p in perguntas.items()}, originais)
        _, dados = self.indice(4)
        perguntas = {p['id']: p['lentes'] for p in dados['perguntas']}
        self.assertEqual(perguntas['C1'], ['capacidade'])
        self.assertEqual(perguntas['C2'], ['processo'])
        self.assertEqual(perguntas['C4'], ['gestao'])

    def test_indice_exige_a_ficha(self):
        _, erro = self.cli('indice', '--numero', 3, '--semana', self.s3,
                           '--ficha', self.cliente / 'Outra.md', codigo=1)
        self.assertIn('ficha não encontrada', erro)

    def test_indice_refeito_preserva_leituras_e_decisao(self):
        self.indice(3)
        conteudos = {'leitura-meta.md': 'leitura antiga ç\n', 'decisao.md': 'decisão antiga\n', 'uso.md': 'uso antigo\n'}
        for nome, texto in conteudos.items():
            (self.leituras(3) / nome).write_text(texto, encoding='utf-8')
        antes = {nome: (self.leituras(3) / nome).read_bytes() for nome in conteudos}
        self.indice(3)
        for nome, bruto in antes.items():
            self.assertEqual((self.leituras(3) / nome).read_bytes(), bruto, nome)

    def test_indice_expande_curingas(self):
        (self.texto / 'diagnostico.txt').write_text('Outra transcrição.\n', encoding='utf-8')
        _, dados = self.indice(4)
        processo = next(l for l in dados['lentes'] if l['id'] == 'processo')
        for nome in ('kickoff.txt', 'diagnostico.txt'):
            self.assertIn((self.texto / nome).as_posix(), processo['insumos'])
        anuncio = self.s3 / '_fonte/anuncios/concorrentes/x/2026-01-01/ad-001/meta.json'
        anuncio.parent.mkdir(parents=True)
        anuncio.write_text('{}', encoding='utf-8')
        _, dados = self.indice(3)
        self.assertIn('concorrencia', [l['id'] for l in dados['lentes']])
        concorrencia = next(l for l in dados['lentes'] if l['id'] == 'concorrencia')
        self.assertIn(anuncio.as_posix(), concorrencia['insumos'])


TITULOS = config_bruta(3)['titulos']


def texto_leitura(itens=None, extra=0, titulos=TITULOS, vazia=None):
    """Sete títulos, cada seção com 'Observação (N01).': 24 palavras nos títulos e 14 nas seções."""
    partes = []
    for titulo in titulos:
        corpo = 'Observação (N01).'
        if titulo == 'O que não pode ficar de fora' and itens:
            corpo += '\n' + itens
        if titulo == vazia:
            corpo = ''
        partes.append(f'## {titulo}\n{corpo}\n')
    if extra:
        partes[0] = partes[0].rstrip('\n') + ' ' + ' '.join(['palavra'] * extra) + '\n'
    return '\n'.join(partes)


class Conferir(ComArvore):
    def test_conferir_cobra_titulos_ordem_e_limite(self):
        limite = ls.ler_config(3)['limite_palavras']
        self.assertEqual(ls.contar_palavras(texto_leitura()), 38)
        saida, _ = self.conferir(self.gravar(texto_leitura(extra=limite - 38)))
        self.assertIn(f'{limite} palavras', saida)
        self.assertEqual(saida.strip(), f'Leitura conferida: sete títulos, {limite} palavras.')
        _, erro = self.conferir(self.gravar(texto_leitura(extra=limite - 37)), codigo=1)
        self.assertIn(f'{limite + 1} palavras incluindo títulos e origens; limite de {limite}', erro)
        trocados = [('Conclusão' if t == 'E daí' else t) for t in TITULOS]
        _, erro = self.conferir(self.gravar(texto_leitura(titulos=trocados)), codigo=1)
        self.assertIn('títulos', erro)
        _, erro = self.conferir(self.gravar(texto_leitura(vazia='Confronto com o cliente')), codigo=1)
        self.assertIn('texto em cada seção', erro)

    def test_conferir_usa_o_limite_da_configuracao(self):
        config = config_bruta(3)
        config['limite_palavras'] = 50
        copia = self.cliente / 'lentes-50.json'
        copia.write_text(json.dumps(config, ensure_ascii=False), encoding='utf-8')
        caminho = self.gravar(texto_leitura(extra=13))
        _, erro = self.conferir(caminho, '--config', copia, codigo=1)
        self.assertIn('51 palavras', erro)
        self.assertIn('limite de 50', erro)
        self.conferir(caminho)

    def test_conferir_cobra_marcador_da_propria_lente(self):
        casos = [
            ('- [meta-1] item · N01 · muda X', None),
            ('- [midia-1] item · N01 · muda X', 'marcador de outra lente: [midia-1]'),
            ('- [meta-1] item · N01 · muda X\n- [meta-1] outro · N02 · muda Y', 'marcador repetido: [meta-1]'),
            ('\n'.join(f'- [meta-{n}] item {n} · N0{n} · muda X' for n in range(1, 5)), 'mais de três itens marcados'),
            ('nada além dos achados', None),
        ]
        for itens, mensagem in casos:
            with self.subTest(itens=itens):
                caminho = self.gravar(texto_leitura(itens=itens))
                if mensagem is None:
                    self.conferir(caminho)
                else:
                    _, erro = self.conferir(caminho, codigo=1)
                    self.assertIn(mensagem, erro)
        texto = texto_leitura(itens='- [meta-1] a · N01 · muda X\n* [meta-2] b · N02 · muda Y')
        self.assertEqual(ls.itens_marcados(texto, config_bruta(3)), ['meta-1', 'meta-2'])

    def test_conferir_recusa_arquivo_que_nao_e_de_uma_lente(self):
        for nome in ('leitura-xyz.md', 'notas.md'):
            with self.subTest(nome=nome):
                _, erro = self.conferir(self.gravar(texto_leitura(), nome=nome), codigo=1)
                self.assertIn('leitura-<id>.md de uma lente da semana', erro)


TITULOS_DECISAO = ['Resposta', 'O que sustenta', 'A conta', 'A hipótese mais fraca',
                   'O que faria a recomendação mudar', 'Onde as leituras discordam', 'Para o deck']


class Estado(ComArvore):
    def gravar_leitura(self, lente, itens=None, numero=3):
        return self.gravar(texto_leitura(itens=itens), nome=f'leitura-{lente}.md', numero=numero)

    def gravar_decisao(self, ids, sem=None, numero=3):
        blocos = []
        for pid in ids:
            partes = [f'## {pid} · Pergunta de exemplo?']
            for titulo in TITULOS_DECISAO:
                if (pid, titulo) != sem:
                    partes.append(f'### {titulo}\nTexto de {titulo.lower()} (N01).')
            blocos.append('\n\n'.join(partes))
        caminho = self.leituras(numero) / 'decisao.md'
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_text('# Decisão\n\n' + '\n\n'.join(blocos) + '\n', encoding='utf-8')

    def gravar_uso(self, linhas, numero=3):
        tabela = ['| Item | Lente | Destino | Motivo |', '|---|---|---|---|', *linhas]
        (self.leituras(numero) / 'uso.md').write_text('\n'.join(tabela) + '\n', encoding='utf-8')

    def estado(self, *extra, numero=3):
        saida, _ = self.cli('estado', '--numero', numero, '--semana', self.semana(numero), *extra)
        dados = json.loads((self.leituras(numero) / 'estado.json').read_text(encoding='utf-8'))
        return saida, dados

    def test_estado_ausente_sem_indice(self):
        saida, dados = self.estado()
        self.assertEqual(dados['veredito'], 'ausente')
        self.assertEqual(dados['motivos'], ['indice.json ausente'])
        self.assertEqual(saida.splitlines(), ['Leituras da Semana 3: ausente, 1 motivos.', 'Motivo: indice.json ausente'])

    def test_estado_aponta_leitura_ausente_e_reprovada(self):
        auditoria = self.s3 / '_fonte/auditoria/auditoria.md'
        auditoria.parent.mkdir(parents=True)
        auditoria.write_text('# Auditoria\n', encoding='utf-8')
        self.indice(3)
        trocados = [('Conclusão' if t == 'E daí' else t) for t in TITULOS]
        caminho = self.gravar(texto_leitura(titulos=trocados))
        _, erro = self.conferir(caminho, codigo=1)
        mensagem = erro.strip().removeprefix('Erro: ')
        _, dados = self.estado()
        self.assertIn('leitura ausente para comprador', dados['motivos'])
        self.assertIn(f'leitura meta reprovada: {mensagem}', dados['motivos'])
        self.assertEqual(dados['veredito'], 'pela metade')
        self.assertEqual(dados['lentes'], ['meta', 'comprador'])
        self.assertEqual(dados['leituras_validas'], [])

    def test_estado_cobra_um_bloco_de_decisao_por_pergunta(self):
        self.indice(3)
        self.gravar_leitura('meta')
        _, dados = self.estado()
        self.assertEqual(dados['motivos'], [f'decisao.md ausente para M{n}' for n in range(1, 5)])
        self.gravar_decisao(['M1', 'M2'])
        _, dados = self.estado()
        self.assertEqual(dados['motivos'], ['decisao.md sem bloco para M3', 'decisao.md sem bloco para M4'])
        self.gravar_decisao(['M1', 'M2', 'M3', 'M4'], sem=('M1', 'Para o deck'))
        _, dados = self.estado()
        self.assertEqual(dados['motivos'], ['decisao.md incompleta para M1: falta Para o deck'])

    def test_estado_com_deck_cobra_destino_de_cada_item(self):
        self.indice(3)
        self.gravar_leitura('meta', itens='- [meta-1] a · N01 · muda X\n- [meta-2] b · N02 · muda Y')
        self.gravar_decisao(['M1', 'M2', 'M3', 'M4'])
        _, dados = self.estado()
        self.assertEqual(dados['motivos'], [])
        _, dados = self.estado('--deck')
        self.assertEqual(dados['motivos'], ['uso.md ausente com leitura válida'])
        self.gravar_uso(['| `[meta-1]` | meta | tela 03 | |'])
        _, dados = self.estado('--deck')
        self.assertEqual(dados['motivos'], ['uso.md sem destino para meta-2'])
        self.gravar_uso(['| meta-1 | meta | tela 03 | |', 'meta-2 | meta | fora | '])
        _, dados = self.estado('--deck')
        self.assertEqual(dados['motivos'], ['uso.md sem motivo para meta-2'])
        self.gravar_uso(['| meta-1 | meta | tela 03 | |', '| meta-2 | meta | | |'])
        _, dados = self.estado('--deck')
        self.assertEqual(dados['motivos'], ['uso.md sem destino para meta-2'])

    def test_estado_com_avaliacao_cobra_o_arquivo(self):
        self.indice(3)
        self.gravar_leitura('meta')
        self.gravar_decisao(['M1', 'M2', 'M3', 'M4'])
        avaliacao = self.cliente / '_ensaios-internos/qualidade-semana-3.md'
        _, dados = self.estado('--avaliacao', avaliacao)
        self.assertEqual(dados['motivos'], ['avaliação ausente'])
        avaliacao.parent.mkdir(parents=True)
        avaliacao.write_text('  \n', encoding='utf-8')
        _, dados = self.estado('--avaliacao', avaliacao)
        self.assertEqual(dados['motivos'], ['avaliação ausente'])

    def test_estado_completo_nao_tem_motivos(self):
        self.indice(3)
        self.gravar_leitura('meta', itens='- [meta-1] a · N01 · muda X\n- [meta-2] b · N02 · muda Y')
        self.gravar_decisao(['M1', 'M2', 'M3', 'M4'])
        self.gravar_uso(['| [meta-1] | meta | tela 03 | |', '| meta-2 | meta | fora | repete a tela 05 |'])
        avaliacao = self.cliente / '_ensaios-internos/qualidade-semana-3.md'
        avaliacao.parent.mkdir(parents=True)
        avaliacao.write_text('Média 7,5.\n', encoding='utf-8')
        saida, dados = self.estado('--deck', '--avaliacao', avaliacao)
        self.assertEqual(dados['veredito'], 'completa')
        self.assertEqual(dados['motivos'], [])
        self.assertEqual(dados['leituras_validas'], ['meta'])
        self.assertEqual(dados['sem_dado'], ['comprador', 'midia', 'concorrencia'])
        self.assertEqual(saida.strip(), 'Leituras da Semana 3: completa, 0 motivos.')

    def test_estado_ignora_leitura_de_lente_fora_do_indice(self):
        self.indice(3)
        self.gravar_leitura('meta')
        self.gravar_leitura('midia', itens='- [midia-1] a · N01 · muda X')
        self.gravar_decisao(['M1', 'M2', 'M3', 'M4'])
        self.gravar_uso([])
        _, dados = self.estado('--deck')
        self.assertEqual(dados['motivos'], [])
        self.assertEqual(dados['leituras_validas'], ['meta'])


TELA_DO_DECK = ('<section><div class="eyebrow">{eyebrow}</div><h2>{titulo}</h2><p>{texto}</p></section>')


class Pacote(ComArvore):
    """O pacote que o redator abre numa mensagem só: seções juntas, em poucas partes."""

    def setUp(self):
        super().setUp()
        self.indice(3)

    def pacote(self, numero=3, codigo=0):
        saida, erro = self.cli('pacote', '--numero', numero, '--semana', self.semana(numero),
                               '--ficha', self.ficha, codigo=codigo)
        arquivo = self.leituras(numero) / 'pacote-redator.json'
        if codigo:
            return saida, erro
        return saida, json.loads(arquivo.read_text(encoding='utf-8'))

    def partes(self, dados):
        return [Path(p).read_text(encoding='utf-8') for p in dados['partes']]

    def cabecalhos(self, dados):
        """(título, origem) de cada seção, na ordem das partes, lidos das linhas de abertura."""
        achados = []
        for texto in self.partes(dados):
            for linha in texto.splitlines():
                m = re.fullmatch(r'# (.+) · origem: ((?:[A-Za-z]:)?/\S.*)', linha)
                if m:
                    achados.append((m.group(1), m.group(2)))
        return achados

    def gravar_arquivo(self, caminho, texto):
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_text(texto, encoding='utf-8')
        return caminho

    def montar_semana_3(self):
        """Decisão, uma leitura válida (meta) e uma inválida (comprador), auditoria, ficha e deck da Semana 2."""
        auditoria = self.gravar_arquivo(self.s3 / '_fonte/auditoria/auditoria.md', '# Auditoria\nTexto da auditoria.\n')
        self.indice(3)
        meta = self.gravar_arquivo(self.leituras(3) / 'leitura-meta.md', texto_leitura())
        self.gravar_arquivo(self.leituras(3) / 'leitura-comprador.md', 'texto solto, sem os sete títulos\n')
        decisao = self.gravar_arquivo(self.leituras(3) / 'decisao.md', '# Decisão\n\n## M1 · Pergunta?\nResposta.\n')
        self.ficha.write_text('---\ncliente: Cliente Exemplo\n---\n\n## Status\n- [x] Semana 2\n\n'
                              '## Meta\nMeta de exemplo.\n\n## Anotação sem uso\nNão entra no pacote.\n', encoding='utf-8')
        deck = self.gravar_arquivo(self.cliente / '2. Pesquisa de Mercado/V4_Cliente_Pesquisa.html', '<html><body>'
                                   + TELA_DO_DECK.format(eyebrow='Próximos passos', titulo='Trava', texto='Texto da trava.')
                                   + TELA_DO_DECK.format(eyebrow='Segunda tela', titulo='Posição 2', texto='Entra pela posição.')
                                   + TELA_DO_DECK.format(eyebrow='Outro assunto', titulo='Fora', texto='Fica de fora.')
                                   + '</body></html>')
        return auditoria, meta, decisao, deck

    def test_pacote_junta_as_secoes_na_ordem(self):
        auditoria, meta, decisao, deck = self.montar_semana_3()
        saida, dados = self.pacote()
        origens = [o for _, o in self.cabecalhos(dados)]
        raiz = RAIZ.as_posix()
        self.assertEqual(origens, [
            decisao.resolve().as_posix(), meta.resolve().as_posix(), self.ficha.resolve().as_posix(),
            deck.resolve().as_posix(),
            f'{raiz}/skills/diagnostico-marketing/metodo-marketing.md',
            f'{raiz}/skills/diagnostico-marketing/biblioteca-marketing.md',
            f'{raiz}/skills/estruturacao-estrategica/esqueleto/semana-3-diagnostico-marketing.md',
            f'{raiz}/skills/estruturacao-estrategica/base-de-todo-encontro.md',
            f'{raiz}/padrao/estilo-de-escrita.md',
            auditoria.resolve().as_posix()])
        self.assertEqual([s['origem'] for s in dados['secoes']], origens)
        self.assertNotIn('leitura-comprador', ' '.join(self.partes(dados)))
        texto = '\n'.join(self.partes(dados))
        self.assertIn('Meta de exemplo.', texto)
        self.assertIn('Texto da trava.', texto)
        self.assertIn('Entra pela posição.', texto)
        self.assertNotIn('Fica de fora.', texto)
        self.assertNotIn('Não entra no pacote.', texto)
        self.assertEqual(len(dados['invalidas']), 1)
        self.assertIn('sete títulos', dados['invalidas'][0]['motivo'])
        self.assertTrue(dados['invalidas'][0]['origem'].endswith('leitura-comprador.md'))

    def test_pacote_respeita_o_limite_por_parte(self):
        self.montar_semana_3()
        grande = ''.join(f'linha {n:05d} da ficha grande, com texto de enchimento para passar do limite.\n'
                         for n in range(1, 2001))
        self.ficha.write_text('---\ncliente: Cliente Exemplo\n---\n\n## Status\n- [x] Semana 2\n\n## Meta\n' + grande,
                              encoding='utf-8')
        for n in range(1, 5):
            self.gravar_arquivo(self.s3 / f'_fonte/anuncios/c/{n}/meta.json', f'{{"n": {n}, "texto": "' + 'x' * 25000 + '"}')
        _, dados = self.pacote()
        textos = self.partes(dados)
        self.assertGreater(len(textos), 3)
        self.assertEqual(dados['caracteres'], [len(t) for t in textos])
        for texto in textos:
            self.assertLessEqual(len(texto), 60000)
        cabecalhos = self.cabecalhos(dados)
        sem_continuacao = [o for t, o in cabecalhos if '(continuação)' not in t]
        self.assertEqual(len(sem_continuacao), len(set(sem_continuacao)))
        self.assertEqual(set(sem_continuacao), {o for _, o in cabecalhos})
        ficha = [t for t, o in cabecalhos if o == self.ficha.resolve().as_posix()]
        self.assertGreater(len(ficha), 1)
        self.assertEqual(sum('(continuação)' in t for t in ficha), len(ficha) - 1)
        junto = '\n'.join(textos)
        for n in range(1, 2001):
            self.assertEqual(junto.count(f'linha {n:05d} da ficha grande'), 1, n)
        # seção que cabe no limite não é cortada: cada meta.json está inteiro numa parte só
        for n in range(1, 5):
            conteudo = (self.s3 / f'_fonte/anuncios/c/{n}/meta.json').read_text(encoding='utf-8')
            self.assertEqual(sum(conteudo in t for t in textos), 1, n)
        self.assertEqual([s['parte'] for s in dados['secoes']], sorted(s['parte'] for s in dados['secoes']))

    def test_pacote_lista_o_que_falta_sem_erro(self):
        self.gravar_arquivo(self.leituras(3) / 'decisao.md', '# Decisão\n')
        saida, dados = self.pacote()
        esperados = [a['esperado'] for a in dados['ausentes']]
        self.assertTrue(any(e.endswith('_fonte/auditoria/auditoria.md') for e in esperados), esperados)
        self.assertTrue(any('2. Pesquisa de Mercado' in e for e in esperados), esperados)
        for ausente in dados['ausentes']:
            self.assertTrue(ausente['titulo'])
        self.assertEqual(saida.strip(), f'Pacote do redator da Semana 3: {len(dados["partes"])} partes, '
                         f'{len(dados["secoes"])} seções, {len(dados["ausentes"])} ausentes.')
        self.assertRegex(saida.strip(), r'^Pacote do redator da Semana 3: \d+ partes, \d+ seções, \d+ ausentes\.$')

    def test_pacote_exige_a_ficha(self):
        _, erro = self.cli('pacote', '--numero', 3, '--semana', self.s3, '--ficha', self.cliente / 'Outra.md', codigo=1)
        self.assertIn('ficha não encontrada', erro)

    def test_pacote_nao_inclui_o_molde(self):
        self.montar_semana_3()
        molde = RAIZ / 'moldes/semana-3.textos.json'
        dados_molde = json.loads(molde.read_text(encoding='utf-8'))
        marca = dados_molde['tela-14']['titulo']
        self.assertGreater(len(marca), 30)
        _, dados = self.pacote()
        for texto in self.partes(dados):
            self.assertNotIn(marca, texto)
            self.assertNotIn('"tela-14"', texto)
        self.assertEqual(dados['molde'], molde.resolve().as_posix())
        self.assertTrue(Path(dados['molde']).is_file())
        self.assertNotIn(dados['molde'], [s['origem'] for s in dados['secoes']])

    def test_pacote_e_o_mesmo_em_duas_rodadas(self):
        self.montar_semana_3()
        _, primeira = self.pacote()
        bytes1 = [Path(p).read_bytes() for p in primeira['partes']]
        indice1 = (self.leituras(3) / 'pacote-redator.json').read_bytes()
        _, segunda = self.pacote()
        self.assertEqual(segunda, primeira)
        self.assertEqual([Path(p).read_bytes() for p in segunda['partes']], bytes1)
        self.assertEqual((self.leituras(3) / 'pacote-redator.json').read_bytes(), indice1)

    def test_pacote_apaga_as_partes_da_rodada_anterior(self):
        self.montar_semana_3()
        velha = self.gravar_arquivo(self.leituras(3) / 'pacote-redator-9.md', 'sobra de outra rodada\n')
        _, dados = self.pacote()
        self.assertFalse(velha.exists())
        self.assertEqual(sorted(p.name for p in self.leituras(3).glob('pacote-redator-*.md')),
                         sorted(Path(p).name for p in dados['partes']))

    def test_pacote_da_semana_4_traz_as_telas_das_semanas_anteriores(self):
        self.indice(4)
        for pasta, eyebrow in (('2. Pesquisa de Mercado', 'Concorrentes'), ('3. Diagnóstico de Marketing', 'Próximos passos')):
            raiz = self.cliente / pasta
            self.gravar_arquivo(raiz / 'V4_Cliente.html', '<html><body>' + TELA_DO_DECK.format(
                eyebrow=eyebrow, titulo='Título', texto=f'Texto de {pasta}.') + '</body></html>')
            self.gravar_arquivo(raiz / 'detalhe-cliente.html', '<html><body>' + TELA_DO_DECK.format(
                eyebrow=eyebrow, titulo='Detalhe', texto=f'Detalhe de {pasta}.') + '</body></html>')
            self.gravar_arquivo(raiz / '_rascunho.html', '<html><body>' + TELA_DO_DECK.format(
                eyebrow=eyebrow, titulo='Rascunho', texto=f'Rascunho de {pasta}.') + '</body></html>')
        _, dados = self.pacote(4)
        texto = '\n'.join(self.partes(dados))
        for pasta in ('2. Pesquisa de Mercado', '3. Diagnóstico de Marketing'):
            self.assertIn(f'Texto de {pasta}.', texto)
            self.assertNotIn(f'Detalhe de {pasta}.', texto)
            self.assertNotIn(f'Rascunho de {pasta}.', texto)
        raiz = RAIZ.as_posix()
        origens = [o for _, o in self.cabecalhos(dados)]
        self.assertIn(f'{raiz}/skills/diagnostico-comercial/metodo-comercial.md', origens)
        self.assertIn(f'{raiz}/skills/diagnostico-comercial/biblioteca-comercial.md', origens)
        self.assertIn(f'{raiz}/skills/estruturacao-estrategica/esqueleto/semana-4-diagnostico-comercial.md', origens)
        self.assertIn(f'{raiz}/skills/diagnostico-comercial/fluxo-comercial.md', origens)
        self.assertIn(f'{raiz}/padrao/dores-comerciais.md', origens)
        self.assertEqual(dados['molde'], (RAIZ / 'moldes/semana-4.textos.json').resolve().as_posix())

    def test_pacote_das_duas_semanas_esta_configurado(self):
        for numero in (3, 4):
            config = config_bruta(numero)
            with self.subTest(semana=numero):
                self.assertIn('pacote', config)
                ls.validar_config(config, numero)
                ls.validar_pacote(config)
                pacote = config['pacote']
                padroes = [pacote['decisao'], pacote['molde']]
                for chave in ('metodo', 'biblioteca', 'esqueleto', 'base', 'estilo', 'insumos'):
                    padroes += pacote[chave]
                do_plugin = [p for p in padroes if p.startswith('{plugin}/')]
                self.assertGreaterEqual(len(do_plugin), 6)
                for padrao in padroes:
                    if '{plugin}' in padrao:
                        self.assertTrue((RAIZ / padrao[len('{plugin}/'):]).is_file(), padrao)
                for anterior in pacote['anteriores']:
                    self.assertTrue(anterior['titulo'] and anterior['pasta'] and anterior['telas'])

    def test_configuracao_de_pacote_invalida_e_recusada(self):
        def sem_pacote(c):
            del c['pacote']

        def sem_molde(c):
            c['pacote']['molde'] = ''

        def metodo_solto(c):
            c['pacote']['metodo'] = 'metodo.md'

        def anterior_sem_telas(c):
            c['pacote']['anteriores'][0]['telas'] = []

        for mudar in (sem_pacote, sem_molde, metodo_solto, anterior_sem_telas):
            with self.subTest(caso=mudar.__name__):
                config = deepcopy(config_bruta(3))
                mudar(config)
                with self.assertRaisesRegex(ValueError, 'lentes.json inválido'):
                    ls.validar_pacote(config)


AGENTES_NOVOS = ('analista-diagnostico', 'analista-estrategia', 'avaliador-marketing', 'avaliador-comercial')


def cabecalho_e_corpo(caminho):
    texto = caminho.read_text(encoding='utf-8-sig')
    _, cabecalho, corpo = texto.split('---\n', 2)
    campos = dict(linha.split(':', 1) for linha in cabecalho.splitlines() if ':' in linha)
    return {chave.strip(): valor.strip() for chave, valor in campos.items()}, corpo


class ContratoDosAgentes(unittest.TestCase):
    def test_agentes_novos_rodam_em_opus_e_so_leem_e_gravam(self):
        for nome in AGENTES_NOVOS:
            with self.subTest(agente=nome):
                caminho = RAIZ / f'agents/{nome}.md'
                self.assertTrue(caminho.is_file())
                campos, _ = cabecalho_e_corpo(caminho)
                self.assertEqual(campos.get('name'), nome)
                self.assertEqual(campos.get('model'), 'opus')
                self.assertEqual(campos.get('tools'), 'Read, Grep, Glob, Write')
                if nome.startswith('analista-'):
                    self.assertEqual(campos.get('effort'), 'high')

    def test_titulos_da_leitura_sao_os_da_configuracao(self):
        _, corpo = cabecalho_e_corpo(RAIZ / 'agents/analista-diagnostico.md')
        titulos = [t for t, _ in ls.secoes(corpo)]
        for numero in (3, 4):
            with self.subTest(semana=numero):
                self.assertEqual(titulos, config_bruta(numero)['titulos'])

    def test_decisao_tem_os_titulos_que_o_estado_cobra(self):
        linhas = (RAIZ / 'agents/analista-estrategia.md').read_text(encoding='utf-8').splitlines()
        for titulo in ls.COBRADOS_NA_DECISAO:
            self.assertIn(f'### {titulo}', linhas)

    def test_avaliadores_gravam_no_arquivo_que_o_guia_passa(self):
        for nome in ('avaliador-marketing', 'avaliador-comercial'):
            with self.subTest(agente=nome):
                texto = (RAIZ / f'agents/{nome}.md').read_text(encoding='utf-8')
                for trecho in ('## Lista de defeitos', '## Objeções', 'Só avalie.'):
                    self.assertIn(trecho, texto)


class ContratoDosGuias(unittest.TestCase):
    def conferir_guia(self, guia, numero, antes, depois, avaliador, metodo):
        texto = (RAIZ / guia).read_text(encoding='utf-8')
        passo = texto.find('## 3b. Ler por lente e decidir')
        self.assertGreater(passo, -1)
        self.assertGreater(passo, texto.find(antes))
        self.assertGreater(texto.find(antes), -1)
        self.assertGreater(texto.find(depois), -1)
        self.assertLess(passo, texto.find(depois))
        for comando in (f'leituras_semana.py" indice --numero {numero}', f'conferir --numero {numero}',
                        f'pacote --numero {numero}'):
            self.assertIn(comando, texto)
        for agente in ('ee-trieme:analista-diagnostico', 'ee-trieme:analista-estrategia', f'ee-trieme:{avaliador}'):
            self.assertIn(agente, texto)
        self.assertGreaterEqual(texto.count('sem passar `model`'), 3)
        for citado in (metodo, 'uso.md', f'qualidade-semana-{numero}.md'):
            self.assertIn(citado, texto)
        escrita = (RAIZ / guia).parent / 'escrita-do-deck.md'
        self.assertIn(f'estado --numero {numero}', escrita.read_text(encoding='utf-8'))
        self.assertIn('pacote-redator.json', escrita.read_text(encoding='utf-8'))

    def test_guia_da_semana_3_chama_a_camada_de_leitura(self):
        self.conferir_guia('skills/diagnostico-marketing/SKILL.md', 3, '## 3. Coletar',
                           '## 4. Escrever, pelo redator', 'avaliador-marketing', 'metodo-marketing.md')

    def test_guia_da_semana_4_chama_a_camada_de_leitura(self):
        self.conferir_guia('skills/diagnostico-comercial/SKILL.md', 4, '## 3. Contas pelo Python',
                           '## 4. Escrever, pelo redator', 'avaliador-comercial', 'metodo-comercial.md')

    def test_maestro_lista_os_agentes_que_rodam_no_proprio_modelo(self):
        texto = (RAIZ / 'skills/estruturacao-estrategica/SKILL.md').read_text(encoding='utf-8')
        for agente in AGENTES_NOVOS:
            self.assertIn(agente, texto)
        self.assertIn('nas Semanas 2 a 4, avaliador', texto)

    def test_planejamento_le_as_decisoes_das_semanas_3_e_4(self):
        texto = (RAIZ / 'skills/plano-final/SKILL.md').read_text(encoding='utf-8')
        self.assertIn('3. Diagnóstico de Marketing/_fonte/leituras/decisao.md', texto)
        self.assertIn('4. Diagnóstico Comercial/_fonte/leituras/decisao.md', texto)

    def test_todo_agente_citado_nos_guias_existe(self):
        orfaos = []
        for guia in (RAIZ / 'skills').rglob('SKILL.md'):
            for nome in re.findall(r'(?<![/\w])ee-trieme:([a-z0-9-]+)', guia.read_text(encoding='utf-8')):
                if not (RAIZ / f'agents/{nome}.md').is_file() and not (RAIZ / f'skills/{nome}').is_dir():
                    orfaos.append(f'{guia.relative_to(RAIZ)}: {nome}')
        self.assertEqual(orfaos, [])


GUIAS_DE_DECK = {3: ('skills/diagnostico-marketing', 'biblioteca-marketing.md'),
                 4: ('skills/diagnostico-comercial', 'biblioteca-comercial.md')}


class FluxoEnxuto(ComArvore):
    """Quem escreve o deck, quem monta e a biblioteca de regras das Semanas 3 e 4."""

    def test_redator_pensa_em_opus_e_montador_monta_em_sonnet(self):
        campos, _ = cabecalho_e_corpo(RAIZ / 'agents/redator-deck.md')
        self.assertEqual(campos.get('name'), 'redator-deck')
        self.assertEqual(campos.get('model'), 'opus')
        ferramentas = [f.strip() for f in campos.get('tools', '').split(',')]
        self.assertIn('Write', ferramentas)
        self.assertIn('Bash', ferramentas)
        campos, _ = cabecalho_e_corpo(RAIZ / 'agents/montador-deck.md')
        self.assertEqual(campos.get('name'), 'montador-deck')
        self.assertEqual(campos.get('model'), 'sonnet')
        self.assertEqual(campos.get('tools'), 'Read, Grep, Glob, Edit, Bash')

    def test_guias_separam_quem_escreve_de_quem_monta(self):
        for numero, (pasta, _) in GUIAS_DE_DECK.items():
            with self.subTest(semana=numero):
                guia = (RAIZ / pasta / 'SKILL.md').read_text(encoding='utf-8')
                for citado in ('ee-trieme:redator-deck', 'ee-trieme:montador-deck', 'tres-degraus.md',
                               'escrita-do-deck.md'):
                    self.assertIn(citado, guia)
                for fora in ('preencher_molde.py', 'preparar_entrega.py'):
                    self.assertNotIn(fora, guia)
                escrita = (RAIZ / pasta / 'escrita-do-deck.md').read_text(encoding='utf-8')
                for citado in ('preencher_molde.py', 'preparar_entrega.py', '--modo rascunho', '--modo final'):
                    self.assertIn(citado, escrita)
                self.assertIn('## 5. Montagem', escrita.splitlines())

    def test_os_tres_degraus_estao_escritos_e_o_maestro_aponta(self):
        degraus = RAIZ / 'skills/estruturacao-estrategica/tres-degraus.md'
        self.assertTrue(degraus.is_file())
        texto = degraus.read_text(encoding='utf-8')
        for palavra in ('Pensar', 'Montar', 'Calcular'):
            self.assertIn(palavra, texto)
        maestro = (RAIZ / 'skills/estruturacao-estrategica/SKILL.md').read_text(encoding='utf-8')
        for citado in ('tres-degraus.md', 'redator-deck', 'montador-deck'):
            self.assertIn(citado, maestro)

    def test_biblioteca_entra_nos_insumos_de_toda_lente(self):
        for numero, (pasta, nome) in GUIAS_DE_DECK.items():
            with self.subTest(semana=numero):
                comuns = config_bruta(numero)['comuns']
                self.assertTrue(any(padrao.endswith(nome) for padrao in comuns), comuns)
                biblioteca = RAIZ / pasta / nome
                self.assertTrue(biblioteca.is_file())
                _, dados = self.indice(numero)
                self.assertTrue(dados['lentes'])
                for lente in dados['lentes']:
                    self.assertIn(biblioteca.as_posix(), lente['insumos'], lente['id'])

    def test_planejamento_le_o_metodo_da_semana_5(self):
        guia = (RAIZ / 'skills/plano-final/SKILL.md').read_text(encoding='utf-8')
        self.assertIn('metodo-planejamento.md', guia)
        metodo = RAIZ / 'skills/plano-final/metodo-planejamento.md'
        self.assertTrue(metodo.is_file())
        self.assertGreater(len(metodo.read_text(encoding='utf-8').splitlines()), 20)

    def test_escrita_do_deck_nao_perde_o_agente_do_usuario(self):
        for numero, (pasta, _) in GUIAS_DE_DECK.items():
            with self.subTest(semana=numero):
                escrita = (RAIZ / pasta / 'escrita-do-deck.md').read_text(encoding='utf-8')
                comandos = [l for l in escrita.splitlines() if 'preparar_entrega.py' in l]
                self.assertTrue(comandos)
                for comando in comandos:
                    self.assertIn('--consultor "<consultor>" --cargo "<cargo>"', comando)
                guia = (RAIZ / pasta / 'SKILL.md').read_text(encoding='utf-8')
                for variavel in ('${user_config.consultor_nome}', '${user_config.consultor_cargo}'):
                    self.assertIn(variavel, guia)


class FluxoEnxutoSemana2(unittest.TestCase):
    """A Pesquisa de Mercado separa quem escreve de quem monta, como as Semanas 3 e 4."""
    PASTA = RAIZ / 'skills/pesquisa-mercado'

    def guia(self):
        return (self.PASTA / 'SKILL.md').read_text(encoding='utf-8')

    def escrita(self):
        return (self.PASTA / 'escrita-do-deck.md').read_text(encoding='utf-8')

    def test_guia_cita_redator_montador_e_os_tres_degraus(self):
        guia = self.guia()
        for citado in ('ee-trieme:redator-deck', 'ee-trieme:montador-deck', 'tres-degraus.md', 'escrita-do-deck.md',
                       '## Quem faz o quê'):
            self.assertIn(citado, guia)
        chamados = set(re.findall(r'`ee-trieme:([a-z-]+)`', guia))
        self.assertTrue({'analista-mercado', 'analista-decisao', 'avaliador-pesquisa', 'redator-deck',
                         'montador-deck'} <= chamados, chamados)
        for agente in chamados - {'pesquisador-mercado'}:
            with self.subTest(agente=agente):
                self.assertTrue(any(f'ee-trieme:{agente}' in paragrafo and 'sem passar `model`' in paragrafo
                                    for paragrafo in re.split(r'\n\s*\n|\n(?=\d+\. )', guia)), agente)

    def test_passos_mantem_numero_e_titulo(self):
        guia = self.guia()
        passos = re.findall(r'^## (\d+b?)\. (.+)$', guia, flags=re.M)
        self.assertEqual([n for n, _ in passos], ['1', '2', '3', '4', '4b', '5', '6', '7', '8', '9', '10', '11'])
        titulos = dict(passos)
        self.assertEqual(titulos['6'], 'Contas e escada da estimativa')
        self.assertEqual(titulos['7'], 'Ideia central e títulos')
        self.assertEqual(titulos['8'], 'Escrever o deck')
        for numero in ('6', '7', '8'):
            corpo = guia.split(f'## {numero}. ', 1)[1].split('\n## ', 1)[0]
            with self.subTest(passo=numero):
                self.assertIn('redator-deck', corpo)
                self.assertIn('**Pronto quando:**', corpo)
                self.assertIn('escrita-do-deck.md', corpo)
        nove = guia.split('## 9. ', 1)[1].split('\n## ', 1)[0]
        self.assertIn('ee-trieme:montador-deck', nove)
        self.assertIn('ee-trieme:redator-deck', nove)

    def test_escrita_da_semana_2_tem_as_seis_secoes_e_os_comandos(self):
        escrita = self.escrita()
        secoes = re.findall(r'^## (.+)$', escrita, flags=re.M)
        self.assertEqual(secoes, ['1. O que ler', '2. Contas e escada da estimativa', '3. Ideia central e títulos',
                                  '4. Escrever o conteúdo', '5. Antes de devolver', '6. Montagem'])
        montagem = escrita.split('## 6. Montagem', 1)[1]
        for comando in ('gerar_pesquisa.py" "<semana>/_fonte/conteudo.json" --validar',
                        'preparar_entrega.py" "<semana>/_fonte/conteudo.json"', '--modo rascunho',
                        'pesquisa_camadas.py" placar', 'pesquisa_camadas.py" detalhe'):
            self.assertIn(comando, montagem)
        for linha in escrita.splitlines():
            if 'preparar_entrega.py' in linha:
                self.assertIn('--consultor "<consultor>" --cargo "<cargo>"', linha)
        self.assertNotIn('${user_config', escrita)
        self.assertNotIn('campo a campo', escrita)
        guia = self.guia()
        for variavel in ('${user_config.consultor_nome}', '${user_config.consultor_cargo}'):
            self.assertIn(variavel, guia.split('## 9. ', 1)[1])
        for fora in ('modelo-pesquisa.json', 'gerar_pesquisa.py', 'dados-<id>.md'):
            self.assertNotIn(fora, guia)

    def test_redator_e_montador_valem_para_a_semana_2(self):
        for nome in ('redator-deck', 'montador-deck'):
            with self.subTest(agente=nome):
                campos, corpo = cabecalho_e_corpo(RAIZ / f'agents/{nome}.md')
                self.assertIn('Semana 2', campos.get('description', ''))
                self.assertIn('2, 3 ou 4', corpo)
        _, corpo = cabecalho_e_corpo(RAIZ / 'agents/montador-deck.md')
        self.assertIn('`conteudo.json` na Semana 2', corpo)
        degraus = (RAIZ / 'skills/estruturacao-estrategica/tres-degraus.md').read_text(encoding='utf-8')
        self.assertIn('Semanas 2, 3 e 4', degraus)
        maestro = (RAIZ / 'skills/estruturacao-estrategica/SKILL.md').read_text(encoding='utf-8')
        self.assertIn('Nas Semanas 2, 3 e 4, a conversa principal rege', maestro)


if __name__ == '__main__':
    unittest.main()
