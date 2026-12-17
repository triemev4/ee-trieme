"""Identidade EE V4 aplicada na montagem, com o mesmo conteúdo para HTML e Word."""
from html import escape
from decimal import Decimal
import math
import re

from bs4 import BeautifulSoup

import ee_v4


def numero(v):
    return type(v) in (float, int) and 0 <= v <= 2**53 - 1 and math.isfinite(v)


def rotulo(v):
    return isinstance(v, str) and bool(v.strip())


def validar_linha(d):
    periodos, series = d.get('x'), d.get('series')
    if (not isinstance(periodos, list) or not 2 <= len(periodos) <= 36
            or not all(rotulo(x) for x in periodos) or len(set(periodos)) != len(periodos)):
        raise ValueError('Use entre 2 e 36 períodos distintos na linha.')
    if not isinstance(series, list) or not 1 <= len(series) <= 4:
        raise ValueError('Use entre uma e quatro séries na linha.')
    for serie in series:
        if not isinstance(serie, dict) or not rotulo(serie.get('nome')):
            raise ValueError('Informe o nome de cada série.')
        valores = serie.get('v')
        if (not isinstance(valores, list) or len(valores) != len(periodos)
                or not all(numero(v) for v in valores)):
            raise ValueError('Cada período exige um valor conhecido e não negativo por série.')
    if not any(any(s['v']) for s in series):
        raise ValueError('A linha exige pelo menos um valor positivo.')
    if 'corte' in d and (type(d['corte']) is not int or not 0 <= d['corte'] < len(periodos)-1):
        raise ValueError('corte indica a posição do último período observado, contando de zero.')
    if 'horizontes' in d or 'meta' in d:
        raise ValueError('Para uma meta horizontal use colunas. Na linha, marque as projeções com corte.')


def precisao(d, valores):
    casas = max(0, max(-Decimal(str(v)).normalize().as_tuple().exponent for v in valores))
    if casas > d.get('casas', 8):
        raise ValueError('As casas decimais precisam preservar os valores da figura (até oito casas).')
    d.setdefault('casas', casas)


def dados_figura(item):
    if not isinstance(item, dict) or item.get('tipo') not in ('barras', 'funil', 'colunas', 'linha'):
        raise ValueError('Use figura do tipo barras, funil, colunas ou linha.')
    fonte = item.get('fonte')
    d = item.get('dados')
    if not isinstance(fonte, str) or not fonte.strip() or not isinstance(d, dict):
        raise ValueError('A figura precisa de dados e fonte identificável.')
    if 'ressalva' in item and not rotulo(item['ressalva']):
        raise ValueError('A ressalva da figura precisa ser texto.')
    d = ee_v4.limpar(d)
    if type(d.get('casas', 0)) is not int or not 0 <= d.get('casas', 0) <= 8:
        raise ValueError('casas precisa ser um inteiro de 0 a 8.')
    if item['tipo'] == 'linha':
        validar_linha(d)
        precisao(d, [v for s in d['series'] for v in s['v']])
        return d, 'Fonte · ' + fonte.strip()
    if item['tipo'] == 'colunas' and 'meta' in d and (not numero(d['meta']) or d['meta'] == 0):
        raise ValueError('A meta das colunas precisa ser positiva.')
    funil = item['tipo'] == 'funil'
    serie = d.get('etapas' if funil else 'itens')
    if not isinstance(serie, list) or not 2 <= len(serie) <= (5 if funil else 10):
        raise ValueError('Figura sem série válida de comparação.')
    valores = []
    for x in serie:
        if funil and isinstance(x, dict):
            legenda, v = x.get('nome'), x.get('v')
        elif not funil and isinstance(x, list) and len(x) in (2, 3):
            legenda, v = x[:2]
        else:
            raise ValueError('Confira o formato dos itens da figura.')
        if (not isinstance(legenda, str) or not legenda.strip() or type(v) not in (int, float)
                or not math.isfinite(v) or v < 0):
            raise ValueError('Use rótulo e valor numérico não negativo na figura.')
        valores.append(v)
    if max(valores) == 0 or (funil and (valores != sorted(valores, reverse=True) or 0 in valores[:-1])):
        raise ValueError('Confira a base da figura e a ordem das etapas do funil.')
    if item['tipo'] == 'colunas':
        precisao(d, valores + [d.get('meta', 0)])
    if funil and (type(d.get('vaza', 0)) is not int or not 0 <= d.get('vaza', 0) < len(serie)):
        raise ValueError('Etapa de perda inexistente no funil.')
    return ee_v4.limpar(d), 'Fonte · ' + fonte.strip()


def aplicar_visual(html, figuras=None):
    if 'id="ee-v4-pele"' in html or '</head>' not in html:
        return html
    if figuras is not None and not isinstance(figuras, list):
        raise ValueError('figuras deve ser uma lista.')
    if figuras:
        soup = BeautifulSoup(html, 'html.parser')
        for item in figuras:
            d, fonte = dados_figura(item)
            tela = item.get('tela', '')
            secoes = soup.find_all('section', attrs={'data-tela-ee': tela}) if isinstance(tela, str) and tela else []
            if len(secoes) != 1 or 'hero' in secoes[0].get('class', []) or secoes[0].find('figure'):
                raise ValueError(f'Tela indisponível ou repetida para figura: {tela}')
            grafico = ee_v4.figura(item['tipo'], d)
            nota = f'<p>{escape(item["ressalva"])}</p>' if 'ressalva' in item else ''
            trecho = f'<div class="prova-visual">{grafico}{nota}<p class="fonte-viz">{escape(fonte)}</p></div>'
            bloco = BeautifulSoup(trecho, 'html.parser').div
            destino = secoes[0].select_one('.container, .wrap, .inner') or secoes[0]
            fim = destino.select_one('.pausa, .gancho, .foot')
            if fim:
                fim.insert_before(bloco)
            else:
                destino.append(bloco)
        html = str(soup)
    html = re.sub(r'<link\b[^>]*fonts\.googleapis\.com/css[^>]*>', '', html, flags=re.I)
    html = html.replace('</head>', ee_v4.FONTES + '\n</head>', 1)
    if '<figure data-viz=' in html:
        return ee_v4.vestir(html)
    return html.replace('</head>', ee_v4.pele() + '\n</head>', 1)
