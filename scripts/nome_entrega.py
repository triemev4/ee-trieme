"""Nomes dos arquivos de entrega das semanas da EE."""
import re
import unicodedata

PREFIXO = "V4TriemeeCo"
ENTREGAS = {
    1: "Kickoff",
    2: "PesquisadeMercado",
    3: "DiagnosticodeMarketing",
    4: "DiagnosticoComercial",
    5: "PED",
}


def nome_da_entrega(cliente, semana, extensao="html"):
    normalizado = unicodedata.normalize("NFKD", cliente)
    sem_acento = "".join(c for c in normalizado if not unicodedata.category(c).startswith("M"))
    nome = "".join(p.capitalize() if semana != 2 or p.islower() else p
                   for p in re.findall(r"[^\W_]+", sem_acento))
    if not nome:
        raise ValueError("cliente: informe um nome com pelo menos uma letra ou número")
    if semana not in ENTREGAS or extensao not in ("html", "docx"):
        raise ValueError("nome de entrega: use uma semana de 1 a 5 e extensão html ou docx")
    return f"{PREFIXO}_{nome}_{ENTREGAS[semana]}.{extensao}"


def pesquisa_na_pasta(pasta):
    padroes = (f"{PREFIXO}_*_{ENTREGAS[2]}.html", "pesquisa-mercado-*.html")
    for padrao in padroes:
        deck = next((p for p in sorted(pasta.glob(padrao)) if p.is_file()), None)
        if deck:
            return deck
    return None
