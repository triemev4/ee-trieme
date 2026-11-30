---
cliente: "{{NOME}}"
etapa: Pasta criada
proxima_data: a confirmar
formato: a confirmar
modalidade_ee: {{MODALIDADE_EE}}
setor: a confirmar
maturidade: a confirmar
decisor: a confirmar
nda: não informado
versao_pacote: "{{VERSAO_PACOTE}}"
---

# {{NOME}}

<!--
Ficha do cliente: única fonte de contrato, dados, números, meta e status. Uso interno, nunca vai ao cliente.
Medição e ensaios com o cliente simulado ficam fora da ficha, em `_ensaios-internos/registro.md` (modelo: `modelos/registro-interno.md`).
Preencha na ordem das seções. Pessoas por função (nome só na Nota de preparo).
Campo sem resposta recebe "pendente · dono · data", nunca um valor presumido.
formato = E-commerce, PDV ou Inside Sales (primário; secundário, se houver, após "+"). modalidade_ee = pocket ou normal, confirmada no cadastro. nda = não informado, solicitado ou assinado. setor = o mesmo nome da pasta em `base/<setor>/` (ex.: saude-b2g), ou um nome novo para o curador.
O cadastro Pocket aplica as seções de `skills/ee-pocket/references/ficha-pocket.md` antes de gravar o arquivo.
-->

## Status

<!-- Marque cada passo com a data. O primeiro passo aberto é o próximo; o guia-mãe e o painel leem esta seção. -->

- [x] Pasta do cliente criada · {{DATA}}
- [ ] Passagem da venda conferida (portão do Kickoff) · data:
- [ ] Pré-Kickoff: diferença de prazo formalizada por escrito, formulário de 48 h, nota de preparo, deck · data:
- [ ] Kickoff realizado · data:
- [ ] Pós-Kickoff: Registro, Dados mínimos fechados, Meta e efeitos, mensagem enviada · data:
- [ ] Semana 2 · Pesquisa de Mercado realizada e mensagem enviada · data:
- [ ] Cliente oculto iniciado após Semana 2 · data: · concorrentes e protocolo:
- [ ] Semana 3 · Diagnóstico de Marketing realizado e mensagem enviada · data:
- [ ] Semana 4 · Diagnóstico Comercial realizado e mensagem enviada · data:
- [ ] Entregáveis de criação produzidos e revisados · data:
- [ ] Mesa com o cliente na cabeceira feita e ajustes decididos · data:
- [ ] Semana 5 · Planejamento Estratégico + Entregáveis realizada e mensagem enviada · data:
- [ ] Encerramento (ou Handoff, se houver Executar) · data:
- [ ] Conversão registrada no dia 31 · data:

## Contrato

<!--
Origem: formulário do closer (/ee-trieme:passagem-venda). Só os itens que estão no contrato; o que está fora não é produzido.
Status do item: a fazer · em produção · revisado · enviado em dd/mm · aprovado em dd/mm · pendente (só pendência do cliente: a célula traz o dono do lado do cliente, as datas dos 2 pedidos, a limitação dita ao cliente em dd/mm e o que a versão limitada não cobre; condições em `skills/estruturacao-estrategica/esqueleto/encerramento.md`).
Esta seção impressa é o "combinado" mostrado ao cliente no Kickoff.
-->

Origem: formulário do closer em dd/mm · ou "preenchido pelo consultor". Conferido contra o contrato e a transcrição em: dd/mm. Visto do gestor: dd/mm.

| Item do contrato | Semana do contrato | Semana da EE | Peça ou briefing | Responsável | Revisor | Data-limite | Status |
|---|---|---|---|---|---|---|---|
| Formulário de diagnóstico em 48 h | Início | Pré-Kickoff | · | Cliente | Consultor | | a fazer |
| Descoberta do Negócio e Pesquisa de Mercado | 1 | Kickoff + Pesquisa de Mercado | · | Consultor | | | a fazer |
| Diagnóstico Digital e Posicionamento Estratégico | 2 | Diagnóstico de Marketing | · | Consultor | | | a fazer |
| Estrutura da Operação de Vendas | 3 | Diagnóstico Comercial | · | Consultor | | | a fazer |
| Identidade de Comunicação e Plano de Mídia | 4 | Planejamento Estratégico + Entregáveis | · | Consultor | | | a fazer |
| Relatório Estratégico do Negócio | 4 | DOCX da Semana 5 | Peça | Consultor | | | a fazer |
| 3 criativos para anúncios | 4 | Produzidos entre as Semanas 4 e 5 | | Consultor | | | a fazer |
| Landing Page (se contratada): protótipo ou briefing, conforme o contrato | 4 | Protótipo entre S3 e S4; validação S4; entrega S5 | | Consultor | | | a fazer |
| Manual de Copy | 4 | Idem | | Consultor | | | a fazer |
| Manual de Identidade Visual | 4 | Idem | | Consultor | | | a fazer |
| Plano de Ação | 4 | Mapa de Ações da Semana 5 | Peça | Consultor | | | a fazer |
| Forecast de 6 meses de mídia | 4 | Tela da Semana 3 + "Investimento e projeção" da Semana 5 | Peça | Consultor | | | a fazer |

Correspondência EE 3.0 Inside Sales (dita no Kickoff; contrato de outro produto troca as linhas pela do contrato):

| Semana do contrato | Semana da EE |
|---|---|
| 1 · Descoberta do Negócio e Pesquisa de Mercado | Kickoff + Pesquisa de Mercado |
| 2 · Diagnóstico Digital e Posicionamento Estratégico | Diagnóstico de Marketing |
| 3 · Estrutura da Operação de Vendas | Diagnóstico Comercial |
| 4 · Identidade de Comunicação e Plano de Mídia | Planejamento Estratégico + Entregáveis (criação produzida entre as Semanas 4 e 5) |

### Promessas da venda

<!-- Promessa fora do contrato, com o tempo na gravação. Só vira pergunta ao cliente depois de o closer confirmar. -->

| Promessa | Tempo na gravação | Confirmada pelo closer em | Tratamento | Dono | Data |
|---|---|---|---|---|---|
| | | | | | |

### Prazo e calendário

<!-- Diferença entre a data final contratual e o calendário: formalizada por escrito com o cliente antes da Semana 2 (base B10). Sem isso, a Semana 2 não é agendada. -->

- Assinatura: dd/mm/aaaa · Data final contratual: dd/mm/aaaa · Encontros: 5 (4 só com contrato de 4 semanas sem extensão)
- Diferença entre prazo e calendário: nenhuma · ou dd dias, formalizada em dd/mm (forma: ; entregáveis e critério de aceite anexados: sim ou não)
- Formulário de diagnóstico de 48 h: enviado em dd/mm · recebido em dd/mm

| Encontro | Data prevista | Data real |
|---|---|---|
| Kickoff | | |
| Pesquisa de Mercado | | |
| Diagnóstico de Marketing | | |
| Diagnóstico Comercial | | |
| Planejamento Estratégico + Entregáveis | | |

## Landing page

<!-- Resumo operacional opcional. A matriz continua dona do escopo e do status de entrega. Ausência desta seção em ficha antiga significa decisão não registrada. Não acrescentar checkbox obrigatório à Status. Método: skills/landing-page/SKILL.md. -->

- Decisão do consultor: não registrada · data: · origem/linha da matriz:
- Fase interna: decisão pendente
- Pasta de trabalho: 5. Planejamento Estratégico + Entregáveis/_fonte/landing-page/
- Próximo passo e dependência: · responsável: · data:
- Validação comercial S4: não realizada · referência às decisões:
- Revisão conferida: caminho do comprovante · SHA-256:
- Decisão do consultor sobre esta revisão: não registrada · data: · SHA-256 aprovado:

## Dados mínimos

<!--
Classe: Bloqueia, Limita ou Não se aplica (regra e portão: base B13). Valor, fonte com o tempo na gravação, ou "pendente · dono · data".
Classes iguais às da tabela do esqueleto da Semana 1. Dado que não existe no formato fica "Não se aplica" com o motivo.
Apague as linhas dos formatos que não valem.
-->

| Formato | Dado | Classe | Valor | Fonte e tempo na gravação | Pendência (dono · data) |
|---|---|---|---|---|---|
| Todos | Quem decide e quem influencia (função) | Limita | | | |
| Todos | Foco de mercado (B2B, B2C ou B2G) e um nível | Bloqueia | | | |
| Todos | Meta de 12 meses em número (R$ ou contratos), ou carteira com estágio | Bloqueia | | | |
| Todos | Receita dos últimos 12 meses, ou "sem histórico" com o que existe | Limita | | | |
| Todos | Preço e unidade de venda | Bloqueia | | | |
| Todos | Carteira ou funil de oportunidades com estágio | Limita | | | |
| Todos | Conversão observada (reuniões para fechamentos), ou "não medida" | Limita | | | |
| Todos | Ciclo e orçamento de quem compra | Limita | | | |
| Todos | Equipe e papéis | Limita | | | |
| Todos | Verba mínima e máxima de mídia | Limita | | | |
| Todos | Dependência do dono; evento crítico em 90 dias | Limita | | | |
| Todos | Acessos às contas concedidos, ou data | Bloqueia | | | |
| Todos | Exportação de 90 dias de mídia | Limita | | | |
| Inside Sales | Tempo de resposta ao primeiro contato | Limita | | | |
| Inside Sales | Volume de contatos por mês e origem | Limita | | | |
| Inside Sales | Objeções principais com a resposta atual | Limita | | | |
| Inside Sales | Pedidos por mês | Não se aplica | · | Inside Sales não tem pedido | · |
| E-commerce | Pedidos por mês e ticket | Limita | | | |
| E-commerce | Conversão do site por etapa | Limita | | | |
| E-commerce | Margem por categoria e plataforma | Limita | | | |
| E-commerce | Raio de atendimento | Não se aplica | · | E-commerce não tem raio | · |
| PDV | Unidades e fluxo por unidade | Limita | | | |
| PDV | Base de clientes identificados e recompra | Limita | | | |
| PDV | Raio de atendimento | Limita | | | |

Portão (registrar no fim do Kickoff; atualizar quando uma pendência fechar): registrado em dd/mm · aplicáveis: · confirmados: · com pendência: · % confirmado: · % com pendência:

## Números-fonte

<!--
Toda alteração de número começa aqui; o deck vem depois (base B2). Um id por dado (N01, N02...).
Situação: vigente ou substituído (o substituído fica na linha, nunca é apagado).
Decisivo = sim para o que entra na trava, no SOM, no forecast e no Mapa de Ações. Usado em: semana e tela.
Valor sem dono e sem fonte datada não entra.
Conta (soma, percentual, TAM, SAM, SOM, forecast, funil, custo por resultado) não se faz de cabeça: `scripts/calcular.py` escreve a linha, com a fórmula e a origem na coluna de fonte.
-->

| id | dado | valor | unidade | período | dono do número | fonte e data | situação | decisivo | usado em |
|---|---|---|---|---|---|---|---|---|---|
| N01 | | | | | | | vigente | | |

## Meta, condições e efeitos indesejados

<!-- Alimenta a restrição principal da Semana 5. Fonte de cada item entre parênteses, com tempo na gravação. Leitura da V4 vem marcada como tal. -->

**Meta principal, nas palavras do cliente:** (sem número: "não declarada" e a pergunta para a Semana 2; número recebido cita o id da seção Números-fonte)

### Meta ao longo

Registre como a meta e seus critérios evoluem entre encontros. Separe fala do cliente, leitura do consultor, evidência e decisão; atualização não apaga o registro anterior. Números entram primeiro em Números-fonte e são referenciados pelo ID.

| Encontro/data | Meta ou critério vigente | Fala ou evidência (fonte/ID) | Leitura do consultor | O que mudou e por quê | Próxima validação |
|---|---|---|---|---|---|
| Kickoff · | | | | | |

**Critério de sucesso, nas palavras do cliente:** (fonte e tempo na gravação; de acordo do cliente em dd/mm)

**Condições necessárias** (6 a 8: o que precisa ser verdade para a meta)

| # | Condição | Fonte | Semana que trata |
|---|---|---|---|
| 1 | | | |

**Efeitos indesejados** (8 a 10: sintomas de hoje, no presente)

| # | Efeito indesejado | Fonte | Semana que trata |
|---|---|---|---|
| 1 | | | |

## Direcionamento

<!-- Fio condutor do cliente: resumo vigente e trilha de mudanças. Fato do cliente e leitura do consultor têm autoria explícita. Cada afirmação decisiva aponta fonte ou número; hipótese recebe condição de revisão. -->

### Fio vigente

| Tema | Registro vigente | Origem (cliente/consultor) | Fonte ou ID | Situação | Condição para revisar |
|---|---|---|---|---|---|
| Modelo do negócio em uma linha | | | | proposta | |
| Objetivo do marketing | | | | proposta | |
| Comprador procura ativamente esta oferta? | sim · não · não conhecido; evidência e fonte: | | | proposta | |
| Fala sobre volume ou qualidade: | literal: | cliente | fonte/data: | proposta | |
| Conta numérica da meta | valor calculado, unidade e período: | | ID/fórmula em Números-fonte: | proposta | |
| Oferta e posicionamento | | | | proposta | |
| Crescimento e capacidade | | | | proposta | |
| Fora desta fase | fala literal do cliente: | cliente | fonte/data: | proposta | |

### Marketing e frentes

**Modo do marketing:** volume | conta | combinado | a verificar · motivo e evidência:

| Frente | Público | Função | Abordagem | Evento de conversão | Destino | Limite operacional |
|---|---|---|---|---|---|---|
| | | | | | | |

### Histórico do Fio

| Data/encontro | Formulação anterior ou mudança | Por que mudou | Origem | Fonte/ID | Situação | Substituído por (ID ou decisão) | Proveniência |
|---|---|---|---|---|---|---|---|
| | | | | | proposta | | |

## Restrição

<!-- A restrição pode permanecer como hipótese de trabalho se a evidência ainda não fecha a causa. Não confunda trava de encontro com restrição principal. Proveniência reconstituída é fonte do registro, não situação estratégica. -->

| Campo | Registro |
|---|---|
| ID estável | R-K1 · R-M1 · R-MK1 · R-C1 · R-PL1 (etapa + contador; não renumerar) |
| Formulação vigente | |
| Situação | proposta · validada · em execução · substituída · descartada |
| Origem e mecanismo causal | |
| Evidência favorável (fonte/ID) | |
| Evidência contrária ou limite | |
| Alternativa considerada | |
| Teste decisivo / leitura do dobro | sim · não · inconclusivo; evidência e fonte: |
| Capacidade atual / corda | capacidade, limite ou dado a medir; fonte/data: |
| Próxima restrição | causa seguinte provável ou "a verificar"; evidência: |
| Decisão provisória que permite agir | |
| Condição ou marco para revisar | |
| Última mudança | data/encontro · o que mudou · por que · fonte/ID |
| Substitui / substituída por | ID da restrição anterior / ID que assume |
| Proveniência | contemporânea · reconstituída de (fonte e data) |

### Histórico da restrição

| Data/encontro | Mudança e razão | Fonte/ID | Situação | Substitui | Substituída por | Proveniência |
|---|---|---|---|---|---|---|
| | | | proposta | | | contemporânea |

## Pontos, soluções e estrutura

<!-- Registro PSE vivo. ID estável = tipo + etapa + contador, por exemplo P-M1, S-MK2, E-C3. K=Kickoff; M=Mercado/S2; MK=Marketing/S3; C=Comercial/S4; PL=Planejamento/S5. Não renumere. Situação: proposta, validada, em execução, substituída ou descartada. Reconstituído é proveniência, não situação. Preserve a linha anterior e ligue cada Ponto à Solução, à Estrutura e à Restrição (R-ID) correspondente. -->

| ID | Encontro | Tipo | Ponto, solução ou elemento de estrutura | Liga-se a (P/S/E/R-ID) | Fonte/ID | Situação | Substitui | Substituído por | Próxima ação/condição | Proveniência |
|---|---|---|---|---|---|---|---|---|---|---|
| P-M1 | Mercado · S2 | P | | R-M1 | | proposta | | | | contemporânea |
| S-MK2 | Marketing · S3 | S | | P-M1 · R-M1 | | proposta | | | | contemporânea |
| E-C3 | Comercial · S4 | E | | S-MK2 · R-M1 | | proposta | | | | contemporânea |

## Decisões por encontro

<!-- Separe o que o cliente decidiu do que o consultor recomenda ou decide operacionalmente. Histórico preservado; o resumo vigente aponta os IDs que comandam o trabalho. -->

### Resumo vigente

| Encontro/tema | Decisão vigente | Autor (cliente/consultor) | ID | Situação | Substitui | Condição de revisão | Proveniência |
|---|---|---|---|---|---|---|---|
| Kickoff | | | D-K1 | proposta | | | contemporânea |

### Histórico

| Data/encontro | Decisão ou recomendação | Autor | Evidência/fonte | Situação | Substituída por | Proveniência |
|---|---|---|---|---|---|---|
| | | | | proposta | | contemporânea |

## Contexto do consultor

<!-- Informação operacional interna. Não confundir com fatos declarados pelo cliente nem com decisões do cliente. GrowthClass pode ser anotada quando constar da venda; use-a para evitar repetir perguntas já respondidas. -->

| Tema | Contexto ou hipótese do consultor | Origem/fonte e data | Estado (fato, hipótese, pendente) | Efeito na condução/pergunta restante |
|---|---|---|---|---|
| GrowthClass | | | | |
| Qualidade e volume desejados | | | | |
| Orçamento de mídia | | | | |
| Crescimento e capacidade | | | | |

## Persona do cliente

<!--
Quem simula o cliente lê só esta seção (ensaio e mesa: `padrao/rubrica-cliente.md`). Até 40 linhas.
Só o que o cliente disse ou fez, com a fonte em cada linha (encontro e minuto). Sem suposição do que ele pensaria.
Semeada pela call de venda no pré-Kickoff, montada depois do Kickoff, atualizada na rotina pós-encontro.
O consultor corrige quando quiser; vale a partir do próximo ensaio. Nunca vai para a base de conhecimento.
-->

| Campo | Conteúdo | Fonte |
|---|---|---|
| Decisor e influenciadores | Função, papel na decisão e perfil (Analítico, Comunicador, Executor, Planejador) pelo Mapa de Pessoas; perfil só com evidência | |
| Critério de sucesso | Nas palavras do cliente | fala e minuto |
| Dores (até 5) | Literais | fala e minuto |
| Objeções e dúvidas já ditas | Literais | fala e minuto |
| Vocabulário | Termos que usa e termos que não domina | exemplo da transcrição |
| Validações e ressalvas | O que aceitou e o que contestou, por encontro | encontro e minuto |
| Cuidados de tom | Só o necessário para conduzir, sem detalhe pessoal | |

## Glossário

<!-- 5 a 7 termos, aplicados antes de ler cada transcrição. Termo do mercado do cliente mora aqui, nunca no deck. -->

| Grafia na transcrição | Termo correto | Observação |
|---|---|---|
| | | |

## Pendências

<!-- Toda pendência com dono e data, do cliente ou do consultor. Diga o que não será concluído sem ela. -->

| Pendência | O que não será concluído sem ela | Dono | Data | Situação |
|---|---|---|---|---|
| | | | | |

### Encerramento

<!-- Status final: "EE concluída em dd/mm". Pergunta ao curador: o que muda no padrão? -->
