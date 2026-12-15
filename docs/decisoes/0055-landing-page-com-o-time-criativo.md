# 0055 · A landing page é do time criativo

O dono do produto decidiu em 15/12/2026 que quem faz landing page é o time criativo da agência. O consultor não produz mais landing page com o plugin. O módulo que fazia isso saiu do pacote: o guia `landing-page`, o guia de configuração do Stitch, o agente de design da LP, o protótipo, o briefing, a direção visual e a integração com o Stitch.

Na EE Normal, o plugin não produz, não faz briefing e não confere landing page. A LP pode continuar no contrato. Na matriz da ficha, ela aparece como item contratado, com responsável Time criativo, e a EE só registra o status que o time criativo informar. O time criativo parte dos decks da EE. As regras de coerência entre criativo e página, nos entregáveis da Semana 5, valem para a página que ele fizer.

Na EE Pocket, a etapa `pocket-lp` continua, com o mesmo identificador, mas só confere a página que o cliente já tem. A matriz aceita `conferencia` ou `fora-do-escopo` e recusa `briefing` e `producao` com a orientação de que a LP é do time criativo. Ficha gravada antes com uma dessas formas não quebra: os comandos param com uma orientação para registrar a matriz de novo. O esquema e o texto do registro da conferência moram em `skills/ee-pocket/references/`. Os scripts `conferir_landing_page.py` e `inspecionar_lp.py` ficaram só com a validação do registro e a inspeção da página existente.

Landing page como assunto de marketing fica: a auditoria da página do cliente na Semana 3, o ativo de conversão nos formatos de negócio, as perguntas do Kickoff e as ações do plano que recomendam criar ou consertar uma página. Sai o que mandava o consultor produzir, briefar, prototipar, aprovar ou retomar uma LP pelo plugin.

Esta decisão substitui a regra de LP que estava no índice das decisões (seção Contrato e aceite, que remetia ao guia `landing-page`) e o próprio guia apagado, que era onde as regras de protótipo, briefing, Stitch e aceite moravam. Não havia decisão numerada de LP neste pacote para revogar.
