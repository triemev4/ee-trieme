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
from decimal import ROUND_FLOOR
import json
from pathlib import Path
import re

sys.path.insert(0, str(Path(__file__).resolve().parent))
from calcular import ORIGEM_FICHA, ORIGEM_PREMISSA, ErroConta, Ficha, _un, avaliar_u, formatar, parse_valor
from dados_publicos import gravar_json

ORDEM = ('direto', 'compradores', 'demanda')
TIPOS = ORDEM + ('oferta',)
PAPEIS = ('principal', 'conferencia', 'teto')
COBRE_MERCADO = 'dinheiro.mercado_comparacao'
COBRE_RECORTE = 'dinheiro.mercado_recorte'
CAMINHO = 'recorte'
PREFIXO = 'Recorte do mercado · '
USADO_EM = 'S2 · recorte do mercado'
ID_PREMISSA = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
FUNCOES = {'min', 'max', 'round', 'ceil', 'soma'}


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
            'contas': fonte / 'contas.json', 'resultado': fonte / 'recorte-mercado.resultado.json'}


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
        validas = [l for l in (linha_valida(i, nome) for i in lados[0] + lados[1]) if l is not None]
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


def montar_contas(recorte, dados, ficha=None):
    """Contas de mercado do recorte, na ordem fixa: mercado, participação e recorte por base, premissas."""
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
        numerador = list(dict.fromkeys(base['numerador']))
        denominador = list(dict.fromkeys(base['denominador']))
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


def resultado_do_recorte(recorte, contas, avisos):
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
    return saida


def preservar_conferido(novas, antigas):
    """O `conferido` que o consultor deu a uma entrada segue enquanto a entrada não mudar."""
    por_nome = {c.get('dado'): c for c in antigas if isinstance(c, dict)}
    for conta in novas:
        antiga = por_nome.get(conta['dado'])
        if not antiga or not isinstance(antiga.get('entradas'), dict):
            continue
        for nome, entrada in conta['entradas'].items():
            velha = antiga['entradas'].get(nome)
            if (isinstance(velha, dict) and velha.get('conferido')
                    and all(str(velha.get(k)) == str(entrada.get(k)) for k in ('valor', 'origem', 'piso', 'teto'))):
                entrada['conferido'] = velha['conferido']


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
    novas = montar_contas(recorte, dados, ficha)
    resultado = resultado_do_recorte(recorte, novas, avisos)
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
