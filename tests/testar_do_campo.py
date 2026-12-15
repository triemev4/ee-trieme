"""Contrato da leva 6 (decisão 0056): o que vem do campo.

Parte A: toda tela diz o que o cliente não sabia. Cada parte nova acrescenta suas classes neste arquivo.
Os testes leem só os arquivos do pacote; nada de rede, de modelo ou de dado de cliente.
"""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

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


if __name__ == '__main__':
    unittest.main()
