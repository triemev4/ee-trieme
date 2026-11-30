# Landing page Pocket

Recupere a matriz e a oferta vigente da ficha. `inaplicavel` permite seguir ao acompanhamento. Na ausência de acesso, registre o limite observado e solicite URL, captura identificada ou outra evidência que permita a tarefa. Guarde o registro em `registro_lp`, ao lado de `cliente` e `interno` no JSON da revisão.

## Conferência de página existente

Documente URL ou captura identificada, revisão quando conhecida, data, alcance da observação, oferta aprovada, CTA, evidência da fricção e primeira correção. Identifique quem realizou a tarefa. Quando couber observar um comprador elegível no celular, proponha uma tarefa real como descobrir se a oferta atende sua necessidade e como pedir orçamento. Registre tarefa, fricção, consequência e primeira mudança. Com percurso feito pelo consultor, use `inspecao_tecnica`. O inspetor automatiza checagens repetíveis de CTA e destino; compreensão da mensagem pede julgamento humano. [Registro comum, teste e inspeção](../../landing-page/references/registro-e-teste.md)

Com acesso bloqueado, a revisão pode ter `status: pendente` e `limitacao`. O plano pode avançar com uma condição explícita para as ações dependentes. Só trate a obrigação como pendência de entrega quando houver dono do lado do cliente, dois pedidos escritos datados e envio de versão limitada com evidência e limitação comunicada. O comando `tratar-pendencia "<ficha>" pocket-lp <revisao> "<entrada.json>" --por "<consultor>"` recebe `responsavel_cliente`, `pedido_1`, `pedido_2`, `data_pedido_1`, `data_pedido_2`, `data_envio_limitado`, `limitacao_comunicada`, `arquivo_enviado` e `evidencia_envio`. Caminhos relativos ao projeto e datas em AAAA-MM-DD. [Base de entrega](../../estruturacao-estrategica/esqueleto/encerramento.md)

## Briefing e produção contratados

Para gerar o briefing pela CLI, informe em `cliente` `objetivo`, `publico`, `oferta`, `cta`, `prova`, `objecao`, `medicao` e `criterio_aceite`. Use a mesma oferta aceita. Após o aceite próprio, a peça fica em `Pocket/Entregaveis/`. Revisão de peça criada fora do gerador usa o schema comum com o caminho do arquivo relativo ao projeto. Para produção contratada com escopo resolvido, abra diretamente a seção [Protótipo contratado na Pocket](../../landing-page/SKILL.md#protótipo-contratado-na-pocket) como continuação de `pocket-lp` e registre a revisão da peça no fluxo Pocket.
