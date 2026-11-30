# Modalidade e comandos diretos

Leia `modalidade_ee` no cabeçalho da ficha do cliente antes de preparar qualquer material. É a escolha Pocket ou Normal. `formato` identifica Inside Sales, E-commerce ou PDV.

```
python "${CLAUDE_PLUGIN_ROOT}/scripts/fluxo_pocket.py" rota "<ficha>" "<comando>"
```

Use o nome do comando em execução, por exemplo `diagnostico-marketing`. Em consulta de status use `status` e preserve a ficha.

- Normal confirmada: siga o guia semanal solicitado.
- Pocket confirmada: siga `skills/ee-pocket/SKILL.md` e use a ação e a etapa retornadas pela rota. Para consulta, mostre a modalidade, o último estado registrado e o próximo passo aplicável. Contrato, etapa atual e revisão determinam o que pode avançar.
- Ficha legada em consulta: mostre o andamento registrado. Para produzir, pergunte “Qual é a modalidade desta EE: Pocket ou Normal?” e aguarde. Com a resposta, registre a confirmação via `definir-modalidade "<ficha>" <normal|pocket> --confirmada` e retome a etapa. Se já houver trabalho e o consultor pedir outra modalidade, confira primeiro o contrato e o trabalho realizado na passagem da venda.

Guarde a modalidade por ficha. Em alternância entre clientes, obtenha a modalidade da ficha ativa antes de abrir outros guias.
