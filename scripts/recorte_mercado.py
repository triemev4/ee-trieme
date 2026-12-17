"""Confere o recorte do mercado e gera as contas de mercado da Semana 2.

Uso: python recorte_mercado.py conferir|contas --help
As regras estão em skills/pesquisa-mercado/recorte-do-mercado.md. O recorte fica em
<semana>/_fonte/recorte-mercado.json e usa os ids de <semana>/_fonte/dados-pesquisa.json.
O comando contas grava <semana>/_fonte/recorte-mercado.resultado.json e repõe, em <semana>/_fonte/contas.json,
as contas marcadas com "caminho": "recorte", que o calcular.py leva a Números-fonte.
"""
import sys
sys.dont_write_bytecode = True
import argparse
from decimal import ROUND_FLOOR, Decimal, localcontext
import json
from pathlib import Path
import re

sys.path.insert(0, str(Path(__file__).resolve().parent))
from calcular import (FUNCOES, ORIGEM_FICHA, ORIGEM_PREMISSA, ErroConta, Ficha, _un,
                      aceite_confirmado, avaliar_u, formatar, parse_valor)
from dados_publicos import gravar_json

ORDEM = ('direto', 'compradores', 'demanda')
TIPOS = ORDEM + ('oferta',)
PAPEIS = ('principal', 'conferencia', 'teto')
COBRE_MERCADO = 'dinheiro.mercado_comparacao'
COBRE_RECORTE = 'dinheiro.mercado_recorte'
COBRE_CRESCIMENTO = 'dinheiro.crescimento'
COBRE_POR_REGIAO = 'dinheiro.por_regiao'
CAMINHO = 'recorte'
PREFIXO = 'Recorte do mercado · '
USADO_EM = 'S2 · recorte do mercado'
ID_PREMISSA = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
REGRA_6 = 'regra 6 (curva de vários anos)'
REGRA_7 = 'regra 7 (recorte por parte)'
MAXIMO_PARTES = 8
PONTOS_PARA_CRESCIMENTO = 3


def _texto(valor):
    return isinstance(valor, str) and bool(valor.strip())


def tem_valor(linha):
    valor = linha.get('valor')
    return valor is not None and bool(str(valor).strip())


def ler_json(caminho, padrao):
    return json.loads(caminho.read_text(encoding='utf-8-sig')) if caminho.is_file() else padrao


def caminhos(semana):
    fonte = Path(semana) / '_fonte'
    return {'recorte': fonte / 'recorte-mercado.json', 'dados': fonte / 'dados-pesquisa.json',
            'contas': fonte / 'contas.json', 'resultado': fonte / 'recorte-mercado.resultado.json',
            'plano': fonte / 'plano-pesquisa.json'}


def ano_do_periodo(periodo):
    achado = re.search(r'(?<!\d)(\d{4})(?!\d)', str(periodo))
    return int(achado.group(1)) if achado else None


def partes_da_base(base):
    """(id, rótulo) de cada linha do numerador, ou None quando nenhuma linha traz rótulo."""
    numerador = base.get('numerador') if isinstance(base, dict) else None
    if not isinstance(numerador, list) or not any(isinstance(i, dict) and 'rotulo' in i for i in numerador):
        return None
    return [(i.get('id'), i.get('rotulo')) if isinstance(i, dict) else (i, None) for i in numerador]


def trecho_da_curva(serie):
    """O trecho sem quebra com mais pontos; no empate, o mais recente."""
    quebras = {str(q.get('depois_de', '')).strip() for q in serie.get('quebras') or [] if isinstance(q, dict)}
    trechos, atual = [], []
    for ponto in serie['pontos']:
        atual.append(ponto)
        if str(ponto['periodo']).strip() in quebras:
            trechos.append(atual)
            atual = []
    if atual:
        trechos.append(atual)
    return max(reversed(trechos), key=len)


def conferir_curvas(series, linha_valida, erros, avisos):
    if not isinstance(series, list):
        erros.append(f'{REGRA_6}: series precisa ser uma lista de curvas')
        return
    nomes = set()
    for serie in series:
        ident = serie.get('id') if isinstance(serie, dict) else None
        if not _texto(ident) or ident.strip() in nomes:
            erros.append(f'{REGRA_6}: cada curva precisa de um id único; {ident!r} falta ou repete')
            continue
        nomes.add(ident.strip())
        onde = f'{REGRA_6} · curva {ident.strip()}'
        pontos = serie.get('pontos')
        if (not isinstance(pontos, list) or not pontos
                or any(not isinstance(p, dict) or not _texto(p.get('periodo')) or not isinstance(p.get('ids'), list)
                       or not p['ids'] for p in pontos)):
            erros.append(f'{onde}: cada ponto precisa de periodo e de uma lista de ids')
            continue
        antes = len(erros)
        primeira, primeiro_ponto, ultimo_ano, periodos = None, pontos[0], None, []
        for ponto in pontos:
            periodo = ponto['periodo'].strip()
            periodos.append(periodo)
            for ident_linha in ponto['ids']:
                linha = linha_valida(ident_linha, f'{onde}, ponto {periodo}')
                if linha is None:
                    continue
                if primeira is None:
                    primeira = linha
                elif _un(linha.get('unidade')) != _un(primeira.get('unidade')):
                    erros.append(f"{onde}: {ident_linha} está na unidade {linha.get('unidade')!r}, e {primeira['id']} "
                                 f"em {primeira.get('unidade')!r}; os pontos precisam da mesma unidade")
            if len(ponto['ids']) != len(primeiro_ponto['ids']):
                erros.append(f"{onde}: o ponto {periodo} soma {len(ponto['ids'])} parcelas, e o ponto "
                             f"{primeiro_ponto['periodo'].strip()} soma {len(primeiro_ponto['ids'])}; "
                             'todos os pontos somam a mesma quantidade de parcelas')
            ano = ano_do_periodo(periodo)
            if ano is None:
                erros.append(f'{onde}: o período {periodo} não traz o ano; a curva se ordena pelo ano')
            elif ultimo_ano is not None and ano <= ultimo_ano:
                erros.append(f'{onde}: o período {periodo} está repetido ou fora de ordem; os pontos vão do mais '
                             'antigo ao mais recente, um por ano')
            ultimo_ano = max(ultimo_ano or 0, ano or 0)
        quebras = serie.get('quebras') or []
        if not isinstance(quebras, list):
            erros.append(f'{onde}: quebras precisa ser uma lista')
            quebras = []
        for quebra in quebras:
            depois = str(quebra.get('depois_de', '')).strip() if isinstance(quebra, dict) else ''
            if depois not in periodos:
                erros.append(f"{onde}: a quebra depois de {depois or '(vazio)'} não é período da curva")
            elif not _texto(quebra.get('motivo')):
                erros.append(f'{onde}: a quebra depois de {depois} está sem motivo')
        if len(erros) == antes and len(trecho_da_curva(serie)) < PONTOS_PARA_CRESCIMENTO:
            avisos.append(f'{onde}: nenhum trecho sem quebra tem três pontos; a curva não gera crescimento')


def conferir_partes(base, erros, avisos):
    partes = partes_da_base(base)
    if partes is None:
        return
    nome = nome_da_base(base)
    if len(partes) > MAXIMO_PARTES:
        erros.append(f'{REGRA_7} · {nome}: há {len(partes)} partes; o recorte por parte aceita até oito')
    for ident, rotulo in partes:
        if not _texto(rotulo):
            erros.append(f'{REGRA_7} · {nome}: {ident} está sem rótulo; dê um rótulo a cada linha do numerador')
    rotulos = [r.strip() for _, r in partes if _texto(r)]
    for rotulo in dict.fromkeys(r for r in rotulos if rotulos.count(r) > 1):
        erros.append(f'{REGRA_7} · {nome}: o rótulo {rotulo} está repetido')
    ids = [i for i, _ in partes]
    for ident in dict.fromkeys(i for i in ids if ids.count(i) > 1):
        erros.append(f'{REGRA_7} · {nome}: {ident} aparece mais de uma vez no numerador')
    if len(partes) == 1:
        avisos.append(f'{REGRA_7} · {nome}: uma parte só não reparte o recorte; nenhuma conta por parte')


def nome_da_base(base):
    return f"base de {base.get('tipo')} ({base.get('papel')})"


def nomes_das_bases(bases):
    """Nome estável de cada base; repetições de tipo e papel ganham número."""
    vistos, nomes = {}, []
    for base in bases:
        nome = nome_da_base(base)
        vistos[nome] = vistos.get(nome, 0) + 1
        nomes.append(nome if vistos[nome] == 1 else f'{nome} {vistos[nome]}')
    return nomes


def dados_por_id(dados):
    if not isinstance(dados, dict) or not isinstance(dados.get('dados'), list):
        raise ValueError('dados-pesquisa.json ausente ou inválido')
    return {d['id']: d for d in dados['dados'] if isinstance(d, dict) and d.get('id')}


def conferir(recorte, dados):
    """Devolve (erros, avisos). Cada erro diz a regra de recorte-do-mercado.md e o id."""
    linhas = dados_por_id(dados)
    erros, avisos = [], []
    if not isinstance(recorte, dict) or recorte.get('esquema_recorte') != 1:
        return ['formato: o recorte precisa de esquema_recorte 1'], avisos

    def linha_valida(ident, onde):
        if not isinstance(ident, str) or ident not in linhas:
            erros.append(f'linha de dados · {onde}: {ident} não existe em dados-pesquisa.json')
            return None
        linha = linhas[ident]
        if not tem_valor(linha) or linha.get('pendente'):
            erros.append(f'linha de dados · {onde}: {ident} está sem valor em dados-pesquisa.json')
            return None
        try:
            parse_valor(linha['valor'])
        except ValueError:
            erros.append(f"linha de dados · {onde}: {ident} não tem valor numérico ({linha['valor']!r})")
            return None
        return linha

    mercado = recorte.get('mercado')
    if not isinstance(mercado, dict) or not _texto(mercado.get('periodo')):
        erros.append('formato: mercado precisa de periodo e de parcelas')
        mercado = {}
    parcelas = mercado.get('parcelas')
    if not isinstance(parcelas, list) or not parcelas:
        erros.append('formato: mercado precisa de ao menos uma parcela')
        parcelas = []
    periodo = str(mercado.get('periodo', '')).strip()
    primeira = None
    for parcela in parcelas:
        ident = parcela.get('id') if isinstance(parcela, dict) else parcela
        linha = linha_valida(ident, 'mercado')
        if linha is None:
            continue
        if str(linha.get('periodo', '')).strip() != periodo:
            erros.append(f"regra 1 (produtos) · mercado: a parcela {ident} é de {linha.get('periodo')}, "
                         f'e o mercado declara {periodo}')
        if primeira is None:
            primeira = linha
        elif _un(linha.get('unidade')) != _un(primeira.get('unidade')):
            erros.append(f"regra 1 (produtos) · mercado: a parcela {ident} está na unidade {linha.get('unidade')!r}, "
                         f"e {primeira['id']} em {primeira.get('unidade')!r}; as parcelas precisam da mesma unidade")
    for item in mercado.get('fora') or []:
        ident = item.get('id') if isinstance(item, dict) else item
        if not isinstance(item, dict) or not _texto(item.get('motivo')):
            erros.append(f'regra 1 (produtos) · fora: {ident} está sem motivo')

    bases = recorte.get('bases')
    if not isinstance(bases, list) or not bases:
        erros.append('formato: o recorte precisa de ao menos uma base em bases')
        bases = []
    nomes = nomes_das_bases([b if isinstance(b, dict) else {} for b in bases])
    for base, nome in zip(bases, nomes):
        if not isinstance(base, dict) or base.get('tipo') not in TIPOS or base.get('papel') not in PAPEIS:
            erros.append(f"formato · {nome}: tipo precisa ser {', '.join(TIPOS)} e papel, {', '.join(PAPEIS)}")
            continue
        if base['tipo'] == 'oferta' and base['papel'] != 'teto':
            erros.append(f'regra 3 (como repartir) · {nome}: base de oferta mede onde se fabrica; só entra com papel teto')
        lados = [base.get('numerador'), base.get('denominador')]
        if any(not isinstance(lado, list) or not lado for lado in lados):
            erros.append(f'formato · {nome}: numerador e denominador precisam ser listas de ids')
            continue
        validas = [l for l in (linha_valida(i, nome) for i in ids_da_lista(lados[0]) + ids_da_lista(lados[1]))
                   if l is not None]
        if not validas:
            continue
        referencia = validas[0]
        for linha in validas[1:]:
            if str(linha.get('periodo', '')).strip() != str(referencia.get('periodo', '')).strip():
                erros.append(f"regra 4 (mesmo ano na base) · {nome}: {linha['id']} é de {linha.get('periodo')}, "
                             f"e {referencia['id']} é de {referencia.get('periodo')}")
            if _un(linha.get('unidade')) != _un(referencia.get('unidade')):
                erros.append(f"regra 4 (mesmo ano na base) · {nome}: {linha['id']} está na unidade "
                             f"{linha.get('unidade')!r}, e {referencia['id']} em {referencia.get('unidade')!r}")
        ano_base = str(referencia.get('periodo', '')).strip()
        if periodo and ano_base and ano_base != periodo:
            avisos.append(f'regra 4 (mesmo ano na base) · {nome}: a base é de {ano_base}, e o mercado é de {periodo}')
    validas = [b for b in bases if isinstance(b, dict) and b.get('tipo') in TIPOS and b.get('papel') in PAPEIS]
    principais = [b for b in validas if b['papel'] == 'principal']
    if len(principais) != 1:
        erros.append(f'regra 3 (como repartir): é preciso exatamente uma base com papel principal; há {len(principais)}')
    elif principais[0]['tipo'] == 'oferta':
        erros.append(f'regra 3 (como repartir) · {nome_da_base(principais[0])}: a base principal não pode ser de oferta')
    else:
        presentes = [ORDEM.index(b['tipo']) for b in validas if b['tipo'] in ORDEM]
        melhor = min(presentes)
        if melhor < ORDEM.index('demanda') and ORDEM.index(principais[0]['tipo']) > melhor:
            erros.append(f"regra 3 (como repartir) · {nome_da_base(principais[0])}: existe base de {ORDEM[melhor]}; "
                         f"pela ordem direto, compradores, demanda, a principal é a de {ORDEM[melhor]}, "
                         f"e não a de {principais[0]['tipo']}")
    if len(principais) == 1:
        conferir_partes(principais[0], erros, avisos)
    if 'series' in recorte:
        conferir_curvas(recorte['series'], linha_valida, erros, avisos)

    premissas = recorte.get('premissas_da_meta') or []
    if not isinstance(premissas, list):
        erros.append('formato: premissas_da_meta precisa ser lista')
        premissas = []
    ids = set()
    for premissa in premissas:
        if not isinstance(premissa, dict):
            erros.append('formato: cada premissa precisa ser um objeto')
            continue
        ident = premissa.get('id')
        if not isinstance(ident, str) or not ID_PREMISSA.fullmatch(ident) or ident in FUNCOES or ident in ids:
            erros.append(f'regra 5 (premissas da conta da meta) · {ident}: id precisa ser único, '
                         'com letras, números e _ (sem espaço)')
            continue
        ids.add(ident)
        faltam = [campo for campo in ('piso', 'teto', 'fundamento', 'origem')
                  if premissa.get(campo) is None or not str(premissa[campo]).strip()]
        if faltam:
            erros.append(f"regra 5 (premissas da conta da meta) · premissa {ident}: falta {', '.join(faltam)}")
            continue
        if not ORIGEM_PREMISSA.match(premissa['origem']):
            erros.append(f'regra 5 (premissas da conta da meta) · premissa {ident}: a origem segue '
                         '"premissa: consultoria (proposta), dd/mm/aaaa"')
        try:
            piso, teto = parse_valor(str(premissa['piso']))[0], parse_valor(str(premissa['teto']))[0]
        except ValueError as erro:
            erros.append(f'regra 5 (premissas da conta da meta) · premissa {ident}: piso e teto precisam ser números ({erro})')
            continue
        if piso > teto:
            erros.append(f"regra 5 (premissas da conta da meta) · premissa {ident}: o piso ({premissa['piso']}) "
                         f"é maior que o teto ({premissa['teto']})")
        cliente = premissa.get('dado_do_cliente')
        if cliente is not None and not (isinstance(cliente, str) and ORIGEM_FICHA.match(cliente)):
            erros.append(f'regra 5 (premissas da conta da meta) · premissa {ident}: dado_do_cliente é um id de '
                         'Números-fonte (N07)')
    return erros, avisos


def numero_texto(valor):
    texto = format(valor.normalize(), 'f') if valor == valor.to_integral_value() else format(valor, 'f')
    return texto.replace('.', ',')


def centro_da_premissa(premissa):
    piso, teto = parse_valor(str(premissa['piso']))[0], parse_valor(str(premissa['teto']))[0]
    meio = (piso + teto) / 2
    if piso == piso.to_integral_value() and teto == teto.to_integral_value():
        meio = meio.to_integral_value(rounding=ROUND_FLOOR)
    return meio


def entrada_de_dado(linha):
    return {'valor': str(linha['valor']), 'unidade': str(linha.get('unidade') or ''),
            'origem': f"dados-pesquisa.json#{linha['id']}"}


def soma(ids):
    termos = ' + '.join(dict.fromkeys(ids))
    return f'({termos})' if len(set(ids)) > 1 else termos


def ids_da_lista(lista):
    return [item.get('id') if isinstance(item, dict) else item for item in lista]


def montar_contas(recorte, dados, ficha=None, itens_previstos=None, avisos=None):
    """Contas de mercado do recorte, na ordem fixa: mercado, participação e recorte por base, premissas,
    compradores do recorte, partes do recorte e crescimento de cada curva."""
    linhas = dados_por_id(dados)
    mercado = recorte['mercado']
    parcelas = list(dict.fromkeys(ids_da_lista(mercado['parcelas'])))
    unidade = str(linhas[parcelas[0]].get('unidade') or '')
    periodo = str(mercado['periodo']).strip()
    contas = []
    entradas_mercado = {i: entrada_de_dado(linhas[i]) for i in parcelas}
    conta_mercado = {'dado': PREFIXO + 'mercado de comparação', 'formula': soma(parcelas), 'unidade': unidade,
                     'periodo': periodo, 'decisivo': 'sim', 'usado_em': USADO_EM, 'caminho': CAMINHO,
                     'entradas': entradas_mercado}
    if len(parcelas) == 1:
        conta_mercado['cobre'] = [COBRE_MERCADO]
    else:
        conta_mercado['estimativa'] = {'degrau': 2, 'cobre': [COBRE_MERCADO]}
    contas.append(conta_mercado)
    for base, nome in zip(recorte['bases'], nomes_das_bases(recorte['bases'])):
        numerador = list(dict.fromkeys(ids_da_lista(base['numerador'])))
        denominador = list(dict.fromkeys(ids_da_lista(base['denominador'])))
        periodo_base = str(linhas[numerador[0]].get('periodo', '')).strip()
        entradas = {i: entrada_de_dado(linhas[i]) for i in numerador + denominador}
        decisivo = 'sim' if base['papel'] == 'principal' else 'não'
        contas.append({'dado': f'{PREFIXO}participação pela {nome}',
                       'formula': f'{soma(numerador)} / {soma(denominador)} * 100', 'unidade': '%', 'casas': 2,
                       'periodo': periodo_base, 'decisivo': 'não', 'usado_em': USADO_EM, 'caminho': CAMINHO,
                       'entradas': entradas})
        contas.append({'dado': f'{PREFIXO}recorte pela {nome}',
                       'formula': f'{soma(parcelas)} * {soma(numerador)} / {soma(denominador)}',
                       'unidade': unidade, 'periodo': periodo, 'decisivo': decisivo, 'usado_em': USADO_EM,
                       'caminho': CAMINHO, 'estimativa': {'degrau': 2, 'cobre': [COBRE_RECORTE]},
                       'entradas': {**entradas_mercado, **entradas}})
    for premissa in recorte.get('premissas_da_meta') or []:
        ident = premissa['id']
        conta = {'dado': f'{PREFIXO}premissa da meta · {ident}', 'formula': ident, 'periodo': '',
                 'decisivo': 'não', 'usado_em': USADO_EM, 'caminho': CAMINHO}
        cliente = premissa.get('dado_do_cliente')
        if cliente:
            if ficha is None:
                raise ValueError(f'premissa {ident}: dado_do_cliente {cliente} pede --ficha para ler o valor')
            linha = ficha.vigente_por_id(cliente)
            if linha is None:
                raise ValueError(f'premissa {ident}: {cliente} não está vigente em Números-fonte')
            entrada = {'valor': linha['valor'], 'unidade': linha.get('unidade') or 'unidades', 'origem': cliente.upper()}
        else:
            entrada = {'valor': numero_texto(centro_da_premissa(premissa)),
                       'unidade': str(premissa.get('unidade') or 'unidades'), 'origem': premissa['origem'],
                       'fundamento': premissa['fundamento'], 'piso': str(premissa['piso']),
                       'teto': str(premissa['teto'])}
        conta['unidade'] = entrada['unidade']
        conta['entradas'] = {ident: entrada}
        contas.append(conta)

    def cobre(item):
        if itens_previstos is None or item in itens_previstos:
            return [item]
        if avisos is not None and not any(item in a for a in avisos):
            avisos.append(f'{item} não está no plano da pesquisa; as contas que o responderiam saem sem cobre')
        return []

    compradores = next((b for b in recorte['bases'] if b['tipo'] == 'compradores'), None)
    if compradores:
        ids = list(dict.fromkeys(ids_da_lista(compradores['numerador'])))
        primeira = linhas[ids[0]]
        contas.append({'dado': PREFIXO + 'compradores do recorte', 'formula': soma(ids),
                       'unidade': str(primeira.get('unidade') or ''), 'periodo': str(primeira.get('periodo', '')).strip(),
                       'decisivo': 'não', 'usado_em': USADO_EM, 'caminho': CAMINHO,
                       'entradas': {i: entrada_de_dado(linhas[i]) for i in ids}})
    principal = next(b for b in recorte['bases'] if b['papel'] == 'principal')
    partes = partes_da_base(principal) or []
    if 2 <= len(partes) <= MAXIMO_PARTES:
        denominador = list(dict.fromkeys(ids_da_lista(principal['denominador'])))
        for ident, rotulo in partes:
            entradas = {**entradas_mercado, ident: entrada_de_dado(linhas[ident]),
                        **{i: entrada_de_dado(linhas[i]) for i in denominador}}
            contas.append({'dado': f'{PREFIXO}parte do recorte · {rotulo.strip()}',
                           'formula': f'{soma(parcelas)} * {ident} / {soma(denominador)}', 'unidade': unidade,
                           'periodo': periodo, 'decisivo': 'não', 'usado_em': USADO_EM, 'caminho': CAMINHO,
                           'estimativa': {'degrau': 2, 'cobre': cobre(COBRE_POR_REGIAO)}, 'entradas': entradas})
    for ordem, serie in enumerate(recorte.get('series') or []):
        trecho = trecho_da_curva(serie)
        if len(trecho) < PONTOS_PARA_CRESCIMENTO:
            continue
        inicio, fim = trecho[0], trecho[-1]
        ids_inicio, ids_fim = list(dict.fromkeys(inicio['ids'])), list(dict.fromkeys(fim['ids']))
        anos = ano_do_periodo(fim['periodo']) - ano_do_periodo(inicio['periodo'])
        estimativa = {'degrau': 2}
        if ordem == 0:
            estimativa['cobre'] = cobre(COBRE_CRESCIMENTO)
        contas.append({'dado': f"{PREFIXO}crescimento · {serie['id'].strip()}",
                       'formula': f'(raiz({soma(ids_fim)} / {soma(ids_inicio)}, {anos}) - 1) * 100',
                       'unidade': '%', 'casas': 2,
                       'periodo': f"{inicio['periodo'].strip()} a {fim['periodo'].strip()}, ao ano",
                       'decisivo': 'não', 'usado_em': USADO_EM, 'caminho': CAMINHO, 'estimativa': estimativa,
                       'entradas': {i: entrada_de_dado(linhas[i]) for i in ids_inicio + ids_fim}})
    return contas


def nomes_das_contas(recorte):
    """Os nomes que as contas do recorte recebem, sem precisar da ficha."""
    bases = recorte.get('bases') or []
    nomes = [PREFIXO + 'mercado de comparação']
    for nome in nomes_das_bases([b if isinstance(b, dict) else {} for b in bases]):
        nomes += [f'{PREFIXO}participação pela {nome}', f'{PREFIXO}recorte pela {nome}']
    nomes += [f"{PREFIXO}premissa da meta · {p.get('id')}" for p in recorte.get('premissas_da_meta') or []
              if isinstance(p, dict)]
    return nomes


def valor_da_conta(conta):
    valores = {n: parse_valor(e['valor'])[0] for n, e in conta['entradas'].items()}
    unidades = {n: e['unidade'] for n, e in conta['entradas'].items()}
    try:
        return avaliar_u(conta['formula'], valores, unidades)[0]
    except ErroConta as erro:
        raise ValueError(f"{conta['dado']}: {erro}") from erro


def resultado_do_recorte(recorte, contas, avisos, linhas=None):
    por_nome = {c['dado']: c for c in contas}
    mercado = por_nome[PREFIXO + 'mercado de comparação']
    valor_mercado = valor_da_conta(mercado)
    unidade = mercado['unidade']
    saida = {'esquema_resultado_recorte': 1, 'produto': recorte.get('produto', ''),
             'confirmacao': recorte.get('confirmacao') or {'estado': 'proposto'},
             'mercado': {'descricao': recorte['mercado'].get('descricao', ''), 'periodo': mercado['periodo'],
                         'parcelas': ids_da_lista(recorte['mercado']['parcelas']), 'unidade': unidade,
                         'valor': formatar(valor_mercado, unidade=unidade), 'valor_num': str(valor_mercado)},
             'bases': [], 'premissas_da_meta': [], 'contas': [c['dado'] for c in contas], 'avisos': avisos}
    for base, nome in zip(recorte['bases'], nomes_das_bases(recorte['bases'])):
        participacao = valor_da_conta(por_nome[f'{PREFIXO}participação pela {nome}'])
        valor = valor_da_conta(por_nome[f'{PREFIXO}recorte pela {nome}'])
        item = {'nome': nome, 'tipo': base['tipo'], 'papel': base['papel'], 'descricao': base.get('descricao', ''),
                'periodo': por_nome[f'{PREFIXO}participação pela {nome}']['periodo'],
                'numerador': base['numerador'], 'denominador': base['denominador'],
                'participacao': formatar(participacao, 'percentual', 2), 'participacao_num': str(participacao),
                'recorte': formatar(valor, unidade=unidade), 'recorte_num': str(valor)}
        saida['bases'].append(item)
        if base['papel'] == 'principal':
            saida['recorte_principal'] = {'base': nome, 'valor': item['recorte'], 'valor_num': item['recorte_num'],
                                          'unidade': unidade, 'periodo': mercado['periodo']}
    for premissa in recorte.get('premissas_da_meta') or []:
        conta = por_nome[f"{PREFIXO}premissa da meta · {premissa['id']}"]
        entrada = conta['entradas'][premissa['id']]
        saida['premissas_da_meta'].append({
            'id': premissa['id'], 'descricao': premissa.get('descricao', ''), 'piso': str(premissa['piso']),
            'teto': str(premissa['teto']), 'centro': numero_texto(parse_valor(entrada['valor'])[0]),
            'unidade': entrada['unidade'],
            'origem_do_centro': (premissa.get('dado_do_cliente') or '').upper() or 'ponto médio entre piso e teto',
            'fundamento': premissa['fundamento'], 'origem': premissa['origem']})
    acrescentar_curva_e_partes(saida, recorte, por_nome, linhas or {})
    return saida


def valor_e_texto(valor, unidade, formato=None, casas=None):
    return {'valor': formatar(valor, formato, casas, unidade=unidade), 'valor_num': str(valor)}


def acrescentar_curva_e_partes(saida, recorte, por_nome, linhas):
    """Compradores do recorte, recorte por parte e curvas; só entram quando o recorte traz os dados."""
    compradores = por_nome.get(PREFIXO + 'compradores do recorte')
    if compradores:
        nome = next(n for b, n in zip(recorte['bases'], nomes_das_bases(recorte['bases'])) if b['tipo'] == 'compradores')
        saida['compradores_do_recorte'] = {
            'base': nome, 'conta': compradores['dado'], 'unidade': compradores['unidade'],
            'periodo': compradores['periodo'], 'numerador': list(compradores['entradas']),
            **valor_e_texto(valor_da_conta(compradores), compradores['unidade'])}
    principal = next(b for b in recorte['bases'] if b['papel'] == 'principal')
    partes = [(ident, rotulo.strip(), por_nome.get(f'{PREFIXO}parte do recorte · {rotulo.strip()}'))
              for ident, rotulo in partes_da_base(principal) or []]
    if partes and all(conta for _, _, conta in partes):
        saida['recorte_por_parte'] = [{'rotulo': rotulo, 'id': ident, 'conta': conta['dado'], 'unidade': conta['unidade'],
                                       **valor_e_texto(valor_da_conta(conta), conta['unidade'])}
                                      for ident, rotulo, conta in partes]
    if 'series' not in recorte:
        return
    saida['series'] = []
    for ordem, serie in enumerate(recorte['series']):
        unidade = str(linhas[serie['pontos'][0]['ids'][0]].get('unidade') or '')
        pontos = {}
        for ponto in serie['pontos']:
            ids = list(dict.fromkeys(ponto['ids']))
            pontos[ponto['periodo'].strip()] = sum((parse_valor(linhas[i]['valor'])[0] for i in ids), Decimal(0))
        trecho = trecho_da_curva(serie)
        de, ate = trecho[0]['periodo'].strip(), trecho[-1]['periodo'].strip()
        item = {'id': serie['id'].strip(), 'descricao': serie.get('descricao', ''), 'unidade': unidade,
                'pontos': [{'periodo': p, **valor_e_texto(v, unidade)} for p, v in pontos.items()],
                'quebras': serie.get('quebras') or [], 'trecho': {'de': de, 'ate': ate, 'pontos': len(trecho)}}
        conta = por_nome.get(f"{PREFIXO}crescimento · {serie['id'].strip()}")
        if conta:
            with localcontext() as contexto:
                contexto.prec = 40
                variacao = (pontos[ate] / pontos[de] - 1) * 100
            taxa = valor_da_conta(conta)
            item.update({'anos': ano_do_periodo(ate) - ano_do_periodo(de), 'conta': conta['dado'],
                         'variacao_total': formatar(variacao, 'percentual', 2), 'variacao_total_num': str(variacao),
                         'taxa_ao_ano': formatar(taxa, 'percentual', 2), 'taxa_ao_ano_num': str(taxa)})
            if conta['estimativa'].get('cobre'):
                item['responde'] = conta['estimativa']['cobre']
        saida['series'].append(item)


def preservar_conferido(novas, antigas):
    """O `conferido` que o consultor deu a uma entrada segue enquanto a entrada não mudar."""
    por_nome = {(c.get('dado'), c.get('periodo')): c for c in antigas if isinstance(c, dict)}
    for conta in novas:
        antiga = por_nome.get((conta['dado'], conta.get('periodo')))
        if not antiga or not isinstance(antiga.get('entradas'), dict):
            continue
        for nome, entrada in conta['entradas'].items():
            velha = antiga['entradas'].get(nome)
            if (entrada.get('conferido') in (None, '') and isinstance(velha, dict) and aceite_confirmado(velha)
                    and all(str(velha.get(k)) == str(entrada.get(k)) for k in ('valor', 'unidade', 'origem', 'piso', 'teto', 'fundamento', 'periodo', 'base'))):
                entrada['conferido'] = velha['conferido']


def itens_do_plano(caminho):
    """Itens camada.item das camadas previstas no plano, ou None sem plano legível."""
    try:
        plano = ler_json(caminho, None)
    except (ValueError, OSError):
        return None
    if not isinstance(plano, dict) or not isinstance(plano.get('camadas'), list):
        return None
    return {f"{c.get('id')}.{i.get('id')}" for c in plano['camadas'] if isinstance(c, dict) and c.get('estado') == 'prevista'
            for i in c.get('itens') or [] if isinstance(i, dict)}


def ler_recorte(arquivos):
    if not arquivos['recorte'].is_file():
        raise ValueError(f"{arquivos['recorte'].name} ausente: o especialista de tamanho propõe o recorte")
    return ler_json(arquivos['recorte'], None), ler_json(arquivos['dados'], None)


def comando_conferir(args):
    arquivos = caminhos(args.semana)
    recorte, dados = ler_recorte(arquivos)
    erros, avisos = conferir(recorte, dados)
    for aviso in avisos:
        print(f'Aviso: {aviso}')
    if erros:
        print('Recorte reprovado:', file=sys.stderr)
        for erro in erros:
            print(f'- {erro}', file=sys.stderr)
        return 1
    print(f"Recorte conferido: {len(recorte['bases'])} bases, {len(recorte.get('premissas_da_meta') or [])} premissas.")
    return 0


def comando_contas(args):
    arquivos = caminhos(args.semana)
    recorte, dados = ler_recorte(arquivos)
    erros, avisos = conferir(recorte, dados)
    if erros:
        print('Recorte reprovado; nada foi gravado:', file=sys.stderr)
        for erro in erros:
            print(f'- {erro}', file=sys.stderr)
        return 1
    try:
        ficha = Ficha(args.ficha) if args.ficha else None
    except ErroConta as erro:
        raise ValueError(f'ficha: {erro}') from erro
    novas = montar_contas(recorte, dados, ficha, itens_do_plano(arquivos['plano']), avisos)
    resultado = resultado_do_recorte(recorte, novas, avisos, dados_por_id(dados))
    atual = ler_json(arquivos['contas'], {'contas': []})
    lista = atual.get('contas') if isinstance(atual, dict) else atual
    if not isinstance(lista, list):
        raise ValueError('contas.json precisa de {"contas": [ ... ]}')
    antigas = [c for c in lista if isinstance(c, dict) and c.get('caminho') == CAMINHO]
    preservar_conferido(novas, antigas)
    outras = [c for c in lista if not (isinstance(c, dict) and c.get('caminho') == CAMINHO)]
    corpo = dict(atual) if isinstance(atual, dict) else {}
    corpo['contas'] = novas + outras
    gravar_json(arquivos['resultado'], resultado)
    gravar_json(arquivos['contas'], corpo)
    principal = resultado.get('recorte_principal', {})
    print(f"Recorte conferido. Mercado de comparação: {resultado['mercado']['valor']} {resultado['mercado']['unidade']} "
          f"({resultado['mercado']['periodo']}). Recorte principal: {principal.get('valor')} {principal.get('unidade')}, "
          f"pela {principal.get('base')}. {len(novas)} contas repostas em contas.json.")
    for aviso in avisos:
        print(f'Aviso: {aviso}')
    return 0


def principal():
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding='utf-8')
        except Exception:
            pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    comandos = ap.add_subparsers(dest='comando', required=True)
    c = comandos.add_parser('conferir', help='confere o recorte pelas regras, sem gravar nada')
    c.add_argument('--semana', type=Path, required=True)
    g = comandos.add_parser('contas', help='confere, grava o resultado do recorte e repõe as contas em contas.json')
    g.add_argument('--semana', type=Path, required=True)
    g.add_argument('--ficha', type=Path, help='ficha do cliente; obrigatória quando uma premissa traz dado_do_cliente')
    args = ap.parse_args()
    try:
        return {'conferir': comando_conferir, 'contas': comando_contas}[args.comando](args)
    except (ValueError, OSError, KeyError, TypeError) as erro:
        print(f'Erro: {erro}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(principal())
