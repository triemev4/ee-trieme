# Passagem da venda e abertura Pocket

Na [passagem da venda](../../passagem-venda/SKILL.md), confira o que foi assinado, o que foi dito e a matriz. Se o cliente pediu produção de LP, identifique como a mudança de escopo foi resolvida e registre o instrumento antes de encaminhar ao guia da peça. Confirmada somente a conferência ou o briefing, a preparação segue a forma correspondente. Uma divergência volta ao closer com motivo, responsável e prazo.

## Registro do contrato

O comando `contrato "<ficha>" "<entrada.json>"` recebe `modalidade_ee` do contrato, `fonte` com referência identificável ao contrato, `data` de conferência, `dono` da divergência e `prazo` de resolução em AAAA-MM-DD. Defina `lp` como `conferencia`, `briefing`, `producao` ou `fora-do-escopo`. `docx` é booleano e corresponde ao DOCX do resumo previsto na matriz. Em `itens`, informe os itens contratados com `item`, `responsavel`, `prazo` e, quando aplicáveis, `marco`, `etapa`, `peca` e `revisor`. Use `peca` com `resumo-html`, `resumo-docx` ou `lp` para vincular o comprovante de envio à peça aprovada. Preencha `resolucao` com o instrumento identificado se a produção de LP estiver contratada ou o escopo de um projeto em produção tiver sido revisado. Registre a data final, encontros e critério de aceite de cada peça na seção Contrato.

## Abertura com o cliente

Parta das fontes disponíveis. Pergunte o essencial para decidir. Qual comprador e problema merecem foco? O que o cliente quer observar até o marco combinado, quem responde e que evidência tem hoje? Qual foi o último caso concreto de compra ou perda? Quais acessos e restrições importam para a decisão? Registre as respostas na ficha e as pendências com dono e prazo. Aproveite a gravação se a abertura já ocorreu.

O comando `kickoff "<ficha>" "<entrada.json>"` recebe `data` real em AAAA-MM-DD, `fonte`, `formato` (Inside Sales, PDV ou E-commerce), `foco`, `objetivo`, `responsavel` e `evidencia`. Inclua `evento_critico` quando combinado. Decida o que cabe no marco contratado.
