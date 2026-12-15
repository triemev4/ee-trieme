"""Consulta IBGE, Banco Central e as sugestões de busca do Google e registra cada valor na cadeia de prova da pesquisa.

Uso: python dados_publicos.py <receita> --help
Receitas de dados exigem --coleta e --saida, sempre fora do pacote.
As bases podem ser substituídas por EE_IBGE_BASE, EE_BCB_SGS_BASE, EE_BCB_OLINDA_BASE e EE_SUGESTOES_BASE.
A receita sugestoes recusa, antes de consultar, o termo que contém um texto de --nao-enviar (o nome do cliente).
"""
import sys
sys.dont_write_bytecode = True
import argparse
from datetime import datetime
from decimal import Decimal, InvalidOperation
import hashlib
import json
import os
from pathlib import Path
from tempfile import mkstemp
import re
import tempfile
from urllib.parse import quote, urlencode
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import coletar_fontes as coletor

REGIOES = {'N': '1', 'NE': '2', 'SE': '3', 'S': '4', 'CO': '5'}
UFS = dict(zip('RO AC AM RR PA AP TO MA PI CE RN PB PE AL SE BA MG ES RJ SP PR SC RS MS MT GO DF'.split(),
               '11 12 13 14 15 16 17 21 22 23 24 25 26 27 28 29 31 32 33 35 41 42 43 50 51 52 53'.split()))
SIMBOLOS = {'X': 'valor sigiloso', '...': 'não disponível', '..': 'não se aplica'}
SERIES = {'432': ('Meta Selic definida pelo Copom', '% a.a.'),
          '13522': ('IPCA acumulado em 12 meses', '%'),
          '1': ('Taxa de câmbio livre, dólar americano, venda', 'R$/US$'),
          '7326': ('PIB, taxa de variação real no ano', '%'),
          '24369': ('Taxa de desocupação, PNAD Contínua', '%')}
SUGESTOES_FONTE = 'Google, sugestões de busca (autocompletar)'
SUGESTOES_OBS = ('Sugestão mostra o que as pessoas completam; não mede volume. '
                 'Varia com o lugar de onde a consulta sai.')


def ler_json(caminho, padrao):
    return json.loads(caminho.read_text(encoding='utf-8')) if caminho.exists() else padrao


def gravar_json(caminho, dados):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    descritor, nome = mkstemp(prefix=caminho.name + '.', suffix='.tmp', dir=caminho.parent)
    temporario = Path(nome)
    try:
        with os.fdopen(descritor, 'w', encoding='utf-8') as arquivo:
            json.dump(dados, arquivo, ensure_ascii=False, indent=2)
        temporario.replace(caminho)
    finally:
        temporario.unlink(missing_ok=True)


def local_sidra(texto):
    por_nivel = {}
    for local in texto.split(','):
        local = local.strip().upper()
        if local == 'BR':
            nivel, codigo = 'N1', 'all'
        elif local.startswith('UF:') and local[3:] in UFS:
            nivel, codigo = 'N3', UFS[local[3:]]
        elif local.startswith('REGIAO:') and local[7:] in REGIOES:
            nivel, codigo = 'N2', REGIOES[local[7:]]
        elif re.fullmatch(r'MUN:\d{7}', local):
            nivel, codigo = 'N6', local[4:]
        else:
            raise ValueError(f'localidade inválida: {local}. Use BR, REGIAO:S, UF:SC ou MUN:4202404')
        codigos = por_nivel.setdefault(nivel, [])
        if codigo not in codigos:
            codigos.append(codigo)
    return '|'.join(f"{nivel}[{','.join(codigos)}]" for nivel, codigos in por_nivel.items())


def valor_brasileiro(cru):
    texto = str(cru).strip()
    if texto in SIMBOLOS:
        raise ValueError(SIMBOLOS[texto])
    if texto == '-':
        return '0'
    valor = Decimal(texto.replace(',', '.'))
    if not valor.is_finite():
        raise ValueError('valor não finito')
    return texto.replace('.', ',')


def codigo_cnae(texto):
    texto = texto.strip()
    if not re.fullmatch(r'\d{2}(?:\.\d{1,2}(?:-\d(?:/\d{2})?)?)?|\d{4}-\d(?:/\d{2})?|\d{3,5}|\d{7}', texto):
        raise ValueError(f'CNAE inválida: {texto}. Informe um código público de atividade.')
    return re.sub(r'\D', '', texto)


def codigos_da_categoria(nome):
    prefixo = re.match(r'^([\d.-]+(?: +\+ +[\d.-]+)*)\s', nome)
    return tuple(re.sub(r'\D', '', c)[:4] for c in prefixo[1].split('+')) if prefixo else ()


def nota_atividade(nome, prefixos, pedidos, classes):
    codigos = [codigo_cnae(cnae) for cnae in pedidos]
    raizes = {cnae[:4] for cnae in codigos}
    tem_subclasse = any(len(cnae) == 7 for cnae in codigos)
    if len(prefixos) == 1 and raizes == {prefixos[0]} and not tem_subclasse:
        return ''
    nivel = 'classes agrupadas' if len(prefixos) > 1 else {2: 'divisão', 3: 'grupo', 4: 'classe'}[len(prefixos[0])]
    outras = [f"{c['id'][:2]}.{c['id'][2:4]}-{c['id'][4:]} {c['descricao']}"
              for c in classes if c['id'].startswith(prefixos)
              and not any(c['id'].startswith(raiz) for raiz in raizes)]
    nota = f"A tabela abre {nivel} {nome} para CNAE {', '.join(pedidos)}."
    if outras:
        nota += f" Inclui também {', '.join(outras)}."
    if tem_subclasse:
        nota += ' A linha abrange também as demais subclasses das classes pedidas.'
    return nota


def linhas_sidra(resposta, tabela, nome):
    """Normaliza as séries, preservando uma linha e os dígitos de cada observação."""
    linhas, ausentes = [], []
    for variavel in resposta:
        for resultado in variavel.get('resultados', []):
            categorias = ', '.join(f"{c['id']}={k} ({v})" for c in resultado.get('classificacoes', [])
                                   for k, v in c.get('categoria', {}).items())
            for serie in resultado.get('series', []):
                local = serie['localidade']
                for periodo, cru in serie.get('serie', {}).items():
                    contexto = (f"IBGE | tabela {tabela} | variável {variavel['id']} | categoria {categorias or 'total'}"
                                f" | localidade {local['id']} ({local['nome']}) | período {periodo}")
                    try:
                        valor = valor_brasileiro(cru)
                    except (ValueError, InvalidOperation) as erro:
                        ausentes.append(f'{contexto}: {cru}, {erro}')
                        continue
                    trecho = f'{contexto} | valor cru {cru} | valor brasileiro {valor} | unidade {variavel["unidade"]}'
                    linhas.append({'dado': f"{variavel['variavel']} · {local['nome']}" + (f' · {categorias}' if categorias else ''),
                                   'valor': valor, 'unidade': variavel['unidade'], 'periodo': periodo,
                                   'fonte': f'IBGE, {nome}, tabela {tabela}', 'trecho': trecho,
                                   'obs': 'O traço do IBGE representa zero.' if str(cru) == '-' else ''})
    return linhas, ausentes


def linhas_sgs(resposta, serie, nome, unidade, data=None):
    linhas = []
    for d in resposta:
        if data and d['data'] != data:
            continue
        valor = valor_brasileiro(d['valor'])
        trecho = (f"Banco Central | série {serie} | {nome} | período {d['data']}"
                  f" | valor cru {d['valor']} | valor brasileiro {valor} | unidade {unidade}")
        linhas.append({'dado': nome, 'valor': valor, 'unidade': unidade, 'periodo': d['data'],
                       'fonte': f'Banco Central, SGS, série {serie}', 'trecho': trecho})
    return linhas


def linhas_focus(resposta):
    linhas = []
    for d in resposta.get('value', []):
        if d.get('baseCalculo') != 0:
            continue
        valor = valor_brasileiro(d['Mediana'])
        unidade = 'R$/US$' if d['Indicador'] == 'Câmbio' else '%'
        linhas.append({'dado': f"Focus, mediana de {d['Indicador']} para {d['DataReferencia']}",
                       'valor': valor, 'unidade': unidade, 'periodo': str(d['DataReferencia']),
                       'fonte': 'Banco Central, Focus, expectativas anuais',
                       'trecho': f"Banco Central | Focus | {d['Indicador']} | ano {d['DataReferencia']}"
                                 f" | pesquisa {d['Data']} | baseCalculo 0 | valor cru {d['Mediana']}"
                                 f" | valor brasileiro {valor} | unidade {unidade}",
                       'obs': 'Base 0, respostas válidas nos últimos 30 dias corridos. Expectativa do mercado.'})
    return linhas


def endereco_sugestoes(base, termo):
    consulta = urlencode({'client': 'firefox', 'hl': 'pt-BR', 'gl': 'BR', 'ie': 'utf-8', 'oe': 'utf-8', 'q': termo},
                         quote_via=quote)
    return f'{base}/complete/search?{consulta}'


def linhas_sugestoes(resposta, termo, data):
    """Uma linha com até dez sugestões do termo; lista vazia quando o Google não completou nada."""
    if not (isinstance(resposta, list) and len(resposta) >= 2 and isinstance(resposta[1], list)
            and all(isinstance(s, str) for s in resposta[1])):
        raise ValueError('a resposta não veio no formato esperado: uma lista com o termo e a lista de sugestões')
    sugestoes = list(dict.fromkeys(' '.join(s.split()) for s in resposta[1] if s.strip()))[:10]
    if not sugestoes:
        return []
    valor = ' · '.join(sugestoes)
    contexto = f'Google | sugestões de busca | termo "{termo}" | consulta {data}'
    return [{'dado': f'Sugestões de busca para "{termo}"', 'valor': valor, 'unidade': 'texto', 'periodo': data,
             'fonte': SUGESTOES_FONTE, 'trecho': f'{contexto} | valor cru {valor}', 'obs': SUGESTOES_OBS}]


def reconsultar_texto(url, consulta, timeout=25):
    """Reconstrói o texto da coleta a partir da mesma consulta oficial."""
    bruto, *_ = coletor.baixar_com_tentativas(url, timeout)
    resposta = json.loads(bruto, parse_float=str)
    tipo = consulta['tipo']
    if tipo == 'sidra':
        linhas, _ = linhas_sidra(resposta, consulta['tabela'], consulta['nome'])
    elif tipo == 'sgs':
        parametros = parse_qs(urlsplit(url).query)
        inicio = parametros.get('dataInicial', [None])[0]
        fim = parametros.get('dataFinal', [None])[0]
        data = inicio if inicio == fim else None
        linhas = linhas_sgs(resposta, consulta['serie'], consulta['nome'], consulta['unidade'], data)
    elif tipo == 'focus':
        linhas = linhas_focus(resposta)
    elif tipo == 'sugestoes':
        linhas = linhas_sugestoes(resposta, consulta['termo'], consulta['data'])
    else:
        raise ValueError(f'desconhecida a consulta de base pública: {tipo}')
    if not linhas:
        raise ValueError('a consulta de base pública não voltou com valores')
    return '\n'.join(linha['trecho'] for linha in linhas)


class Consulta:
    def __init__(self, args):
        self.args = args
        self.ibge = os.environ.get('EE_IBGE_BASE', 'https://servicodados.ibge.gov.br').rstrip('/')
        pasta_cache = Path(args.coleta) if args.coleta else Path(tempfile.gettempdir())
        self.cache = Path(args.cache or os.environ.get('EE_CACHE_DADOS') or pasta_cache / 'cache-dados-publicos')
        self.saida = Path(args.saida) if args.saida else None
        self.coleta = Path(args.coleta) if args.coleta else None
        pacote = Path(__file__).resolve().parents[1]
        for destino in (self.cache, self.saida, self.coleta):
            if destino and (destino.resolve() == pacote or pacote in destino.resolve().parents):
                raise ValueError('coleta, saída e cache precisam ficar fora do plugin')
        self.dados = ler_json(self.saida, {'camada': args.camada or args.receita, 'autor': 'script',
                                         'dados': [], 'tentativas': [], 'consultas': {'api': 0}}) if self.saida else {}
        if self.saida and (self.dados.get('autor') != 'script' or
                           self.dados.get('camada') != (args.camada or args.receita)):
            raise ValueError('a saída precisa pertencer ao script e à camada informada')

    def obter(self, url, cache=False):
        arquivo = self.cache / (hashlib.sha256(url.encode()).hexdigest() + '.json')
        if cache and arquivo.exists():
            return ler_json(arquivo, None)
        bruto, *_ = coletor.baixar_com_tentativas(url, self.args.timeout)
        resposta = json.loads(bruto, parse_float=str)
        if cache:
            gravar_json(arquivo, resposta)
        return resposta

    def tentativa(self, url, motivo, resultado='sem dado'):
        reg = {'item': self.args.item or self.args.receita, 'tipo': 'api', 'o_que': url,
               'resultado': resultado, 'detalhe': motivo}
        if reg not in self.dados['tentativas']:
            self.dados['tentativas'].append(reg)

    def registrar(self, url, linhas, consulta):
        if not linhas:
            return
        quando = datetime.now().isoformat(timespec='seconds')
        texto = '\n'.join(d['trecho'] for d in linhas)
        self.coleta.mkdir(parents=True, exist_ok=True)
        titulo = consulta.get('titulo', 'Consulta de base pública')
        arquivos = coletor.gravar(self.coleta, coletor.nome_de(url), url, titulo, '', quando, '', texto, 25000)
        caminho = self.coleta / 'indice.json'
        indice = ler_json(caminho, [])
        reg = next((r for r in indice if r['url'] == url), None)
        if reg is None:
            reg = {'url': url}
            indice.append(reg)
        reg.update(status='ok', http=200, arquivo=arquivos[0], partes=arquivos, caracteres=len(texto),
                   titulo=titulo, coletado_em=quando, motivo='', webfetch=False,
                   api={**consulta, 'url': url})
        for linha in linhas:
            linha.update(item=self.args.item or self.args.receita, papel=self.args.papel,
                         link=url, tipo_fonte=consulta.get('tipo_fonte', 'oficial'),
                         tipo_valor=consulta.get('tipo_valor', 'observado'),
                         via='api', prova='normal', data_coleta=quando[:10], pendente=False, conferido='', motivo='')
            chave = tuple(linha.get(k) for k in ('item', 'link', 'periodo', 'dado', 'valor'))
            existente = next((d for d in self.dados['dados'] if tuple(d.get(k) for k in
                            ('item', 'link', 'periodo', 'dado', 'valor')) == chave), None)
            if existente:
                linha['ref'] = existente['ref']
            else:
                linha['ref'] = 'api-' + hashlib.sha256(repr(chave).encode()).hexdigest()[:16]
                self.dados['dados'].append(linha)
        entradas = [{'id': d['ref'], 'termo': d['valor'],
                     'contexto': [d['trecho'].partition(' | valor cru ')[0]]} for d in linhas]
        buscas = coletor.aplicar_procurar(self.coleta, reg, entradas)
        reg['procurar'] = coletor.juntar_buscas(reg.get('procurar'), buscas)
        gravar_json(caminho, indice)

    def sidra(self, tabela, variavel, periodo='-1', classificacao='', tipo_valor='observado', *, locais=None, nota=''):
        base = f'{self.ibge}/api/v3/agregados/{tabela}/periodos/'
        parametros = {'localidades': local_sidra(locais if locais is not None else self.args.local)}
        if classificacao:
            parametros['classificacao'] = classificacao
        sufixo = f'/variaveis/{variavel}?' + urlencode(parametros, quote_via=quote)
        url = base + quote(periodo) + sufixo
        self.dados['consultas']['api'] += 1
        try:
            meta = self.obter(f'{self.ibge}/api/v3/agregados/{tabela}/metadados', cache=True)
            resposta = self.obter(url)
            linhas, ausentes = linhas_sidra(resposta, tabela, meta.get('pesquisa', meta['nome']))
            if nota:
                for linha in linhas:
                    linha['obs'] = ' '.join(filter(None, (linha['obs'], nota)))
            link = url
            if periodo.startswith('-') and linhas:
                codigos = sorted({p for v in resposta for r in v.get('resultados', [])
                                  for serie in r.get('series', []) for p in serie.get('serie', {})})
                link = base + quote('|'.join(codigos)) + sufixo
            self.registrar(link, linhas, {'tipo': 'sidra', 'tabela': tabela,
                                         'nome': meta.get('pesquisa', meta['nome']), 'tipo_valor': tipo_valor})
            for motivo in ausentes:
                self.tentativa(url, motivo)
            if not linhas and not ausentes:
                self.tentativa(url, 'A base não devolveu valores para o recorte.')
        except Exception as erro:
            self.tentativa(url, str(erro), 'falhou')

    def metadados(self, tabela):
        return self.obter(f'{self.ibge}/api/v3/agregados/{tabela}/metadados', cache=True)

    def periodos_publicados(self, tabela, limite=None):
        periodos = self.obter(f'{self.ibge}/api/v3/agregados/{tabela}/periodos')
        anos = sorted({str(p['id']) for p in periodos})
        if not anos:
            raise ValueError(f'Tabela {tabela} sem períodos publicados.')
        return '|'.join(anos[-limite:] if limite else anos)

    def locais_publicados(self, tabela, meta):
        base = f'{self.ibge}/api/v3/agregados/{tabela}'
        niveis = {n for grupo in meta['nivelTerritorial'].values() for n in grupo}
        publicados = {'N1': {'all'}} if 'N1' in niveis else {}
        erros_por_nivel = {}
        selecionados = []
        for local in dict.fromkeys(self.args.local.upper().replace(' ', '').split(',')):
            nivel, codigo = local_sidra(local).rstrip(']').split('[')
            url_nivel = f'{base}/localidades/{nivel}'
            if nivel in niveis and nivel not in publicados and nivel not in erros_por_nivel:
                try:
                    publicados[nivel] = {str(l['id']) for l in self.obter(url_nivel, cache=True)}
                except (OSError, ValueError, KeyError, TypeError) as erro:
                    erros_por_nivel[nivel] = str(erro)
            if nivel in erros_por_nivel:
                self.tentativa(url_nivel, f'Falha ao conferir {local}: {erros_por_nivel[nivel]}', 'falhou')
                continue
            if codigo in publicados.get(nivel, set()):
                selecionados.append(local)
            else:
                self.tentativa(base + '/metadados', f'Tabela {tabela} sem abertura para {local}.')
        return ','.join(selecionados)

    def dinheiro_por_atividade(self):
        industria = self.args.receita == 'industria'
        tabela, classificacao = ('10454', 12762) if industria else ('10645', 11070)
        meta_url = f'{self.ibge}/api/v3/agregados/{tabela}/metadados'
        try:
            meta = self.metadados(tabela)
            locais = self.locais_publicados(tabela, meta)
            if not locais:
                return
            periodo = self.periodos_publicados(tabela, 3 if industria else 1)
            classe = next(c for c in meta['classificacoes'] if c['id'] == classificacao)
            categorias = {c['id']: (c['nome'], codigos_da_categoria(c['nome'])) for c in classe['categorias']}
            por_categoria = {}
            for cnae in self.args.cnae.split(','):
                cnae = cnae.strip()
                raiz = codigo_cnae(cnae)[:4]
                opcoes = [(len(p), ident) for ident, (_, prefixos) in categorias.items()
                          for p in prefixos if raiz.startswith(p)]
                if not opcoes:
                    self.tentativa(meta_url, f'CNAE {cnae} sem categoria na tabela {tabela}.')
                    continue
                _, ident = max(opcoes, key=lambda opcao: opcao[0])
                pedidos = por_categoria.setdefault(ident, [])
                if cnae not in pedidos:
                    pedidos.append(cnae)

            variaveis = ('836',) if industria else ('504', '310')
            for categoria_id, pedidos in por_categoria.items():
                nome, prefixos = categorias[categoria_id]
                classes = []
                if len(prefixos) > 1 or len(prefixos[0]) < 4:
                    classes_url = f'{self.ibge}/api/v2/cnae/classes'
                    try:
                        classes = self.obter(classes_url, cache=True)
                    except (OSError, ValueError) as erro:
                        self.tentativa(classes_url, f'Detalhe das atividades agrupadas indisponível: {erro}', 'falhou')
                nota = nota_atividade(nome, prefixos, pedidos, classes)
                for variavel in variaveis:
                    self.sidra(tabela, variavel, periodo, f'{classificacao}[{categoria_id}]', locais=locais, nota=nota)
        except (OSError, KeyError, ValueError, StopIteration) as erro:
            self.tentativa(meta_url, str(erro), 'falhou')

    def categorias_produto(self, tabela):
        meta = self.metadados(tabela)
        return next(c['categorias'] for c in meta['classificacoes'] if c['id'] == 1264)

    def produto(self):
        categoria = self.args.classe
        for tabela in ('10476', '7752'):
            meta_url = f'{self.ibge}/api/v3/agregados/{tabela}/metadados'
            try:
                if not any(str(c['id']) == categoria for c in self.categorias_produto(tabela)):
                    self.tentativa(meta_url, f'Classe de produto {categoria} ausente da tabela {tabela}.')
                    continue
                locais = self.locais_publicados(tabela, self.metadados(tabela))
                if not locais:
                    continue
                periodo = self.periodos_publicados(tabela)
                for variavel in ('215', '864', '1982'):
                    self.sidra(tabela, variavel, periodo, f'1264[{categoria}]', locais=locais)
            except (OSError, KeyError, ValueError, StopIteration) as erro:
                self.tentativa(meta_url, str(erro), 'falhou')

    def demografia(self):
        receita = self.args.receita
        if receita == 'populacao':
            self.sidra('4709', '93', '2022')
            self.sidra('6579', '9324', tipo_valor='estimativa')
        elif receita == 'pib':
            self.sidra('5938', '37')
        else:
            tabela = '9514' if receita == 'idade' else '10295'
            try:
                meta = self.metadados(tabela)
                categorias = []
                for classe in meta['classificacoes']:
                    if receita == 'idade' and classe['id'] == 287:
                        ids = [str(c['id']) for c in classe['categorias'] if c['nivel'] == 1]
                    else:
                        ids = [str(c['id']) for c in classe['categorias'] if coletor.sem_acento(c['nome']) == 'total']
                    if not ids:
                        raise ValueError(f"classificação {classe['id']} sem categoria total ou faixas")
                    categorias.append(f"{classe['id']}[{','.join(ids)}]")
                variaveis = ['93'] if receita == 'idade' else [str(v['id']) for v in meta['variaveis']
                                                                if 'Reais' in v['unidade']]
                for variavel in variaveis:
                    self.sidra(tabela, variavel, '2022', '|'.join(categorias))
            except Exception as erro:
                self.tentativa(f'{self.ibge}/api/v3/agregados/{tabela}/metadados', str(erro), 'falhou')

    def empresas(self):
        for tabela, variaveis in (('9418', ['2585']), ('9528', ['706', '707'])):
            url = f'{self.ibge}/api/v3/agregados/{tabela}/metadados'
            try:
                meta = self.metadados(tabela)
                classe = next(c for c in meta['classificacoes'] if c['id'] == 12762)
                for cnae in self.args.cnae.split(','):
                    categoria = next((str(c['id']) for c in classe['categorias']
                                      if c['nome'].split()[0] == cnae.strip()), None)
                    if categoria is None:
                        self.tentativa(url, f'CNAE {cnae} não encontrada na classificação da tabela {tabela}.')
                        continue
                    for variavel in variaveis:
                        self.sidra(tabela, variavel, '-3', f'12762[{categoria}]')
            except Exception as erro:
                self.tentativa(url, str(erro), 'falhou')

    def sgs(self, serie, do_dia=False):
        base = os.environ.get('EE_BCB_SGS_BASE', 'https://api.bcb.gov.br').rstrip('/')
        caminho = f'{base}/dados/serie/bcdata.sgs.{serie}/dados'

        def por_data(inicio, fim):
            return caminho + '?' + urlencode({'formato': 'json', 'dataInicial': inicio, 'dataFinal': fim},
                                             quote_via=quote)

        hoje = datetime.now().strftime('%d/%m/%Y')
        url = por_data(hoje, hoje) if do_dia else f'{caminho}/ultimos/{self.args.ultimos}?formato=json'
        self.dados['consultas']['api'] += 1
        try:
            resposta = self.obter(url)
            nome, unidade = SERIES.get(serie, (f'Série SGS {serie}', 'unidade da série'))
            linhas = linhas_sgs(resposta, serie, nome, unidade, hoje if do_dia else None)
            if linhas:
                link = por_data(linhas[0]['periodo'], linhas[-1]['periodo'])
                self.registrar(link, linhas, {'tipo': 'sgs', 'serie': serie, 'nome': nome, 'unidade': unidade})
            else:
                self.tentativa(url, 'A base não devolveu valores para a data pedida.')
        except Exception as erro:
            self.tentativa(url, str(erro), 'falhou')

    def focus(self):
        base = os.environ.get('EE_BCB_OLINDA_BASE', 'https://olinda.bcb.gov.br').rstrip('/')
        caminho = base + '/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais?'
        for indicador in ('IPCA', 'PIB Total', 'Selic', 'Câmbio'):
            for ano in (datetime.now().year, datetime.now().year + 1):
                filtro = f"Indicador eq '{indicador}' and DataReferencia eq '{ano}' and baseCalculo eq 0"
                query = {'$filter': filtro,
                         '$top': '1', '$orderby': 'Data desc', '$format': 'json'}
                url = caminho + urlencode(query, quote_via=quote)
                self.dados['consultas']['api'] += 1
                try:
                    resposta = self.obter(url)
                    linhas = linhas_focus(resposta)
                    if linhas:
                        data = next(d['Data'] for d in resposta['value'] if d.get('baseCalculo') == 0)
                        filtro_fixo = filtro + f" and Data eq '{data}'"
                        link = caminho + urlencode({'$filter': filtro_fixo, '$format': 'json'}, quote_via=quote)
                        self.registrar(link, linhas, {'tipo': 'focus', 'tipo_valor': 'estimativa'})
                    else:
                        self.tentativa(url, 'A base não devolveu expectativas na base 0.')
                except Exception as erro:
                    self.tentativa(url, str(erro), 'falhou')

    def sugestoes(self):
        """Uma consulta por termo ao autocompletar do Google; nenhuma falha de rede vira erro de Python."""
        base = os.environ.get('EE_SUGESTOES_BASE', 'https://suggestqueries.google.com').rstrip('/')
        hoje = datetime.now().strftime('%d/%m/%Y')
        for termo in self.args.termo:
            url = endereco_sugestoes(base, termo)
            self.dados['consultas']['api'] += 1
            try:
                linhas = linhas_sugestoes(self.obter(url), termo, hoje)
                if linhas:
                    self.registrar(url, linhas, {'tipo': 'sugestoes', 'termo': termo, 'data': hoje,
                                                 'tipo_fonte': 'plataforma', 'titulo': 'Sugestões de busca do Google'})
                else:
                    self.tentativa(url, 'O Google não devolveu sugestões para o termo.')
            except Exception as erro:
                self.tentativa(url, str(erro) or type(erro).__name__, 'falhou')

    def buscar(self):
        receita = self.args.receita
        if receita == 'localidade':
            resposta = self.obter(self.ibge + '/api/v1/localidades/municipios?view=nivelado', cache=True)
            linhas = [f"MUN:{d['municipio-id']} · {d['municipio-nome']} · UF:{d['UF-sigla']} · REGIAO:{d['regiao-sigla']}"
                      for d in resposta]
        elif receita == 'cnae':
            linhas = []
            for tipo in ('classes', 'subclasses'):
                resposta = self.obter(self.ibge + '/api/v2/cnae/' + tipo, cache=True)
                for d in resposta:
                    codigo = d['id']
                    codigo = f'{codigo[:2]}.{codigo[2:4]}-{codigo[4:]}' if tipo == 'classes' else codigo
                    linhas.append(f"{codigo} · {d['descricao']}")
        elif receita == 'produto':
            linhas = [f"{c['id']} · {c['nome']}" for c in self.categorias_produto('10476')]
        else:
            resposta = self.obter(self.ibge + '/api/v3/agregados', cache=True)
            linhas = [f"{d['id']} · {d['nome']}" for grupo in resposta for d in grupo['agregados']]
        limite = 20 if receita == 'localidade' else 30
        achadas = [l for l in linhas if coletor.sem_acento(self.args.buscar) in coletor.sem_acento(l)][:limite]
        # Até duas localidades ou tabelas por linha mantém o terminal dentro de 15 linhas.
        for pos in range(0, len(achadas), 2):
            print(' | '.join(achadas[pos:pos + 2]))


def termos_para_consulta(termos, proibidos):
    """Termos limpos e sem repetição. Recusa, antes de qualquer consulta, o que contém um texto de --nao-enviar."""
    limpos = list(dict.fromkeys(' '.join(termo.split()) for termo in termos))
    if not 1 <= len(limpos) <= 8 or not all(limpos):
        raise ValueError('sugestoes precisa de um a oito --termo, sem termo vazio')
    if any(len(termo) > 120 for termo in limpos):
        raise ValueError('cada --termo aceita até 120 caracteres')
    textos = [' '.join(coletor.sem_acento(texto).split()) for texto in proibidos]
    if not all(textos):
        raise ValueError('--nao-enviar não pode ser vazio')
    for termo in limpos:
        achado = next((original for original, texto in zip(proibidos, textos)
                       if texto in ' '.join(coletor.sem_acento(termo).split())), None)
        if achado is not None:
            raise ValueError(f'o termo "{termo}" contém "{achado.strip()}", que não pode sair da máquina '
                             '(--nao-enviar). Nenhuma consulta foi feita; use um termo do mercado, '
                             'sem o nome do cliente.')
    return limpos


def principal():
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('receita', choices=['localidade', 'cnae', 'tabelas', 'populacao', 'idade', 'renda',
                                      'pib', 'empresas', 'macro', 'sidra', 'sgs', 'industria', 'comercio', 'produto',
                                      'sugestoes'])
    ap.add_argument('--local')
    ap.add_argument('--termo', action='append', default=[],
                    help='sugestoes: termo que o comprador digitaria, de um a oito, sem o nome do cliente')
    ap.add_argument('--nao-enviar', action='append', default=[], metavar='TEXTO',
                    help='sugestoes: texto (como o nome do cliente) que nenhum termo pode conter; pode repetir')
    ap.add_argument('--buscar')
    ap.add_argument('--cnae')
    ap.add_argument('--classe', help='código numérico da classe de produto que aparece na busca')
    ap.add_argument('--tabela')
    ap.add_argument('--variavel')
    ap.add_argument('--classificacao', action='append', default=[])
    ap.add_argument('--periodo', default='-1')
    ap.add_argument('--serie')
    ap.add_argument('--ultimos', type=int, default=1)
    ap.add_argument('--grupo', choices=['precos', 'atividade', 'expectativas'])
    ap.add_argument('--coleta')
    ap.add_argument('--saida')
    ap.add_argument('--camada')
    ap.add_argument('--item')
    ap.add_argument('--papel', choices=['resposta', 'parcela'], default='resposta')
    ap.add_argument('--cache')
    ap.add_argument('--timeout', type=float, default=25)
    args = ap.parse_args()
    try:
        busca_produto = args.receita == 'produto' and args.buscar is not None
        busca = args.receita in ('localidade', 'cnae', 'tabelas') or busca_produto
        if busca and not args.buscar:
            raise ValueError('a busca precisa de --buscar')
        if args.receita == 'produto':
            if (busca_produto and args.classe is not None) or (not busca_produto and not args.classe):
                raise ValueError('produto precisa de --buscar ou --classe')
            args.local = args.local or 'BR'
        if args.receita == 'sugestoes':
            args.termo = termos_para_consulta(args.termo, args.nao_enviar)
        elif args.termo or args.nao_enviar:
            raise ValueError('--termo e --nao-enviar só valem para a receita sugestoes')
        if not busca and not (args.coleta and args.saida):
            raise ValueError('a receita precisa de --coleta e --saida')
        if args.receita not in ('localidade', 'cnae', 'tabelas', 'macro', 'sgs', 'sugestoes'):
            if not args.local:
                raise ValueError('a receita precisa de --local')
            local_sidra(args.local)
        if args.receita in ('empresas', 'industria', 'comercio') and not args.cnae:
            raise ValueError(f'{args.receita} precisa de --cnae')
        if args.receita in ('industria', 'comercio'):
            for cnae in args.cnae.split(','):
                codigo_cnae(cnae)
        for campo in ('tabela', 'variavel', 'serie', 'classe'):
            valor = getattr(args, campo)
            if valor is not None and not re.fullmatch(r'\d+', valor):
                raise ValueError(f'--{campo} precisa ser um código público numérico')
        if args.receita == 'sidra' and not (args.tabela and args.variavel):
            raise ValueError('sidra precisa de --tabela e --variavel')
        if args.receita == 'sgs' and not args.serie:
            raise ValueError('sgs precisa de --serie')
        if args.ultimos < 1 or args.timeout <= 0:
            raise ValueError('ultimos e timeout precisam ser positivos')
        if not re.fullmatch(r'-?\d+(?:\|\d+)*', args.periodo):
            raise ValueError('período precisa ser um código público')
        classificacoes = []
        for c in args.classificacao:
            if not re.fullmatch(r'\d+=\d+(?:,\d+)*', c):
                raise ValueError('classificação precisa estar no formato C=cat,cat')
            classe, categorias = c.split('=')
            classificacoes.append(f'{classe}[{categorias}]')
        consulta = Consulta(args)
        if busca:
            consulta.buscar()
            return 0
        if args.receita in ('populacao', 'idade', 'renda', 'pib'):
            consulta.demografia()
        elif args.receita == 'empresas':
            consulta.empresas()
        elif args.receita in ('industria', 'comercio'):
            consulta.dinheiro_por_atividade()
        elif args.receita == 'produto':
            consulta.produto()
        elif args.receita == 'sidra':
            consulta.sidra(args.tabela, args.variavel, args.periodo, '|'.join(classificacoes))
        elif args.receita == 'sgs':
            consulta.sgs(args.serie)
        elif args.receita == 'sugestoes':
            consulta.sugestoes()
        else:
            if args.grupo in (None, 'precos'):
                consulta.sgs('432', do_dia=True)
                consulta.sgs('13522')
                consulta.sgs('1')
            if args.grupo in (None, 'atividade'):
                consulta.sgs('7326')
                consulta.sgs('24369')
            if args.grupo in (None, 'expectativas'):
                consulta.focus()
        gravar_json(consulta.saida, consulta.dados)
    except (ValueError, OSError) as erro:
        ap.error(str(erro))
    print(f"{args.receita}: {len(consulta.dados['dados'])} dados, {len(consulta.dados['tentativas'])} tentativas.")
    print(f'Saída: {consulta.saida}')
    return 0


if __name__ == '__main__':
    sys.exit(principal())
