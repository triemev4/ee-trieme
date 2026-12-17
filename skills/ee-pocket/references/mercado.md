# Pesquisa de mercado Pocket

Escolha uma decisão de mercado que ajude a empresa a atender a meta. Compare públicos, acesso, concorrentes, compra, capacidade e economia quando esses fatores mudarem a prioridade. Reaproveite os critérios de evidência da [pesquisa de mercado Normal](../../pesquisa-mercado/SKILL.md). Em B2B, inclua o comitê se a compra exigir. Use TAM, SAM e SOM quando houver base e efeito na decisão.

Aplique a comparação de [investigação](../../../padrao/investigacao.md) diretamente no objeto cliente, sem criar o arquivo de decisão da Normal. Na primeira entrega, acrescente alternativa (a outra explicação), comparacao (fonte independente, data e achado), captura (onde entra o contato) e descoberta (qual prioridade muda). Esses quatro campos são obrigatórios para a peça mercado-marketing. Compare o que o mercado promete com o que a operação consegue cumprir. Se faltar prova, descreva a limitação, a fonte a consultar, quem mede e até quando, e formule a decisão como teste. Identifique o trecho e a consequência, evitando transcrever o pedido como evidência.

Com fontes congeladas, preserve o acervo desde a abertura e pule todas as receitas online abaixo. Se houver autorização online, investigue primeiro o que pode inverter a decisão.

Antes de formular a hipótese, rode `python "${CLAUDE_PLUGIN_ROOT}/scripts/dados_publicos.py" <receita>` para as receitas pertinentes entre `populacao`, `idade`, `renda`, `empresas` e `macro`. Ache o código da praça com `python "${CLAUDE_PLUGIN_ROOT}/scripts/dados_publicos.py" localidade --buscar "<praça>"`. Use os códigos públicos em `--local` quando a receita pedir e em `--cnae` para empresas.
Passe `--coleta "<cliente>/Pocket/_fonte/coleta/<receita>" --saida "<cliente>/Pocket/_fonte/<receita>.script.json"`. Registre o dado que sustenta a decisão em `evidencia`, com origem, período e link.

O objeto `cliente` reúne `decisao`, `publico`, `quem_decide`, `objecao`, `evidencia` com origem, `alcance` e `condicao_revisao`. Com base escassa, formule uma hipótese e inclua `pergunta` e `fonte_consultar`. `comite` cabe quando relevante. Em `interno`, guarde o que precisa ser conferido e o roteiro do consultor. [Testes de decisão](../../../padrao/testes-de-decisao.md)

## Conferir o diagnóstico antes de planejar a oferta

Quando houver mercado-marketing na matriz e o consultor já tiver aceitado o mercado, gere a prévia para a reunião. Confira a decisão, a comparação e o limite na apresentação. O comando usa somente as versões aceitas, grava em Pocket/_fonte/previas e preserva a ficha. A consolidação gera a peça definitiva.

    python "${CLAUDE_PLUGIN_ROOT}/scripts/fluxo_pocket.py" previa "<ficha>" mercado-marketing --consultor "<nome>" --cargo "<cargo>"
