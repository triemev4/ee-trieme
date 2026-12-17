"""Identificadores de trabalho e rótulos usados na ficha e na medição."""

ETAPAS_POCKET = {
    "pocket-kickoff": "Pocket · Kickoff",
    "pocket-mercado": "Pocket · Pesquisa de mercado",
    "pocket-oferta": "Pocket · Oferta e posicionamento",
    "pocket-lp": "Pocket · Conferência da página",
    "pocket-acompanhamento": "Pocket · Plano de acompanhamento",
    "pocket-final": "Pocket · Resumo executivo",
    "pocket-encerramento": "Pocket · Encerramento",
}

# Rótulos que registros antigos ainda trazem; a medição os lê como a mesma etapa.
ROTULOS_ANTERIORES = {
    "pocket-lp": ("Pocket · Landing page",),
}
