# Resumo e encerramento Pocket

Na revisão de acompanhamento, se houver planejamento-ofertas na matriz, preencha em cliente os campos canal, verba, capacidade e meta. Para fluxo-campanhas preencha canal e fluxo, do contato até a venda, com gatilho, destino, ação, dono e prazo por estágio. Nomeie os estágios para distinguir prazos diferentes. Confira a regra vigente de cada público contra a oferta aceita e o atendimento antes de consolidar.

A consolidação gera as peças de encontro confirmadas na matriz, junto do resumo. Examine os arquivos da lista pecas. Confirme limites de evidência, condição de revisão e equivalência com o Word. Aceitar o resumo exige que os arquivos correspondam às mesmas revisões. A entrega externa é uma ação separada.


## Consolidar e oferecer para revisão

Confira se cada etapa anterior está aprovada, inaplicável pela matriz ou com pendência tratada. O resumo reúne as decisões e evidências destinadas ao cliente, a prioridade executável, responsável, prazo e condição de revisão. O contrato decide se há DOCX e outras peças. Roteiro do consultor, checklist e atas internas ficam nas suas fontes.

```text
python "${CLAUDE_PLUGIN_ROOT}/scripts/preparar_entrega.py" --etapa pocket-final --ficha "<ficha>" --consultor "<nome>" --cargo "<cargo>"
python "${CLAUDE_PLUGIN_ROOT}/scripts/verificar_entrega.py" "<html>" --etapa pocket-final --ficha "<ficha>"
python "${CLAUDE_PLUGIN_ROOT}/scripts/fluxo_pocket.py" aprovar "<ficha>" pocket-final <revisao> --por "<consultor>"
```

Repita a preparação com os mesmos insumos e a mesma assinatura após uma falha. A revisão final só depende do conjunto aplicável quando chega a hora de consolidar. Peça ao consultor o aceite da revisão identificada antes de preparar o envio. Confira o arquivo, o link que abre, a data e as regras comuns da [base B12](../../estruturacao-estrategica/base-de-todo-encontro.md).

## Fechar

Preserve as obrigações e o status na matriz. No fechamento Pocket, prepare mensagem curta para o marco combinado com a decisão, os responsáveis, o prazo, as limitações e os links das peças da matriz. Confira texto e situação dos entregáveis pelas regras de revisão do [padrão de mensagens](../../../padrao/mensagens-pos-encontro.md). A decisão do envio continua com o consultor. Registre o dia 31 a partir da data do marco final efetivamente combinado, com Executar contratado, em negociação ou não contratado. Handoff real exige aceite documentado do CSAM.

A CLI `encerrar "<ficha>" "<entrada.json>"` registra evidência. O objeto contém `modo` (`real` ou `simulacao`), `data` e `data_marco` (AAAA-MM-DD), `por`, `executar` (`contratado`, `em-negociacao` ou `nao-contratado`), `mensagem`, `retrospectiva` e `itens`, um objeto por linha contratada. Em modo real, informe `evidencia_mensagem`; para Handoff, `aceite_csam`. Nos itens reais, use `item`, `status` (`enviado`, `aprovado` ou `pendente`), `data`, `arquivo` e `evidencia_envio` em arquivos do projeto. Para `pendente`, use os comprovantes da [regra de entrega limitada](landing-page.md). Na simulação, os itens ficam `simulado` e o comprovante é interno. A conversão em aberto não impede encerrar. Registre a retrospectiva com a medição e a calibração, com “não medido” quando necessário.

Se a conferência da página integra o resumo, registre na linha da conferência o HTML ou o DOCX contratado da revisão final aprovada.
