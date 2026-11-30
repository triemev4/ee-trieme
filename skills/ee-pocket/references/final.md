# Resumo e encerramento Pocket

## Consolidar e oferecer para revisão

Confira se cada etapa anterior está aprovada, inaplicável pela matriz ou com pendência tratada. O resumo reúne as decisões e evidências destinadas ao cliente, a prioridade executável, responsável, prazo e condição de revisão. O contrato decide se há DOCX e outras peças. Roteiro do consultor, checklist e atas internas ficam nas suas fontes. Briefing contratado tem arquivo e aceite próprios.

```text
python "${CLAUDE_PLUGIN_ROOT}/scripts/preparar_entrega.py" --etapa pocket-final --ficha "<ficha>" --consultor "<nome>" --cargo "<cargo>"
python "${CLAUDE_PLUGIN_ROOT}/scripts/verificar_entrega.py" "<html>" --etapa pocket-final --ficha "<ficha>"
python "${CLAUDE_PLUGIN_ROOT}/scripts/fluxo_pocket.py" aprovar "<ficha>" pocket-final <revisao> --por "<consultor>"
```

Repita a preparação com os mesmos insumos e a mesma assinatura após uma falha. A revisão final só depende do conjunto aplicável quando chega a hora de consolidar. Peça ao consultor o aceite da revisão identificada antes de preparar o envio. Confira o arquivo, o link que abre, a data e as regras comuns da [base B12](../../estruturacao-estrategica/base-de-todo-encontro.md).

## Fechar

Preserve as obrigações e o status na matriz. Use a [rotina de mensagens](../../estruturacao-estrategica/rotina-pos-encontro.md) e o [padrão de mensagens](../../../padrao/mensagens-pos-encontro.md) no marco combinado, incluindo decisão, responsáveis, prazo, limitações e links das peças da matriz. A decisão do envio continua com o consultor. Registre o dia 31 a partir da data do marco final efetivamente combinado, com Executar contratado, em negociação ou não contratado. Handoff real exige aceite documentado do CSAM.

A CLI `encerrar "<ficha>" "<entrada.json>"` registra evidência. O objeto contém `modo` (`real` ou `simulacao`), `data` e `data_marco` (AAAA-MM-DD), `por`, `executar` (`contratado`, `em-negociacao` ou `nao-contratado`), `mensagem`, `retrospectiva` e `itens`, um objeto por linha contratada. Em modo real, informe `evidencia_mensagem`; para Handoff, `aceite_csam`. Nos itens reais, use `item`, `status` (`enviado`, `aprovado` ou `pendente`), `data`, `arquivo` e `evidencia_envio` em arquivos do projeto. Para `pendente`, use os comprovantes da [regra de entrega limitada](landing-page.md). Na simulação, os itens ficam `simulado` e o comprovante é interno. A conversão em aberto não impede encerrar. Registre a retrospectiva com a medição e a calibração, com “não medido” quando necessário.
