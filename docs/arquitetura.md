# Arquitetura do pacote

`ee-trieme` é um plugin do Claude Code para guiar a execução da Estruturação Estratégica (EE). Os arquivos do plugin descrevem o método; os arquivos de cada projeto ficam na pasta de trabalho do consultor.

## Camadas

| Camada | Responsabilidade |
|---|---|
| `.claude-plugin/` | Identidade do marketplace e configuração do plugin. |
| `skills/` | Fluxos acionados por comando, incluindo instalação, encontros, pesquisa, diagnóstico e entregáveis. |
| `agents/` | Papéis especializados chamados pelos fluxos quando aplicável. |
| `padrao/` | Regras estáveis de método, escrita, análise e apresentação. |
| `modelos/` | Arquivos limpos que o instalador usa para iniciar uma pasta de trabalho. |
| `moldes/` | Estrutura de HTML para decks e scripts de preenchimento. |
| `scripts/` | Operações determinísticas de leitura, validação, geração e conversão. |
| `docs/` | Contexto arquitetural e razões técnicas resumidas. |

## Fluxo de trabalho

O consultor instala o plugin no escopo de usuário e abre uma pasta de trabalho no Claude Code. `/ee-trieme:instalar` prepara nela a estrutura `EE/`, com instruções locais, índice de clientes e configurações. Os comandos seguintes leem as fontes e decisões pertinentes ao projeto, produzem arquivos na pasta de trabalho e usam os scripts para validar formatos ou artefatos.

O cadastro persiste `modalidade_ee` na ficha. O maestro e os comandos produtivos consultam essa escolha antes de selecionar etapa e validador. As etapas Normal seguem os esquemas de semana. A Pocket guarda revisões em `Pocket/_fonte/` e publica localmente o resumo em `Pocket/Entregaveis/` após a preparação. O aceite corresponde à revisão conferida, e o consultor confirma o envio. Os identificadores de etapa Pocket também orientam o painel e a medição.

Na pesquisa, `scripts/dados_publicos.py` registra consultas oficiais com as provas, e `scripts/pesquisa_camadas.py` reúne as saídas e gera o placar de cobertura da Semana 2.

Após a coleta da Semana 2, `pesquisa_camadas.py leituras` prepara fatias dos dados por especialidade e indica quais ajudam a responder a cada pergunta de decisão. Os analistas de mercado leem todas as fatias com dados. O analista de decisão cruza as leituras disponíveis para responder às perguntas. Ambos trabalham com arquivos locais. O guia confere as provas, usa `calcular.py` para as contas, escreve o deck e registra o destino dos achados em `leituras/uso.md`. [Decisão sobre a camada de leitura](decisoes/0052-leituras-antes-do-deck.md)

O plugin é tratado como material de referência. Arquivos específicos de clientes, credenciais e configurações locais ficam fora do plugin. Cada recomendação deve distinguir fatos fornecidos, fontes externas, estimativas, hipóteses e lacunas; um exemplo de documentação nunca é evidência para um projeto.

## Autoridade e precedência

Para encontros e decks, a base comum define as regras transversais; o esqueleto define sequência e escopo da semana; o guia da etapa conduz a execução; os padrões definem critérios reutilizáveis. Moldes e referências visuais orientam a forma, sem fornecer conteúdo de cliente. Se documentos divergirem, aplica-se a hierarquia declarada em `skills/estruturacao-estrategica/SKILL.md`, e a divergência deve ser registrada para correção do pacote.

A landing page é feita pelo time criativo da agência, fora do plugin, a partir dos decks da EE; a matriz contratual só registra o item e o status informado. Na Pocket, o plugin confere a página que o cliente já tem ([decisão 0055](decisoes/0055-landing-page-com-o-time-criativo.md)).

## Limites

O plugin orienta o trabalho e valida artefatos locais; não substitui decisão do consultor, aprovação do cliente, fonte primária, contrato ou configuração de acesso a serviços externos. Integrações opcionais dependem da ferramenta e da conta configuradas no ambiente de trabalho.
