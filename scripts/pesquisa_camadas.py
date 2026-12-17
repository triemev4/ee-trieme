"""Resolve as camadas de pesquisa, reúne autores e mede profundidade.

Uso: python pesquisa_camadas.py planejar|juntar|leituras|placar|detalhe --help
A lista de camadas e os mínimos vêm do arquivo de dados do plugin.
"""
import sys
sys.dont_write_bytecode = True
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from decimal import Decimal, ROUND_HALF_UP
from functools import lru_cache
import hashlib
from html import escape
import json
from pathlib import Path
import re
import shlex
from urllib.parse import quote, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dados_publicos import gravar_json, ler_json, local_sidra
import coletar_fontes as coletor
import recorte_mercado as recorte
from calcular import aceite_confirmado

CONFIG_CAMADAS = Path(__file__).resolve().parents[1] / 'skills/pesquisa-mercado/camadas.json'
DETALHE_DADOS = 'Detalhe · Dados de mercado por camada'
ARQUIVO_PREVIA = 'placar-previa.json'
ITENS_POR_LOCAL = {'praca_comparada', 'onde_estao', 'por_regiao'}


def configuracao_camadas():
    return ler_json(CONFIG_CAMADAS, {})


def aplica(regra, entrada):
    if not regra:
        return True
    def marca(campo):
        valor = entrada.get(campo)
        return valor is True or isinstance(valor, list) and bool(valor)
    if 'quando' in regra:
        varios = regra.get('ou_mais_de_um')
        return marca(regra['quando']) or bool(varios) and len(lista_de_locais(entrada.get(varios) or [])) > 1
    return entrada['tipo_comprador'] in regra.get('tipo_comprador', []) or marca(regra.get('ou'))


def validar_camadas(config):
    if config.get('esquema_camadas') != 1 or not isinstance(config.get('camadas'), list):
        raise ValueError('camadas precisa de esquema_camadas 1 e lista de camadas')
    ids = set()
    for camada in config['camadas']:
        ident = camada.get('id', '')
        if not re.fullmatch(r'[a-z][a-z0-9_-]*', ident) or ident in ids:
            raise ValueError(f'id de camada inválido ou repetido: {ident}')
        ids.add(ident)
        if camada.get('executor') not in ('script', 'agente'):
            raise ValueError(f'executor inválido em {ident}')
        itens = set()
        for item in camada['itens']:
            if not re.fullmatch(r'[a-z][a-z0-9_-]*', item['id']) or item['id'] in itens:
                raise ValueError(f'item inválido ou repetido em {ident}')
            itens.add(item['id'])
            if item['tipo'] not in ('moeda', 'preco', 'percentual', 'contagem', 'numero', 'texto'):
                raise ValueError(f"tipo inválido em {ident}.{item['id']}")


def orcamento_total(orcamento):
    candidatos = orcamento.get('candidatos', 0)
    return {'buscas': orcamento.get('buscas', 0) + orcamento.get('buscas_de_descoberta', 0) +
                      candidatos * orcamento.get('buscas_por_candidato', 0),
            'aberturas': orcamento.get('aberturas', 0) + candidatos * orcamento.get('aberturas_por_candidato', 0),
            'coletas': orcamento.get('coletas', 0) + candidatos * orcamento.get('coletas_por_candidato', 0)}


def lista_de_locais(valor):
    return [local.strip() for local in valor.split(',')] if isinstance(valor, str) else list(valor)


def comando_receita(receita, camada, item, entrada, plugin, papel='resposta'):
    args = ['python', (plugin / 'scripts/dados_publicos.py').as_posix(), receita['receita']]
    locais = lista_de_locais(entrada['locais'])
    comparacao = lista_de_locais(entrada['local_de_comparacao'])
    referencias = entrada.get('locais_de_referencia', [])
    seletores = {'recorte': locais, 'comparacao': comparacao,
                 'recorte_e_comparacao': locais + comparacao,
                 'referencia': referencias,
                 'recorte_comparacao_e_referencia': locais + comparacao + referencias}
    if receita.get('local'):
        locais = seletores[receita['local']]
        if not locais:
            return None
        args.extend(['--local', ','.join(dict.fromkeys(locais))])
    if receita.get('cnae'):
        codigos = entrada.get('cnaes_' + receita['cnae'], [])
        if not codigos:
            return None
        args.extend(['--cnae', ','.join(codigos)])
    if receita.get('grupo'):
        args.extend(['--grupo', receita['grupo']])
    args.extend(['--coleta', camada['coleta'], '--saida', camada['saida_script'], '--camada', camada['id'],
                 '--item', item, '--papel', papel])
    return shlex.join(args)


def tarefa_de_sugestoes(camada, plugin, cliente):
    """Comando pronto das sugestões de busca para comprador.busca. O nome do cliente (a ficha é <Nome>.md)
    entra só em --nao-enviar, que faz o comando recusar o termo que o contenha."""
    comando = (shlex.join(['python', (plugin / 'scripts/dados_publicos.py').as_posix(), 'sugestoes']) + ' '
               + ' '.join(f'--termo "<termo {n}>"' for n in range(1, 7)) + ' '
               + shlex.join(['--nao-enviar', cliente, '--coleta', camada['coleta'], '--saida', camada['saida_script'],
                             '--camada', camada['id'], '--item', 'busca', '--papel', 'resposta']))
    return (f' No item comprador.busca, rode primeiro {comando}. Troque cada marcador por um termo que o comprador '
            'digitaria no Google, de três a seis termos, sem o nome do cliente, e apague os marcadores que sobrarem: '
            'a categoria; a categoria com "preço"; com "fornecedor" ou "onde comprar"; uma dúvida de confiança; '
            'a comparação com a alternativa. O comando recusa o termo que contém o nome do cliente. '
            'A consulta conta como api e não gasta busca nem abertura do orçamento. '
            'Depois tente o Trends e a Biblioteca de Anúncios e, se bloquearem, registre o limite. '
            'Sugestão mostra o que as pessoas completam e não mede volume.')


def planejar(args):
    entrada = ler_json(args.entrada, {})
    config = ler_json(args.camadas, {})
    validar_camadas(config)
    if entrada.get('tipo_comprador') not in ('B2C', 'B2B', 'B2G'):
        raise ValueError('tipo_comprador inválido: use B2C, B2B ou B2G')
    if entrada.get('esquema_entrada') != 1:
        raise ValueError('esquema_entrada precisa ser 1')
    referencias = entrada.get('locais_de_referencia', [])
    if not isinstance(referencias, list):
        raise ValueError('locais_de_referencia precisa ser uma lista')
    if len(referencias) > 12:
        raise ValueError('use no máximo 12 locais de referência')
    for valor in (entrada['locais'], entrada['local_de_comparacao'], referencias):
        for local in lista_de_locais(valor):
            local_sidra(local)
    conhecidas = {c['id']: c for c in config['camadas']}
    fora = {}
    avisos = []
    perguntas = entrada.get('perguntas_de_decisao')
    if 'perguntas_de_decisao' not in entrada:
        perguntas = []
        avisos.append('Entrada sem perguntas de decisão; o fluxo continua sem elas.')
    else:
        if not isinstance(perguntas, list) or not 1 <= len(perguntas) <= 3:
            raise ValueError('perguntas de decisão: informe de uma a três perguntas')
        ids_perguntas = set()
        for pergunta in perguntas:
            if not isinstance(pergunta, dict) or pergunta.get('id') not in ('Q1', 'Q2', 'Q3'):
                raise ValueError('pergunta de decisão: id deve ser Q1, Q2 ou Q3')
            if pergunta['id'] in ids_perguntas:
                raise ValueError('pergunta de decisão: id repetido')
            ids_perguntas.add(pergunta['id'])
            if any(not isinstance(pergunta.get(k), str) or not pergunta[k].strip() for k in ('pergunta', 'origem')):
                raise ValueError('pergunta de decisão precisa de pergunta e origem')
            camadas_da_pergunta = pergunta.get('camadas')
            if (not isinstance(camadas_da_pergunta, list) or not camadas_da_pergunta
                    or any(not isinstance(c, str) or c not in conhecidas for c in camadas_da_pergunta)
                    or len(set(camadas_da_pergunta)) != len(camadas_da_pergunta)):
                raise ValueError('pergunta de decisão precisa de camadas conhecidas, sem repetição')
    for excluida in entrada.get('camadas_fora', []):
        ident = excluida['id']
        if ident not in conhecidas:
            raise ValueError(f'camada desconhecida: {ident}')
        if not aplica(conhecidas[ident].get('aplica'), entrada):
            avisos.append(f'{ident} já não se aplica ao perfil')
            continue
        if not str(excluida.get('motivo') or '').strip():
            raise ValueError(f'camada {ident} tirada sem motivo')
        fora[ident] = excluida['motivo']
    selecionadas = {c['id'] for c in config['camadas'] if aplica(c.get('aplica'), entrada) and c['id'] not in fora}
    for q in perguntas:
        if not selecionadas.intersection(q['camadas']):
            raise ValueError(f"{q['id']} sem camada aplicável: escolha a fonte que pode mudar a decisão")
        if q.get('iniciativa'):
            for k in ('alternativa', 'dado_que_decide', 'impacto'):
                if not isinstance(q.get(k), str) or not q[k].strip():
                    raise ValueError(f"{q['id']} sem {k}")
    for hipotese in entrada.get('hipoteses', []):
        if hipotese.get('camada') not in selecionadas:
            raise ValueError(f"hipótese {hipotese.get('id')} com camada inválida ou fora: {hipotese.get('camada')}")
    fonte = args.semana.resolve() / '_fonte'
    plugin = args.plugin.resolve()
    camadas = []
    for original in config['camadas']:
        ident = original['id']
        if ident in fora:
            camadas.append({'id': ident, 'nome': original['nome'], 'estado': 'fora: ' + fora[ident]})
            continue
        if ident not in selecionadas:
            continue
        camada = deepcopy(original)
        camada['estado'] = 'prevista'
        camada['itens'] = [i for i in camada['itens'] if aplica(i.get('aplica'), entrada)]
        camada['coleta'] = (fonte / 'coleta' / ident).as_posix()
        camada['saida_script'] = (fonte / 'camadas' / f'{ident}.script.json').as_posix()
        camada['saida'] = (fonte / 'camadas' / f"{ident}.{camada['executor']}.json").as_posix()
        camada['saida_agente'] = (fonte / 'camadas' / f'{ident}.agente.json').as_posix()
        camada['saida_agente_2'] = (fonte / 'camadas' / f'{ident}.agente-2.json').as_posix()
        camada['hipoteses'] = [h for h in entrada.get('hipoteses', []) if h['camada'] == ident]
        # O relato e o nome do cliente não fazem parte do pedido público.
        camada['investigar'] = [{k: q[k] for k in ('id', 'alternativa', 'dado_que_decide', 'impacto') if k in q}
                                for q in perguntas if ident in q['camadas']]
        camada['nota'] = entrada.get('notas_por_camada', {}).get(ident, '')
        camada['comandos'] = []
        for item in camada['itens']:
            for receita in item.get('receitas', []):
                comando = comando_receita(receita, camada, item['id'], entrada, plugin)
                if comando:
                    camada['comandos'].append(comando)
        itens_aplicaveis = {i['id'] for i in camada['itens']}
        for receita in camada.get('parcelas_por_receita', []):
            if receita['item'] not in itens_aplicaveis:
                continue
            comando = comando_receita(receita, camada, receita['item'], entrada, plugin, papel='parcela')
            if comando:
                camada['comandos'].append(comando)
        setor = entrada.get('setor')
        fontes = plugin / 'base' / setor / 'fontes.md' if setor and re.fullmatch(r'[a-z0-9-]+', setor) else None
        contexto = {'produto': entrada.get('produto'), 'tipo_comprador': entrada['tipo_comprador'],
                    'locais': entrada['locais'], 'local_de_comparacao': entrada['local_de_comparacao'],
                    'locais_de_referencia': referencias,
                    'concorrentes_citados': entrada.get('concorrentes_citados', []) if ident == 'concorrentes' else []}
        camada['tarefa'] = (f"Pesquise uma camada. Ficha: {args.ficha.resolve().as_posix()}. "
                            f"Fontes do setor: {fontes.as_posix() if fontes and fontes.is_file() else 'use fontes.md da pesquisa'}. "
                            f"Contexto: {json.dumps(contexto, ensure_ascii=False)}. "
                            f"Camada: {json.dumps(camada, ensure_ascii=False)}. "
                            f"Mínimo de tentativas por lacuna: {config['minimos']['tentativas_para_lacuna']}, de dois tipos ou mais. "
                            'Para cada questão em investigar, tente refutar a explicação inicial com o dado que decide. '
                            'Privacidade: buscar o mercado, sem nome, número nem fala do cliente nos termos de busca. '
                            'Grave apenas o arquivo agente indicado. Na segunda passada use .agente-2.json. '
                            'Os comandos de dados públicos gravam somente no arquivo .script.json.')
        if ident == 'dinheiro':
            publico = shlex.join(['python', (plugin / 'scripts/dados_publicos.py').as_posix(), 'produto'])
            saidas = shlex.join(['--coleta', camada['coleta'], '--saida', camada['saida_script'],
                                 '--camada', ident, '--item', 'mercado_comparacao', '--papel', 'parcela'])
            camada['tarefa'] += (f' Comece pelas receitas acima. Para produto industrial, liste as classes do IBGE com '
                                 f'{publico} --buscar "<termo público do produto>". Escolha pelo recorte e rode '
                                 f'{publico} --classe "<código numérico da busca>" {saidas}. '
                                 'A receita traz a série nacional. Confira o que a classe abrange antes de usar.')
        if ident == 'comprador' and any(i['id'] == 'busca' for i in camada['itens']):
            camada['tarefa'] += tarefa_de_sugestoes(camada, plugin, args.ficha.stem)
        camadas.append(camada)
    teto = {k: sum(orcamento_total(c['orcamento'])[k] for c in camadas if c['estado'] == 'prevista')
            for k in ('buscas', 'aberturas', 'coletas')}
    plano = {'esquema_plano': 1, 'investigacao': True, 'congelada': entrada.get('fontes') == 'congeladas',
             'perguntas_de_decisao': perguntas, 'tipo_comprador': entrada['tipo_comprador'],
             'locais_de_referencia': referencias, 'estado': config['estado'], 'minimos': config['minimos'],
             'camadas': camadas, 'orcamento_total': teto, 'avisos': avisos}
    if plano['congelada']:
        for tarefa in camadas:
            if tarefa['estado'] == 'prevista':
                tarefa['comandos'] = []
                tarefa['tarefa'] = 'Acervo congelado. Analise somente os arquivos locais desta camada. Nenhuma consulta externa.'
    gravar_json(fonte / 'plano-pesquisa.json', plano)
    print(f"Plano: {len(selecionadas)} camadas. Teto: {teto['buscas']} buscas, {teto['aberturas']} aberturas, {teto['coletas']} coletas.")


def camadas_previstas(plano):
    return {c['id']: c for c in plano['camadas'] if c['estado'] == 'prevista'}


def conferir_leitura(caminho):
    texto = caminho.read_text(encoding='utf-8-sig')
    titulos = ['Achados', 'Número principal', 'Confronto com o cliente', 'A conta que vale fazer',
               'Dado que não pode ficar de fora', 'E daí', 'O que falta']
    blocos = re.split(r'^##[ \t]+([^\n]+?)\s*$', texto, flags=re.MULTILINE)
    if blocos[1::2] != titulos or any(not corpo.strip() for corpo in blocos[2::2]):
        raise ValueError('a leitura precisa dos sete títulos na ordem e de texto em cada seção')
    palavras = sum(bool(re.search(r'[^\W_]', termo)) for termo in texto.split())
    limite = 900
    if palavras > limite:
        raise ValueError(f'leitura com {palavras} palavras incluindo títulos e IDs; limite de {limite}')
    return palavras


def leituras(args):
    if args.conferir:
        palavras = conferir_leitura(args.conferir)
        print(f'Leitura conferida: sete títulos, {palavras} palavras.')
        return
    fonte = args.semana.resolve() / '_fonte'
    dados = ler_json(fonte / 'dados-pesquisa.json', None)
    if not isinstance(dados, dict) or not isinstance(dados.get('dados'), list):
        raise ValueError('dados-pesquisa.json ausente ou inválido')
    plano = ler_json(fonte / 'plano-pesquisa.json', {})
    entrada = ler_json(fonte / 'pesquisa-entrada.json', plano)
    perguntas = plano.get('perguntas_de_decisao', entrada.get('perguntas_de_decisao', [])) or []
    pasta = fonte / 'leituras'
    pasta.mkdir(parents=True, exist_ok=True)
    locais = {campo: lista_de_locais(entrada.get(campo) or [])
              for campo in ('locais', 'local_de_comparacao', 'locais_de_referencia')}
    cabecalho = ' · '.join(f"{rotulo}: {', '.join(locais[campo]) or 'nenhum'}" for campo, rotulo in (
        ('locais', 'Recorte do cliente'), ('local_de_comparacao', 'Local de comparação'),
        ('locais_de_referencia', 'Locais de referência')))
    indice = {**locais, 'especialidades': [], 'sem_dado': []}

    def curto(valor, limite):
        texto = ' '.join(str(valor if valor is not None else '').split()).replace('|', '/')
        return texto if len(texto) <= limite else texto[:limite - 1] + '…'

    for especialidade in configuracao_camadas()['especialidades']:
        ident = especialidade['id']
        seletores = dict(especialidade['itens'])
        seletores.update(especialidade.get('itens_por_tipo_comprador', {}).get(entrada.get('tipo_comprador'), {}))
        aplicavel = aplica(especialidade.get('aplica'), entrada)
        linhas = [d for d in dados['dados'] if isinstance(d, dict) and d.get('camada') in seletores
                  and (seletores[d['camada']] == '*' or d.get('item') in seletores[d['camada']])] if aplicavel else []
        destino = pasta / f'dados-{ident}.md'
        if not any(tem_valor(d) for d in linhas):
            indice['sem_dado'].append(ident)
            if destino.is_file():
                destino.unlink()
            continue
        saida = [f"# Dados da seção: {especialidade['nome']}", '', cabecalho, '',
                 '| id | camada.item | papel | dado | valor | unidade | período | fonte | tipo | observação | prova | via | conferido |',
                 '|---|---|---|---|---|---|---|---|---|---|---|---|---|']
        notas = defaultdict(list)
        for d in linhas:
            valor = d.get('valor')
            observacao = d.get('obs') or d.get('motivo') or ''
            if len(observacao) > 140:
                notas[observacao].append(d['id'])
            if not tem_valor(d):
                valor = 'sem dado'
                if d.get('obs') and d.get('motivo') and d['motivo'] != d['obs']:
                    notas[d['motivo']].append(d['id'])
            campos = ((d.get('id'), 8), (f"{d.get('camada')}.{d.get('item')}", 40),
                      (d.get('papel', 'resposta'), 10), (d.get('dado'), 150), (valor, 160),
                      (d.get('unidade'), 30), (d.get('periodo'), 24), (d.get('fonte'), 70),
                      (d.get('tipo_valor'), 12), (observacao, 140), (d.get('prova'), 18),
                      (d.get('via'), 18), (d.get('conferido') or 'não', 48))
            saida.append('| ' + ' | '.join(curto(v, n) for v, n in campos) + ' |')
        if notas:
            saida += ['', '## Observações completas e motivos das lacunas', '']
            saida += [f"- {', '.join(ids)}: {nota}" for nota, ids in notas.items()]
        camadas = set(seletores)
        hipoteses = [h for h in dados.get('hipoteses', []) if h.get('camada') in camadas]
        if hipoteses:
            saida += ['', '## O que os pesquisadores leram de cada hipótese', '']
            saida += [f"- {h.get('id')} ({h.get('resultado')}; dados {', '.join(h.get('dados') or []) or 'sem id'}): "
                      f"{curto(h.get('leitura'), 900)}" for h in hipoteses]
        contas = [c for c in dados.get('contas_possiveis', []) if c.get('camada') in camadas]
        if contas:
            saida += ['', '## Contas que os pesquisadores acharam possíveis', '']
            saida += [f"- {c.get('camada')}.{c.get('item')} (dados {', '.join(c.get('dados') or []) or 'sem id'}): "
                      f"{curto(c.get('ideia'), 500)}" for c in contas]
        destino.write_text('\n'.join(saida) + '\n', encoding='utf-8')
        indice['especialidades'].append({**especialidade, 'caminho': destino.as_posix(), 'linhas': len(linhas),
                                         'perguntas_de_decisao': [p['id'] for p in perguntas
                                                                  if camadas.intersection(p.get('camadas', []))]})
    gravar_json(pasta / 'indice.json', indice)
    print(f"Leituras: {len(indice['especialidades'])} fatias em {pasta}.")


def chave_dado(dado):
    recorte = tuple(json.dumps(dado.get(k), sort_keys=True, ensure_ascii=False)
                    for k in ('publico', 'recorte', 'local', 'localidade', 'indicador', 'populacao', 'base'))
    return (*(dado.get(k) for k in ('camada', 'item', 'link', 'periodo', 'dado')),
            recorte, coletor.sem_acento(dado.get('unidade') or ''), dado.get('valor'))


def chave_original(dado):
    return (*chave_dado(dado)[:-1], dado.get('valor_original', dado.get('valor')))


def chave_numerica(dado, separado):
    valor, unidade = separado or (dado.get('valor'), dado.get('unidade'))
    return (*chave_dado(dado)[:-2], valor, coletor.sem_acento(unidade or ''))


def associar_equivalentes(equivalentes, equivalentes_atuais, antigos, atuais):
    """Mantém a observação antiga quando o valor normalizado identifica mais de uma linha."""
    associados, preservados = {}, []
    for numerica, anteriores in equivalentes.items():
        candidatas = equivalentes_atuais.get(numerica, [])
        if not candidatas:
            continue
        if len(anteriores) == len(candidatas) == 1 and candidatas[0] not in antigos:
            associados[candidatas[0]] = anteriores[0]
            continue
        contagem_trechos = Counter(d.get('trecho') for d in anteriores)
        por_trecho = defaultdict(list)
        for chave in candidatas:
            por_trecho[atuais[chave].get('trecho')].append(chave)
        for d in anteriores:
            trecho = d.get('trecho')
            chaves = por_trecho[trecho]
            if trecho and len(chaves) == contagem_trechos[trecho] == 1 and chaves[0] not in antigos:
                associados[chaves[0]] = d
            else:
                preservados.append(d)
    return associados, preservados


def numero_id(dado):
    ident = str(dado.get('id', ''))
    return int(ident[1:]) if re.fullmatch(r'D\d+', ident) else 0


def tem_valor(linha):
    valor = linha.get('valor')
    return valor is not None and bool(str(valor).strip())


def validar_dado(dado, itens):
    if bool(dado.get('pendente')) == tem_valor(dado):
        raise ValueError('pendente precisa ser verdadeiro só quando o valor está vazio')
    via = dado.get('via')
    if via not in ('coletor', 'webfetch', 'websearch', 'api'):
        raise ValueError(f'via inválida: {via}')
    if via == 'webfetch' and dado.get('prova') != 'fraca':
        raise ValueError('webfetch exige prova fraca')
    if dado.get('item') not in itens:
        raise ValueError(f"item inválido ou ausente: {dado.get('item')}")
    if dado.get('papel', 'resposta') not in ('resposta', 'parcela'):
        raise ValueError(f"papel inválido: {dado.get('papel')}")


def url_chave(url):
    return str(url).strip().split('#', 1)[0].rstrip('/')


def combinar_coletas(fonte, camadas):
    """Reaponta provas completas para a coleta comum, preservando todas as versões de uma URL."""
    coleta = fonte / 'coleta'
    caminho_indice = coleta / 'indice.json'
    anterior = ler_json(caminho_indice, [])
    por_url = defaultdict(list)
    for ident in camadas:
        pasta = coleta / ident
        for registro in ler_json(pasta / 'indice.json', []):
            por_url[url_chave(registro['url'])].append((pasta, registro))
    coleta.mkdir(parents=True, exist_ok=True)
    indice = [r for r in anterior if url_chave(r['url']) not in por_url]
    registros_anteriores = {url_chave(r['url']): r for r in anterior}
    for chave, versoes in por_url.items():
        boas = [(pasta, reg) for pasta, reg in versoes if reg.get('status') == 'ok']
        if not boas:
            indice.append(versoes[0][1])
            continue
        registro = dict(next((r for _, r in boas if r.get('api')), boas[0][1]))
        corpos = [coletor.ler_corpo(pasta, reg)[0] for pasta, reg in boas]
        texto = '\n\n'.join(dict.fromkeys(corpos))
        url = registro['url']
        sufixo = hashlib.sha256(texto.encode()).hexdigest()[:12]
        arquivos = coletor.gravar(coleta, f'{coletor.nome_de(url)}-{sufixo}', url,
                                  registro.get('titulo'), registro.get('publicado'),
                                  registro.get('coletado_em', ''), '', texto, 25000)
        registro.update(arquivo=arquivos[0], partes=arquivos, caracteres=len(texto))
        entradas = []
        for _, versao in boas:
            buscas = [b for b in versao.get('procurar', []) if b.get('achou')]
            entradas = coletor.juntar_buscas(entradas, buscas)
        provas = coletor.aplicar_procurar(coleta, registro, entradas)
        anterior_da_url = registros_anteriores.get(chave, {})
        if anterior_da_url.get('arquivo') == registro['arquivo']:
            provas_anteriores = {coletor.chave_busca(p): p for p in anterior_da_url.get('procurar') or []}
            for prova in provas:
                antiga = provas_anteriores.get(coletor.chave_busca(prova), {})
                if 'procurado_em' in antiga and {**antiga, 'procurado_em': prova['procurado_em']} == prova:
                    prova['procurado_em'] = antiga['procurado_em']
        registro['procurar'] = provas
        indice.append(registro)
    gravar_json(caminho_indice, indice)


def juntar(args):
    fonte = args.semana / '_fonte'
    plano = ler_json(fonte / 'plano-pesquisa.json', None)
    if plano is None:
        raise ValueError('plano-pesquisa.json ausente. Rode planejar primeiro.')
    camadas = camadas_previstas(plano)
    caminho = fonte / 'dados-pesquisa.json'
    anterior = ler_json(caminho, {})
    anteriores = anterior.get('dados', [])
    antigos = {chave_original(d): d for d in anteriores if 'camada' in d}
    legados = {posicao: dado for posicao, dado in enumerate(anteriores) if 'camada' not in dado}
    legados_por_observacao = defaultdict(list)
    for posicao, dado in legados.items():
        if numero_id(dado):
            legados_por_observacao[chave_dado(dado)[1:]].append(posicao)
    maior_id_ainda_em_uso = max(map(numero_id, anteriores), default=0)
    proximo = max(maior_id_ainda_em_uso, anterior.get('ultimo_id_dado', 0)) + 1
    dados = {}
    antigas_ambiguas = []
    avisos = []
    resultado = {**anterior, 'tentativas': [], 'contas_possiveis': [], 'hipoteses': [], 'consultas': {}}
    arquivos = {ident: {autor: ler_json(fonte / 'camadas' / f'{ident}.{autor}.json', None)
                        for autor in ('script', 'agente', 'agente-2')} for ident in camadas}
    itens_por_camada = {ident: {i['id']: i for i in camada['itens']} for ident, camada in camadas.items()}
    linhas_atuais = ({**d, 'camada': ident} for ident, autores in arquivos.items()
                     for a in autores.values() if a is not None for d in a.get('dados', []))
    atuais = {}
    for dado in linhas_atuais:
        atuais.setdefault(chave_dado(dado), dado)
    chaves_atuais = atuais.keys()
    chaves_legadas_exatas = {chave[1:] for chave in chaves_atuais} | {(None, *chave[2:]) for chave in chaves_atuais}
    equivalentes_atuais = defaultdict(list)
    correspondencias_atuais = Counter()
    for chave, dado in atuais.items():
        item = itens_por_camada[dado['camada']].get(dado.get('item'))
        if item and item['tipo'] != 'texto' and tem_valor(dado):
            partes = coletor.separar_unidade(dado['valor'], dado.get('unidade'))
            numerica = chave_numerica(dado, partes)
            equivalentes_atuais[numerica].append(chave)
            correspondencias_atuais[numerica[1:]] += 1
            correspondencias_atuais[(None, *numerica[2:])] += 1
    for ident, camada in camadas.items():
        itens = itens_por_camada[ident]
        equivalentes = defaultdict(list)
        for chave, antigo in antigos.items():
            if chave[0] != ident or chave in chaves_atuais or antigo.get('item') not in itens:
                continue
            if itens[antigo['item']]['tipo'] != 'texto' and tem_valor(antigo):
                separado = coletor.separar_unidade(antigo['valor'], antigo.get('unidade'))
                equivalentes[chave_numerica(antigo, separado)].append(antigo)
        associados, preservados = associar_equivalentes(equivalentes, equivalentes_atuais, antigos, atuais)
        antigas_ambiguas.extend(preservados)
        consultas = Counter()
        for autor, arquivo in arquivos[ident].items():
            nome = f'{ident}.{autor}.json'
            if arquivo is None:
                continue
            if arquivo.get('camada') != ident or arquivo.get('autor') != autor:
                raise ValueError(f'{nome}: cabeçalho precisa identificar camada {ident} e autor {autor}')
            por_ref = {}
            for posicao, linha in enumerate(arquivo.get('dados', []), start=1):
                try:
                    validar_dado(linha, itens)
                except ValueError as erro:
                    raise ValueError(f'{nome}: {erro}') from erro
                dado = {**linha, 'camada': ident, 'papel': linha.get('papel', 'resposta')}
                ref = dado.pop('ref', None)
                chave = chave_dado(dado)
                precisa_separar = (itens[dado['item']]['tipo'] != 'texto' and tem_valor(dado)
                                    and coletor.alvo_numerico(dado['valor']) is None)
                separado = coletor.separar_unidade(dado['valor'], dado.get('unidade')) if precisa_separar else None
                if chave not in dados:
                    antigo = antigos.get(chave) or associados.get(chave, {})
                    candidatos_legados = (legados_por_observacao.get(chave[1:])
                                          or legados_por_observacao.get((None, *chave[2:])))
                    if not antigo and candidatos_legados:
                        antigo = legados.pop(candidatos_legados.pop(0))
                    if not antigo and itens[dado['item']]['tipo'] != 'texto' and tem_valor(dado):
                        numerica = chave_numerica(dado, separado)
                        if numerica not in equivalentes:
                            legados_equivalentes = []
                            for pos, legado in legados.items():
                                if legado.get('item') not in (None, dado['item']) or not numero_id(legado):
                                    continue
                                chave_legada = chave_dado(legado)
                                if chave_legada[1:] in chaves_legadas_exatas or chave_legada[2:-2] != chave[2:-2]:
                                    continue
                                legado_na_camada = {**legado, 'camada': ident, 'item': dado['item']}
                                partes = coletor.separar_unidade(legado.get('valor'), legado.get('unidade'))
                                if chave_numerica(legado_na_camada, partes) == numerica:
                                    legados_equivalentes.append(pos)
                            if len(legados_equivalentes) == 1:
                                pos = legados_equivalentes[0]
                                chave_equivalente = (legados[pos].get('item'), *numerica[2:])
                                if correspondencias_atuais[chave_equivalente] == 1:
                                    antigo = legados.pop(pos)
                                    legados_por_observacao[chave_dado(antigo)[1:]].remove(pos)
                    dado['id'] = antigo.get('id') or f'D{proximo:02d}'
                    if not antigo.get('id'):
                        proximo += 1
                    if (aceite_confirmado(antigo) and dado.get('conferido') in (None, '')
                            and all(antigo.get(k) == dado.get(k)
                                    for k in ('trecho', 'prova', 'via', 'fonte', 'tipo_valor'))):
                        dado['conferido'] = antigo['conferido']
                    if separado:
                        dado['valor_original'] = dado['valor']
                        dado['valor'], dado['unidade'] = separado
                    dados[chave] = dado
                if precisa_separar:
                    linha_info = f"{nome}, linha {posicao} ({dados[chave]['id']})"
                    if separado:
                        avisos.append(f'{linha_info} separou o número em valor ({separado[0]!r}) e a unidade ({separado[1]!r}).')
                    else:
                        avisos.append(f'{linha_info} mantém valor {linha["valor"]!r}. Grave o número em valor, '
                                      'a unidade em unidade e o período em periodo.')
                if ref:
                    if ref in por_ref and por_ref[ref] != dados[chave]['id']:
                        raise ValueError(f'{nome}: ref repetida: {ref}')
                    por_ref[ref] = dados[chave]['id']
            for campo in ('contas_possiveis', 'hipoteses'):
                for linha in arquivo.get(campo, []):
                    try:
                        refs = [por_ref[ref] for ref in linha.get('dados', [])]
                    except KeyError as erro:
                        raise ValueError(f'{nome}: ref inexistente em {campo}: {erro}') from erro
                    resultado[campo].append({**linha, 'camada': ident, 'dados': refs})
            resultado['tentativas'].extend({**t, 'camada': ident, 'autor': autor}
                                           for t in arquivo.get('tentativas', []))
            consultas.update({k: v for k, v in arquivo.get('consultas', {}).items()
                              if k in ('buscas', 'aberturas', 'coletas', 'api') and isinstance(v, int)})
        resultado['consultas'][ident] = dict(consultas)
    resultado['dados'] = sorted([*legados.values(), *antigas_ambiguas, *dados.values()], key=numero_id)
    resultado['ultimo_id_dado'] = proximo - 1
    combinar_coletas(fonte, camadas)
    gravar_json(caminho, resultado)
    print(f"Junção: {len(resultado['dados'])} dados e {len(resultado['tentativas'])} tentativas.")
    for aviso in avisos:
        print(f'Aviso: {aviso}')


def unidade_compativel(item, dado):
    tipo = item['tipo']
    if tipo == 'texto':
        return tem_valor(dado)
    if not tem_valor(dado) or coletor.alvo_numerico(str(dado['valor'])) is None:
        return False
    unidade_gravada = str(dado.get('unidade') or '').strip()
    unidade = coletor.sem_acento(unidade_gravada)
    moeda = (re.search(r'\br\$', unidade) or 'reais' in unidade or unidade == 'real')
    percentual = '%' in unidade or 'percent' in unidade
    original = dado.get('valor_original')
    if original and coletor.separar_unidade(original, unidade_gravada) == (dado['valor'], unidade_gravada):
        moeda = moeda or bool(re.match(r'R\$', dado['valor'], re.I))
        percentual = percentual or dado['valor'].endswith('%')
    if tipo in ('moeda', 'preco'):
        return bool(moeda)
    if tipo == 'percentual':
        return percentual
    if tipo == 'contagem':
        return bool(unidade) and not (moeda or percentual)
    return True


def urls_no_texto(texto):
    return [u.rstrip('.,;:') for u in re.findall(r'https?://[^\s<>"\')\]]+', texto)]


def sites(urls):
    return sorted({coletor.sem_www(urlsplit(u).hostname) for u in urls if urlsplit(u).hostname})


NAO_LETRA = rf'(?![{coletor.LETRA}])'
PALAVRAS_DE_ESCALA = tuple((escala, rf'(?:{palavras}){NAO_LETRA}') for escala, palavras in (
    (10 ** 3, r'mil'), (10 ** 6, r'milh(?:ão|ões|ao|oes)|mi'),
    (10 ** 9, r'bilh(?:ão|ões|ao|oes)|bi'), (10 ** 12, r'trilh(?:ão|ões|ao|oes)|tri')))
SINAL_DE_PERCENTUAL = rf'(?:%|por[ \u00a0]cento{NAO_LETRA}|percent{NAO_LETRA})'
ESCALA_NA_UNIDADE = re.compile(r'(mil|milh(?:ao|oes)|bilh(?:ao|oes)|trilh(?:ao|oes))\b')
FIM_DO_NUMERO = r'(?!\d|[.,]\d)[ \u00a0\u202f]{0,2}'


def valor_absoluto(valor, unidade):
    """Valor em unidades inteiras, ou None se não for número. A escala da unidade (Mil, Milhões, Bilhões)
    multiplica o número, a menos que o próprio valor já traga a palavra de escala."""
    alvo = coletor.alvo_numerico(str(valor))
    if alvo is None or alvo[1]:
        return None
    if coletor.TERMO_NUMERO.match(str(valor))['esc']:
        return alvo[0]
    escala = ESCALA_NA_UNIDADE.match(coletor.sem_acento(unidade or ''))
    return alvo[0] * (coletor.ESCALA_TXT[escala[1]] if escala else 1)


@lru_cache(maxsize=None)
def formas_em_outra_escala(valor, unidade):
    """Como o deck escreve o valor numa escala maior: (número com vírgula, palavras da escala).
    Vale cada escala em que o valor dividido por ela fica entre 1 e 999,99, com uma e com duas casas;
    sem casa decimal só quando as duas casas são zero."""
    absoluto = valor_absoluto(valor, unidade)
    formas = []
    for escala, palavras in PALAVRAS_DE_ESCALA if absoluto is not None else ():
        quociente = absoluto / escala
        if not Decimal(1) <= quociente <= Decimal('999.99'):
            continue
        duas, uma = (quociente.quantize(Decimal(casas), ROUND_HALF_UP) for casas in ('0.01', '0.1'))
        candidatos = [f'{duas:f}', f'{uma:f}'] + ([f'{duas:.0f}'] if duas == duas.to_integral_value() else [])
        formas.extend((candidato.replace('.', ','), palavras) for candidato in dict.fromkeys(candidatos)
                      if Decimal(candidato) < 1000)
    return tuple(formas)


def arredondado_para_percentual(valor, unidade):
    """O valor com uma casa decimal e vírgula, quando a linha ou a conta está em percentual."""
    alvo = coletor.alvo_numerico(str(valor))
    if alvo is None or not (alvo[1] or re.search(r'%|percent', coletor.sem_acento(unidade or ''))):
        return None
    return f"{alvo[0].quantize(Decimal('0.1'), ROUND_HALF_UP):f}".replace('.', ',')


def numero_em_tela(texto, valor, unidade):
    """O número aparece na tela como está, numa escala maior (8,9 bilhões para 8876961 em Mil Reais)
    ou arredondado com o sinal de percentual (24,9% para 24,94)."""
    if coletor.procurar_termo(texto, {'termo': str(valor)})['achou']:
        return True
    formas = list(formas_em_outra_escala(str(valor), str(unidade or '')))
    percentual = arredondado_para_percentual(valor, unidade)
    if percentual is not None:
        formas.append((percentual, SINAL_DE_PERCENTUAL))
    return any(re.search(rf'(?<![\d.,]){re.escape(forma)}{FIM_DO_NUMERO}{palavras}', texto, re.I)
               for forma, palavras in formas)


def valor_sem_numero(linha):
    """Linha cujo conteúdo é texto, qualquer que seja a unidade (texto, norma ou outra): vale o link da fonte."""
    return linha.get('unidade') == 'texto' or coletor.alvo_numerico(str(linha.get('valor'))) is None


def valor_em_tela(linha, texto):
    unidade = linha.get('unidade')
    if numero_em_tela(texto, linha['valor'], unidade):
        return True
    faixa = linha.get('faixa')
    return bool(faixa) and all(numero_em_tela(texto, faixa[ponta], unidade) for ponta in ('piso', 'teto'))


def corpo_e_links(corpo):
    inicio_rodape = re.search(r'^[ \t]*(?:RODAPÉ|LINKS|FONTES?)\s*(?::|·)', corpo, flags=re.M | re.I)
    if not inicio_rodape:
        return corpo, []
    links = []

    def recolher_linha(marca):
        enderecos = marca[1].split()
        if enderecos and all(url.startswith(('http://', 'https://')) for url in enderecos):
            links.extend(enderecos)
            return ''
        return marca[0]

    texto = corpo[:inicio_rodape.start()]
    rodape = re.sub(r'^[ \t]*LINKS[ \t]*:[ \t]*([^\n]*)$', recolher_linha,
                    corpo[inicio_rodape.start():], flags=re.M | re.I)
    links.extend(urls_no_texto(rodape))
    return texto, links


def regua_deck(caminho, conteudo, respondidos):
    texto = caminho.read_text(encoding='utf-8-sig')
    partes = re.split(r'^## Tela \d+[ \t]*(?:·[ \t]*)?([^\n]*)\n', texto, flags=re.M)
    extraidas = [(titulo.strip(), *corpo_e_links(corpo)) for titulo, corpo in zip(partes[1::2], partes[2::2])]
    return regua_telas(extraidas, conteudo, respondidos)


def textos_da_tela(valor, chave=''):
    """Textos e números de uma tela do conteúdo.json; chave com _ é nota e `fontes` é rodapé."""
    if chave.startswith('_') or chave in ('fontes', 'eyebrow'):
        return
    if isinstance(valor, dict):
        for k, v in valor.items():
            yield from textos_da_tela(v, str(k))
    elif isinstance(valor, list):
        for v in valor:
            yield from textos_da_tela(v, chave)
    elif isinstance(valor, str):
        yield valor
    elif isinstance(valor, (int, float)) and not isinstance(valor, bool):
        yield str(valor)


def regua_previa(conteudo, respondidos):
    """Uso no deck pelo texto das telas visíveis do conteúdo.json, antes de gerar."""
    telas = [t for t in conteudo.get('telas', []) if isinstance(t, dict) and not t.get('so_docx')]
    extraidas = [(str(t.get('eyebrow', '')).strip(), '\n'.join(textos_da_tela(t)), []) for t in telas]
    resultado = regua_telas(extraidas, conteudo, respondidos)
    resultado['previa'] = True
    resultado['nota_previa'] = ('Prévia pelo conteudo.json, antes de gerar. Não muda o veredito: '
                                'vale o placar rodado com --telas, pelo montador.')
    return resultado


def regua_telas(extraidas, conteudo, respondidos):
    telas = [t for t in conteudo.get('telas', []) if isinstance(t, dict)]
    titulos_detalhe = {t.get('eyebrow', '') for t in telas if t.get('so_docx')}
    titulos_detalhe.add(DETALHE_DADOS)
    fontes_tela = {t.get('eyebrow', ''): [f[2] for f in t.get('fontes', [])
                                         if isinstance(f, list) and len(f) >= 3 and str(f[2]).startswith(('http://', 'https://'))]
                   for t in telas if not t.get('so_docx')}
    camadas_por_titulo = {t['eyebrow']: t['tela_de_camada'] for t in telas
                         if t.get('eyebrow') and t.get('tela_de_camada') and not t.get('so_docx')}
    textos, todas_urls, sem_fonte = [], [], []
    camadas_com_tela = []
    avisos = 0
    for titulo, corpo, urls in extraidas:
        if any(titulo == t or titulo.startswith(t + ' · ') for t in titulos_detalhe if t):
            continue
        camadas_com_tela.extend(camada for t, camada in camadas_por_titulo.items()
                                if titulo == t or titulo.startswith(t + ' · '))
        urls = list(urls)
        urls.extend(url for campo, links in fontes_tela.items()
                    if campo and (titulo == campo or titulo.startswith(campo + ' · ')) for url in links)
        todas_urls.extend(urls)
        if re.match(r'^\d{2}\s*·', titulo) and not urls:
            sem_fonte.append(titulo)
        corpo = re.sub(r'https?://\S+', '', corpo)
        titulo_sem_secao = re.sub(r'^\d{2}\s*·\s*', '', titulo)
        textos.append(f'{titulo_sem_secao}\n{corpo}')
        avisos += len(re.findall(r'\b(?:lacunas?|sem base|a verificar|a confirmar|não identificad[oa]s?|pendentes?|sem dado)\b',
                                 textos[-1], re.I))
    links_do_deck = {url_chave(url) for url in todas_urls}
    por_valor = {chave for chave, linhas in respondidos.items()
                 if any(valor_em_tela(linha, texto) for linha in linhas if linha.get('unidade') != 'texto'
                        for texto in textos)}
    por_link = {chave for chave, linhas in respondidos.items()
                if any(url_chave(linha['link']) in links_do_deck for linha in linhas
                       if linha.get('link') and valor_sem_numero(linha))}
    usados = [chave for chave in respondidos if chave in por_valor or chave in por_link]
    fora = [{'item': chave, 'ids': list(dict.fromkeys(l.get('id') or l.get('dado') for l in linhas
                                                      if l.get('id') or l.get('dado')))}
            for chave, linhas in respondidos.items() if chave not in usados]
    resultado = {'itens_no_deck': usados, 'itens_fora_do_deck': fora,
                 'itens_no_deck_por_link': [chave for chave in usados if chave not in por_valor],
                 'uso_no_deck': len(usados) / len(respondidos) if respondidos else 0,
                 'nota_uso_no_deck': 'Para itens de texto, o link mede a presença da fonte. '
                                     'A conferência do conteúdo depende de leitura.',
                 'telas_sem_fonte': sem_fonte if todas_urls else None,
                 'sites_diferentes': len(sites(todas_urls)) if todas_urls else None,
                 'avisos_falta_dado': avisos, 'total_telas': len(textos),
                 'telas_de_camada': len(camadas_com_tela),
                 'camadas_com_tela': list(dict.fromkeys(camadas_com_tela))}
    if not todas_urls:
        resultado['nota_fontes'] = 'A contagem de sites e de telas sem fonte exige links no rodapé das telas ou no conteúdo.'
    return resultado


def tentativas_validas(fonte, tentativas, camadas):
    urls_por_camada = {ident: {url_chave(r['url']) for r in ler_json(fonte / 'coleta' / ident / 'indice.json', [])}
                       for ident in camadas}
    por_item = defaultdict(dict)
    for t in tentativas:
        camada, tipo = t.get('camada'), t.get('tipo')
        consulta = str(t.get('o_que') or '').strip()
        if not consulta or t.get('resultado') not in ('achou', 'sem dado', 'falhou'):
            continue
        if tipo == 'api' and t.get('autor') != 'script':
            continue
        if tipo == 'pagina' and url_chave(consulta) not in urls_por_camada.get(camada, set()):
            continue
        if tipo not in ('api', 'busca', 'pagina', 'fonte'):
            continue
        por_item[f"{camada}.{t.get('item')}"][(tipo, coletor.sem_acento(consulta))] = t
    return {k: list(v.values()) for k, v in por_item.items()}


def medir_itens(fonte, plano, dados, contas, saida):
    camadas = camadas_previstas(plano)
    itens = {f'{ident}.{item["id"]}': item for ident, camada in camadas.items() for item in camada['itens']}
    por_item = defaultdict(list)
    parcelas = defaultdict(list)
    for linha in dados['dados']:
        if 'camada' not in linha:
            continue
        if linha.get('papel', 'resposta') == 'resposta':
            por_item[f"{linha.get('camada')}.{linha.get('item')}"].append(linha)
        elif tem_valor(linha):
            parcelas[linha['camada']].append(linha)
    por_conta = defaultdict(list)
    for conta in contas:
        for chave in (conta.get('estimativa') or conta).get('cobre', []):
            if chave not in itens:
                saida['erros'].append(f"cobre inválido em {conta.get('id') or conta.get('dado')}: {chave}")
            else:
                por_conta[chave].append(conta)
    tentativas = tentativas_validas(fonte, dados.get('tentativas', []), camadas)
    respondidos = {}
    incompatibilidades = defaultdict(list)
    obrigatorios = Counter()
    profundidade = {}
    minimo = plano['minimos']['tentativas_para_lacuna']
    for chave, item in itens.items():
        linhas = [l for l in por_item[chave] if unidade_compativel(item, l)]
        incompatibilidades[chave.split('.', 1)[0]].extend(
            l['id'] for l in por_item[chave] if l.get('id') and tem_valor(l) and not unidade_compativel(item, l))
        contas_item = [l for l in por_conta[chave] if unidade_compativel(item, l)]
        esforco = tentativas.get(chave, [])
        direto = linhas or any(not c.get('estimativa') for c in contas_item)
        estado = 'dado' if direto else 'estimativa' if contas_item else 'lacuna sem tentativa'
        if not (linhas or contas_item) and len(esforco) >= minimo and len({t['tipo'] for t in esforco}) >= 2:
            estado = 'lacuna com tentativa'
        profundidade[chave] = {'estado': estado, 'obrigatorio': item['obrigatorio'],
                               'ids': [l['id'] for l in linhas + contas_item if l.get('id')],
                               'tentativas': esforco}
        if item['obrigatorio']:
            obrigatorios[estado] += 1
            if linhas or contas_item:
                respondidos[chave] = linhas + contas_item
            elif estado == 'lacuna sem tentativa':
                saida['erros'].append(f'lacuna sem tentativa em {chave}: busque a base pública, duas buscas com '
                                      'termos diferentes e uma fonte do setor, ou monte a estimativa pela escada')
    saida['itens'] = profundidade
    saida['obrigatorios_por_estado'] = {estado: obrigatorios[estado] for estado in
                                      ('dado', 'estimativa', 'lacuna com tentativa', 'lacuna sem tentativa')}
    saida['cobertura_obrigatorios'] = len(respondidos) / sum(obrigatorios.values()) if obrigatorios else 1
    saida['camadas'] = {}
    avisos = saida.setdefault('avisos', [])
    for ident, camada in camadas.items():
        tem_dado = any(k.startswith(ident + '.') and i['estado'] in ('dado', 'estimativa')
                       for k, i in profundidade.items())
        consultas = dados.get('consultas', {}).get(ident, {})
        orcamento = orcamento_total(camada.get('orcamento', {}))
        reserva = camada.get('orcamento_reserva', {})
        saida['camadas'][ident] = {'estado': 'com dado ou estimativa' if tem_dado else 'só lacuna',
                                  'consultas': consultas, 'orcamento': orcamento, 'orcamento_reserva': reserva}
        usou_reserva = (camada.get('executor') == 'script'
                       and (fonte / 'camadas' / f'{ident}.agente-2.json').is_file())
        for campo, inicial in orcamento.items():
            teto = inicial + (reserva.get(campo, 0) if usou_reserva else 0)
            total = consultas.get(campo, 0)
            if isinstance(total, int) and total > teto:
                avisos.append(f'camada {ident}: {total} {campo} declaradas, orçamento de {teto}')
        if not tem_dado:
            motivo = f'camada {ident} só tem lacuna'
            ids = incompatibilidades[ident][:4 if parcelas[ident] else 5]
            if ids:
                motivo += f'. O placar não leu o valor ou a unidade de {", ".join(ids)}'
            if parcelas[ident]:
                chaves = [f"{ident}.{item['id']}" for item in camada['itens'] if item['obrigatorio']]
                obrigatorios_em_aberto = ', '.join(chaves) or 'nenhum'
                ids_parcelas = [d['id'] for d in parcelas[ident] if d.get('id')][:5 - len(ids)]
                amostra = f' ({", ".join(ids_parcelas)})' if ids_parcelas else ''
                cobertura = ('as contas que declaram cobrir os itens não têm valor e unidade compatíveis'
                             if any(por_conta[chave] for chave in chaves)
                             else 'nenhuma conta declara cobrir esses itens')
                motivo += (f'. Há {len(parcelas[ident])} parcelas com valor{amostra}. '
                           f'Itens obrigatórios sem resposta: {obrigatorios_em_aberto}. {cobertura.capitalize()}.')
            saida['motivos'].append(motivo)
    saida['camadas_fora'] = {c['id']: c['estado'].removeprefix('fora: ') for c in plano['camadas']
                            if c['estado'].startswith('fora: ')}
    return respondidos


def ler_para_placar(caminho, padrao):
    try:
        return ler_json(caminho, padrao)
    except (ValueError, OSError) as erro:
        raise ValueError(f'{caminho.name}: {erro}') from erro


def motivos_leituras(fonte, plano, medir_deck):
    pasta = fonte / 'leituras'
    motivos = []
    try:
        indice = json.loads((pasta / 'indice.json').read_text(encoding='utf-8-sig'))
    except FileNotFoundError:
        return motivos
    except (ValueError, OSError):
        motivos.append('indice.json de leituras ilegível')
        indice = {'especialidades': []}
    especialidades = indice.get('especialidades') if isinstance(indice, dict) else None
    if not isinstance(especialidades, list) or any(not isinstance(e, dict)
                                                   or not re.fullmatch(r'[a-z][a-z0-9_-]*', str(e.get('id', '')))
                                                   for e in especialidades):
        motivos.append('indice.json de leituras sem lista válida de especialidades')
        especialidades = []
    tem_leitura_valida = False
    for especialidade in especialidades:
        ident = especialidade['id']
        try:
            conferir_leitura(pasta / f'leitura-{ident}.md')
        except FileNotFoundError:
            motivos.append(f'leitura ausente para {ident}')
        except (ValueError, OSError) as erro:
            motivos.append(f'leitura {ident} reprovada: {erro}')
        else:
            tem_leitura_valida = True
    perguntas = plano.get('perguntas_de_decisao') or []
    if perguntas:
        try:
            texto = (pasta / 'decisao.md').read_text(encoding='utf-8-sig')
        except FileNotFoundError:
            motivos.extend(f"decisao.md ausente para {p['id']}" for p in perguntas)
        except (ValueError, OSError):
            motivos.extend(f"decisao.md ilegível para {p['id']}" for p in perguntas)
        else:
            blocos = re.split(r'^##[ \t]+([^\n]+)$', texto, flags=re.MULTILINE)
            respondidas = {m[1] for titulo, corpo in zip(blocos[1::2], blocos[2::2])
                           if (m := re.match(r'^(Q[1-3])[ \t]*·[ \t]*\S', titulo))
                           and re.search(r'^###[ \t]+Resposta[ \t]*\n\s*[^#\s]', corpo, re.M)}
            motivos.extend(f"decisao.md sem bloco para {p['id']}" for p in perguntas if p['id'] not in respondidas)
    if medir_deck and tem_leitura_valida and not (pasta / 'uso.md').is_file():
        motivos.append('uso.md ausente com leitura válida')
    return motivos


def motivos_recorte(fonte, dados, contas):
    """Recorte do mercado ausente, reprovado ou contornado por conta de mercado feita por fora."""
    if not any(d.get('camada') == 'dinheiro' and tem_valor(d) for d in dados['dados'] if isinstance(d, dict)):
        return []
    caminho = fonte / 'recorte-mercado.json'
    if not caminho.is_file():
        return ['recorte do mercado ausente']
    try:
        recorte_lido = json.loads(caminho.read_text(encoding='utf-8-sig'))
        erros, _ = recorte.conferir(recorte_lido, dados)
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as erro:
        return [f'recorte do mercado reprovado: {caminho.name} ilegível ({erro})']
    if erros:
        return ['recorte do mercado reprovado: ' + '; '.join(erros)]
    nomes = set(recorte.nomes_das_contas(recorte_lido))
    motivos = []
    for conta in contas:
        cobre = (conta.get('estimativa') or conta).get('cobre') or []
        if not {recorte.COBRE_MERCADO, recorte.COBRE_RECORTE}.intersection(cobre):
            continue
        if conta.get('caminho') == 'baixo_para_cima':
            continue
        if conta.get('caminho') == recorte.CAMINHO and conta.get('dado') in nomes:
            continue
        motivos.append(f"conta de mercado fora do recorte: {conta.get('dado') or conta.get('id')}")
    return motivos


def placar(args):
    fonte = args.semana / '_fonte'
    dados = ler_para_placar(fonte / 'dados-pesquisa.json', {'dados': []})
    plano = ler_para_placar(fonte / 'plano-pesquisa.json', None)
    contas = ler_para_placar(args.contas or fonte / 'contas.resultado.json', {}).get('resultados', [])
    valores = [d for d in dados['dados'] if tem_valor(d)]
    saida = {'veredito': 'sem plano', 'erros': [], 'avisos': [], 'motivos': [],
             'linhas_com_valor': len(valores), 'linhas_em_branco': len(dados['dados']) - len(valores),
             'linhas_api': sum(d.get('via') == 'api' for d in valores),
             'fontes_por_tipo': dict(Counter(d['tipo_fonte'] for d in valores if d.get('tipo_fonte'))),
             'linhas_por_via': dict(Counter(d['via'] for d in valores if d.get('via'))),
             'sites_diferentes': len(sites(d['link'] for d in valores if d.get('link'))),
             'estimativas_por_degrau': dict(Counter(c['estimativa']['degrau'] for c in contas if c.get('estimativa'))),
             'premissas_propostas': [{'id': c.get('id'), 'entradas': c['premissas_propostas']}
                                     for c in contas if c.get('premissas_propostas')],
             'hipoteses_por_resultado': dict(Counter(h['resultado'] for h in dados.get('hipoteses', [])
                                                     if h.get('resultado'))),
             'nota_consultas': 'Buscas, aberturas e coletas declaradas pelo pesquisador.'}
    respondidos = medir_itens(fonte, plano, dados, contas, saida) if plano else {}
    if args.previa:
        saida['deck'] = regua_previa(ler_para_placar(args.conteudo, {}), respondidos)
    elif args.telas:
        conteudo = ler_para_placar(args.conteudo, {}) if args.conteudo else {}
        saida['deck'] = regua_deck(args.telas, conteudo, respondidos)
    saida['motivos'].extend(motivos_leituras(fonte, plano or {}, bool(args.telas)))
    saida['motivos'].extend(motivos_recorte(fonte, dados, contas))
    if plano:
        if saida['cobertura_obrigatorios'] < plano['minimos']['cobertura_obrigatorios']:
            saida['motivos'].append('cobertura dos obrigatórios abaixo do mínimo')
        if args.telas and respondidos and saida['deck']['uso_no_deck'] < plano['minimos']['uso_no_deck']:
            saida['motivos'].append('uso no deck abaixo do mínimo')
    if plano or saida['motivos']:
        saida['veredito'] = 'erro' if saida['erros'] else 'raso' if saida['motivos'] else 'apto'
    if args.previa:
        gravar_json(fonte / ARQUIVO_PREVIA, saida)
        deck = saida['deck']
        print(f"Prévia do uso no deck: {len(deck['itens_no_deck'])} de {len(respondidos)} itens respondidos "
              f"aparecem nas telas; {len(deck['itens_fora_do_deck'])} fora. Lista completa em {ARQUIVO_PREVIA}. "
              'O veredito que vale é o do placar com --telas.')
        for item in deck['itens_fora_do_deck'][:10]:
            print(f"- {item['item']}: {', '.join(item['ids'][:6])}")
        return
    gravar_json(fonte / 'placar-pesquisa.json', saida)
    print(f"Placar {saida['veredito']}: {len(valores)} linhas com valor, {len(saida['erros'])} erros.")
    for aviso in saida['avisos'][:14]:
        print(f'Aviso: {aviso}')


def tabela_detalhe(cab, linhas):
    return {'t': 'tabela', 'cab': [texto_detalhe(v) for v in cab],
            'linhas': [[texto_detalhe(v) for v in linha] for linha in linhas]}


def texto_detalhe(valor):
    texto = str(valor if valor is not None else '')
    return escape(re.sub(r'\s*—\s*', ' · ', texto), quote=False)


def valor_com_unidade(dado):
    valor, unidade = str(dado['valor']), str(dado.get('unidade') or '')
    if not unidade or unidade == 'texto' or unidade in valor:
        return valor
    if dado.get('camada') and coletor.alvo_numerico(valor) is not None:
        prefixo = re.match(r'^(R\$|US\$|€|\$|%)\s+', unidade, re.I)
        if prefixo and (valor.lower().startswith(prefixo[1].lower()) or prefixo[1] == '%' and valor.endswith('%')):
            unidade = unidade[prefixo.end():]
    return f'{valor} {unidade}'


def tabela_de_locais(dados):
    colunas = {}
    locais = defaultdict(lambda: defaultdict(list))
    for dado in dados:
        if dado.get('item') not in ITENS_POR_LOCAL:
            continue
        rotulo = dado['dado']
        local, indicador = dado.get('localidade'), dado.get('indicador')
        if not local:
            # As receitas SIDRA trazem localidade e indicador no trecho e no rótulo.
            trecho = re.search(r'\| localidade \S+ \((.*?)\) \| período', dado.get('trecho', ''))
            local = trecho.group(1) if trecho else None
        if not local:
            continue
        indicador = indicador or rotulo.replace(f' · {local}', '').replace(f' — {local}', '')
        colunas[indicador] = None
        periodo = f" ({dado['periodo']})" if dado.get('periodo') else ''
        locais[local][indicador].append(f"{valor_com_unidade(dado)}{periodo} [{dado['id']}]")
    return tabela_detalhe(['Local', *colunas], ([local, *[' / '.join(celulas[c]) for c in colunas]]
                                               for local, celulas in locais.items()))


def blocos_detalhe(fonte, plano, dados, contas):
    por_camada = defaultdict(list)
    por_id = {d['id']: d for d in dados['dados'] if d.get('id') and tem_valor(d)}
    for dado in por_id.values():
        if 'camada' in dado:
            por_camada[dado['camada']].append(dado)
    medicao = {'erros': [], 'motivos': []}
    medir_itens(fonte, plano, dados, contas, medicao)
    blocos, hipoteses = [], []
    resultados = defaultdict(list)
    for resultado in dados.get('hipoteses', []):
        resultados[resultado['id']].append(resultado)
    for ident, camada in camadas_previstas(plano).items():
        linhas = []
        for dado in por_camada[ident]:
            tipos = [dado.get('tipo_fonte') or dado.get('via')]
            if dado.get('papel') == 'parcela':
                tipos.append('parcela')
            if dado.get('prova') == 'fraca':
                tipos.append('prova fraca')
            linhas.append([f"{dado['id']} · {dado['dado']}", valor_com_unidade(dado), dado.get('periodo'),
                           dado.get('fonte'), ' · '.join(filter(None, tipos))])
        blocos.append({'t': 'frase', 'rotulo': 'Camada de pesquisa',
                       'texto': texto_detalhe(camada.get('nome', ident))})
        blocos.append(tabela_detalhe(['Dado', 'Valor', 'Período', 'Fonte', 'Tipo'], linhas))
        estimativas, diretas = [], []
        for conta in contas:
            meta = conta.get('estimativa')
            if not any(k.startswith(ident + '.') for k in (meta or conta).get('cobre', [])):
                continue
            entradas = [' · '.join(str(v) for v in (
                f"{campo} = {valor_com_unidade(e)}", e.get('origem'), e.get('fundamento')) if v)
                        for campo, e in conta.get('entradas', {}).items()]
            if meta:
                estimativas.append([conta['dado'], conta.get('formula'), ' | '.join(entradas),
                                    conta.get('valor_faixa') or conta.get('valor'),
                                    meta.get('substitui_quando'), meta.get('teste')])
            else:
                rotulo = ' · '.join(filter(None, (conta.get('id'), conta.get('dado'))))
                diretas.append([rotulo, valor_com_unidade(conta), ' | '.join(entradas), conta.get('fonte')])
        if diretas:
            blocos.append(tabela_detalhe(['Conta direta', 'Valor', 'Entrada e origem', 'Fonte'], diretas))
        if estimativas:
            blocos.append(tabela_detalhe(['Estimativa V4', 'Conta', 'Premissas e parcelas',
                                         'Faixa ou valor', 'Dado que substitui', 'Como testar'], estimativas))
        lacunas = []
        for item in camada['itens']:
            estado = medicao['itens'][f"{ident}.{item['id']}"]
            if not estado['estado'].startswith('lacuna'):
                continue
            pendentes = [d for d in dados['dados'] if d.get('camada') == ident and d.get('item') == item['id']
                         and d.get('pendente')]
            tentativas = ' | '.join(f"{t['tipo']} · {t['o_que']} ({t['resultado']})"
                                   for t in estado['tentativas'])
            destrava = ' | '.join(dict.fromkeys(d['motivo'] for d in pendentes if d.get('motivo')))
            lacunas.append([item.get('pergunta', item['id']), tentativas or 'Sem tentativa registrada',
                            destrava or 'Obter uma resposta verificável para este recorte.'])
        if lacunas:
            blocos.append(tabela_detalhe(['Lacuna', 'Tentativas', 'O que destrava'], lacunas))
        for hipotese in camada.get('hipoteses', []):
            for resultado in resultados.pop(hipotese['id'], [{}]):
                hipoteses.append(linha_hipotese(hipotese, resultado, por_id))
    for versoes in resultados.values():
        for resultado in versoes:
            hipoteses.append(linha_hipotese(resultado, resultado, por_id))
    cruzada = tabela_de_locais(por_id.values())
    if cruzada['linhas']:
        blocos.append({'t': 'frase', 'rotulo': 'Praças', 'texto': 'Comparação por local e indicador'})
        blocos.append(cruzada)
    if hipoteses:
        blocos.append(tabela_detalhe(['Hipótese', 'Origem', 'Resultado', 'Dado e leitura'], hipoteses))
    return blocos


def linha_hipotese(hipotese, resultado, por_id):
    provas = [f"{d['id']} · {d['dado']}: {valor_com_unidade(d)}" for ident in resultado.get('dados', [])
              if (d := por_id.get(ident))]
    if resultado.get('leitura'):
        provas.append(resultado['leitura'])
    return [hipotese.get('afirmacao') or hipotese['id'], hipotese.get('origem'),
            resultado.get('resultado', 'Sem resultado registrado'), ' | '.join(provas)]


def fontes_detalhe(dados):
    fontes = {}
    for dado in dados:
        if not tem_valor(dado):
            continue
        titulo = texto_detalhe(dado.get('fonte') or dado.get('id'))
        url = quote(str(dado.get('link') or '').strip(), safe=":/?#[]@!$&()*+,;=%~")
        try:
            partes = urlsplit(url)
            link = url if partes.scheme in ('http', 'https') and partes.hostname else None
        except ValueError:
            link = None
        fontes[(titulo, link)] = None
    return [['Pesquisa', titulo, link] for titulo, link in fontes] or [
        ['Limites', 'A pesquisa ainda não registrou fonte para os dados deste recorte.', None]]


def detalhe(args):
    fonte = args.semana / '_fonte'
    plano = ler_json(fonte / 'plano-pesquisa.json', None)
    dados = ler_json(fonte / 'dados-pesquisa.json', None)
    if plano is None or dados is None:
        raise ValueError('rode planejar e juntar antes de gerar o detalhe')
    contas = ler_json(fonte / 'contas.resultado.json', {}).get('resultados', [])
    conteudo = json.loads(args.conteudo.read_text(encoding='utf-8-sig'))
    tela = {'eyebrow': DETALHE_DADOS, 'so_docx': True, 'fontes': fontes_detalhe(dados['dados']),
            'blocos': blocos_detalhe(fonte, plano, dados, contas)}
    telas = [t for t in conteudo['telas'] if t.get('eyebrow') != DETALHE_DADOS]
    fechamento = 'Detalhe · Pontos de melhoria, soluções e estrutura ideal'
    indice = next((i for i, t in enumerate(telas) if t.get('eyebrow') == fechamento), len(telas))
    telas.insert(indice, tela)
    conteudo['telas'] = telas
    gravar_json(args.conteudo, conteudo)
    print(f'Detalhe por camada atualizado em {args.conteudo}.')


def principal():
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description=__doc__)
    comandos = ap.add_subparsers(dest='comando', required=True)
    p = comandos.add_parser('planejar')
    p.add_argument('entrada', type=Path)
    p.add_argument('--camadas', type=Path, required=True)
    p.add_argument('--semana', type=Path, required=True)
    p.add_argument('--plugin', type=Path, required=True)
    p.add_argument('--ficha', type=Path, required=True)
    j = comandos.add_parser('juntar')
    j.add_argument('--semana', type=Path, required=True)
    l = comandos.add_parser('leituras')
    l.add_argument('--semana', type=Path, required=True)
    l.add_argument('--conferir', type=Path, metavar='LEITURA', help='conferir os títulos e o tamanho da leitura de um especialista')
    d = comandos.add_parser('detalhe')
    d.add_argument('--semana', type=Path, required=True)
    d.add_argument('--conteudo', type=Path, required=True)
    m = comandos.add_parser('placar')
    m.add_argument('--semana', type=Path)
    m.add_argument('--contas', type=Path)
    m.add_argument('--conteudo', type=Path)
    m.add_argument('--telas', type=Path)
    m.add_argument('--previa', action='store_true',
                   help=f'mede o uso pelo --conteudo antes de gerar o deck e grava _fonte/{ARQUIVO_PREVIA}, '
                        'sem mudar o veredito')
    args = ap.parse_args()
    if args.comando == 'placar' and args.previa and (args.conteudo is None or args.telas is not None):
        m.error('a prévia usa --conteudo, sem --telas')
    if args.comando == 'placar' and args.semana is None:
        base = args.conteudo if args.previa else args.telas
        if base is None:
            m.error('informe --semana ou --telas')
        pasta = base.parent
        args.semana = pasta.parent if pasta.name == '_fonte' else pasta
    try:
        {'planejar': planejar, 'juntar': juntar, 'leituras': leituras, 'placar': placar, 'detalhe': detalhe}[args.comando](args)
    except (ValueError, OSError, KeyError, TypeError) as erro:
        if args.comando == 'placar':
            destino = args.semana / '_fonte' / (ARQUIVO_PREVIA if args.previa else 'placar-pesquisa.json')
            try:
                gravar_json(destino, {'veredito': 'erro', 'erros': [str(erro)], 'motivos': []})
            except OSError as falha:
                print(f'Erro ao gravar {destino}: {falha}', file=sys.stderr)
            print(f'Placar erro: {erro}')
            return 0
        print(f'Erro: {erro}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(principal())
