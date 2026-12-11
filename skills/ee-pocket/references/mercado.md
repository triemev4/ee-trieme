# Pesquisa de mercado Pocket

Escolha uma decisão de mercado que ajude a empresa a atender a meta. Compare públicos, acesso, concorrentes, compra, capacidade e economia quando esses fatores mudarem a prioridade. Reaproveite os critérios de evidência da [pesquisa de mercado Normal](../../pesquisa-mercado/SKILL.md). Em B2B, inclua o comitê se a compra exigir. Use TAM, SAM e SOM quando houver base e efeito na decisão.

Antes de formular a hipótese, rode `python "${CLAUDE_PLUGIN_ROOT}/scripts/dados_publicos.py" <receita>` para as receitas pertinentes entre `populacao`, `idade`, `renda`, `empresas` e `macro`. Ache o código da praça com `python "${CLAUDE_PLUGIN_ROOT}/scripts/dados_publicos.py" localidade --buscar "<praça>"`. Use os códigos públicos em `--local` quando a receita pedir e em `--cnae` para empresas.
Passe `--coleta "<cliente>/Pocket/_fonte/coleta/<receita>" --saida "<cliente>/Pocket/_fonte/<receita>.script.json"`. Registre o dado que sustenta a decisão em `evidencia`, com origem, período e link.

O objeto `cliente` reúne `decisao`, `publico`, `quem_decide`, `objecao`, `evidencia` com origem, `alcance` e `condicao_revisao`. Com base escassa, formule uma hipótese e inclua `pergunta` e `fonte_consultar`. `comite` cabe quando relevante. Em `interno`, guarde o que precisa ser conferido e o roteiro do consultor. [Testes de decisão](../../../padrao/testes-de-decisao.md)
