---
name: novo-cliente
description: 'Use quando o consultor pedir "novo cliente", "começar uma EE" ou criar a pasta de um cliente. Guia de comando /ee-trieme:novo-cliente.'
disable-model-invocation: true
model: sonnet
argument-hint: "[Nome do cliente]"
---

# Novo cliente

Pergunte **“Qual é a modalidade desta EE: Pocket ou Normal?”** antes de criar pastas, ficha ou material. Se o pedido já indicar a modalidade, confirme essa indicação na mesma interação e aguarde a resposta. Peça o nome na mesma interação se estiver faltando. Uma saudação sozinha não abre cadastro.

Se o maestro já fez essa pergunta e o consultor respondeu ou confirmou para esta mesma EE na conversa, aproveite a resposta no cadastro.

1. Localize a raiz `EE/` que contém `CLAUDE.md` e `Clientes/`. Se não estiver instalada, encaminhe para `/ee-trieme:instalar`.
2. Com o nome e a modalidade confirmados pelo consultor, execute:

```text
python "${CLAUDE_PLUGIN_ROOT}/scripts/fluxo_pocket.py" cadastrar "<raiz EE>" "<Nome>" --modalidade pocket --confirmada
```

Para a modalidade Normal, use `--modalidade normal`. Dados fictícios passam pelo mesmo cadastro.

3. Confira a ficha que o comando retornou, a nova linha no índice e `modalidade_ee`. `formato` indica Inside Sales, E-commerce ou PDV, decidido com os insumos.

O cadastro cria a ficha, a Nota de preparo, o registro interno, `0. Inputs e Transcrições/` e `Encerramento/`. A EE Pocket começa com `Pocket/_fonte/` e `Pocket/Entregaveis/`. A EE Normal começa com as cinco pastas semanais e os modelos JSON do Kickoff. Os modelos já foram aplicados ao gravar. Um nome duplicado requer conferir a ficha existente.

Informe o caminho da ficha e peça que o consultor reúna contrato, formulário e transcrição da venda nos Insumos. O próximo passo é `/ee-trieme:passagem-venda <Nome>`.
