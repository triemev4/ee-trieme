"""Indica as fases que uma correção exige antes de editar os arquivos."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from manifesto_entrega import NOME, comprovante_basico

ORDEM = ('coleta','analise','contas','decisao','fluxo','redacao','edicao','montagem','verificacao')
ROTAS = {
    'titulo':['edicao'], 'texto':['edicao'], 'tema':['montagem'], 'arte':['montagem'],
    'margem':['contas'], 'meta':['contas'], 'oferta':['analise','fluxo'],
    'tese':['analise'], 'fonte':['coleta'], 'prazo':['analise','fluxo'],
    'coleta':['analise'], 'analise':['contas'], 'contas':['decisao'], 'decisao':['redacao'],
    'fluxo':['redacao'], 'edicao':['montagem'], 'redacao':['montagem'], 'montagem':['verificacao'],
    'verificacao':[]
}


def fases_afetadas(mudancas, dependencias=None):
    rotas = ROTAS | (dependencias or {})
    fila = list(mudancas or ['fonte'])
    vistas = set()
    while fila:
        atual = fila.pop()
        if atual not in vistas:
            vistas.add(atual)
            fila.extend(rotas.get(atual, ['coleta','fluxo']))
    return [f for f in ORDEM if f in vistas]


def escopo(mudancas, antes, agora, vigente):
    if not (antes and antes.get('arquivos') and vigente and antes == agora):
        mudancas = set(mudancas) | {'fonte'}
    return fases_afetadas(mudancas)


def plano_revisao(html, mudancas, vigente, ficha=None):
    html = Path(html).resolve()
    arquivo = html.parent / '_fonte' / NOME
    plano = {'fases': escopo(mudancas, None, None, vigente),
             'revisao_base': None, 'hash_insumos': None, 'preparacao': None}
    if not vigente:
        return plano
    try:
        texto = arquivo.read_text(encoding='utf-8')
        m = json.loads(texto)
        contexto, config = m['contexto'], m['configuracao']
        ficha_base = Path(contexto['ficha']).resolve()
        if (ficha_base.parent != html.parent.parent or (ficha and ficha.resolve() != ficha_base)
                or m['conclusao_tecnica'] != 'aprovada' or not m['revisao']):
            return plano
        basica = comprovante_basico(html) or {}
        if basica.get('status') != 'aprovada' or arquivo.read_text(encoding='utf-8') != texto:
            return plano
        snapshot = m['snapshot']
        arquivos = {p: h for p, h in snapshot['arquivos'].items() if p not in m['saidas']}
        assinatura = hashlib.sha256(json.dumps(arquivos, sort_keys=True).encode('utf-8')).hexdigest()
        preparar = [contexto['entrada'], str(html), '--semana', str(config['semana']), '--cliente',
                    config['cliente'], '--ficha', str(ficha_base), '--modo', m['modo']]
        for campo, origem in [('fontes', config), ('coleta', contexto), ('detalhe', contexto), ('foto', contexto),
                              ('consultor', config), ('cargo', config)]:
            if origem.get(campo):
                preparar.extend([f'--{campo}', origem[campo]])
        if m['modo'] == 'final':
            preparar.append('--exigir-decisao')
        return {'fases': escopo(mudancas, snapshot, snapshot, vigente), 'revisao_base': m['revisao'],
                'hash_insumos': assinatura, 'preparacao': preparar}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return plano


def main():
    for fluxo in (sys.stdout, sys.stderr):
        fluxo.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('html', type=Path)
    ap.add_argument('mudancas', nargs='+')
    ap.add_argument('--ficha', type=Path, help='ficha do cliente cuja revisão foi solicitada')
    ap.add_argument('--vigente', action='store_true', help='recorte, período e origens continuam válidos')
    a = ap.parse_args()
    print(json.dumps(plano_revisao(a.html, set(a.mudancas), a.vigente, a.ficha), ensure_ascii=False))


if __name__ == '__main__':
    main()
