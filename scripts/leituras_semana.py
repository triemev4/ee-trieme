"""Monta o índice das leituras por lente das Semanas 3 e 4 e confere o que voltou.

Uso: python leituras_semana.py indice|conferir|estado --help
As lentes, as perguntas de decisão e os limites vêm do lentes.json de cada semana.
"""
import sys
sys.dont_write_bytecode = True
import argparse
import json
from pathlib import Path
import re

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


def carregar(args):
    config = ler_config(args.numero, args.config)
    validar_config(config, args.numero)
    return config


def nao_implementado(args):
    raise ValueError('ainda não implementado')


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
    args = ap.parse_args()
    acoes = {'indice': nao_implementado, 'conferir': nao_implementado, 'estado': nao_implementado}
    try:
        return acoes[args.comando](args) or 0
    except (ValueError, OSError, KeyError, TypeError) as erro:
        print(f'Erro: {erro}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(principal())
