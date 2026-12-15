---
name: estruturacao-estrategica
description: 'Conduz a EE Normal e Pocket da Trieme. Use para começar a EE, consultar andamento, preparar a etapa seguinte ou entender o método. Para uma EE nova, oriente /ee-trieme:novo-cliente <Nome>.'
argument-hint: "[cliente]"
model: sonnet
---

# Estruturação Estratégica · maestro

Descobre a etapa pela ficha, confere o que bloqueia e chama o guia da etapa. Arquivos deste guia: `${CLAUDE_PLUGIN_ROOT}/skills/estruturacao-estrategica/` (`base-de-todo-encontro.md`, `rotina-pos-encontro.md` e `esqueleto/`). Padrões e glossário: `${CLAUDE_PLUGIN_ROOT}/padrao/`. Por que cada regra existe: `${CLAUDE_PLUGIN_ROOT}/docs/decisoes/`.

## Racional
A EE é um diagnóstico de dores e travas que termina em plano. A Normal segue o quadro de cinco encontros abaixo. A Pocket concentra mercado, oferta, escopo de LP, acompanhamento e resumo executivo no calendário contratado. A matriz assinada define o que será entregue em ambas.

| # | Encontro | Pergunta que responde | Sai com |
|---|---|---|---|
| 1 | Kickoff | O que dói, o que já sabemos e o que falta saber? | Dados mínimos com classe (B13), critério de sucesso nas palavras do cliente, seção Meta, condições e efeitos indesejados, Registro do Kickoff |
| 2 | Pesquisa de Mercado | O mercado comporta a meta? Contra quem e para quem? | Mercado, concorrência, ICP, posicionamento na tela 04 com origem e estado da evidência e Próximos passos |
| 3 | Diagnóstico de Marketing | Os canais atraem e medem? Onde investir primeiro? | Auditoria por frente, cenários sustentados ou teste com limite e condição, maturidade decidida na ficha e Próximos passos |
| 4 | Diagnóstico Comercial | O comercial converte a demanda? Onde perde? | Cliente oculto, funil, CRM, Horizontes e Próximos passos |
| 5 | Planejamento Estratégico + Entregáveis | Qual restrição a evidência sustenta e como atacá-la? | Restrição sustentada ou hipótese de trabalho com teste decisivo e condição de revisão, Mapa de Ações, entregáveis e decisão sobre o Executar |

## O que o maestro faz
1. Identifique o cliente pela mensagem ou pelo índice `EE/Clientes/Clientes.md`. Para começar uma EE nova, pergunte “Qual é a modalidade desta EE: Pocket ou Normal?”. Confirme a modalidade indicada se o pedido já a trouxer e conduza o cadastro por `/ee-trieme:novo-cliente <Nome>`. Sem instalação, oriente `/ee-trieme:instalar`.
2. Aplique [Modalidade e comandos diretos](modalidade.md). Para andamento, leia cabeçalho, Status e Pendências. Na Pocket, passe ao guia `ee-pocket` e encerre este roteiro. Os passos abaixo valem para a Normal. Consulte a seção Landing page para a decisão de escopo.
3. Confere os dados "Bloqueia" de Dados mínimos que alimentam a etapa (B13). Pendência vencida só bloqueia quando sua ausência impede esta atividade; diga qual é, quem responde e até quando. Dependência de foto ou MCP da LP não impede preparar ou realizar a S4.
4. Sem bloqueio da semana, chama o guia da etapa com o nome do cliente. O maestro mantém a leitura curta de Status e LP; cada guia da etapa consulta as seções pertinentes da ficha, incluindo Direcionamento, Restrição, Pontos, soluções e estrutura, Decisões por encontro e Contexto do consultor quando alimentarem o trabalho. Entre S3 concluída e S4, decisão LP ausente vai ao passo 1 de `/ee-trieme:landing-page <Nome>` para conferir contrato e perguntar ao consultor. LP confirmada e ainda em insumos/preparo segue ao mesmo guia para a primeira versão. Depois retorna à S4. Pendência da LP não bloqueia o encontro; se a dependência continua sem mudança, informa a pendência e segue, sem repetir a tentativa.
5. Para "como está" e "o que falta", responde em até 5 linhas com Status, resumo da LP quando aplicável e Pendências, sem chamar produção. Pedido explícito de LP segue ao seu guia, que confere o contrato.

| Passo aberto na Status | Guia | Pronto quando |
|---|---|---|
| Passagem da venda | `/ee-trieme:passagem-venda` | Formulário conferido contra contrato e call; seção Contrato preenchida |
| Pré-Kickoff | `/ee-trieme:kick-off` | Matriz com visto do gestor; diferença de prazo formalizada; formulário de 48 h enviado; nota de preparo e deck prontos; verificador sem erro |
| Kickoff realizado e Pós-Kickoff | `/ee-trieme:kick-off` (passo 6 para o pós) | Portão B13 cumprido; % confirmado e % com pendência na ficha; Registro, dados mínimos e mensagem prontos |
| Semana 2 | `/ee-trieme:pesquisa-mercado` | HTML e DOCX com o checklist B12; ensaio e avaliador feitos e cada ajuste e corte decidido; mensagem pronta; ficha atualizada |
| Semana 3 | `/ee-trieme:diagnostico-marketing` | Idem. Consultor decide a maturidade e registra na ficha, com forecast sustentado ou teste com limite de gasto e condição de avanço |
| Semana 4 | `/ee-trieme:diagnostico-comercial` | Idem, com Horizontes confirmados |
| Entregáveis de criação produzidos e revisados | `/ee-trieme:plano-final` | Cada item de criação com arquivo em `Entregaveis/` e status real; LP retomada do módulo próprio |
| Mesa com o cliente na cabeceira (entre as Semanas 4 e 5) | `/ee-trieme:mesa-cliente <Nome>` | Ata de até 30 linhas no registro interno; consultor decidiu cada ajuste e cada divergência |
| Semana 5 | `/ee-trieme:plano-final` | HTML e DOCX com B12, ajustes da mesa, ensaio e cortes decididos, restrição sustentada ou hipótese com teste decisivo e condição de revisão, links dos entregáveis e mensagem |
| Encerramento | `/ee-trieme:encerramento <Nome>` | Matriz toda "enviado" com data e evidência; "EE concluída em dd/mm". Handoff só com Executar contratado. Conversão no dia 31: só lembrete, o gestor registra |

## O ciclo de cada semana
Ler (base, esqueleto, as seções da ficha que o guia pede e os insumos novos) · perguntar uma vez, com a resposta recomendada · produzir pelo molde e pelos scripts · revisar numa rodada (ensaio e, nas Semanas 2 a 4, avaliador) · conferir uma vez no fim · o consultor decide e envia · depois da reunião, a rotina pós-encontro. Os passos com comandos estão no guia de cada etapa.

Na Semana 2, a rodada de perguntas vem depois da coleta. Nas Semanas 3 a 5, o tamanho de mercado é o do recorte confirmado na Semana 2, lido de Números-fonte.

**Uma conversa por semana.** A conversa longa custa a cada resposta (no primeiro teste real, uma conversa só chegou a 390 mil tokens por resposta). Ao fechar cada semana, termine a resposta com este aviso: "Semana N fechada. Abra uma conversa nova (`/clear`) antes da próxima: a ficha guarda tudo o que a próxima semana precisa."

**Modelo dos agentes.** Os guias passam `model: "sonnet"` por padrão, porque o parâmetro da chamada vale mais que o do arquivo do agente. Na Semana 2, o `analista-mercado`, o `analista-decisao` e o `avaliador-pesquisa` interpretam as evidências, cruzam as leituras e testam a sustentação do deck. Nas Semanas 3 e 4, o `analista-diagnostico`, o `analista-estrategia`, o `redator-deck`, o `avaliador-marketing` e o `avaliador-comercial` leem as evidências por lente, respondem às perguntas de decisão da semana, escrevem o conteúdo do deck e testam a sustentação dele. A cabeceira da mesa e o `designer-lp-stitch` julgam a qualidade do plano e do visual. Os guias chamam esses dez agentes sem passar `model`. Cada um roda no `opus` definido no próprio arquivo.

**Os três degraus.** Quem pensa, quem monta e quem calcula estão em [tres-degraus.md](tres-degraus.md). Nas Semanas 2, 3 e 4, a conversa principal rege: o `redator-deck` escreve o conteúdo do deck e o `montador-deck`, em `sonnet`, gera e confere. Chame os dois sem passar `model`. A Semana 5 segue o próprio guia.

Ficam com o consultor: enviar qualquer material, toda ação com o cliente, decidir a trava e a restrição principal, aprovar mudança de guia (curador). Os gatilhos do pacote (painel ao abrir a sessão, verificação ao gravar um HTML, lembrete da ficha e medição de uso ao fim da tarefa) rodam sozinhos; aviso de gatilho se trata antes de seguir. Gasto de tokens e tempo por etapa: `/ee-trieme:uso-tokens` e `/ee-trieme:tempo-etapas`. Relatório completo para a banca, com CSV: `python "${CLAUDE_PLUGIN_ROOT}/scripts/relatorio_uso.py" "<pasta EE>"`.

## Hierarquia
Base > esqueleto da semana > guia da etapa > padrões > referências visuais neutras, que orientam apenas o layout; nas Semanas 3 a 5 o layout vem do molde (`moldes/`). Divergência entre arquivos: vale o de cima, e o consultor avisa o curador, que corrige no pacote. Ninguém grava dentro da pasta do pacote.

Essa hierarquia governa as duas modalidades. Use o esqueleto e o guia da modalidade escolhida. A matriz do contrato governa o escopo e os prazos. A LP segue seu guia de peça, a régua de evidência e a identidade do cliente.

## Cliente em curso quando o padrão muda
A entrega em preparo segue na versão em que começou; a nova vale a partir da seguinte. A ficha pode ser atualizada a qualquer momento. Regras de conteúdo entram na próxima semana ainda não produzida. Pastas, nomes e instalação mudam só entre clientes.
