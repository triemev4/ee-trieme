"""Monta o índice das leituras por lente das Semanas 3 e 4 e confere o que voltou.

Uso: python leituras_semana.py indice|conferir|estado|pacote --help
As lentes, as perguntas de decisão e os limites vêm do lentes.json de cada semana.
O comando pacote junta, em poucas partes de até 60.000 caracteres, o que o redator do deck lê; o que entra
(caminhos, seções da ficha, telas das semanas anteriores) vem da chave pacote do lentes.json.
"""
import sys
sys.dont_write_bytecode = True
import argparse
import glob
import json
from pathlib import Path
import re

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ler_ficha
from dados_publicos import gravar_json
from extrair_telas import escolher, extrair, formatar

PLUGIN = Path(__file__).resolve().parents[1]
CONFIGS = {3: PLUGIN / 'skills/diagnostico-marketing/lentes.json',
           4: PLUGIN / 'skills/diagnostico-comercial/lentes.json'}
ID_LENTE = re.compile(r'[a-z][a-z0-9_-]*')


def ler_config(numero, caminho=None):
    caminho = Path(caminho) if caminho is not None else CONFIGS[numero]
    return json.loads(caminho.read_text(encoding='utf-8-sig'))


def _texto(valor):
    return isinstance(valor, str) and bool(valor.strip())


def validar_config(config, numero):
    def recusar(detalhe):
        raise ValueError(f'lentes.json inválido: {detalhe}')

    if not isinstance(config, dict):
        recusar('a configuração precisa ser um objeto')
    if config.get('esquema_lentes') != 1:
        recusar('esquema_lentes precisa ser 1')
    if config.get('semana') != numero:
        recusar(f'semana precisa ser {numero}')
    titulos = config.get('titulos')
    if (not isinstance(titulos, list) or len(titulos) != 7 or not all(_texto(t) for t in titulos)
            or len(set(titulos)) != 7):
        recusar('titulos precisa de sete textos, sem vazio e sem repetido')
    if config.get('secao_itens') not in titulos:
        recusar('secao_itens precisa ser um dos titulos')
    limite = config.get('limite_palavras')
    if not isinstance(limite, int) or isinstance(limite, bool) or limite <= 0:
        recusar('limite_palavras precisa ser inteiro maior que zero')
    for chave in ('comuns', 'lentes', 'perguntas'):
        if not isinstance(config.get(chave), list):
            recusar(f'{chave} precisa ser lista')
    ids_pergunta = []
    for pergunta in config['perguntas']:
        if not isinstance(pergunta, dict) or not _texto(pergunta.get('id')):
            recusar('pergunta sem id')
        if pergunta['id'] in ids_pergunta:
            recusar(f'pergunta repetida: {pergunta["id"]}')
        if not _texto(pergunta.get('pergunta')):
            recusar(f'pergunta {pergunta["id"]} sem texto')
        telas = pergunta.get('telas')
        if not isinstance(telas, list) or not telas:
            recusar(f'pergunta {pergunta["id"]} sem telas')
        ids_pergunta.append(pergunta['id'])
    ids_lente, citadas = [], set()
    for lente in config['lentes']:
        if not isinstance(lente, dict) or not isinstance(lente.get('id'), str) or not ID_LENTE.fullmatch(lente['id']):
            recusar('lente sem id válido')
        if lente['id'] in ids_lente:
            recusar(f'lente repetida: {lente["id"]}')
        ids_lente.append(lente['id'])
        if not _texto(lente.get('nome')) or not _texto(lente.get('lente')):
            recusar(f'lente {lente["id"]} sem nome ou sem papel')
        for chave in ('exige', 'insumos', 'perguntas'):
            if not isinstance(lente.get(chave), list):
                recusar(f'lente {lente["id"]}: {chave} precisa ser lista')
        for pid in lente['perguntas']:
            if pid not in ids_pergunta:
                recusar(f'lente {lente["id"]} cita pergunta que não existe: {pid}')
            citadas.add(pid)
    soltas = [pid for pid in ids_pergunta if pid not in citadas]
    if soltas:
        recusar('pergunta que nenhuma lente cita: ' + ', '.join(soltas))


ARQUIVOS_DO_PACOTE = ('metodo', 'biblioteca', 'esqueleto', 'base', 'estilo', 'insumos')


def validar_pacote(config):
    def recusar(detalhe):
        raise ValueError(f'lentes.json inválido: pacote {detalhe}')

    pacote = config.get('pacote')
    if not isinstance(pacote, dict):
        recusar('precisa ser um objeto')
    for chave in ('decisao', 'molde'):
        if not _texto(pacote.get(chave)):
            recusar(f'sem {chave}')
    for chave in ARQUIVOS_DO_PACOTE:
        padroes = pacote.get(chave)
        if not isinstance(padroes, list) or not all(_texto(p) for p in padroes):
            recusar(f'{chave} precisa ser lista de caminhos')
    ficha = pacote.get('ficha')
    if not isinstance(ficha, dict) or not _texto(ficha.get('secoes')):
        recusar('ficha precisa de secoes')
    anteriores = pacote.get('anteriores')
    if not isinstance(anteriores, list):
        recusar('anteriores precisa ser lista')
    for anterior in anteriores:
        if (not isinstance(anterior, dict) or not _texto(anterior.get('titulo')) or not _texto(anterior.get('pasta'))
                or not isinstance(anterior.get('telas'), list) or not anterior['telas']
                or not all(_texto(t) for t in anterior['telas'])):
            recusar('anteriores precisa de titulo, pasta e telas')


def _posix(caminho):
    return str(caminho).replace('\\', '/')


def resolver(padrao, marcadores):
    """Troca os marcadores e devolve, ordenados, os arquivos que o glob acha."""
    for nome, valor in marcadores.items():
        padrao = padrao.replace('{' + nome + '}', glob.escape(_posix(valor)))
    return sorted(_posix(Path(achado).resolve()) for achado in glob.glob(padrao, recursive=True)
                  if Path(achado).is_file())


def _sem_dado(padrao):
    for nome in ('semana', 'cliente', 'plugin'):
        padrao = padrao.replace('{' + nome + '}', f'<{nome}>')
    return padrao


def montar_indice(config, *, ficha, semana, plugin):
    ficha, semana, plugin = Path(ficha).resolve(), Path(semana).resolve(), Path(plugin).resolve()
    if not ficha.is_file():
        raise ValueError(f'ficha não encontrada: {ficha}')
    marcadores = {'ficha': ficha, 'semana': semana, 'cliente': semana.parent, 'plugin': plugin}
    pasta = semana / '_fonte/leituras'
    comuns = [achado for padrao in config['comuns'] for achado in resolver(padrao, marcadores)]
    lentes, sem_dado = [], []
    for lente in config['lentes']:
        if lente['exige'] and not any(resolver(padrao, marcadores) for padrao in lente['exige']):
            sem_dado.append({'id': lente['id'], 'nome': lente['nome'],
                             'faltou': [_sem_dado(padrao) for padrao in lente['exige']]})
            continue
        proprios = [achado for padrao in lente['insumos'] for achado in resolver(padrao, marcadores)]
        lentes.append({'id': lente['id'], 'nome': lente['nome'], 'lente': lente['lente'],
                       'perguntas': list(lente['perguntas']),
                       'insumos': list(dict.fromkeys(comuns + proprios)),
                       'saida': _posix(pasta / f'leitura-{lente["id"]}.md')})
    perguntas = [{'id': p['id'], 'pergunta': p['pergunta'], 'telas': list(p['telas']),
                  'lentes': [l['id'] for l in lentes if p['id'] in l['perguntas']]}
                 for p in config['perguntas']]
    return {'semana': config['semana'], 'investigacao': True, 'limite_palavras': config['limite_palavras'],
            'titulos': list(config['titulos']), 'lentes': lentes, 'sem_dado': sem_dado,
            'perguntas': perguntas, 'decisao': _posix(pasta / 'decisao.md'), 'uso': _posix(pasta / 'uso.md')}


def cmd_indice(args):
    config = carregar(args)
    indice = montar_indice(config, ficha=args.ficha, semana=args.semana, plugin=PLUGIN)
    gravar_json(Path(args.semana) / '_fonte/leituras/indice.json', indice)
    print(f'Leituras da Semana {args.numero}: com insumo {len(indice["lentes"])}, '
          f'sem insumo {len(indice["sem_dado"])}.')


TITULO_2 = re.compile(r'^##[ \t]+(.+?)[ \t]*$')
ITEM_MARCADO = re.compile(r'^\s*[-*]\s*\[([a-z][a-z0-9_-]*)-(\d+)\]')


def contar_palavras(texto):
    """Conta como a Semana 2: termo com ao menos uma letra ou um algarismo."""
    return sum(bool(re.search(r'[^\W_]', termo)) for termo in texto.split())


def secoes(texto):
    """Lista de (título, corpo) dos títulos de nível 2, na ordem em que aparecem."""
    achadas = []
    for linha in texto.splitlines():
        titulo = TITULO_2.match(linha)
        if titulo:
            achadas.append([titulo.group(1), []])
        elif achadas:
            achadas[-1][1].append(linha)
    return [(titulo, '\n'.join(linhas)) for titulo, linhas in achadas]


def itens_marcados(texto, config):
    corpo = next((c for t, c in secoes(texto) if t == config['secao_itens']), '')
    return [f'{m.group(1)}-{m.group(2)}' for m in map(ITEM_MARCADO.match, corpo.splitlines()) if m]


def id_da_leitura(caminho, config):
    nome = Path(caminho).name
    ids = [lente['id'] for lente in config['lentes']]
    achado = re.fullmatch(r'leitura-([a-z][a-z0-9_-]*)\.md', nome)
    if not achado or achado.group(1) not in ids:
        raise ValueError('o nome do arquivo precisa ser leitura-<id>.md de uma lente da semana')
    return achado.group(1)


def conferir_leitura(caminho, config):
    lente = id_da_leitura(caminho, config)
    texto = Path(caminho).read_text(encoding='utf-8-sig')
    achadas = secoes(texto)
    if [t for t, _ in achadas] != list(config['titulos']) or not all(c.strip() for _, c in achadas):
        raise ValueError('a leitura precisa dos sete títulos na ordem e de texto em cada seção')
    palavras = contar_palavras(texto)
    if palavras > config['limite_palavras']:
        raise ValueError(f'leitura com {palavras} palavras incluindo títulos e origens; '
                         f'limite de {config["limite_palavras"]}')
    vistos = []
    for item in itens_marcados(texto, config):
        prefixo = item.rsplit('-', 1)[0]
        if prefixo != lente:
            raise ValueError(f'marcador de outra lente: [{item}]')
        if item in vistos:
            raise ValueError(f'marcador repetido: [{item}]')
        vistos.append(item)
    if len(vistos) > 3:
        raise ValueError('mais de três itens marcados')
    return palavras


def cmd_conferir(args):
    config = carregar(args)
    palavras = conferir_leitura(args.leitura, config)
    print(f'Leitura conferida: sete títulos, {palavras} palavras.')


BLOCO_DECISAO = re.compile(r'^##[ \t]+([^\n]+)$', re.M)
TITULO_3 = re.compile(r'^###[ \t]+(.+?)[ \t]*$', re.M)
COBRADOS_NA_DECISAO = ('Resposta', 'O que sustenta', 'A conta', 'A hipótese mais fraca',
                       'O que faria a recomendação mudar', 'Onde as leituras discordam', 'Para o deck')


def _ler(caminho):
    return Path(caminho).read_text(encoding='utf-8-sig')


def motivos_da_decisao(texto, perguntas):
    partes = BLOCO_DECISAO.split(texto)
    blocos = list(zip(partes[1::2], partes[2::2]))
    motivos = []
    for pid in perguntas:
        cabeca = re.compile(rf'^{re.escape(pid)}[ \t]*·[ \t]*\S')
        corpo = next((c for t, c in blocos if cabeca.match(t.strip()) and c.strip()), None)
        if corpo is None:
            motivos.append(f'decisao.md sem bloco para {pid}')
            continue
        sub = TITULO_3.split(corpo)
        secoes3 = {t: c for t, c in zip(sub[1::2], sub[2::2])}
        for titulo in COBRADOS_NA_DECISAO:
            if not secoes3.get(titulo, '').strip():
                motivos.append(f'decisao.md incompleta para {pid}: falta {titulo}')
    return motivos


def linhas_de_uso(texto):
    """Item sem colchetes e crases -> (destino, motivo), da tabela Item | Lente | Destino | Motivo."""
    linhas = {}
    for linha in texto.splitlines():
        linha = linha.strip()
        if '|' not in linha:
            continue
        if linha.startswith('|'):
            linha = linha[1:]
        if linha.endswith('|'):
            linha = linha[:-1]
        celulas = [c.strip() for c in linha.split('|')] + ['', '', '', '']
        item = celulas[0].strip('`[] ')
        if not item or item.lower() == 'item' or re.fullmatch(r':?-+:?', item):
            continue
        linhas[item] = (celulas[2], celulas[3])
    return linhas


def estado(config, semana, *, deck, avaliacao):
    pasta = Path(semana) / '_fonte/leituras'
    resultado = {'semana': config['semana'], 'veredito': 'ausente', 'motivos': [],
                 'lentes': [], 'sem_dado': [], 'leituras_validas': []}
    motivos = resultado['motivos']
    caminho_indice = pasta / 'indice.json'
    if not caminho_indice.is_file():
        motivos.append('indice.json ausente')
        return resultado
    try:
        indice = json.loads(_ler(caminho_indice))
        lentes = [l['id'] for l in indice['lentes']]
        sem_dado = [l['id'] for l in indice['sem_dado']]
        perguntas = [p['id'] for p in indice['perguntas']]
    except (OSError, ValueError, KeyError, TypeError) as erro:
        motivos.append(f'indice.json ilegível: {erro}')
        resultado['veredito'] = 'pela metade'
        return resultado
    resultado['lentes'], resultado['sem_dado'] = lentes, sem_dado
    itens = []
    for lente in lentes:
        leitura = pasta / f'leitura-{lente}.md'
        if not leitura.is_file():
            motivos.append(f'leitura ausente para {lente}')
            continue
        try:
            conferir_leitura(leitura, config)
            itens += itens_marcados(_ler(leitura), config)
        except (OSError, ValueError) as erro:
            motivos.append(f'leitura {lente} reprovada: {erro}')
            continue
        resultado['leituras_validas'].append(lente)
    decisao = pasta / 'decisao.md'
    if not decisao.is_file():
        motivos += [f'decisao.md ausente para {pid}' for pid in perguntas]
    else:
        try:
            motivos += motivos_da_decisao(_ler(decisao), perguntas)
        except (OSError, ValueError) as erro:
            motivos.append(f'decisao.md ilegível: {erro}')
    if deck and resultado['leituras_validas']:
        uso = pasta / 'uso.md'
        if not uso.is_file():
            motivos.append('uso.md ausente com leitura válida')
        else:
            try:
                linhas = linhas_de_uso(_ler(uso))
            except (OSError, ValueError) as erro:
                motivos.append(f'uso.md ilegível: {erro}')
            else:
                for item in itens:
                    destino, motivo = linhas.get(item, ('', ''))
                    if not destino:
                        motivos.append(f'uso.md sem destino para {item}')
                    elif destino.lower().startswith('fora') and not motivo:
                        motivos.append(f'uso.md sem motivo para {item}')
    if avaliacao is not None:
        try:
            vazia = not _ler(avaliacao).strip()
        except (OSError, ValueError):
            vazia = True
        if vazia:
            motivos.append('avaliação ausente')
    resultado['veredito'] = 'pela metade' if motivos else 'completa'
    return resultado


def cmd_estado(args):
    config = carregar(args)
    resultado = estado(config, args.semana, deck=args.deck, avaliacao=args.avaliacao)
    try:
        gravar_json(Path(args.semana) / '_fonte/leituras/estado.json', resultado)
    except OSError as erro:
        print(f'Erro ao gravar estado.json: {erro}', file=sys.stderr)
    print(f'Leituras da Semana {args.numero}: {resultado["veredito"]}, {len(resultado["motivos"])} motivos.')
    for motivo in resultado['motivos']:
        print(f'Motivo: {motivo}')


LIMITE_PARTE = 60000


def _expandir(padrao, marcadores):
    for nome, valor in marcadores.items():
        padrao = padrao.replace('{' + nome + '}', _posix(valor))
    return padrao


def _ler_texto(caminho):
    return Path(caminho).read_text(encoding='utf-8-sig').replace('\r\n', '\n')


def secoes_do_pacote(config, *, ficha, semana, plugin):
    """([(título, origem, corpo)], ausentes, inválidas), na ordem em que o redator lê.
    O que a configuração cita e não existe vira ausente, com o caminho esperado, e não erro."""
    ficha, semana, plugin = Path(ficha).resolve(), Path(semana).resolve(), Path(plugin).resolve()
    marcadores = {'ficha': ficha, 'semana': semana, 'cliente': semana.parent, 'plugin': plugin}
    pacote = config['pacote']
    itens, ausentes, invalidas, vistas = [], [], [], set()

    def arquivos(papel, padroes):
        for padrao in padroes:
            achados = resolver(padrao, marcadores)
            if not achados:
                esperado = _expandir(padrao, marcadores)
                ausentes.append({'titulo': f'{papel} ({Path(esperado).name})', 'esperado': esperado})
            for caminho in achados:
                if caminho not in vistas:
                    vistas.add(caminho)
                    itens.append((f'{papel} ({Path(caminho).name})', caminho, _ler_texto(caminho)))

    arquivos('Decisão', [pacote['decisao']])
    caminho_indice = semana / '_fonte/leituras/indice.json'
    indice = (json.loads(_ler_texto(caminho_indice)) if caminho_indice.is_file()
              else montar_indice(config, ficha=ficha, semana=semana, plugin=plugin))
    for lente in indice['lentes']:
        leitura = Path(lente['saida'])
        titulo = f'Leitura ({leitura.name})'
        if not leitura.is_file():
            ausentes.append({'titulo': titulo, 'esperado': _posix(leitura)})
            continue
        try:
            conferir_leitura(leitura, config)
        except (OSError, ValueError) as erro:
            invalidas.append({'origem': _posix(leitura.resolve()), 'motivo': str(erro)})
            continue
        itens.append((titulo, _posix(leitura.resolve()), _ler_texto(leitura)))
    configuracao = pacote['ficha']
    linhas = _ler_texto(ficha).splitlines()
    todas = ler_ficha.secoes(linhas)
    pedidos = [p.strip() for p in configuracao['secoes'].split(',') if p.strip()]
    obrigatorias = [p.strip() for p in configuracao.get('obrigatorias', '').split(',') if p.strip()]
    resolvidas, _ = ler_ficha.resolver_obrigatorias(todas, pedidos, obrigatorias)
    texto, faltam = ler_ficha.selecionar(linhas, todas, pedidos, resolvidas, configuracao.get('cabecalho', False))
    if texto.strip():
        itens.append((f'Ficha ({ficha.name})', _posix(ficha), texto))
        vistas.add(_posix(ficha))
    ausentes += [{'titulo': f'Ficha (seção {nome})', 'esperado': _posix(ficha)} for nome in faltam]
    for anterior in pacote['anteriores']:
        pasta = Path(_expandir(anterior['pasta'], marcadores))
        decks = sorted((p for p in pasta.iterdir() if p.is_file() and p.suffix.lower() == '.html'
                        and not p.name.startswith('_') and 'detalhe' not in p.name.lower()),
                       key=lambda p: (p.stat().st_mtime, p.name)) if pasta.is_dir() else []
        if not decks:
            ausentes.append({'titulo': anterior['titulo'], 'esperado': f'{_posix(pasta)}/*.html'})
            continue
        deck = decks[-1]
        telas = extrair(deck.read_text(encoding='utf-8', errors='replace'))
        posicoes, _ = escolher(telas, anterior['telas'])
        if not posicoes:
            ausentes.append({'titulo': anterior['titulo'], 'esperado': _posix(deck.resolve()),
                             'motivo': 'nenhuma das telas pedidas está no deck'})
            continue
        itens.append((f'{anterior["titulo"]} ({deck.name})', _posix(deck.resolve()), formatar(telas, posicoes)))
    arquivos('Método', pacote['metodo'])
    arquivos('Biblioteca', pacote['biblioteca'])
    arquivos('Esqueleto', pacote['esqueleto'])
    arquivos('Base', pacote['base'])
    arquivos('Estilo', pacote['estilo'])
    arquivos('Insumo', pacote['insumos'])
    return itens, ausentes, invalidas


def _cabecalho(titulo, origem, continuacao=False):
    return f'# {titulo}{" (continuação)" if continuacao else ""} · origem: {origem}'


def _textos_da_secao(titulo, origem, corpo, limite):
    """O texto da seção, inteiro. Só se ela sozinha passar do limite, vira pedaços de linhas inteiras,
    cada um com o mesmo título e "(continuação)". Devolve [(título, texto)]."""
    corpo = corpo.strip('\n')
    inteira = f'{_cabecalho(titulo, origem)}\n\n{corpo}\n\n'
    if len(inteira) <= limite:
        return [(titulo, inteira)]
    capacidade = limite - len(_cabecalho(titulo, origem, True)) - 4
    pedacos, atual, tamanho = [], [], 0
    for linha in corpo.split('\n'):
        while len(linha) + 1 > capacidade:
            if atual:
                pedacos.append('\n'.join(atual))
                atual, tamanho = [], 0
            pedacos.append(linha[:capacidade - 1])
            linha = linha[capacidade - 1:]
        if atual and tamanho + len(linha) + 1 > capacidade:
            pedacos.append('\n'.join(atual))
            atual, tamanho = [], 0
        atual.append(linha)
        tamanho += len(linha) + 1
    if atual:
        pedacos.append('\n'.join(atual))
    return [(titulo + (' (continuação)' if i else ''), f'{_cabecalho(titulo, origem, i > 0)}\n\n{pedaco}\n\n')
            for i, pedaco in enumerate(pedacos)]


def montar_partes(itens, limite=LIMITE_PARTE):
    """(textos das partes, onde ficou cada seção). Uma parte nunca passa do limite; a seção não é cortada."""
    partes, lugares, tamanho = [[]], [], 0
    for titulo, origem, corpo in itens:
        for titulo_do_trecho, texto in _textos_da_secao(titulo, origem, corpo, limite):
            if partes[-1] and tamanho + len(texto) > limite:
                partes.append([])
                tamanho = 0
            partes[-1].append(texto)
            tamanho += len(texto)
            lugares.append({'titulo': titulo_do_trecho, 'origem': origem, 'parte': len(partes)})
    return [''.join(parte) for parte in partes if parte], lugares


def cmd_pacote(args):
    config = carregar(args)
    validar_pacote(config)
    ficha, semana = Path(args.ficha).resolve(), Path(args.semana).resolve()
    if not ficha.is_file():
        raise ValueError(f'ficha não encontrada: {ficha}')
    itens, ausentes, invalidas = secoes_do_pacote(config, ficha=ficha, semana=semana, plugin=PLUGIN)
    textos, lugares = montar_partes(itens)
    molde = _expandir(config['pacote']['molde'], {'ficha': ficha, 'semana': semana, 'cliente': semana.parent,
                                                  'plugin': PLUGIN.resolve()})
    if not Path(molde).is_file():
        ausentes.append({'titulo': f'Molde ({Path(molde).name})', 'esperado': molde})
    pasta = semana / '_fonte/leituras'
    pasta.mkdir(parents=True, exist_ok=True)
    for antiga in pasta.glob('pacote-redator-*.md'):
        antiga.unlink()
    caminhos = []
    for numero, texto in enumerate(textos, 1):
        caminho = pasta / f'pacote-redator-{numero}.md'
        with open(caminho, 'w', encoding='utf-8', newline='\n') as arquivo:
            arquivo.write(texto)
        caminhos.append(_posix(caminho))
    gravar_json(pasta / 'pacote-redator.json',
                {'semana': config['semana'], 'limite_caracteres': LIMITE_PARTE, 'partes': caminhos,
                 'caracteres': [len(t) for t in textos], 'secoes': lugares, 'ausentes': ausentes,
                 'invalidas': invalidas, 'molde': molde})
    print(f'Pacote do redator da Semana {args.numero}: {len(caminhos)} partes, {len(lugares)} seções, '
          f'{len(ausentes)} ausentes.')


def carregar(args):
    config = ler_config(args.numero, args.config)
    validar_config(config, args.numero)
    return config


def principal():
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding='utf-8')
        except Exception:
            pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    comandos = ap.add_subparsers(dest='comando', required=True)
    i = comandos.add_parser('indice', help='monta o índice das lentes com insumo')
    i.add_argument('--numero', type=int, choices=(3, 4), required=True)
    i.add_argument('--semana', type=Path, required=True)
    i.add_argument('--ficha', type=Path, required=True)
    i.add_argument('--config', type=Path)
    c = comandos.add_parser('conferir', help='confere uma leitura por lente')
    c.add_argument('--numero', type=int, choices=(3, 4), required=True)
    c.add_argument('leitura', type=Path, metavar='LEITURA')
    c.add_argument('--config', type=Path)
    e = comandos.add_parser('estado', help='diz se a etapa de leitura ficou completa')
    e.add_argument('--numero', type=int, choices=(3, 4), required=True)
    e.add_argument('--semana', type=Path, required=True)
    e.add_argument('--deck', action='store_true')
    e.add_argument('--avaliacao', type=Path)
    e.add_argument('--config', type=Path)
    p = comandos.add_parser('pacote', help='junta em poucas partes o que o redator do deck lê')
    p.add_argument('--numero', type=int, choices=(3, 4), required=True)
    p.add_argument('--semana', type=Path, required=True)
    p.add_argument('--ficha', type=Path, required=True)
    p.add_argument('--config', type=Path)
    args = ap.parse_args()
    acoes = {'indice': cmd_indice, 'conferir': cmd_conferir, 'estado': cmd_estado, 'pacote': cmd_pacote}
    try:
        return acoes[args.comando](args) or 0
    except (ValueError, OSError, KeyError, TypeError) as erro:
        print(f'Erro: {erro}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(principal())
