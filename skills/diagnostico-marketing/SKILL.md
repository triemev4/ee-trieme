---
name: diagnostico-marketing
description: "Use quando o consultor pedir a Semana 3 da Estruturação Estratégica, o Diagnóstico de Marketing de um cliente. Use quando pedir a auditoria de canais, o forecast de mídia, o CRO ou a análise dos anúncios dos concorrentes. Use quando trouxer a transcrição ou o retorno do Diagnóstico de Marketing para registrar."
model: sonnet
argument-hint: "[Nome do cliente]"
---

# Diagnóstico de Marketing · Semana 3

Antes de preparar material, aplique [Modalidade e comandos diretos](../estruturacao-estrategica/modalidade.md) com o comando `diagnostico-marketing`.

Sem o nome, pergunte. `<cliente>` = `EE/Clientes/<N>. <Nome>`; `<slug>` = o nome em minúsculas, sem acento, com hífens; `<semana>` = `<cliente>/3. Diagnóstico de Marketing`. O que vai em cada tela está no esqueleto da semana. A ordem do raciocínio está no método. Aqui ficam os passos e quem faz cada um.

**O que a semana entrega:** leitura por evidência das frentes de marketing, prioridade e ação por frente, e um forecast que usa a base disponível. O formato e a quantidade de cenários dependem da qualidade das referências e da pergunta econômica.

## Quem faz o quê
Você rege a semana. Siga `${CLAUDE_PLUGIN_ROOT}/skills/estruturacao-estrategica/tres-degraus.md`. Os analistas leem e decidem, o redator escreve o deck, o montador gera e confere, e os scripts calculam. Você roda a coleta, chama cada um com os caminhos, lê a resposta curta e fala com o consultor. Não abra o molde, as transcrições, a auditoria nem as leituras para escrever tela: isso é do redator. Chame os agentes sem passar `model`.

**Ajuste de revisão** · Quando o pedido for corrigir uma entrega existente, siga [o escopo de correção](../../padrao/revisao-local.md) agora. Para edição ou arte, vá direto a **Ajuste localizado** em `escrita-do-deck.md`, depois leve a montagem conferida ao consultor. Para mudança de margem, retome pelas contas e atualize a decisão e as peças dependentes. Abra as etapas abaixo apenas conforme as fases apontadas. Ao comparar indicadores ou projetar receita, aplique [as bases e a prova da meta](../../padrao/projecoes.md). Para montar gráficos, use o campo figuras de [sistema visual](../../padrao/sistema-visual.md).

## 1. Preparar
- Da ficha, só o que a semana usa:
  ```
  python "${CLAUDE_PLUGIN_ROOT}/scripts/ler_ficha.py" "<cliente>/<Nome>.md" --cabecalho --secoes "Status, Contrato, Dados mínimos, Números-fonte, Meta, Direcionamento, Restrição, Pontos, Decisões por encontro, Contexto do consultor, Persona, Glossário" --obrigatorias "Status, Números-fonte"
  ```
- Insumo novo: rode a extração. Quem lê o `_texto/` são os analistas e o redator.
  ```
  python "${CLAUDE_PLUGIN_ROOT}/scripts/extrair_insumos.py" "<cliente>/0. Inputs e Transcrições"
  ```
- **Confira na ficha:** o acesso às contas de anúncio (classe Bloqueia), a verba mínima e máxima (classe Limita) e o endereço do site. Sem o endereço na ficha, procure nos insumos (`grep -i -E "www\.|\.com"` em `_texto/`) e grave o achado em Dados mínimos; só sem achado o site vira pendência.

**Pronto quando:** você conhece o status, a trava, a verba disponível (ou a ausência textual), os acessos e o endereço do site.

## 2. Perguntar uma vez
Numa rodada só, cada pergunta com a resposta recomendada: o que a ficha não traz (quem cuida das contas, histórico de anúncios, canal que o cliente já decidiu não usar). Teste os acessos às contas antes de perguntar. A rodada inclui a pergunta da B0 sobre o que já foi combinado com o cliente fora dos insumos.

**Pronto quando:** cada resposta está na ficha ou virou pendência com dono e data.

## 3. Coletar, em paralelo
A auditoria e os anúncios dos concorrentes são independentes: rode os dois ao mesmo tempo, cada um no modelo mais barato que dá conta.
- **Auditoria por script:** prints do site no computador e no celular, Google Meu Negócio, velocidade e SEO por página. Confira só que `auditoria.md` existe: quem lê são os analistas e o redator, e o montador aplica os caminhos dos prints. O Instagram pede login: print à mão em `tela-10.print_atual`.
  ```
  python "${CLAUDE_PLUGIN_ROOT}/scripts/coletar_auditoria.py" --site "<url do site>" --gmn "<url do perfil ou Nome, Cidade>" --saida "<semana>/_fonte/auditoria"
  ```
- **Anúncios reais dos concorrentes, só de quem o cliente nomeou e a Semana 2 achou.** A Biblioteca de Anúncios da Meta entra apenas para o concorrente que o cliente citou pelo nome e que a Semana 2 confirmou com a página oficial (link na ficha ou na tela 03). A busca vai por essa página, nunca pelo nome solto. Sem concorrente assim, a Biblioteca fica fora desta semana: a tela de Criativos traz os formatos e ângulos propostos para o cliente, rotulados como proposta, e o nome sem página vira pergunta ao cliente ("qual é a página da X?").
  Aplique `skills/pesquisa-mercado/concorrentes.md`: até quatro concorrentes nomeados e identificados por etapa, com pergunta concreta, data e filtros no registro. Empresa descoberta na pesquisa permanece fora da Biblioteca enquanto a exceção não tiver aceite explícito do curador. Ausência de anúncio nos filtros não prova ausência geral de publicidade.
  Com a página confirmada: a skill `espionar-concorrente-pro` do consultor, uma chamada por concorrente (URL da Biblioteca), sem análise por IA. Sem a skill, ou se ela falhar, print à mão de 3 a 6 anúncios ativos desse concorrente, com a data de início visível. O print é `concorrentes/<nome>/<data>/ad-NNN/image-1.jpg` (vídeo: print à mão) e vai para `tela-11.<formato>[i].print` do `textos.json`; o `meta.json` traz texto, chamada e "ativo desde". A Biblioteca mostra o anúncio e a data; gasto ela não mostra, então o deck fala de formato, ângulo e tempo no ar.
  ```
  python -X utf8 "<home do consultor>/.claude/skills/espionar-concorrente-pro/scripts/main.py" --name "<concorrente>" --no-headless --max-ads 6 --skip-analyze --output-base "<semana>/_fonte/anuncios" "<URL da Biblioteca>"
  ```
- **Exportação de 90 dias** do Meta e do Google (CSV ou XLSX), quando houver: passe ao script. Preserve gasto e custo por evento conhecido. Use o tipo informado na exportação ou `--unidade-resultado-canal "Meta=lead"` quando a homogeneidade estiver documentada. Consolide canais só após conferir evento, janela, regra de contagem e ausência de sobreposição. Se aparecer aviso sobre métrica antiga, revise seu ID e os usos no forecast.
  ```
  python "${CLAUDE_PLUGIN_ROOT}/scripts/calcular.py" --midia "<exportação do Meta>" "<exportação do Google>" --canal "Meta" "Google" --ficha "<cliente>/<Nome>.md" --periodo "últimos 90 dias" --por-campanha --saida "<semana>/_fonte/midia.resultado.json"
  ```

**Pronto quando:** `auditoria.md` existe, evidências dos anúncios identificados estão em `_fonte/anuncios` (ou em prints feitos à mão), e a exportação, quando disponível, está em Números-fonte. Ausência de histórico próprio fica registrada sem ser confundida com ausência de referência de mercado.

## 3b. Ler por lente e decidir
```
python "${CLAUDE_PLUGIN_ROOT}/scripts/leituras_semana.py" indice --numero 3 --semana "<semana>" --ficha "<cliente>/<Nome>.md"
```

Use o modelo definido no arquivo dos dois analistas e do avaliador. Se o orçamento ou outro recurso impedir uma chamada desta etapa ou da revisão, pare, diga ao consultor qual chamada faltou e por quê, e aguarde a decisão dele.

1. Abra `<semana>/_fonte/leituras/indice.json`. Na mesma mensagem, chame um `ee-trieme:analista-diagnostico` para cada lente listada em `lentes`, sem passar `model`. Na tarefa passe a semana, o id, o nome e o papel da lente, as perguntas dela com o texto, a ficha, os insumos e a saída que o índice indica. `sem_dado` traz as lentes que ficaram de fora e o insumo que faltou: registre cada uma na ficha como pendência com dono e data, ou diga por que não se aplica a este cliente.
2. Depois dos retornos, confira cada leitura desta execução:
   ```
   python "${CLAUDE_PLUGIN_ROOT}/scripts/leituras_semana.py" conferir --numero 3 "<semana>/_fonte/leituras/leitura-<id>.md"
   ```
   O comando confere os sete títulos, o limite de palavras e os itens marcados. Se a leitura for reprovada, chame a lente mais uma vez, com a mensagem do comando. Se falhar de novo, registre em `<cliente>/_ensaios-internos/registro.md` a falha e a leitura que ficou de fora, e siga com as demais.
Passe também ${CLAUDE_PLUGIN_ROOT}/padrao/investigacao.md ao analista. Escolha uma das perguntas já previstas para confrontar o pedido com outra explicação. Cruze as fontes locais e as evidências independentes de S2. Se faltar o dado interno decisivo, registre campo, período, responsável e data sem abrir outra rodada genérica.

3. Chame `ee-trieme:analista-estrategia`, sem passar `model`. Passe a semana, o índice, as leituras válidas, a ficha e o método. Indique `<semana>/_fonte/leituras/decisao.md` como saída.
4. De `decisao.md`, leia só "Resposta" e "O que faria a recomendação mudar" de cada bloco, para falar com o consultor. O resto é do redator.
5. Se chegar insumo novo depois desta etapa (exportação, acesso, auditoria refeita), rode `indice` de novo e chame só as lentes afetadas e o analista de estratégia. Guarde com outro nome as leituras e a decisão da rodada anterior.

**Pronto quando:** cada lente com insumo tem leitura conferida, `decisao.md` tem um bloco por pergunta, e cada lente sem insumo virou pendência com dono ou tem o motivo registrado.

Após duas tentativas realmente distintas sem obter uma leitura acessória, registre em <semana>/_fonte/leituras/falhas.json um objeto por ID de lente, com "secundaria":true, "tentativas" como lista dos dois relatos e "limite" com a consequência para a conclusão. Prova central ausente exige hipótese com teste. Preserve ao menos uma leitura válida.

Antes de redigir, atualize a decisão com a evidência e as contas vigentes. Confira e corrija só os blocos apontados. Se faltar evidência, formule um teste com dono e prazo conforme ${CLAUDE_PLUGIN_ROOT}/padrao/investigacao.md. O destaque deve aparecer literalmente na tela decisiva.

    python "${CLAUDE_PLUGIN_ROOT}/scripts/conferir_decisao.py" --semana "<semana>" --numero 3 --ficha "<cliente>/<Nome>.md"

## 4. Escrever, pelo redator
Antes de chamar o redator, junte o que ele vai ler em poucos arquivos:
```
python "${CLAUDE_PLUGIN_ROOT}/scripts/leituras_semana.py" pacote --numero 3 --semana "<semana>" --ficha "<cliente>/<Nome>.md"
```
O script grava `pacote-redator-N.md` e `pacote-redator.json` em `<semana>/_fonte/leituras`. Leia só a linha que ele devolve; o que faltou fica em `ausentes` do índice.

Chame `ee-trieme:redator-deck`, sem passar `model`. Passe a semana (3), `<semana>`, `<cliente>`, o nome do cliente, a ficha, `<semana>/_fonte/leituras/indice.json`, `<semana>/_fonte/leituras/pacote-redator.json` e `${CLAUDE_PLUGIN_ROOT}/skills/diagnostico-marketing/escrita-do-deck.md`. Ele faz as contas do forecast, grava o `textos.json` inteiro, o detalhe e o `uso.md`, e devolve as lacunas e as perguntas para o consultor.

Nas chamadas seguintes ao redator (a lista de erros do montador, os ajustes da revisão), rode o `pacote` de novo só se a decisão, as leituras ou a ficha mudaram.

**Pronto quando:** o redator devolveu os caminhos, e cada lacuna que ele apontou virou pendência com dono ou pergunta ao consultor.

## 5. Montar, pelo montador
Chame `ee-trieme:montador-deck`, sem passar `model`. Passe a semana (3), `<semana>`, `<cliente>`, o nome do cliente, a ficha, o modo `rascunho`, o consultor "${user_config.consultor_nome}", o cargo "${user_config.consultor_cargo}" e o mesmo `escrita-do-deck.md`. Ele gera o HTML e o DOCX, roda a conferência e conserta erro mecânico.

Erro de conteúdo ele devolve em lista. Mande a lista ao redator, numa chamada nova com os mesmos caminhos, e monte de novo. No máximo duas voltas. O que sobrar vai ao consultor, com a mensagem do verificador.

**Pronto quando:** o deck gera sem erro.

## 6. Revisão numa rodada
1. Na mesma mensagem, chame os dois revisores. Para `ee-trieme:avaliador-marketing`, use Agent sem passar `model`. Passe os caminhos de `_fonte/telas.md`, de `_fonte/textos.json`, do detalhe, da ficha, de `${CLAUDE_PLUGIN_ROOT}/skills/diagnostico-marketing/metodo-marketing.md`, da pasta `_fonte/leituras` e da saída `<cliente>/_ensaios-internos/qualidade-semana-3.md`. Chame também `/ee-trieme:ensaio-cliente <Nome> 3`. O ensaio mantém o papel de leitura pelo cliente, sem assumir a conferência técnica.
2. Junte numa lista os ajustes dos dois, as objeções do avaliador e os cortes do ensaio. Em conflito, vale o que tem prova e respeita o esqueleto; condensação segue B4, com cobertura no detalhe; aprovação segue com o consultor. Passe a lista ao redator, que aplica tudo de uma vez.
3. Chame o montador em modo `final`, com a saída do avaliador `<cliente>/_ensaios-internos/qualidade-semana-3.md`. Ele roda o estado das leituras e prepara a revisão final uma vez só. Erro ou etapa obrigatória não realizada impede conclusão técnica. A aprovação do consultor continua separada.
4. Leia ao consultor o veredito e os motivos do estado das leituras, como o montador devolveu.
5. No registro interno (`<cliente>/_ensaios-internos/registro.md`), em "Ensaios e mesa", a linha do ensaio, com a decisão do consultor sobre cada corte, e abaixo da tabela a do avaliador (data, média, defeitos marcados e arquivo). Segunda rodada, só a pedido do consultor.

**Pronto quando:** a conferência final passa sem erro, o DOCX existe, o estado das leituras foi lido ao consultor e as duas linhas estão no registro.

## 7. Decisão do consultor
Ele lê o rascunho, põe o peso da mão e decide a trava de marketing e a nota de maturidade.

## 8. Depois da reunião
Siga `${CLAUDE_PLUGIN_ROOT}/skills/estruturacao-estrategica/rotina-pos-encontro.md` com `--semana 3`. Desta semana: a trava, o forecast em Números-fonte, e a mensagem com o achado de uma frente, a validação, o gancho com data e as pendências específicas. O consultor decide o envio do HTML, do DOCX e da mensagem.
