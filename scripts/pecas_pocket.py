"""Seleção explícita pela matriz. Cada peça tem suas próprias etapas de origem."""
from nome_entrega import nome_da_entrega

M, O, P = 'pocket-mercado', 'pocket-oferta', 'pocket-acompanhamento'
PECAS = {
    'mercado-marketing': ('Diagnóstico de Marketing', 'DiagnosticodeMarketing', (M,)),
    'planejamento-ofertas': ('Planejamento Estratégico e Ofertas', 'PlanejamentoEstrategico', (O, P)),
    'fluxo-campanhas': ('Fluxo de Campanhas', 'FluxoCampanhas', (O, P)),
}
CAMPOS_EXTRAS = {
    'mercado-marketing': (M, ('alternativa', 'comparacao', 'captura', 'descoberta')),
    'planejamento-ofertas': (P, ('canal', 'verba', 'capacidade', 'meta')),
    'fluxo-campanhas': (P, ('fluxo', 'canal')),
}


def papel(item):
    nome = item.get('peca') or ''
    if not isinstance(nome, str):
        raise ValueError('Use um único código textual por peça.')
    tipo = nome.removesuffix('-docx') if nome.endswith('-docx') else nome.removesuffix('-html')
    if any(nome.startswith(k+'-') for k in PECAS) and tipo not in PECAS:
        raise ValueError('Use uma linha por formato de entrega, com sufixo -docx ou -html.')
    return tipo


def nome_peca(nome, tipo, formato):
    prefixo = nome_da_entrega(nome, 5).rsplit('_', 1)[0]
    return f'{prefixo}_{PECAS[tipo][1]}.{formato}'


def planejar_pecas(matriz, aceites):
    saida = []
    for tipo, (titulo, _, etapas) in PECAS.items():
        itens = [i for i in matriz['itens'] if papel(i) == tipo]
        if itens:
            formatos = sorted({'docx' if i['peca'].endswith('-docx') else 'html' for i in itens})
            saida.append(dict(tipo=tipo, titulo=titulo, fontes=list(etapas), formatos=formatos,
                              revisoes={e: {k: aceites[e][k] for k in ('revisao','hash')} for e in etapas}))
    return saida


def campos_da_peca(matriz, etapa):
    for item in matriz['itens']:
        codigo = papel(item)
        if codigo in CAMPOS_EXTRAS:
            alvo, campos = CAMPOS_EXTRAS[codigo]
            if etapa == alvo:
                yield from campos


def secoes_da_peca(peca, por_etapa):
    for etapa in peca['fontes']:
        titulo, dados, rotulos = por_etapa[etapa]
        if peca['tipo'] == 'fluxo-campanhas':
            ordem = ('oferta','publico','promessa','canal','fluxo','acao','responsavel',
                     'prazo','cadencia','sinal','fonte_medida','criterio_revisao')
            rotulos = {k:rotulos[k] for k in ordem if k in rotulos}
        yield titulo, dados, rotulos
