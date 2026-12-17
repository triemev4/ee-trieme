---
name: ee-pocket
description: Retome a etapa vigente em clientes da EE Pocket. Prepare e revise pesquisa, oferta, conferência da página existente, plano de acompanhamento ou resumo executivo.
argument-hint: "[Nome do cliente]"
model: sonnet
---

Na primeira versão, cruze o pedido com outra explicação e uma prova independente que possa mudar a escolha. Em modo congelado trabalhe só com o acervo em todas as etapas. Use o mapeamento das peças na [abertura](references/abertura.md), a comparação de [mercado](references/mercado.md) e os campos do [acompanhamento e consolidação](references/final.md). Somente campos públicos aprovados seguem para cada peça.

# EE Pocket

Confirme o cliente pela ficha em `EE/Clientes/<N>. <Nome>/<Nome>.md`. Leia a [base comum](../estruturacao-estrategica/base-de-todo-encontro.md) e aplique [modalidade e comandos diretos](../estruturacao-estrategica/modalidade.md). Uma ficha confirma a modalidade daquela EE. A matriz contratual define encontros, prazo, peças e quem executará. Os marcos Pocket descrevem decisões de trabalho.

```text
python "${CLAUDE_PLUGIN_ROOT}/scripts/fluxo_pocket.py" status "<ficha.md>"
python "${CLAUDE_PLUGIN_ROOT}/scripts/fluxo_pocket.py" rota "<ficha.md>" "<comando>"
```

Para seguir, leia o arquivo da etapa retornada e os insumos novos pertinentes. Consulte o resumo aceito e suas fontes antes de reabrir transcrições. Divergência de escopo retorna à passagem da venda. Um dado em falta bloqueia apenas a decisão que depende dele. Mesa e ensaio são revisões internas da etapa atual indicada na ficha. Use a [rubrica do cliente](../../padrao/rubrica-cliente.md) e registre as decisões em `_ensaios-internos/registro.md`. O consultor aprova cada revisão.

| Identificador da etapa | Abrir para trabalhar |
|---|---|
| `passagem-venda`, `pocket-kickoff` | [Passagem da venda e abertura](references/abertura.md) |
| `pocket-mercado` | [Pesquisa de mercado](references/mercado.md) |
| `pocket-oferta` | [Oferta e posicionamento](references/oferta.md) |
| `pocket-lp` | [Conferência da página existente](references/landing-page.md) |
| `pocket-acompanhamento` | [Plano de acompanhamento](references/acompanhamento.md) |
| `pocket-final`, `pocket-encerramento` | [Resumo e encerramento](references/final.md) |

## Preparar a etapa

1. Organize o trabalho em JSON. `cliente` contém os campos comunicáveis da referência da etapa. `interno` guarda roteiro, checklist, perguntas e bastidores. Salve o arquivo de entrada no projeto ou em `EE/.claude/tmp/`. Ao registrar, o script copia a entrada para `Pocket/_fonte/<etapa>/rNNN.json` e registra a revisão na ficha. A área comum de Insumos conserva as fontes originais.
2. Durante o preparo, confira os fatos, o alcance da evidência e o que faria mudar a decisão. Guarde limites e perguntas junto às respectivas hipóteses e torne explícito o próximo passo que cabe nas capacidades do cliente.
3. Execute `validar` para conferir os campos da revisão corrente. Mostre o rascunho e a evidência ao consultor para revisão. Após o aceite explícito da revisão, execute `aprovar`. Se houver correção, registre outra revisão e apresente de novo.

```text
python "${CLAUDE_PLUGIN_ROOT}/scripts/fluxo_pocket.py" revisar "<ficha.md>" "<etapa>" "<dados.json>"
python "${CLAUDE_PLUGIN_ROOT}/scripts/fluxo_pocket.py" validar "<ficha.md>" "<etapa>" <revisao>
python "${CLAUDE_PLUGIN_ROOT}/scripts/fluxo_pocket.py" aprovar "<ficha.md>" "<etapa>" <revisao> --por "<consultor>" --data AAAA-MM-DD
```

Os estados aceitos na consolidação são `aprovado`, `inaplicavel` pela matriz ou `pendencia-tratada` segundo as regras de entrega. Uma aprovação nova que muda a oferta pede revisão dos materiais dependentes. A retomada lê a ficha, inclusive quando você troca de conversa. A escolha do envio e a ação de enviar são do consultor.

Use os comandos para alterar a matriz contratual e o estado das revisões. A ficha também tem campos editáveis para o contexto, fontes e decisões de trabalho. O bloco Controle Pocket é atualizado pela CLI.
