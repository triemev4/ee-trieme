# Plano de acompanhamento Pocket

Parta da oferta aceita e do estado da conferência da página. Ofereça uma ação executável quando for suficiente. Ligue a ação desejada do comprador a um resultado do negócio, com definição, local da leitura, responsável e período. Exemplo fictício de Inside Sales: o Comercial lê semanalmente no CRM as reuniões qualificadas realizadas que vieram de orçamentos da oferta, comparando com o registro do mês anterior. Combine o que a observação faria mudar na prioridade.

Em `cliente`, preencha `prioridade`, `acao`, `responsavel`, `prazo`, `cadencia`, `sinal`, `fonte_medida` e `criterio_revisao`. Inclua `responsavel_leitura` e `periodo` se diferentes da execução. Se faltar acesso à página, registre `condicao_lp` para as tarefas dependentes. Use `marco` para uma entrega datada conforme o contrato. Qualifique `verba` e `limite` com as fontes e os dados conhecidos. Uma decisão de escala com contribuição, reserva e incremento sustentados se apoia na [calculadora](../../../scripts/calcular.py). Sem essa base, priorize um teste com condição de revisão e sem retorno presumido. [Testes de decisão](../../../padrao/testes-de-decisao.md)

Para a peça planejamento-ofertas, inclua em cliente canal, verba, capacidade e meta. Para fluxo-campanhas inclua canal e fluxo com as etapas, condições de passagem, responsáveis e prazos. Verifique as regras vigentes da oferta e atendimento. Revise [a consolidação](final.md) antes de pedir aceite.

Após o aceite do acompanhamento, confira as prévias das peças contratadas antes de consolidar. Para cada peça confirmada, substitua o último argumento por planejamento-ofertas ou fluxo-campanhas. Confira em cada estágio o responsável, a condição de passagem e o prazo contra o combinado na oferta.

    python "${CLAUDE_PLUGIN_ROOT}/scripts/fluxo_pocket.py" previa "<ficha>" planejamento-ofertas

Para um lote com prazo definido, confira o calendário conforme [a investigação](../../../padrao/investigacao.md) e inclua em cliente.janela o objeto da linha Janela. O validador soma apenas os dias de operação informados e desconta as folgas. Escreva o lote e o prazo viáveis também nos campos visíveis da ação. Sem confirmação, condicione a data à escala real.
