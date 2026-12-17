# Conferência da página Pocket

Esta etapa confere a página que o cliente já tem. Landing page nova é feita pelo time criativo da agência, fora do plugin; o time criativo parte das decisões aprovadas da EE.

Recupere a matriz e a oferta vigente da ficha. `inaplicavel` (`lp: fora-do-escopo`) permite seguir ao acompanhamento. Na ausência de acesso, registre o limite observado e solicite URL, captura identificada ou outra evidência que permita a tarefa. Guarde o registro em `registro_lp`, ao lado de `cliente` e `interno` no JSON da revisão.

## Conferência de página existente

Documente URL ou captura identificada, revisão quando conhecida, data, alcance da observação, oferta aprovada, CTA, evidência da fricção e primeira correção. Identifique quem realizou a tarefa. Quando couber observar um comprador elegível no celular, proponha uma tarefa real como descobrir se a oferta atende sua necessidade e como pedir orçamento. Registre tarefa, fricção, consequência e primeira mudança. Com percurso feito pelo consultor, use `inspecao_tecnica`. O inspetor automatiza checagens repetíveis de CTA e destino; compreensão da mensagem pede julgamento humano. [Registro, tarefa do comprador e inspeção](registro-e-teste.md)

Com acesso bloqueado, a revisão pode ter `status: pendente` e `limitacao`. O plano pode avançar com uma condição explícita para as ações dependentes. Só trate a obrigação como pendência de entrega quando houver dono do lado do cliente, dois pedidos escritos datados e envio de versão limitada com evidência e limitação comunicada. O comando `tratar-pendencia "<ficha>" pocket-lp <revisao> "<entrada.json>" --por "<consultor>"` recebe `responsavel_cliente`, `pedido_1`, `pedido_2`, `data_pedido_1`, `data_pedido_2`, `data_envio_limitado`, `limitacao_comunicada`, `arquivo_enviado` e `evidencia_envio`. Caminhos relativos ao projeto e datas em AAAA-MM-DD. [Base de entrega](../../estruturacao-estrategica/esqueleto/encerramento.md)

## Ficha com forma antiga

Ficha gravada antes desta regra pode trazer outra forma de LP na matriz. Os comandos então param e devolvem `orientacao`: registre a matriz de novo com o comando `contrato`, usando `lp` `conferencia` ou `fora-do-escopo`, e informe `resolucao` se já houver revisões.
