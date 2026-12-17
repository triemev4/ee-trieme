---
name: diagnostico-comercial
description: "Use quando o consultor pedir a Semana 4 da Estruturação Estratégica, o Diagnóstico Comercial de um cliente. Use quando pedir a estrutura de vendas, os Horizontes de Crescimento, o desenho do CRM ou o fluxo comercial. Use quando trouxer a transcrição ou o retorno do Diagnóstico Comercial para registrar."
model: sonnet
argument-hint: "[Nome do cliente]"
---

# Diagnóstico Comercial · Semana 4

Antes de preparar material, aplique [Modalidade e comandos diretos](../estruturacao-estrategica/modalidade.md) com o comando `diagnostico-comercial`.

Sem o nome, pergunte. `<cliente>` = `EE/Clientes/<N>. <Nome>`; `<slug>` = o nome em minúsculas, sem acento, com hífens; `<semana>` = `<cliente>/4. Diagnóstico Comercial`. O que vai em cada tela está no esqueleto da semana. A ordem do raciocínio está no método. Aqui ficam os passos e quem faz cada um.

**O que a semana entrega:** leitura do processo comercial real, capacidade atual, perdas e próximos testes; recomenda uma estrutura executável, com estado e limites proporcionais à evidência.

## Quem faz o quê
Você rege a semana. Siga `${CLAUDE_PLUGIN_ROOT}/skills/estruturacao-estrategica/tres-degraus.md`. Os analistas leem e decidem, o redator escreve o deck, o montador gera e confere, e os scripts calculam. Você roda as contas dos arquivos do cliente, chama cada um com os caminhos, lê a resposta curta e fala com o consultor. Não abra o molde, as transcrições nem as leituras para escrever tela: isso é do redator. Chame os agentes sem passar `model`.

**Ajuste de revisão** · Quando o pedido for corrigir uma entrega existente, siga [o escopo de correção](../../padrao/revisao-local.md) agora. Para edição ou arte, vá direto a **Ajuste localizado** em `escrita-do-deck.md`, depois leve a montagem conferida ao consultor. Para mudança de margem, retome pelas contas e atualize a decisão e as peças dependentes. Abra as etapas abaixo apenas conforme as fases apontadas. Ao comparar indicadores ou projetar receita, aplique [as bases e a prova da meta](../../padrao/projecoes.md). Para montar gráficos, use o campo figuras de [sistema visual](../../padrao/sistema-visual.md).

## 1. Preparar
- Da ficha, só o que a semana usa:
  ```
  python "${CLAUDE_PLUGIN_ROOT}/scripts/ler_ficha.py" "<cliente>/<Nome>.md" --cabecalho --secoes "Status, Contrato, Dados mínimos, Números-fonte, Meta, Direcionamento, Restrição, Pontos, Decisões por encontro, Contexto do consultor, Persona, Glossário" --obrigatorias "Status, Números-fonte"
  ```
- Os insumos novos, por data (rode a extração se faltar ou se chegou insumo novo). Quem lê o `_texto/` são os analistas e o redator.
  ```
  python "${CLAUDE_PLUGIN_ROOT}/scripts/extrair_insumos.py" "<cliente>/0. Inputs e Transcrições"
  ```
- **Cliente oculto:** inicie a coleta depois da Semana 2, com dois concorrentes e protocolo comparável. Registre um estado explícito: realizado válido, parcial, inválido ou ausente, com evidência e razão. Se ausente, combine como coletar sem bloquear o restante do diagnóstico. Passe o estado ao redator.

**Pronto quando:** você conhece o status, a trava da semana, o estado do cliente oculto e os arquivos do cliente que existem (CRM, planilhas).

## 2. Perguntar uma vez
Numa rodada só, cada pergunta com a resposta recomendada: o que os arquivos não trazem (etapas reais do funil, quem toca em cada uma, ferramentas em uso). A rodada inclui a pergunta da B0 sobre o que já foi combinado com o cliente fora dos insumos.

**Pronto quando:** cada resposta está na ficha ou virou pendência com dono e data.

## 3. Contas pelo Python
Passe a foto do CRM (CSV ou XLSX) ao script para obter volume por etapa registrada, desfechos disponíveis e etapas fora da ordem. Leia seus avisos e confira se algum ID antigo precisa de revisão no deck. Use `--acumulado` com ordem explícita apenas para descrever a carteira registrada naquela etapa ou adiante.
```
python "${CLAUDE_PLUGIN_ROOT}/scripts/calcular.py" --funil "<arquivo do CRM>" [--ordem "Lead,Qualificado,Proposta,Fechado"] --ficha "<cliente>/<Nome>.md" --unidade "oportunidades" --periodo "<período>" --saida "<semana>/_fonte/funil.resultado.json"
python "${CLAUDE_PLUGIN_ROOT}/scripts/calcular.py" --motivos "<arquivo do CRM>" --ficha "<cliente>/<Nome>.md" --unidade "negócios perdidos" --saida "<semana>/_fonte/motivos.resultado.json"
python "${CLAUDE_PLUGIN_ROOT}/scripts/calcular.py" --tabela "<cliente>/0. Inputs e Transcrições/_texto/<arquivo>.txt" --pagina N --ficha "<cliente>/<Nome>.md" --saida "<semana>/_fonte/tabela.resultado.json"
```
Sem arquivo do cliente, não rode: a tela mostra o que foi observado, sem percentual. As contas com fórmula própria (`contas.json`) ficam com o redator, depois da decisão.

**Pronto quando:** cada arquivo do cliente que existe virou um `*.resultado.json`, ou está registrado que não há arquivo.

## 3b. Ler por lente e decidir
```
python "${CLAUDE_PLUGIN_ROOT}/scripts/leituras_semana.py" indice --numero 4 --semana "<semana>" --ficha "<cliente>/<Nome>.md"
```

Use o modelo definido no arquivo dos dois analistas e do avaliador. Se o orçamento ou outro recurso impedir uma chamada desta etapa ou da revisão, pare, diga ao consultor qual chamada faltou e por quê, e aguarde a decisão dele.

1. Abra `<semana>/_fonte/leituras/indice.json`. Na mesma mensagem, chame um `ee-trieme:analista-diagnostico` para cada lente listada em `lentes`, sem passar `model`. Na tarefa passe a semana, o id, o nome e o papel da lente, as perguntas dela com o texto, a ficha, os insumos e a saída que o índice indica. `sem_dado` traz as lentes que ficaram de fora e o insumo que faltou: registre cada uma na ficha como pendência com dono e data, ou diga por que não se aplica a este cliente.
2. Depois dos retornos, confira cada leitura desta execução:
   ```
   python "${CLAUDE_PLUGIN_ROOT}/scripts/leituras_semana.py" conferir --numero 4 "<semana>/_fonte/leituras/leitura-<id>.md"
   ```
   O comando confere os sete títulos, o limite de palavras e os itens marcados. Se a leitura for reprovada, chame a lente mais uma vez, com a mensagem do comando. Se falhar de novo, registre em `<cliente>/_ensaios-internos/registro.md` a falha e a leitura que ficou de fora, e siga com as demais.
Passe também ${CLAUDE_PLUGIN_ROOT}/padrao/investigacao.md ao analista. Escolha uma das perguntas já previstas para confrontar o pedido com outra explicação. Cruze as fontes locais e as evidências independentes de S2. Se faltar o dado interno decisivo, registre campo, período, responsável e data sem abrir outra rodada genérica.

3. Chame `ee-trieme:analista-estrategia`, sem passar `model`. Passe a semana, o índice, as leituras válidas, a ficha e o método. Indique `<semana>/_fonte/leituras/decisao.md` como saída.
4. De `decisao.md`, leia só "Resposta" e "O que faria a recomendação mudar" de cada bloco, para falar com o consultor. O resto é do redator. A trava continua sendo proposta do assistente e decisão do consultor.
5. Se chegar insumo novo depois desta etapa (arquivo do CRM, transcrição, resultado do cliente oculto), rode `indice` de novo e chame só as lentes afetadas e o analista de estratégia. Guarde com outro nome as leituras e a decisão da rodada anterior.

**Pronto quando:** cada lente com insumo tem leitura conferida, `decisao.md` tem um bloco por pergunta, e cada lente sem insumo virou pendência com dono ou tem o motivo registrado.

Após duas tentativas realmente distintas sem obter uma leitura acessória, registre em <semana>/_fonte/leituras/falhas.json um objeto por ID de lente, com "secundaria":true, "tentativas" como lista dos dois relatos e "limite" com a consequência para a conclusão. Prova central ausente exige hipótese com teste. Preserve ao menos uma leitura válida.

Antes de redigir, atualize a decisão com a evidência e as contas vigentes. Confira e corrija só os blocos apontados. Se faltar evidência, formule um teste com dono e prazo conforme ${CLAUDE_PLUGIN_ROOT}/padrao/investigacao.md. O destaque deve aparecer literalmente na tela decisiva.

    python "${CLAUDE_PLUGIN_ROOT}/scripts/conferir_decisao.py" --semana "<semana>" --numero 4 --ficha "<cliente>/<Nome>.md"

## 4. Escrever, pelo redator
Antes de chamar o redator, junte o que ele vai ler em poucos arquivos:
```
python "${CLAUDE_PLUGIN_ROOT}/scripts/leituras_semana.py" pacote --numero 4 --semana "<semana>" --ficha "<cliente>/<Nome>.md"
```
O script grava `pacote-redator-N.md` e `pacote-redator.json` em `<semana>/_fonte/leituras`. Leia só a linha que ele devolve; o que faltou fica em `ausentes` do índice.

Chame `ee-trieme:redator-deck`, sem passar `model`. Passe a semana (4), `<semana>`, `<cliente>`, o nome do cliente, a ficha, `<semana>/_fonte/leituras/indice.json`, `<semana>/_fonte/leituras/pacote-redator.json`, o estado do cliente oculto e `${CLAUDE_PLUGIN_ROOT}/skills/diagnostico-comercial/escrita-do-deck.md`. Ele faz as contas com fórmula própria, grava o `processo.json`, o `textos.json` inteiro, o detalhe e o `uso.md`, e devolve as lacunas e as perguntas para o consultor.

Nas chamadas seguintes ao redator (a lista de erros do montador, os ajustes da revisão), rode o `pacote` de novo só se a decisão, as leituras ou a ficha mudaram.

**Pronto quando:** o redator devolveu os caminhos, e cada lacuna que ele apontou virou pendência com dono ou pergunta ao consultor.

## 5. Montar, pelo montador
Chame `ee-trieme:montador-deck`, sem passar `model`. Passe a semana (4), `<semana>`, `<cliente>`, o nome do cliente, a ficha, o modo `rascunho`, o consultor "${user_config.consultor_nome}", o cargo "${user_config.consultor_cargo}" e o mesmo `escrita-do-deck.md`. Ele desenha o processo, gera o HTML e o DOCX, roda a conferência e conserta erro mecânico.

Erro de conteúdo ele devolve em lista. Mande a lista ao redator, numa chamada nova com os mesmos caminhos, e monte de novo. No máximo duas voltas. O que sobrar vai ao consultor, com a mensagem do verificador.

**Pronto quando:** o deck gera sem erro.

## 6. Revisão numa rodada
1. Na mesma mensagem, chame os dois revisores. Para `ee-trieme:avaliador-comercial`, use Agent sem passar `model`. Passe os caminhos de `_fonte/telas.md`, de `_fonte/textos.json`, de `_fonte/processo.json`, do detalhe, da ficha, de `${CLAUDE_PLUGIN_ROOT}/skills/diagnostico-comercial/metodo-comercial.md`, da pasta `_fonte/leituras` e da saída `<cliente>/_ensaios-internos/qualidade-semana-4.md`. Chame também `/ee-trieme:ensaio-cliente <Nome> 4`. O ensaio mantém o papel de leitura pelo cliente.
2. Junte numa lista os ajustes dos dois, as objeções do avaliador e os cortes do ensaio. Em conflito, vale o que tem prova e respeita o esqueleto; condensação segue B4, com cobertura no detalhe; aprovação segue com o consultor. Passe a lista ao redator, que aplica tudo de uma vez.
3. Chame o montador em modo `final`, com a saída do avaliador `<cliente>/_ensaios-internos/qualidade-semana-4.md`. Ele roda o estado das leituras e prepara a revisão final uma vez só. Erro ou etapa obrigatória não realizada impede conclusão técnica. A aprovação do consultor continua separada.
4. Leia ao consultor o veredito e os motivos do estado das leituras, como o montador devolveu.
5. No registro interno (`<cliente>/_ensaios-internos/registro.md`), em "Ensaios e mesa", a linha do ensaio, com a decisão do consultor sobre cada corte, e abaixo da tabela a do avaliador (data, média, defeitos marcados e arquivo). Segunda rodada, só a pedido do consultor.

**Pronto quando:** a conferência final passa sem erro, o DOCX existe, o estado das leituras foi lido ao consultor e as duas linhas estão no registro.

## 7. Decisão do consultor
Ele lê o rascunho, põe o peso da mão e decide a trava comercial. Pode manter uma hipótese de trabalho e um teste decisivo quando os dados ainda não sustentam conclusão; registra estado e condição de revisão na ficha.

## 8. Depois da reunião
Siga `${CLAUDE_PLUGIN_ROOT}/skills/estruturacao-estrategica/rotina-pos-encontro.md` com `--semana 4`. Desta semana: a Status passa à mesa com o cliente (`/ee-trieme:mesa-cliente <Nome>`) quando os entregáveis e o rascunho da Semana 5 existirem, e a mensagem sai pelo bloco da Semana 4, com a linha de status dos entregáveis. Condução: `padrao/mapa-de-pessoas.md`. O consultor decide o envio do HTML, do DOCX e da mensagem.
