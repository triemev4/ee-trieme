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

## Quem faz o quê
Você rege a semana. Siga `${CLAUDE_PLUGIN_ROOT}/skills/estruturacao-estrategica/tres-degraus.md`. Os passos 1 a 5 ficam com você: o agente das provas, os pesquisadores e os analistas leem, e os scripts coletam e calculam. Nos passos 6 a 8, o `redator-deck` faz as contas, escreve a ideia central e o conteúdo do deck; no passo 9, o `montador-deck` gera e confere, e os revisores avaliam. Você chama cada um com os caminhos, lê a resposta curta e fala com o consultor. Não abra as fatias de dados, as leituras, as provas nem o modelo do deck para escrever tela: isso é do redator. Chame os agentes sem passar `model`.

Se as fontes estiverem congeladas, use apenas o acervo local desde a abertura. Grave "fontes":"congeladas" na entrada, não chame coletor, consulta, verificação online ou agente com pesquisa externa. Reuse os arquivos da coleta e use --fontes congeladas nos comandos de conferência. Registre o que ficou sem prova.

**Ajuste de revisão** · Quando o pedido for corrigir uma entrega existente, siga [o escopo de correção](../../padrao/revisao-local.md) agora. Para edição ou arte, vá direto a **Ajuste localizado** em `escrita-do-deck.md`, depois leve a montagem conferida ao consultor. Para mudança de margem, retome pelas contas e atualize a decisão e as peças dependentes. Abra as etapas abaixo apenas conforme as fases apontadas. Ao comparar indicadores ou projetar receita, aplique [as bases e a prova da meta](../../padrao/projecoes.md). Para montar gráficos, use o campo figuras de [sistema visual](../../padrao/sistema-visual.md).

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

Leia ${CLAUDE_PLUGIN_ROOT}/padrao/investigacao.md. Marque uma dessas perguntas com "iniciativa":true e preencha "alternativa", "dado_que_decide" e "impacto" com textos específicos. Associe camadas aplicáveis e passe o caminho desse padrão aos analistas e ao redator. A pergunta testa a explicação do briefing. Inclua uma via de investigação independente quando disponível.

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

1. Abra `<semana>/_fonte/leituras/indice.json`. Na mesma mensagem, chame um `ee-trieme:analista-mercado` para cada especialidade listada em `especialidades`, sem passar `model`. Essa lista contém todas as que têm dado. `perguntas_de_decisao` indica quais perguntas a fatia ajuda a responder. Na tarefa passe nome, lente, caminho da fatia, ficha, entrada, provas e a saída `<semana>/_fonte/leituras/leitura-<id>.md`. Só na tarefa da especialidade `tamanho`, passe também `${CLAUDE_PLUGIN_ROOT}/skills/pesquisa-mercado/recorte-do-mercado.md` e a saída `<semana>/_fonte/recorte-mercado.json`, e peça esse arquivo além da leitura, pelas regras e no formato de `recorte-do-mercado.md`. Lembre na tarefa que o recorte traz a curva e os rótulos das partes quando a coleta tiver os dados (regras 6 e 7).
2. Depois dos retornos, rode `python "${CLAUDE_PLUGIN_ROOT}/scripts/pesquisa_camadas.py" leituras --semana "<semana>" --conferir "<leitura do especialista>"` para cada leitura desta execução. O comando confere os títulos e aplica o limite de 900 palavras, incluindo títulos e IDs. Confira também cada conclusão decisiva na fonte. Se a leitura exceder o limite, guarde o original com outro nome e prepare uma cópia curta com os mesmos títulos, IDs, recortes e ressalvas. Rode a conferência na cópia e grave-a em `leitura-<id>.md` quando passar. Se a leitura falhar ou a conclusão carecer de prova e houver pergunta vinculada no índice, chame o especialista mais uma vez. Registre em `<cliente>/_ensaios-internos/registro.md` a falha e a leitura ou conclusão que ficar de fora. Se houve recurso para concluir a etapa, prossiga com o material disponível.
3. Confira o recorte do mercado e gere as contas de mercado, antes do analista de decisão:
   ```
   python "${CLAUDE_PLUGIN_ROOT}/scripts/recorte_mercado.py" contas --semana "<semana>" --ficha "<cliente>/<Nome>.md"
   ```
   O comando confere `recorte-mercado.json` pelas regras de `recorte-do-mercado.md`, grava `<semana>/_fonte/recorte-mercado.resultado.json` e repõe em `contas.json` as contas marcadas com `"caminho": "recorte"`. Se o recorte for reprovado, chame o especialista de tamanho mais uma vez, com a mensagem do comando. Se falhar de novo, registre em `<cliente>/_ensaios-internos/registro.md` e siga sem recorte; o placar mostra a falta.
4. Havendo perguntas na entrada, chame `ee-trieme:analista-decisao` sem passar `model`. Passe as leituras válidas, o índice com os caminhos das fatias, a ficha, a entrada, as provas e `recorte-mercado.resultado.json`, quando existir. Indique `<semana>/_fonte/leituras/decisao.md` como saída. Se a chamada falhar com os recursos disponíveis, registre e siga com as leituras disponíveis.
5. Nos passos 5 a 9, use apenas as leituras, a decisão e os destinos conferidos nesta revisão. Se uma chamada falhar com os recursos disponíveis, registre a ausência e prossiga pelos dados. Guarde arquivos de rodada anterior com outro nome para que o placar confira os arquivos da revisão atual.
6. Nos passos 6 a 8, leia os dados pelas fatias. Para um item do placar que ficou fora delas, procure suas linhas por camada e item em `dados-pesquisa.json`. Isso inclui as linhas legadas e, quando o consumo final importa numa compra entre organizações, as de idade e renda. Confira fonte, link e trecho pelo ID na coleta. Sem fatias, consulte os dados consolidados.
7. Sempre que uma junção ou um recálculo alterar `dados-pesquisa.json`, atualize as fatias com `leituras` antes de usá-las e rode de novo o `recorte_mercado.py contas`. Reconfira as conclusões afetadas pelos dados novos e ajuste os destinos ao rever as telas. Se faltar uma leitura válida, use os dados atuais diretamente.

Se a leitura revelar uma lacuna pública que muda a escolha, sem resposta no acervo, só em modo online confira o saldo de uma camada ligada à pergunta. Substitua Q1 e preco pelos IDs reais.

    python "${CLAUDE_PLUGIN_ROOT}/scripts/conferir_decisao.py" --semana "<semana>" --numero 2 --ficha "<cliente>/<Nome>.md" --retomar Q1 preco --fontes online

Com destino pesquisa, passe ao pesquisador apenas a camada, lacuna, limites retornados e caminho de saída. Respeite as restrições da fonte e abra a origem primária. Depois rode juntar, placar e leituras novamente. Refaça só leituras, recorte, contas e decisão afetados. Com destino acervo, continue localmente. Não abra busca em cadeia. Para lacuna interna, use a rodada abaixo.

## 5. Perguntar uma vez
Depois da coleta, reúna numa rodada capacidade, carteira, plano de negócios e demais dados que só o cliente ou o consultor conhecem. Quando houver leituras, parta de “O que falta” e de “O que faria a recomendação mudar” em `decisao.md`. Mostre as hipóteses marcadas `contradiz`, com as duas origens comparáveis (B0). Liste as provas possivelmente decisivas de OCR com número, arquivo e página. Depois da conferência elas podem ser decisivas, com o tipo preservado. Registre o que falta na ficha, com dono e data. A rodada inclui a pergunta da B0 sobre o que já foi combinado com o cliente fora dos insumos.

Com `recorte-mercado.resultado.json`, a rodada traz uma pergunta sobre o recorte, com a resposta recomendada: em palavras simples, o que entrou no mercado, o ano e a base principal de rateio; e as premissas da conta da meta, com piso, centro e teto. Confirmado, grave em `recorte-mercado.json` `"confirmacao": {"estado": "confirmado", "data": "dd/mm/aaaa"}`. Se o consultor mudar uma escolha, corrija o arquivo, rode o `recorte_mercado.py contas` de novo e registre a decisão em Decisões por encontro, na ficha.

**Pronto quando:** cada resposta está na ficha ou tem pendência com dono e data.

## 6. Contas e escada da estimativa
Quem faz é o `ee-trieme:redator-deck`, pela seção 2 de `${CLAUDE_PLUGIN_ROOT}/skills/pesquisa-mercado/escrita-do-deck.md`. Chame-o uma vez para os passos 6, 7 e 8, sem passar `model`. Passe a semana (2), `<semana>`, `<cliente>`, o nome do cliente, a ficha, `<semana>/_fonte/leituras/indice.json`, `<semana>/_fonte/recorte-mercado.resultado.json` (quando existir) e o `escrita-do-deck.md`. Ele faz as contas pela escada, com as do recorte já em `contas.json`, roda o `calcular.py` e o placar, e devolve as contas feitas, as lacunas e as perguntas para o consultor.

**Pronto quando:** o placar rodou com os resultados das contas, cada conta tem fórmula e origem na ficha, os cenários estão rotulados e as lacunas têm tentativas e próxima verificação.

No mesmo trabalho, o redator confere a decisão depois das contas e antes dos títulos, pela seção 2 do seu guia.

## 7. Ideia central e títulos
Quem faz é o `redator-deck`, na mesma chamada, pela seção 3 do `escrita-do-deck.md`. Ele grava `<semana>/_fonte/ideia-central.md` e as reclassificações em `provas-cliente.md`. Da resposta dele, leve ao consultor a ideia central e a alternativa examinada.

**Pronto quando:** o resumo cabe no total, preserva as três linhas únicas, a alternativa e a contrária foram examinadas, e os títulos contam o argumento. Ausência de base é pendência de decisão, com teste; não exige tese inventada.

## 8. Escrever o deck
Quem faz é o `redator-deck`, na mesma chamada, pelas seções 4 e 5 do `escrita-do-deck.md`. Ele grava o `<semana>/_fonte/conteudo.json` inteiro, o Destino de cada prova em `provas-cliente.md` e o `uso.md`, e valida o JSON sem gerar o deck. Cada lacuna que ele apontar vira pendência com dono ou pergunta ao consultor.

**Pronto quando:** o redator devolveu os caminhos, o `conteudo.json` passa na validação e toda prova decisiva tem destino.

## 9. Revisão numa rodada
1. Chame `ee-trieme:montador-deck`, sem passar `model`. Passe a semana (2), `<semana>`, `<cliente>`, o nome do cliente, a ficha, o modo `rascunho`, o consultor "${user_config.consultor_nome}", o cargo "${user_config.consultor_cargo}" e o mesmo `escrita-do-deck.md`. Ele roda o `detalhe`, gera o rascunho (HTML e DOCX), confere os hashes da preparação e roda o placar sobre esses arquivos antes da revisão. Erro de conteúdo ele devolve em lista: mande a lista ao redator, numa chamada nova com os mesmos caminhos, e monte de novo. No máximo duas voltas. O que sobrar vai ao consultor, com a mensagem do verificador.
2. Na mesma mensagem, chame os dois revisores. Para `ee-trieme:avaliador-pesquisa`, use Agent sem passar `model`. Passe os caminhos de `_fonte/placar-pesquisa.json`, `_fonte/telas.md`, `_fonte/conteudo.json`, `_fonte/ideia-central.md`, `_fonte/provas-cliente.md`, da ficha e da saída `<cliente>/_ensaios-internos/qualidade-semana-2.md`. Inclua as leituras válidas da execução, as fatias, `decisao.md` e `uso.md` quando existirem. Chame também `/ee-trieme:ensaio-cliente <Nome> 2`.
3. Junte numa lista os ajustes dos dois, as objeções do avaliador e os cortes do ensaio. Em conflito, vale o que tem prova e respeita o esqueleto; condensação segue B4, com destino no DOCX; aprovação continua com o consultor. Passe a lista ao `ee-trieme:redator-deck`, sem passar `model`, numa chamada nova com os mesmos caminhos. Ele aplica tudo de uma vez (a ficha primeiro, se mexer em número; depois o `conteudo.json`), confere a revisão corrigida por **Escolha e prioridade** e **Vínculo com a compra** do esqueleto, reconcilia o plano corrigido inteiro pela checagem **Condições e ordem de execução** de B8, inclusive quando um ajuste acrescentar condição a uma etapa, e passa o texto por `padrao/estilo-de-escrita.md`. Essa conferência do autor integra a mesma passagem de correção, sem outra chamada de avaliador ou ensaio. Prepare a revisão final no próximo passo.
4. Depois da última correção, chame o montador de novo, em modo `rascunho`, para regenerar o rascunho e rodar o placar sobre a revisão atual. Leve o veredito para o próximo passo. Leia ao consultor os motivos sobre as leituras, `decisao.md` e `uso.md` como aparecem no placar. Se ainda houver erro após a segunda passada, leve os itens que faltaram e as tentativas registradas. Registre apenas tentativas realizadas.

5. No registro interno (`<cliente>/_ensaios-internos/registro.md`), em "Ensaios e mesa": a linha do ensaio, com a decisão do consultor sobre cada corte, e abaixo da tabela a do avaliador (data, média, defeitos marcados e arquivo). Segunda rodada, só a pedido do consultor.

**Pronto quando:** os ajustes foram aplicados, o placar está atualizado e as duas linhas estão no registro.

## 10. Decisão do consultor
Mostre em três linhas o veredito do placar, a cobertura e as lacunas que pesam na decisão. Leve a lista de premissas propostas, a nota do avaliador e o rascunho. O consultor confere SOM e meta, decide a trava e a tela opcional. Cada premissa depende da confirmação dele. Só depois da resposta, grave `conferido` na entrada de `contas.json` com nome e data e rode `calcular.py`. Se ele tirar o número, atualize a conta, a ficha e o deck. Se o placar disser `raso`, registre a decisão de seguir e o motivo em `_ensaios-internos/registro.md`.

Se o placar ainda tiver erro depois da segunda passada, mostre o erro ao consultor e peça autorização para mais uma passada só nos itens faltantes. Na passada autorizada, preserve o que já ficou na segunda saída e acrescente os dados e tentativas novos. Para camada que não se aplica ao caso, informe o motivo em `camadas_fora` e rode `planejar` de novo. Depois de cada ajuste, rode `juntar` e `placar`. Resolva os erros do placar antes da entrega.

Mostre quais telas de camada entraram e quais ficaram de fora, com o motivo em uma linha por camada.

Se a decisão alterou contas ou conteúdo, rode `detalhe` de novo e regenere o rascunho e o placar para a mesma revisão. Prepare o final:

   ```
   python "${CLAUDE_PLUGIN_ROOT}/scripts/preparar_entrega.py" "<semana>/_fonte/conteudo.json" "<semana>" --semana 2 --cliente "<Nome>" --ficha "<cliente>/<Nome>.md" --modo final --exigir-decisao --fontes online --consultor "${user_config.consultor_nome}" --cargo "${user_config.consultor_cargo}"
   ```
   Em execução com acervo congelado, troque por `--fontes congeladas --coleta "<semana>/_fonte/coleta"`; não faça pesquisa adicional. O relatório declara as limitações das evidências salvas. Erro ou etapa obrigatória não realizada impede conclusão. A extração e o DOCX são da revisão final; qualquer edição posterior exige nova preparação. A revisão editorial continua única. Uma segunda revisão depende de pedido do consultor. A avaliação experimental usa os hashes finais e a rubrica externa.

**Pronto quando:** a preparação final passa e a decisão do consultor fica registrada.

## 11. Depois da reunião
Siga `${CLAUDE_PLUGIN_ROOT}/skills/estruturacao-estrategica/rotina-pos-encontro.md` com `--semana 2`. Desta semana: a trava e a pergunta da Semana 3 vão para a ficha, e as fontes públicas novas são propostas ao curador para `base/<setor>/fontes.md` (fonte, link, o que traz, data de abertura; dado de cliente fica fora). O consultor decide o envio do HTML, do DOCX e da mensagem.
