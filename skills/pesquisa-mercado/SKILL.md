---
name: pesquisa-mercado
description: "Use quando o consultor pedir a Semana 2 da Estruturação Estratégica, a Pesquisa de Mercado de um cliente. Use quando pedir análise de mercado, TAM, SAM e SOM, concorrentes, SWOT, ICP ou PUV. Use quando trouxer a transcrição ou o retorno da Pesquisa de Mercado para registrar."
model: sonnet
argument-hint: "[Nome do cliente]"
---

# Pesquisa de Mercado · Semana 2

Antes de preparar material, aplique [Modalidade e comandos diretos](../estruturacao-estrategica/modalidade.md) com o comando `pesquisa-mercado`.

Sem o nome, pergunte. `<cliente>` = `EE/Clientes/<N>. <Nome>`; `<slug>` = o nome em minúsculas, sem acento, com hífens; `<semana>` = `<cliente>/2. Pesquisa de Mercado`. O que vai em cada tela está no esqueleto da semana; aqui ficam os passos e os comandos.

**O que a semana entrega:** um deck que defende uma ideia central sobre o mercado do cliente, com números que abrem na fonte, escrito para um dono de negócio que não é de marketing.

## 1. Ler
- `${CLAUDE_PLUGIN_ROOT}/skills/estruturacao-estrategica/base-de-todo-encontro.md` e `${CLAUDE_PLUGIN_ROOT}/skills/estruturacao-estrategica/esqueleto/semana-2-pesquisa-mercado.md`.
- Da ficha, só o que a semana usa:
  ```
  python "${CLAUDE_PLUGIN_ROOT}/scripts/ler_ficha.py" "<cliente>/<Nome>.md" --cabecalho --secoes "Status, Dados mínimos, Números-fonte, Meta, Persona, Direcionamento, Restrição, Pontos, Decisões por encontro, Contexto do consultor" --obrigatorias "Status, Dados mínimos, Números-fonte"
  ```
- Os insumos, pelo índice. Rode a extração, leia `_texto/indice.md` e, do Kickoff, o `indice.md` dos blocos e só os blocos de dor, comprador, concorrência, preço e objeção:
  ```
  python "${CLAUDE_PLUGIN_ROOT}/scripts/extrair_insumos.py" "<cliente>/0. Inputs e Transcrições"
  ```
- `${CLAUDE_PLUGIN_ROOT}/base/<setor>/fontes.md`, se existir. Sob demanda, desta pasta: `fontes.md`, `adaptacao_modelos.md`, `indice-docx.md`.
- Os documentos do próprio cliente quem lê é o agente das provas (passo 2), e as páginas da web, o pesquisador (passo 4). Este guia já traz o que você precisa dos agentes e dos geradores.
- **Portões.** Sem ficha: chame `/ee-trieme:novo-cliente` e pare. Foco de mercado com nível em aberto bloqueia a semana (B13): diga e pare. Seção obrigatória ausente ou ambígua é erro de ficha. Meta legitimamente desconhecida não bloqueia: estime SOM apenas com base suficiente; sem ela, registre a verificação necessária e deixe a comparação pendente.

Leia primeiro o estado vigente e as decisões substituídas. O histórico explica o caminho, sem restaurar uma recomendação antiga. **Pronto quando:** você sabe o foco/nível, a meta ou sua ausência, o preço, os papéis na compra e as decisões ainda vigentes.

## 2. Provas do cliente, num agente
Chame a ferramenta Agent (`general-purpose`, `model: "sonnet"`) com a pasta `_texto`, a lista dos documentos do próprio cliente tirada do `indice.md` (propostas, apresentação, plano de negócios, casos, contrato), os blocos do Kickoff que você abriu, o caminho de `<semana>/_fonte/provas-cliente.md` e este pedido:

> Leia os documentos e os blocos. Em `provas-cliente.md`, seção `## Provas do cliente`, grave uma linha por fato ou número que pode provar algo sobre o cliente:
> `| # | Fato ou número | Unidade e período | Tipo | Origem | O que pode provar | Decisiva | Destino |`
> - Tipo: observado, estimativa ou promessa. Número de proposta do cliente costuma ser estimativa ou promessa.
> - Origem: arquivo e página de `_texto`, ou a reunião e o minuto ("K 01:12:18"). Entram também as falas do Kickoff que provam algo: a objeção do comprador e a resposta do cliente; como o comprador faz hoje o trabalho que o cliente vende.
> - O que pode provar: delimite atributo, entidade, unidade, período e alcance cobertos. Fala registrada comprova a declaração; desempenho narrado sem verificação continua relato, identificado neste campo. Preserve os tipos existentes; "observado" para a fala não comprova o desempenho referido. Relatos úteis podem sustentar hipóteses e testes com origem e limites.
> - Antes de registrar divergência, leia B0 de `${CLAUDE_PLUGIN_ROOT}/skills/estruturacao-estrategica/base-de-todo-encontro.md`. Registre as duas origens e a base de comparação, ou o vínculo/contexto que falta conciliar.
> - Decisiva: "sim" quando pode sustentar a ideia central, o recorte, a PUV ou o enquadramento. Dado que a coleta ou as contas ainda vão trazer (preço de referência, tamanho do mercado) mantém o "sim".
> - Destino: em branco durante a coleta. Quem escreve o deck preenche antes de conferir. Preserve os IDs existentes.
> - Registre mudanças em `## Reclassificações`, colunas `ID | Estado anterior | Estado novo | Motivo`. Todo rebaixamento tem motivo e o histórico leva ao estado final da tabela. OCR sem conferência mantém esse motivo.
> - Sem prova disponível, mantenha a tabela com cabeçalho e declare `Sem provas: <motivo>`; isso exige revisão. Arquivo ausente ou inválido é erro; o novo presente não pode ser substituído silenciosamente pelo antigo.

Você lê a tabela e confronta as divergências alegadas com a ficha já lida, pela B0. **Pronto quando:** cada linha tem tipo e origem; contradições têm base comparável e contextos não conciliados têm verificação pendente.

## 3. Montar a entrada da pesquisa
Leia a ficha e os blocos pertinentes do Kickoff. Grave `<semana>/_fonte/pesquisa-entrada.json` com `esquema_entrada: 1`, `tipo_comprador` (B2B, B2C ou B2G), `produto`, `locais`, `local_de_comparacao`, `consumo_final_importa`, `setor_regulado`, `cnaes_compradores`, `cnaes_concorrentes`, `concorrentes_citados`, `hipoteses` e `camadas_fora`. Use `setor` quando houver registro de fontes e `notas_por_camada` para explicar a decisão pertinente. Use `locais_de_referencia` para até 12 vizinhos, estados ou regiões cuja comparação muda uma decisão.

Resolva os códigos públicos com `dados_publicos.py localidade --buscar "<praça>"` e `cnae --buscar "<atividade>"`. Use `BR`, `REGIAO:S`, `UF:SC` ou `MUN:<código>`. Cite cada concorrente como ouvido, em `nome` e `origem` com horário. Transforme afirmações sobre mercado, comprador, preço e concorrentes em hipóteses com `id`, `afirmacao`, `origem` e `camada`. Use o assunto de mercado sem o nome do cliente. Concorrente desconhecido, praça de preço ou mercado secundário entram nas perguntas de pesquisa. Use `camadas_fora` para camada que não se aplica ao caso e informe `id` e `motivo`.

Inclua `perguntas_de_decisao`: uma a três perguntas com `id` (`Q1`, `Q2`, `Q3`), `pergunta`, `origem` (fala com horário ou campo da ficha) e `camadas` que ajudam a responder. Ligue a meta ao que o cliente acredita que a resolve ou à dúvida que ele trouxe. Por exemplo: "O que foi definido como sucesso fecha a meta? Sob quais condições?" ou "O recorte comporta a meta, ou é preciso abrir outro?". Mantenha o assunto de mercado sem nome do cliente.

**Pronto quando:** o planejador lê a entrada, com códigos, recortes e hipóteses rastreáveis.

## 4. Coletar por camada
```
python "${CLAUDE_PLUGIN_ROOT}/scripts/pesquisa_camadas.py" planejar "<semana>/_fonte/pesquisa-entrada.json" --camadas "${CLAUDE_PLUGIN_ROOT}/skills/pesquisa-mercado/camadas.json" --semana "<semana>" --plugin "${CLAUDE_PLUGIN_ROOT}" --ficha "<cliente>/<Nome>.md"
python "${CLAUDE_PLUGIN_ROOT}/scripts/pesquisa_camadas.py" juntar --semana "<semana>"
python "${CLAUDE_PLUGIN_ROOT}/scripts/pesquisa_camadas.py" placar --semana "<semana>"
```
1. Rode `planejar` e abra `<semana>/_fonte/plano-pesquisa.json`. Cada entrada de camada traz o bloco da camada, o texto `tarefa`, `saida_agente_2` e `orcamento_reserva` quando houver. Rode os comandos do plano como estão escritos, sem opções extras no `python`. Execute as receitas das camadas de script em sequência dentro da mesma camada.
2. Na mesma mensagem, chame um `ee-trieme:pesquisador-mercado` por camada de agente, com `model: "sonnet"` e o texto `tarefa` da camada. Cada um usa a sua pasta e grava a sua saída a cada item. Rode `juntar` e `placar` depois dos retornos, com o que ficou gravado quando o limite de voltas interromper a pesquisa.
3. Faça uma única segunda passada para itens obrigatórios em branco e para camadas cujo pesquisador voltou sem arquivo ou relatou comando negado. Use o orçamento que sobrou. Chame um pesquisador novo para cada camada dessa passada, sem retomar o que foi cortado. Quando a receita de uma camada de script falhar, use o `orcamento_reserva` num pesquisador. Diga quais itens faltaram, passe o bloco da camada e indique `saida_agente_2`. Inclua na tarefa: rode os comandos `python` do plano como estão escritos, um por chamada, e leia e grave com as ferramentas de arquivo. Se um comando for negado ou falhar, registre o comando e o motivo, tente uma vez na forma simples e siga com o que houver no orçamento. Grave a camada mesmo que só tenha tentativas. Rode de novo `juntar` e `placar`. Para erro que persistir, siga a decisão dos passos 9 e 10.
4. Leia o placar. Os pesquisadores leem páginas. Use nas contas os IDs da junção. Para número da web, confira o trecho achado na coleta, inclusive para dado de API. Prova fraca aguarda `conferido` pelo consultor.

**Pronto quando:** o placar identifica dados, parcelas, lacunas e tentativas de cada camada aplicável.

## 4b. Ler os dados por especialidade
```
python "${CLAUDE_PLUGIN_ROOT}/scripts/pesquisa_camadas.py" leituras --semana "<semana>"
```

Use o modelo definido no arquivo dos dois analistas e do avaliador. Faça a conferência de cada leitura, chame o analista de decisão quando houver perguntas, grave o `uso.md` quando houver leituras válidas e rode o ensaio. Se o orçamento ou outro recurso impedir uma dessas etapas ou chamadas, pare, diga ao consultor qual etapa faltou e por quê, e aguarde a decisão dele.

1. Abra `<semana>/_fonte/leituras/indice.json`. Na mesma mensagem, chame um `ee-trieme:analista-mercado` para cada especialidade listada em `especialidades`, sem passar `model`. Essa lista contém todas as que têm dado. `perguntas_de_decisao` indica quais perguntas a fatia ajuda a responder. Na tarefa passe nome, lente, caminho da fatia, ficha, entrada, provas e a saída `<semana>/_fonte/leituras/leitura-<id>.md`. Só na tarefa da especialidade `tamanho`, passe também `${CLAUDE_PLUGIN_ROOT}/skills/pesquisa-mercado/recorte-do-mercado.md` e a saída `<semana>/_fonte/recorte-mercado.json`, e peça esse arquivo além da leitura, pelas regras e no formato de `recorte-do-mercado.md`.
2. Depois dos retornos, rode `python "${CLAUDE_PLUGIN_ROOT}/scripts/pesquisa_camadas.py" leituras --semana "<semana>" --conferir "<leitura do especialista>"` para cada leitura desta execução. O comando confere os títulos e aplica o limite de 600 palavras, incluindo títulos e IDs. Confira também cada conclusão decisiva na fonte. Se a leitura exceder o limite, guarde o original com outro nome e prepare uma cópia curta com os mesmos títulos, IDs, recortes e ressalvas. Rode a conferência na cópia e grave-a em `leitura-<id>.md` quando passar. Se a leitura falhar ou a conclusão carecer de prova e houver pergunta vinculada no índice, chame o especialista mais uma vez. Registre em `<cliente>/_ensaios-internos/registro.md` a falha e a leitura ou conclusão que ficar de fora. Se houve recurso para concluir a etapa, prossiga com o material disponível.
3. Confira o recorte do mercado e gere as contas de mercado, antes do analista de decisão:
   ```
   python "${CLAUDE_PLUGIN_ROOT}/scripts/recorte_mercado.py" contas --semana "<semana>" --ficha "<cliente>/<Nome>.md"
   ```
   O comando confere `recorte-mercado.json` pelas regras de `recorte-do-mercado.md`, grava `<semana>/_fonte/recorte-mercado.resultado.json` e repõe em `contas.json` as contas marcadas com `"caminho": "recorte"`. Se o recorte for reprovado, chame o especialista de tamanho mais uma vez, com a mensagem do comando. Se falhar de novo, registre em `<cliente>/_ensaios-internos/registro.md` e siga sem recorte; o placar mostra a falta.
4. Havendo perguntas na entrada, chame `ee-trieme:analista-decisao` sem passar `model`. Passe as leituras válidas, o índice com os caminhos das fatias, a ficha, a entrada, as provas e `recorte-mercado.resultado.json`, quando existir. Indique `<semana>/_fonte/leituras/decisao.md` como saída. Se a chamada falhar com os recursos disponíveis, registre e siga com as leituras disponíveis.
5. Nos passos 5 a 9, use apenas as leituras, a decisão e os destinos conferidos nesta revisão. Se uma chamada falhar com os recursos disponíveis, registre a ausência e prossiga pelos dados. Guarde arquivos de rodada anterior com outro nome para que o placar confira os arquivos da revisão atual.
6. Nos passos 6 a 8, leia os dados pelas fatias. Para um item do placar que ficou fora delas, procure suas linhas por camada e item em `dados-pesquisa.json`. Isso inclui as linhas legadas e, quando o consumo final importa numa compra entre organizações, as de idade e renda. Confira fonte, link e trecho pelo ID na coleta. Sem fatias, consulte os dados consolidados.
7. Sempre que uma junção ou um recálculo alterar `dados-pesquisa.json`, atualize as fatias com `leituras` antes de usá-las e rode de novo o `recorte_mercado.py contas`. Reconfira as conclusões afetadas pelos dados novos e ajuste os destinos ao rever as telas. Se faltar uma leitura válida, use os dados atuais diretamente.

## 5. Perguntar uma vez
Depois da coleta, reúna numa rodada capacidade, carteira, plano de negócios e demais dados que só o cliente ou o consultor conhecem. Quando houver leituras, parta de “O que falta” e de “O que faria a recomendação mudar” em `decisao.md`. Mostre as hipóteses marcadas `contradiz`, com as duas origens comparáveis (B0). Liste as provas possivelmente decisivas de OCR com número, arquivo e página. Depois da conferência elas podem ser decisivas, com o tipo preservado. Registre o que falta na ficha, com dono e data.

Com `recorte-mercado.resultado.json`, a rodada traz uma pergunta sobre o recorte, com a resposta recomendada: em palavras simples, o que entrou no mercado, o ano e a base principal de rateio; e as premissas da conta da meta, com piso, centro e teto. Confirmado, grave em `recorte-mercado.json` `"confirmacao": {"estado": "confirmado", "data": "dd/mm/aaaa"}`. Se o consultor mudar uma escolha, corrija o arquivo, rode o `recorte_mercado.py contas` de novo e registre a decisão em Decisões por encontro, na ficha.

**Pronto quando:** cada resposta está na ficha ou tem pendência com dono e data.

## 6. Contas e escada da estimativa
Comece por “A conta que vale fazer” das leituras e “A conta” de `decisao.md`, quando existirem. Confira as parcelas nas fatias e nas provas. Use a escada para TAM, SAM e SOM em R$ e em compradores, mercado em R$ e participação.

As contas de mercado são as que o `recorte_mercado.py` gerou no passo 4b: mercado de comparação, participação e recorte por base, e o centro de cada premissa da meta. Elas já estão em `contas.json`, com `"caminho": "recorte"`; não as refaça nem as edite. Quem discordar do recorte segue `recorte-do-mercado.md`. As outras contas (fatia da meta, SOM, a conta de baixo para cima) usam como entrada os resultados do recorte, pelos ids de Números-fonte, e não as linhas de dados de novo. Se você regravar `contas.json`, rode o `recorte_mercado.py contas` do passo 4b antes do `calcular.py`: ele repõe as contas do recorte sem duplicar.

1. Use **dado direto** com fonte. Quando a conta responder a um item da camada, liste `camada.item` em `cobre`, no nível da conta. Use uma entrada com fonte, o nome dessa entrada como fórmula e a unidade de origem no resultado.
2. Componha **parcelas com fonte**, em `estimativa.degrau: 2`. Use, por exemplo, compradores vezes gasto, mercado de referência vezes peso do recorte no PIB ou população vezes gasto por pessoa. Mostre receita sobre mercado e parcela igual, que é um dividido pelo número de concorrentes.
3. Componha com **premissa proposta**, em `estimativa.degrau: 3`. Use até duas por conta. Cada entrada tem `fundamento`, `piso`, `teto` e origem `premissa: consultoria (proposta), dd/mm/aaaa`. No bloco `estimativa`, escreva `teste` e `substitui_quando`. O consultor confirma no passo 10.
4. Registre **lacuna** quando as parcelas não sustentarem a estimativa. Mostre as tentativas e o que destrava, uma vez no deck e com detalhe no DOCX.

Para mercado em R$, use dois caminhos quando houver parcelas. Na conta de cima para baixo, aplique ao mercado de comparação a participação do recorte; é a conta do recorte, já gerada. Na de baixo para cima, multiplique compradores por gasto anual por comprador e grave a conta com `"caminho": "baixo_para_cima"`; outra conta de mercado fora do recorte o placar acusa. Grave cada caminho em `contas.json`, com o mesmo item em `cobre`. Se divergirem, mostre os dois, indique o principal e justifique. O principal é o do recorte, pela base principal. Com um caminho só, informe que falta a segunda conta. O SOM usa capacidade da ficha, horizonte explícito e `cobre: []`. Compare o SOM com a fatia do SAM que representa e use a meta como referência.

Toda estimativa lista em `estimativa.cobre` os itens `camada.item` que responde. Na tela, mostre o rótulo "estimativa V4", a faixa e a conta. Nas telas que respondem a perguntas de decisão, apresente a faixa na comparação e leve a conta completa ao DOCX, como no passo 8. A estimativa orienta cenários e decisões condicionais. A prova factual vem das fontes.

```
python "${CLAUDE_PLUGIN_ROOT}/scripts/calcular.py" "<semana>/_fonte/contas.json" --ficha "<cliente>/<Nome>.md" --dados "<semana>/_fonte/dados-pesquisa.json"
python "${CLAUDE_PLUGIN_ROOT}/scripts/pesquisa_camadas.py" placar --semana "<semana>" --contas "<semana>/_fonte/contas.resultado.json"
```
Cada entrada leva valor, unidade e origem rastreável (ID da ficha, ID do dado, arquivo e página, ou premissa proposta). Fórmula usa ponto decimal, nomes de entradas, `+ - * / ( )`, `min`, `max`, `round` e `soma`. Corrija erros na entrada e copie o valor e a faixa de `contas.resultado.json`.

Leia o placar com as contas. Para cada camada com parcelas e nenhum item respondido, monte uma conta pela escada ou registre por que as parcelas não permitem calculá-la. Depois de acrescentar ou corrigir contas, rode o placar de novo com os resultados atualizados.

**Pronto quando:** o placar rodou com os resultados das contas, cada conta tem fórmula e origem na ficha, os cenários estão rotulados e as lacunas têm tentativas e próxima verificação.

## 7. Ideia central e títulos
Grave `<semana>/_fonte/ideia-central.md` com **400 a 700 palavras no total**: ideia central, três linhas contratuais, decisão, títulos e índice curto. Parta de `decisao.md` quando houver. Se divergir dele, registre o motivo e o ID do dado no registro de decisão. O registro tem aproximadamente 300 palavras dentro desse total. As provas completas ficam em `provas-cliente.md`.

1. Releia as provas depois da coleta e das contas. Quando o estado mudar, registre ID, estado anterior, novo e motivo em `Reclassificações`. Rebaixar uma decisiva exige justificativa; OCR sem conferência não vira decisiva.
2. A ideia central é uma conclusão que muda uma decisão sobre a trava, sustentada por duas evidências com fonte, e orienta a próxima conversa com o comprador. Escolha uma proposta e examine uma alternativa real nos quatro campos abaixo. A obrigação histórica de três candidatas da decisão 0040 foi substituída pela decisão 0047. Se os dados não permitem escolher, proponha a verificação que permite decidir.
3. Escreva uma vez cada linha abaixo, com o rótulo no começo da linha. Preserve a leitura literal de `Substituto:` e `Preço comparável:`. Sem substituto real documentado, escreva `Substituto: não identificado · <limite da pesquisa e verificação>` e mantenha-o fora da comparação; isso gera revisão, não ator fictício:
   ```
   O que vendemos: <entrega do cliente, na camada correta>
   Substituto: <nome curto> · <quem resolve hoje o mesmo trabalho no comprador>
   Preço comparável: R$ x · <por quê; ou nenhum · motivo>
   ```
4. Registro de decisão, pela regra de inferência de `padrao/estilo-de-escrita.md`:
   - **Decisão proposta:** escolha, público, prioridade e condições de viabilidade (equipe, orçamento, dependências).
   - **Alternativa considerada:** alternativa plausível e razão de não a escolher, vinculada à trava e às fontes. Aplique **Escolha e prioridade** do esqueleto à comparação e à relação entre registro, capa, ICP e plano.
   - **Evidências e premissa crítica:** provas a favor, evidência contrária mais relevante com referência, começando pelas hipóteses marcadas `contradiz` e o que não está demonstrado. Sem evidência contrária encontrada, declare a ausência e os limites da busca.
   - **Teste e mudança de decisão:** primeira ação ou verificação, responsável, prazo, resultado observável e condição de rever a escolha. Incorpora os antigos campos “Primeira ação” e “O que faria mudar”.
5. Leve a proposta sustentada para a capa; cerca de dez palavras orienta clareza, sem exceder o recorte da evidência. Em `Títulos`, liste 01 a 08, omitindo 07 se a opcional não ajudar. Tema curto é válido quando comunica melhor. Feche com referências às provas, contradições e exclusões no detalhe.

**Pronto quando:** o resumo cabe no total, preserva as três linhas únicas, a alternativa e a contrária foram examinadas, e os títulos contam o argumento. Ausência de base é pendência de decisão, com teste; não exige tese inventada.

## 8. Escrever o deck
- Copie `${CLAUDE_PLUGIN_ROOT}/skills/pesquisa-mercado/gerador/modelo-pesquisa.json` para `<semana>/_fonte/conteudo.json`, se ainda não existir, e troque cada "PREENCHER:" pelo texto do cliente, seguindo a nota do próprio campo. Edite campo a campo, com a ferramenta Edit.
- O modelo padrão usa `esquema_pesquisa:2`, `meta_declarada` booleano e `tipo_comprador` B2B/B2G/B2C. Essa versão exige a nova espinha. JSON antigo sem versão permanece legível; quando um campo novo é introduzido, seu contrato é validado. Migre o fecho antigo `plano` para `proximos_passos`, sem apagar decisões históricas.
- Preencha cenário com fonte/ano/impacto; regulação quando pertinente. TAM/SAM/SOM permanecem três medidas, com dinheiro e compradores comparáveis; contagem segue a escada do passo 6. Com meta, `leitura_meta` e `mercado_limita`; sem meta, pergunta de resultado/prazo, sem número fabricado.
- Em 03, `camadas` tem um ou mais grupos, com recorte, contagem, fonte e papel. Se a escada parar em lacuna, indique a verificação. B2B/B2G exige `comite_compra` em 06 (decide/influencia/usa), inclusive papéis ainda a confirmar. Em 08, `onde_concentrar` compara por critérios comuns e registra papéis e o que fica fora.
- SWOT, posicionamento e TOWS são concluídos após a coleta: SWOT permanece em 05; oportunidade/ameaça sem fonte vira sinal a verificar (onde/quem), e os quatro cruzamentos TOWS ficam no DOCX. Concorrentes confirmados e matriz de oferta ficam juntos em 04; substituto só quando documentado.
- Aplique **Posicionamento, oferta e alcance da prova** do esqueleto à frase de 04 e a `fundamento_oferta`: comprador, situação de compra, promessa, diferencial, provas, objeções e próximo passo. Hipótese traz fundamento e teste. Esse registro já sustenta a LP entre S3 e S4, mesmo sem Manual de Copy contratado; o manual da S5 formaliza o que foi construído.
- Mercado e recorte seguem "Como aparece no deck" de `${CLAUDE_PLUGIN_ROOT}/skills/pesquisa-mercado/recorte-do-mercado.md`: um número principal para o mercado de comparação e um para o recorte, os de `recorte-mercado.resultado.json`, com o rótulo "estimativa V4" quando houver rateio; a faixa aparece uma vez, como prova de que a conclusão aguenta; o teto de oferta entra rotulado como teto ou fica no detalhe; a linha de fonte diz o que entrou no mercado, o ano e a base de rateio.
- Em 01, combine população, dinheiro e preços pertinentes, e selecione até três fatos de macro e referências no cenário. Use a camada de regulação quando aplicável. Em 02, compare a fatia atual, a que a meta pede e a parcela igual. Em 03, use segmentos de comprador e as contagens aplicáveis. Na matriz 04, siga as linhas do esqueleto da Semana 2 e ligue o cartão de substituto ao custo comparável. Em 05, use movimentos, macro e descoberta para o SWOT. Em 06, use perfil, compra e termos públicos de procura. A tela 08 compara praças por indicador pertinente. A comparação completa vai para o detalhe.
- Quando houver `decisao.md`, cada tela que responde a uma pergunta de decisão abre com a resposta em uma frase. Parta de “Para o deck” e confira a frase contra as contas e provas vigentes. Logo abaixo, ponha lado a lado os dois números comparáveis que sustentam a resposta. Se o dado faltar, declare a lacuna e a verificação na tela. Cite a origem de cada número no rodapé de fonte e resuma as parcelas e premissas que o identificam. Registre fórmula, parcelas, premissas e fontes completas no DOCX.
- Com o placar, pergunte para cada camada com dado de fora se muda a decisão deste cliente. Com sim, use uma **tela de camada de pesquisa** no lugar indicado pelo esqueleto. Na comparação por praça, use 02 · Onde estão os compradores ou, em B2C, 01 · A praça. Mostre a conclusão e o número principal no título, uma tabela curta ou até três células, o link da fonte no rodapé e a estimativa rotulada quando for o caso. Use `e_dai` em até duas frases para ligar o dado à decisão, ao risco ou à prioridade. Mantenha o limite de palavras, até duas telas por seção e seis no deck. O dado que ficar de fora vai para o detalhe.
- O DOCX abre com tela `so_docx:true, abertura_docx:true`, com achados que mudam a decisão e como ler dado/estimativa/premissa, indicando o dado que substituirá cada estimativa. O gerador a promove após a capa, sem repeti-la no detalhe. Feche o detalhe com PSE traduzido, sem códigos da ficha.
- Preencha as seções aplicáveis do [índice do DOCX](indice-docx.md) com dados das respectivas camadas. Se a camada não trouxe dado, retire a seção do modelo. Rode `detalhe` para montar as tabelas, as hipóteses e a comparação por local. Em dado comparável apurado pelo pesquisador, use `localidade` e `indicador` quando o trecho não vier do SIDRA. A tabela completa de macroeconomia fica no detalhe.
- Preencha o Destino de cada prova em `provas-cliente.md`: a tela ("tela 08"), "DOCX" ou "fora: motivo".
- Quando houver leituras válidas, grave `<semana>/_fonte/leituras/uso.md` com as colunas `ID do dado | Especialidade | Destino | Motivo`. Registre cada ID listado em “Dado que não pode ficar de fora” com a especialidade e a tela, o DOCX ou “fora”, com o motivo. Faça o mesmo para cada dado das leituras que sustente um achado usado no deck ou no detalhe, inclusive os que chegaram via `decisao.md`. Quando duas especialidades contribuírem com o mesmo ID, preserve uma linha por especialidade. Atualize os destinos junto com as correções.
- **Antes de gerar, confira as 6 falhas que mais derrubam a nota** (regra completa no esqueleto):
  1. Cada título diz no máximo o que os rótulos da tela dizem, no mesmo recorte e no mesmo tipo. Ruim: "o preço do setor" para o preço de 2 concorrentes. Bom: "o preço de 2 concorrentes da região".
  2. Diferencie tração observada, cenário condicional e previsão. Premissa proposta segue a regra de estilo: origem, fundamento e teste; fato ausente continua ausente. Quando a escada terminar em lacuna, mostre uma vez na tela o que falta verificar.
  3. Todo fato duro, inclusive no SWOT, tem "Consequência para o cliente" e "Decisão" na mesma tela, e o título traz a saída, não o medo.
  4. Diferença entre relatos segue B0: só chame contradição após conferir a comparabilidade. Preserve as duas origens e o que falta conciliar, sem criar entidades ou universos adicionais.
  5. Cada fraqueza e ameaça do SWOT tem destino: decisão no TOWS do detalhe, próximo passo ou semana que trata.
  6. O "Comece aqui" ataca a trava, cabe em 7 dias e põe o cliente diante do comprador prioritário.
- Antes de gravar, valide os dados sem criar saída; depois prepare o rascunho (HTML, DOCX S2, extração e conferência básica). Havendo versão enviada, preserve-a em `EE/_arquivo/`.
```
python "${CLAUDE_PLUGIN_ROOT}/scripts/pesquisa_camadas.py" detalhe --semana "<semana>" --conteudo "<semana>/_fonte/conteudo.json"
python "${CLAUDE_PLUGIN_ROOT}/skills/pesquisa-mercado/gerador/gerar_pesquisa.py" "<semana>/_fonte/conteudo.json" --validar
python "${CLAUDE_PLUGIN_ROOT}/scripts/preparar_entrega.py" "<semana>/_fonte/conteudo.json" "<semana>" --semana 2 --cliente "<Nome>" --ficha "<cliente>/<Nome>.md" --modo rascunho --consultor "${user_config.consultor_nome}" --cargo "${user_config.consultor_cargo}"
```
- O gatilho reconhece a conferência dessa revisão pelos hashes. Sem comprovante válido executa a básica; não abre navegador nem rede. Corrija erros na ficha e no JSON e prepare novamente.

**Pronto quando:** o deck gera sem erro e toda prova decisiva tem destino.

O fecho usa um bloco `proximos_passos` com `trava`, `acoes`, `pausa` e `gancho`. Há de uma a cinco ações pertinentes, cada uma com `acao`, um `dono`, `prazo` e `comece_aqui` booleano. Exatamente a primeira é prioritária, cabe em sete dias e respeita dependências e responsável proposto/confirmado. O plano por horizontes será consolidado na S5; a S2 termina com compromisso concreto e pergunta real para a S3.

Inclua iniciar o cliente oculto após a Pesquisa, com dono/data: cliente e dois concorrentes identificados, persona coerente com praça/DDD/e-mail e roteiro comum. Em contas que se conhecem, apenas canais públicos. Registre execução válida, parcial, inválida ou ausente; teste contaminado não gera score e não elimina evidência independente. Se algum insumo faltar, a ação explicita a condição e sua resolução, sem inventar realização.

## 9. Revisão numa rodada
1. Use `_fonte/telas.md` atualizado pelo preparador e confira no manifesto os hashes da extração, do HTML e do `_fonte/conteudo.json` da mesma preparação. As telas `so_docx` desse JSON são a fonte do conteúdo exclusivo do DOCX; a extração HTML não as contém.
   Rode o placar sobre esses arquivos antes da revisão.
   ```
   python "${CLAUDE_PLUGIN_ROOT}/scripts/pesquisa_camadas.py" placar --semana "<semana>" --telas "<semana>/_fonte/telas.md" --conteudo "<semana>/_fonte/conteudo.json" --contas "<semana>/_fonte/contas.resultado.json"
   ```
2. Na mesma mensagem, chame os dois revisores. Para `ee-trieme:avaliador-pesquisa`, use Agent sem passar `model`. Passe os caminhos de `_fonte/placar-pesquisa.json`, `_fonte/telas.md`, `_fonte/conteudo.json`, `_fonte/ideia-central.md`, `_fonte/provas-cliente.md`, da ficha e da saída `<cliente>/_ensaios-internos/qualidade-semana-2.md`. Inclua as leituras válidas da execução, as fatias, `decisao.md` e `uso.md` quando existirem. Chame também `/ee-trieme:ensaio-cliente <Nome> 2`.
3. Junte numa lista os ajustes dos dois, as objeções do avaliador e os cortes do ensaio. Em conflito, vale o que tem prova e respeita o esqueleto; condensação segue B4, com destino no DOCX; aprovação continua com o consultor. Aplique tudo de uma vez (a ficha primeiro, se mexer em número; depois o `conteudo.json`). Confira a revisão corrigida por **Escolha e prioridade** e **Vínculo com a compra** do esqueleto. Reconcilie o plano corrigido inteiro pela checagem **Condições e ordem de execução** de B8, inclusive quando um ajuste acrescentar condição a uma etapa. Essa conferência do autor integra a mesma passagem de correção, sem outra chamada de avaliador ou ensaio. Prepare a revisão final no próximo passo.
4. Depois da última correção, passe por `padrao/estilo-de-escrita.md`, regenere o rascunho e rode o placar sobre a revisão atual. Leve o veredito para o próximo passo. Leia ao consultor os motivos sobre as leituras, `decisao.md` e `uso.md` como aparecem no placar. Se ainda houver erro após a segunda passada, leve os itens que faltaram e as tentativas registradas. Registre apenas tentativas realizadas.

5. No registro interno (`<cliente>/_ensaios-internos/registro.md`), em "Ensaios e mesa": a linha do ensaio, com a decisão do consultor sobre cada corte, e abaixo da tabela a do avaliador (data, média, defeitos marcados e arquivo). Segunda rodada, só a pedido do consultor.

**Pronto quando:** os ajustes foram aplicados, o placar está atualizado e as duas linhas estão no registro.

## 10. Decisão do consultor
Mostre em três linhas o veredito do placar, a cobertura e as lacunas que pesam na decisão. Leve a lista de premissas propostas, a nota do avaliador e o rascunho. O consultor confere SOM e meta, decide a trava e a tela opcional. Cada premissa depende da confirmação dele. Só depois da resposta, grave `conferido` na entrada de `contas.json` com nome e data e rode `calcular.py`. Se ele tirar o número, atualize a conta, a ficha e o deck. Se o placar disser `raso`, registre a decisão de seguir e o motivo em `_ensaios-internos/registro.md`.

Se o placar ainda tiver erro depois da segunda passada, mostre o erro ao consultor e peça autorização para mais uma passada só nos itens faltantes. Na passada autorizada, preserve o que já ficou na segunda saída e acrescente os dados e tentativas novos. Para camada que não se aplica ao caso, informe o motivo em `camadas_fora` e rode `planejar` de novo. Depois de cada ajuste, rode `juntar` e `placar`. Resolva os erros do placar antes da entrega.

Mostre quais telas de camada entraram e quais ficaram de fora, com o motivo em uma linha por camada.

Se a decisão alterou contas ou conteúdo, rode `detalhe` de novo e regenere o rascunho e o placar para a mesma revisão. Prepare o final:

   ```
   python "${CLAUDE_PLUGIN_ROOT}/scripts/preparar_entrega.py" "<semana>/_fonte/conteudo.json" "<semana>" --semana 2 --cliente "<Nome>" --ficha "<cliente>/<Nome>.md" --modo final --fontes online --consultor "${user_config.consultor_nome}" --cargo "${user_config.consultor_cargo}"
   ```
   Em execução com acervo congelado, troque por `--fontes congeladas --coleta "<semana>/_fonte/coleta"`; não faça pesquisa adicional. O relatório declara as limitações das evidências salvas. Erro ou etapa obrigatória não realizada impede conclusão. A extração e o DOCX são da revisão final; qualquer edição posterior exige nova preparação. A revisão editorial continua única. Uma segunda revisão depende de pedido do consultor. A avaliação experimental usa os hashes finais e a rubrica externa.

**Pronto quando:** a preparação final passa e a decisão do consultor fica registrada.

## 11. Depois da reunião
Siga `${CLAUDE_PLUGIN_ROOT}/skills/estruturacao-estrategica/rotina-pos-encontro.md` com `--semana 2`. Desta semana: a trava e a pergunta da Semana 3 vão para a ficha, e as fontes públicas novas são propostas ao curador para `base/<setor>/fontes.md` (fonte, link, o que traz, data de abertura; dado de cliente fica fora). O consultor decide o envio do HTML, do DOCX e da mensagem.
