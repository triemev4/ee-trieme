"""Verifica capacidade em datas inclusivas. A escala e as folgas vêm da operação."""
from datetime import date
import re


def _data(s):
    if not isinstance(s, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', s):
        raise ValueError('Informe as datas da janela no formato AAAA-MM-DD.')
    return date.fromisoformat(s)


def conferir_janela(j):
    """Usa dias ISO (segunda 1, domingo 7). Não presume calendário de feriados."""
    if not isinstance(j, dict) or set(j) != {'inicio','fim','por_dia','volume','dias','folgas'}:
        raise ValueError('A janela exige inicio, fim, por_dia, volume, dias e folgas.')
    inicio, fim = _data(j['inicio']), _data(j['fim'])
    if fim < inicio:
        raise ValueError('O fim da janela antecede o início.')
    volume, taxa, dias = j['volume'], j['por_dia'], j['dias']
    if any(type(n) is not int or n <= 0 for n in (volume, taxa)):
        raise ValueError('Informe volume e capacidade diária como inteiros positivos.')
    if (not isinstance(dias, list) or not dias
            or any(type(d) is not int or not 1 <= d <= 7 for d in dias)
            or len(set(dias)) != len(dias) or not isinstance(j['folgas'], list)):
        raise ValueError('Informe dias de trabalho distintos de 1 a 7 e uma lista de folgas.')
    semanas, resto = divmod((fim - inicio).days + 1, 7)
    uteis = semanas * len(dias) + sum((inicio.weekday() + i) % 7 + 1 in dias for i in range(resto))
    uteis -= sum(inicio <= d <= fim and d.isoweekday() in dias for d in {_data(v) for v in j['folgas']})
    capacidade = uteis * taxa
    necessarios = (volume + taxa - 1) // taxa
    if capacidade < volume:
        raise ValueError(f'No prazo cabem {capacidade} de {volume}. São necessários {necessarios} dias '
                         f'de operação e há {uteis}. Reduza o lote ou reveja a data com a equipe.')
    return dict(dias_disponiveis=uteis, dias_necessarios=necessarios, capacidade=capacidade,
                saldo=capacidade-volume)
