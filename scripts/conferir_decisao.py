"""Confere a investigação antes de redigir e o destaque na entrega final."""
import argparse
import json
from pathlib import Path
import re
import sys
import unicodedata

from manifesto_entrega import fora_do_pacote
from verificar_entrega import ler_numeros_fonte

TITULOS = ('Resposta', 'O que sustenta', 'A conta', 'A hipótese mais fraca',
           'O que faria a recomendação mudar', 'Para o deck')


def ler(caminho):
    return json.loads(caminho.read_text(encoding='utf-8-sig')) if caminho.is_file() else {}


def normalizar(s):
    return ' '.join(re.findall(r'\w+', unicodedata.normalize('NFC', s.casefold())))


def encaminhar(fonte, pergunta, camada, congelada):
    """Reserva uma retomada no saldo real da camada. Nunca abre a rede."""
    from pesquisa_camadas import orcamento_total
    plano = ler(fonte/'plano-pesquisa.json')
    q = next((q for q in plano.get('perguntas_de_decisao', []) if q['id'] == pergunta), None)
    if not q or not q.get('iniciativa') or camada not in q['camadas'] or not re.fullmatch('[a-z0-9_-]+', camada):
        raise ValueError('Use uma pergunta de iniciativa e uma das camadas vinculadas.')
    local = {'destino': 'acervo', 'pergunta': pergunta, 'dado': q['dado_que_decide']}
    c = next((c for c in plano['camadas'] if c['id'] == camada), {})
    pasta = fonte/'camadas'
    saida = pasta/f'{camada}.agente-2.json'
    if congelada or plano.get('congelada') or c.get('estado') != 'prevista' or saida.exists():
        return local
    autor = c['executor']
    gasto = ler(pasta/f'{camada}.{autor}.json').get('consultas', {})
    teto = orcamento_total(c.get('orcamento', {}))
    if autor == 'script':
        if (pasta/f'{camada}.agente.json').exists():
            return local
        teto = orcamento_total(c.get('orcamento_reserva', {}))
        if type(gasto.get('api')) is int and gasto['api'] >= 0:
            gasto = {k: gasto.get(k, 0) for k in teto}
    if any(type(gasto.get(k)) is not int or not 0 <= gasto[k] <= v for k, v in teto.items()):
        return local
    reserva = {k: min(2, v - gasto[k]) for k, v in teto.items()}
    if not reserva['buscas'] or not (reserva['coletas'] or reserva['aberturas']):
        return local
    pedido = {**local, **reserva, 'destino': 'pesquisa', 'saida': str(saida), 'camada': camada}
    caminho = fora_do_pacote(fonte/'retomada-pesquisa.json')
    try:
        with caminho.open('x', encoding='utf-8') as f:
            json.dump(pedido, f, ensure_ascii=False)
    except FileExistsError:
        return local
    return pedido


def contem_trecho(texto, trecho):
    """Aceita mudança de espaçamento sem apagar sinal, percentual ou parte do número."""
    def literal(s):
        return ' '.join(unicodedata.normalize('NFC', s).casefold().split())
    alvo = literal(trecho)
    inicio = r'(?<!\w)' if alvo[:1].isalnum() else ''
    fim = r'(?!\w)' if alvo[-1:].isalnum() else ''
    if alvo[:1].isdigit():
        inicio += r'(?<![+−-])(?<![+−-] )(?<!\d[.,])'
    if alvo[-1:].isdigit():
        fim += r'(?!\s*%|[.,]\d)'
    return bool(alvo and re.search(inicio + re.escape(alvo) + fim, literal(texto)))


def trecho_da_coleta(dado, fonte):
    """Confere o trecho no acervo da etapa, sem fazer consulta externa."""
    from coletar_fontes import alvo_numerico, ler_corpo, mesma_url, procurar_termo
    trecho = str(dado.get('trecho') or '').strip()
    if not trecho:
        return False
    valor = dado['valor']
    if alvo_numerico(valor) is not None:
        busca = procurar_termo(trecho, {'termo': valor}, api=dado.get('via') == 'api')
        if not busca['achou']:
            return False
    elif not contem_trecho(trecho, str(valor)):
        return False
    link = str(dado.get('link') or '').strip()
    if not link:
        # Registros locais anteriores à junção não identificavam uma URL.
        return not dado.get('camada') and dado.get('via') == 'coletor'
    coleta = (fonte/'coleta').resolve()
    for reg in ler(coleta/'indice.json'):
        if reg.get('status') != 'ok' or not mesma_url(reg.get('url'), link):
            continue
        partes = reg.get('partes') or [reg.get('arquivo')]
        if not all(p and (coleta/p).resolve().is_relative_to(coleta) for p in partes):
            continue
        try:
            corpo, _ = ler_corpo(coleta, reg)
        except OSError:
            continue
        if contem_trecho(corpo, trecho):
            return True
    return False


def erro_origem(ref, fonte, ficha):
    if re.fullmatch(r'D\d+', ref):
        from calcular import aceite_confirmado
        linhas = [d for d in ler(fonte/'dados-pesquisa.json').get('dados', []) if d.get('id') == ref]
        if len(linhas) != 1:
            return f'{ref} ausente ou duplicado na coleta da etapa'
        dado = linhas[0]
        if isinstance(dado.get('valor'), bool) or not str(dado.get('valor', '')).strip() or dado.get('valor') is None:
            return f'{ref} sem valor na coleta da etapa'
        aceite = aceite_confirmado(dado)
        if not aceite and dado.get('conferido') not in (None, ''):
            return f"{ref} não confirmado"
        if not str(dado.get('fonte') or '').strip() or dado.get('pendente') or (
                not aceite and (dado.get('prova') != 'normal' or dado.get('via') not in ('api', 'coletor'))):
            return f'{ref} sem prova conferida, mantenha como hipótese ou confira a origem'
        if not aceite and not trecho_da_coleta(dado, fonte):
            return f'{ref} sem trecho de origem verificável na coleta da etapa'
        return ''
    if re.fullmatch(r'N\d+', ref):
        numeros = ler_numeros_fonte(ficha) if ficha.is_file() else []
        linhas = [d for d in numeros or [] if d.get('id', '').upper() == ref]
        if len(linhas) != 1 or not linhas[0].get('valor'):
            return f'{ref} ausente, duplicado ou sem valor na ficha'
        linha = linhas[0]
        origem = linha.get('fonte e data','').casefold()
        if linha.get('situacao','').casefold() != 'vigente' or not origem or any(
                s in origem for s in ('[premissa proposta:', '[prova fraca:')):
            return f'{ref} ausente, substituído ou ainda dependente de confirmação'
        return ''
    arquivo, sep, trecho = ref.partition(' | ')
    if sep and len(normalizar(trecho)) >= 12:
        raiz = ficha.resolve().parent
        p = (raiz/arquivo).resolve()
        if (p.is_relative_to(raiz) and p.is_file() and p.suffix.lower() in ('.txt','.md','.csv')
                and not p.is_relative_to((fonte/'leituras').resolve())
                and contem_trecho(p.read_text(encoding='utf-8-sig'), trecho)):
            return ''
    return f'origem não localizada: {ref[:80]}. Indique D, N ou arquivo relativo à ficha | trecho literal'


def frase(s):
    return ' '.join(unicodedata.normalize('NFC', s).casefold().split()).rstrip('.')


def presente(texto, telas):
    for linha in telas.splitlines():
        if linha.startswith('Links:'):
            continue
        partes = linha.split(' · ')[1:] if linha.startswith('## Tela ') else [linha]
        if any(frase(texto) == frase(p) for p in partes):
            return True
    return False


def validar_projecoes(fonte, referencias, destaque, telas):
    from calcular import ErroConta, resultado_meta
    from manifesto_entrega import sha256
    contas = ler(fonte/'contas.json')
    entrada = contas.get('contas', []) if isinstance(contas,dict) else contas
    dados = ler(fonte/'contas.resultado.json')
    projecoes = [r for r in dados.get('resultados', []) if r.get('projecao')]
    esperadas = [c for c in entrada if str(c.get('formula','')).strip().startswith('meta.')]
    if (esperadas or dados.get('hash_contas')) and (
            len(esperadas) != len(projecoes) or dados.get('hash_contas') != sha256(fonte/'contas.json')):
        return ['Recalcule as projeções da versão vigente de contas.json.']
    erros = []
    for conta, r in zip(esperadas, projecoes):
        try:
            original = resultado_meta(conta)
        except (ErroConta, KeyError, TypeError) as erro:
            return [f'Confira as entradas da projeção: {erro}']
        decisivo = str(conta.get('decisivo', '')).strip().casefold() == 'sim'
        if (decisivo != (r.get('decisivo') == 'sim') or
                any(r.get(k) != original.get(k) for k in ('projecao', 'conclusao_meta'))):
            return ['Recalcule as projeções. A conclusão gravada diverge da conta vigente.']
    for r in projecoes:
        citado = r.get('id') in referencias
        if not citado and r.get('decisivo') != 'sim':
            continue
        conclusao = r.get('conclusao_meta')
        if not conclusao:
            continue
        if citado and frase(destaque) != frase(conclusao):
            erros.append(f"{r['id']} exige a conclusão calculada no destaque: {conclusao}")
        elif telas is not None and not presente(conclusao, telas):
            erros.append(f"Falta na apresentação a insuficiência da projeção: {conclusao}")
    return erros


def conferir(fonte, numero, ficha, telas=None):
    pasta = fonte/'leituras'
    indice = ler(pasta/'indice.json')
    erros, avisos = [], []
    if numero == 2:
        plano = ler(fonte/'plano-pesquisa.json')
        perguntas = plano.get('perguntas_de_decisao', [])
        if not perguntas:
            erros.append('Escolha a pergunta que muda a prioridade e registre a origem.')
        iniciativas = [q['id'] for q in perguntas if q.get('iniciativa') is True]
        if (plano.get('investigacao') or iniciativas) and len(iniciativas) != 1:
            erros.append('Indique em uma pergunta existente a alternativa e o dado que decide.')
    elif numero in (3, 4):
        from leituras_semana import ler_config
        perguntas = ler_config(numero)['perguntas']
    else:
        perguntas = [{'id':'P1'}]
    if numero in (3, 4) and indice:
        from leituras_semana import estado
        situacao = estado(ler_config(numero), fonte.parent, deck=telas is not None, avaliacao=None)
        falhas = ler(pasta/'falhas.json')
        for motivo in situacao['motivos']:
            m = re.match(r'leitura (?:ausente para )?([\w-]+)', motivo)
            falha = falhas.get(m[1], {}) if m else {}
            if (situacao['leituras_validas'] and falha.get('secundaria') is True and
                    len(set(falha.get('tentativas', []))) >= 2 and falha.get('limite')):
                avisos.append(f"{motivo}. Limite registrado: {falha['limite']}")
            else:
                erros.append(motivo)
    if numero != 5 and not indice:
        erros.append('Índice das leituras ausente. Refaça o índice desta etapa.')
    caminho = pasta/'decisao.md'
    texto = caminho.read_text(encoding='utf-8-sig') if caminho.is_file() else ''
    partes = re.split(r'^##[ \t]+(\w+)[ \t]*·[^\n]+$', texto, flags=re.M)
    ids = partes[1::2]
    blocos = dict(zip(ids, partes[2::2]))
    if len(ids) != len(blocos):
        erros.append('Pergunta duplicada em decisao.md.')
    destaques = []
    referencias = []
    discordancia = 'Onde os especialistas discordam' if numero == 2 else 'Onde as leituras discordam'
    for q in perguntas:
        ident = q['id']
        sub = re.split(r'^###[ \t]+([^\n]+)$', blocos.get(ident, ''), flags=re.M)
        secoes = {k.strip():v.strip() for k,v in zip(sub[1::2],sub[2::2])}
        faltam = [k for k in (*TITULOS, discordancia) if not normalizar(secoes.get(k,''))]
        if faltam:
            erros.append(f"{ident} sem " + ', '.join(faltam))
            continue
        if len({normalizar(v) for v in secoes.values()}) < 4:
            erros.append(f'{ident} repete a resposta em lugar de confrontar a evidência')
        linhas_de_campos = re.findall(r'^(Alternativa|Origem|Destaque|Condição|Rever se|Medida|Responsável|Prazo|Janela):[ \t]*([^\n]*)',
                                 secoes['Para o deck'], re.M)
        campos = dict(linhas_de_campos)
        if 'Janela' in campos:
            from janela_execucao import conferir_janela
            try:
                conferir_janela(json.loads(campos['Janela']))
            except ValueError as erro:
                erros.append(f'{ident} · Janela de execução: {erro}')
        if len(campos) != len(linhas_de_campos) or len(secoes) != len(sub[1::2]):
            erros.append(f"{ident} tem campos ou títulos duplicados")
        if not campos:
            continue
        if any(not normalizar(campos.get(k,'')) for k in ('Alternativa','Origem','Destaque','Rever se')):
            erros.append(f'{ident} precisa de alternativa, origem, destaque e condição de revisão')
            continue
        destaque = campos['Destaque'].strip()
        destaques.append(destaque)
        if 'Condição' in campos:
            condicao = frase(campos['Condição'])
            if not normalizar(condicao) or not re.match(re.escape(condicao) + r'[\s,.:—-]+\w', frase(destaque)):
                erros.append(f'{ident} comece o destaque com a condição de execução e indique a ação permitida')
        if numero == 2 and iniciativas and ident not in iniciativas:
            erros.append('O destaque precisa responder à pergunta de iniciativa.')
        if len(normalizar(destaque).split()) < 3:
            erros.append(f'{ident} precisa de uma frase completa no destaque')
        if len(set(normalizar(campos[k]) for k in ('Destaque','Alternativa','Rever se'))) < 3:
            erros.append(f'{ident} precisa de uma alternativa diferente e condição de revisão')
        if normalizar(campos['Origem']) == 'hipótese':
            if not all(normalizar(campos.get(k,'')) for k in ('Medida','Responsável','Prazo')):
                erros.append(f'{ident} sem medida, responsável ou prazo para testar a hipótese')
            if not re.search(r'hipótese|testar|teste|medir|meça|verifique|verificar|valide|validar|confirme|confirmar', destaque, re.I):
                erros.append(f'{ident} apresenta hipótese como certeza')
            avisos.append(f'{ident} condicional, confirmar antes de ampliar a ação')
        else:
            provas = set(re.findall(r'\b[DN]\d+\b', secoes['O que sustenta']))
            for ref in campos['Origem'].split(' + '):
                ref = ref.strip()
                referencias.append(ref)
                erro = erro_origem(ref, fonte, ficha)
                if erro:
                    erros.append(f'{ident} · {erro}')
                elif re.fullmatch(r'[DN]\d+', ref) and ref not in provas:
                    erros.append(f'{ident} relacione {ref} ao fato correspondente em O que sustenta')
        if telas is not None and not presente(destaque, telas):
            erros.append(f'{ident} perdeu o destaque na apresentação: {destaque}')
    if len(destaques) != 1:
        erros.append('Escolha um destaque principal com a prova e a alternativa em Para o deck.')
    erros.extend(validar_projecoes(fonte, referencias, destaques[0] if destaques else '', telas))
    return {'erros': erros, 'avisos': avisos, 'destaques': destaques}


def main():
    for fluxo in (sys.stdout, sys.stderr):
        fluxo.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--semana', type=Path, required=True)
    parser.add_argument('--numero', type=int, choices=(2,3,4,5), required=True)
    parser.add_argument('--ficha', type=Path, required=True)
    parser.add_argument('--retomar', nargs=2, metavar=('PERGUNTA','CAMADA'))
    parser.add_argument('--fontes', choices=('online','congeladas'), default='congeladas')
    args = parser.parse_args()
    fonte = args.semana/'_fonte'
    try:
        if args.retomar:
            resultado = encaminhar(fonte, *args.retomar, args.fontes != 'online')
        else:
            resultado = conferir(fonte, args.numero, args.ficha)
        print(json.dumps(resultado, ensure_ascii=False))
        return int(bool(resultado.get('erros')))
    except (ValueError, OSError, TypeError, KeyError) as e:
        parser.error(str(e))


if __name__ == '__main__':
    sys.exit(main())
