# Teto de aquisição e pedidos necessários

Use quando a decisão do consultor for aumentar a verba. Estime quanto cada primeiro pedido deixa antes da mídia e quanto dessa contribuição o negócio precisa reservar. Apure contribuição depois dos custos variáveis e preserve o recorte de pedido, canal e período.

Na pasta de trabalho, grave `teto.json` com três chaves: `contribuicao_antes_da_midia`, `reserva_por_pedido`, `investimento_adicional`. Cada valor segue `{ "valor": "<número>", "unidade": "R$", "origem": "<fonte>" }`. As duas primeiras entradas são reais por primeiro pedido. A terceira é o gasto adicional em reais.

```
python "${CLAUDE_PLUGIN_ROOT}/scripts/calcular.py" --teto-aquisicao "<teto.json>" --ficha "<ficha>" --saida "<teto.resultado.json>"
```

**Exemplo fictício.** R$ 50 de contribuição menos R$ 20 de reserva deixam R$ 30 por primeiro pedido para aquisição. R$ 3.000 adicionais exigem 100 primeiros pedidos incrementais. Use a quantidade arredondada para cima. Concilie pedidos e janela com o sistema de venda e confira capacidade e autorização antes da escala. Se contribuição, reserva, população ou incremento estiverem em aberto, proponha teste com limite de gasto e condição para decidir.
