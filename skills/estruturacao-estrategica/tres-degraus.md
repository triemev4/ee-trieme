# Os três degraus · quem pensa, quem monta, quem calcula

Vale para qualquer modelo que esteja regendo a conversa. A conversa principal relê tudo o que já passou por ela a cada passo. Por isso ela fica curta: decide a ordem, chama quem faz e fala com o consultor.

| Degrau | Trabalho | Quem faz |
|---|---|---|
| Pensar | ler evidência, diagnosticar, decidir, escrever o conteúdo das telas, avaliar | agente em `opus`, que começa com o contexto limpo |
| Montar | gerar o deck, rodar as conferências, consertar erro mecânico | `montador-deck`, em modelo mais barato |
| Calcular | contas, figuras, HTML, DOCX, conferência de fontes | script Python |

## Regras para quem rege

1. Os agentes que pensam e o montador rodam no modelo do próprio arquivo. Chame sem passar `model`. Não rebaixe quem pensa para economizar e não suba quem monta.
2. Passe caminhos, e não conteúdo. Peça a cada agente uma resposta curta e o caminho do que gravou.
3. Não abra na conversa principal o que só o agente precisa ler: molde, transcrição, auditoria, leitura, texto das telas.
4. Arquivo se grava inteiro, numa chamada. Não se preenche campo a campo, e não se escreve script avulso para preencher JSON.
5. Se faltar recurso para uma chamada, pare e diga ao consultor qual faltou e por quê. Não troque a etapa por uma versão menor.
6. A decisão continua com o consultor: trava, premissa, corte e envio.

## Onde vale

Nas Semanas 2, 3 e 4, os guias separam quem escreve (`redator-deck`) de quem monta (`montador-deck`). A Semana 5 segue o próprio guia.

Em refação, comece por ${CLAUDE_PLUGIN_ROOT}/padrao/revisao-local.md antes de abrir dados ou editar. Envie ao redator ou montador as fases retornadas, o lote único, os caminhos da revisão e os argumentos de preparação. Retome pela primeira fase afetada. Após montar e validar, apresente a revisão ao consultor para aceite.
