---
name: diagnostico-marketing
description: "Use quando o consultor pedir a Semana 3 da Estruturação Estratégica, o Diagnóstico de Marketing de um cliente. Use quando pedir a auditoria de canais, o forecast de mídia, o CRO ou a análise dos anúncios dos concorrentes. Use quando trouxer a transcrição ou o retorno do Diagnóstico de Marketing para registrar."
model: sonnet
argument-hint: "[Nome do cliente]"
---

# Diagnóstico de Marketing · Semana 3

Antes de preparar material, aplique [Modalidade e comandos diretos](../estruturacao-estrategica/modalidade.md) com o comando `diagnostico-marketing`.

Sem o nome, pergunte. `<cliente>` = `EE/Clientes/<N>. <Nome>`; `<slug>` = o nome em minúsculas, sem acento, com hífens; `<semana>` = `<cliente>/3. Diagnóstico de Marketing`. O que vai em cada tela está no esqueleto da semana; aqui ficam os passos e os comandos.

**O que a semana entrega:** leitura por evidência das frentes de marketing, prioridade e ação por frente, e um forecast que usa a base disponível. O formato e a quantidade de cenários dependem da qualidade das referências e da pergunta econômica.

## 1. Ler
- `${CLAUDE_PLUGIN_ROOT}/skills/estruturacao-estrategica/base-de-todo-encontro.md`, `${CLAUDE_PLUGIN_ROOT}/skills/estruturacao-estrategica/esqueleto/semana-3-diagnostico-marketing.md` e `${CLAUDE_PLUGIN_ROOT}/skills/diagnostico-marketing/metodo-marketing.md`, que dá a ordem do raciocínio da semana.
- Da ficha, só o que a semana usa:
  ```
  python "${CLAUDE_PLUGIN_ROOT}/scripts/ler_ficha.py" "<cliente>/<Nome>.md" --cabecalho --secoes "Status, Contrato, Dados mínimos, Números-fonte, Meta, Direcionamento, Restrição, Pontos, Decisões por encontro, Contexto do consultor, Persona, Glossário" --obrigatorias "Status, Números-fonte"
  ```
- A nota de preparo e as transcrições, das mais recentes às mais antigas, pelo `indice.md` dos blocos. Insumo novo: rode a extração e leia pelo `_texto/`:
  ```
  python "${CLAUDE_PLUGIN_ROOT}/scripts/extrair_insumos.py" "<cliente>/0. Inputs e Transcrições"
  ```
- Da Semana 2, só a capa, Posicionamento (ou PUV, nome anterior), "Próximos passos" e "A trava e o plano". Os números saem de Números-fonte. Em `2. Pesquisa de Mercado`, localize o HTML de entrega, cujo nome não começa com `_` nem contém "detalhe".
  ```
  python "${CLAUDE_PLUGIN_ROOT}/scripts/extrair_telas.py" "<deck-da-semana-2.html>" --tela "Próximos passos" --tela "Concorrentes" --tela "Posicionamento" --tela "PUV" --tela "Proposta Única de Valor" --tela "A trava e o plano" --tela "A trava deste encontro" --tela "Plano de ação" --tela 2
  ```
- Dos padrões, só a seção da semana, por Grep: `metodo-pse.md`, `formatos-de-negocio.md` (Semana 3 e maturidade), `mapa-de-pessoas.md`. O visual vem pronto no molde.
- **Confira na ficha:** o acesso às contas de anúncio (classe Bloqueia), a verba mínima e máxima (classe Limita) e o endereço do site. Sem o endereço na ficha, procure nos insumos (`grep -i -E "www\.|\.com"` em `_texto/`) e grave o achado em Dados mínimos; só sem achado o site vira pendência.

**Pronto quando:** cada frente relevante tem público, função, abordagem, conversão, destino e limite; conhece a trava, a verba disponível (ou a ausência textual) e os acessos; os rótulos refletem as evidências.

## 2. Perguntar uma vez
Numa rodada só, cada pergunta com a resposta recomendada: o que a ficha e as transcrições não trazem (quem cuida das contas, histórico de anúncios, canal que o cliente já decidiu não usar). Teste os acessos às contas antes de perguntar.

**Pronto quando:** cada resposta está na ficha ou virou pendência com dono e data.

## 3. Coletar, em paralelo
A auditoria e os anúncios dos concorrentes são independentes: rode os dois ao mesmo tempo, cada um no modelo mais barato que dá conta.
- **Auditoria por script:** prints do site no computador e no celular, Google Meu Negócio, velocidade e SEO por página. Você lê só `auditoria.md`; os caminhos dos prints para o `textos.json` estão em `molde_s3` do `auditoria.json` (com o prefixo `auditoria/`). O Instagram pede login: print à mão em `tela-10.print_atual`.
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
   O comando confere os sete títulos, o limite de palavras e os itens marcados. Confira também cada conclusão decisiva na origem citada. Se a leitura for reprovada ou a conclusão não tiver prova, chame a lente mais uma vez. Se falhar de novo, registre em `<cliente>/_ensaios-internos/registro.md` a falha e a leitura que ficou de fora, e siga com as demais.
3. Chame `ee-trieme:analista-estrategia`, sem passar `model`. Passe a semana, o índice, as leituras válidas, a ficha e o método. Indique `<semana>/_fonte/leituras/decisao.md` como saída.
4. Leia `decisao.md`. A resposta de cada pergunta orienta as telas que o índice liga a ela. "A conta" orienta o forecast do passo 4. "O que faria a recomendação mudar" entra nas condições das ações. Você decide a redação e confere cada fato na origem.
5. Se chegar insumo novo depois desta etapa (exportação, acesso, auditoria refeita), rode `indice` de novo e chame só as lentes afetadas e o analista de estratégia. Guarde com outro nome as leituras e a decisão da rodada anterior.

**Pronto quando:** cada lente com insumo tem leitura conferida, `decisao.md` tem um bloco por pergunta, e cada lente sem insumo virou pendência com dono ou tem o motivo registrado.

## 4. Forecast pela base disponível
Se a decisão for aumentar verba, use [Teto de aquisição e pedidos necessários](../../padrao/teto-aquisicao.md). Concilie evento com CRM, ERP ou PDV antes de projetar o efeito.

Com `decisao.md`, a função e a ordem das frentes partem das respostas de M1 e M2, e a conta parte de "A conta" de M4. Confira cada parcela na origem. O resultado continua saindo do `calcular.py`.

Defina primeiro a função e prioridade das frentes; depois faça o forecast. Separe verba disponível, histórico do cliente, referência de custo, hipótese de conversão, cenário condicional e resultado observado. Ausência de histórico não elimina uma referência defensável; dado com `valor: null` ou de prova fraca fica fora de número decisivo. Escolha apenas os cenários que os dados e a decisão sustentam; não preencha três cenários por padrão. Sem base para retorno numérico, apresente teste, verba/limite disponível e condição de avanço. O forecast e qualquer outra conta vão em `<semana>/_fonte/contas.json`; grave com Write e rode o script:
```json
{"contas": [{"dado": "Leads por mês, cenário conservador", "formula": "verba / custo", "unidade": "leads",
  "periodo": "mês", "decisivo": "sim", "usado_em": "S3 · forecast", "entradas": {
    "verba": {"valor": "R$ 3.000", "unidade": "R$", "origem": "N05"},
    "custo": {"valor": "R$ 25,00", "unidade": "R$", "origem": "relatorio-meta.txt · página 2"}}}]}
```
```
python "${CLAUDE_PLUGIN_ROOT}/scripts/calcular.py" "<semana>/_fonte/contas.json" --ficha "<cliente>/<Nome>.md"
```
Origens aceitas: id de Números-fonte (`N05`), `dados-pesquisa.json#D07`, `arquivo.txt · página 3` (de `_texto`) e `premissa: consultor, dd/mm/aaaa`. Fórmula: `+ - * / ( )`, ponto decimal, nomes das entradas, `min`, `max`, `round`, `soma`. O texto copia o valor de `*.resultado.json`, no formato dele.

**Pronto quando:** cada número do forecast está em Números-fonte, com fórmula e origem.

## 5. Escrever o deck
- Copie `${CLAUDE_PLUGIN_ROOT}/moldes/semana-3.textos.json` para `<semana>/_fonte/textos.json` com `shutil.copyfile` e troque os textos de exemplo pelos do cliente, a partir da ficha, dos insumos e do esqueleto. Edite campo a campo, com a ferramenta Edit. O exemplo orienta a forma; preserve verbo, objeto, responsável, condição e conclusão observável. Reduza palavras somente sem perder significado.
- Frente que o cliente decidiu não usar fica `false` em `opcionais`.
- Para compor Rastreamento e os canais, aplique **Resultado e destino dos canais** do esqueleto; escreva a estratégia por frente antes do forecast. Preserve funções diferentes de busca e contas quando ambas se aplicam. Uma frente não é desativada apenas por faltar histórico próprio se há referência pertinente e teste viável.
- Com `decisao.md`, cada tela que o índice liga a uma pergunta abre com a resposta em uma frase. Parta de "Para o deck" e confira a frase contra as contas e as provas vigentes. O fundamento completo vai para o detalhe. Se você seguir por outro caminho, registre o motivo em `uso.md`.
- Com leituras válidas, grave `<semana>/_fonte/leituras/uso.md` com as colunas `Item | Lente | Destino | Motivo`. Ponha uma linha para cada item `[<lente>-<n>]` de "O que não pode ficar de fora": a tela ("tela 08"), "DOCX" ou "fora", com o motivo. Atualize os destinos junto com as correções.
- Gere o HTML (o HTML sai sempre do molde; `--listar` mostra os caminhos que ele espera):
  ```
  python "${CLAUDE_PLUGIN_ROOT}/scripts/preencher_molde.py" --validar "${CLAUDE_PLUGIN_ROOT}/moldes/semana-3.html" "<semana>/_fonte/textos.json"
  python "${CLAUDE_PLUGIN_ROOT}/scripts/preparar_entrega.py" "<semana>/_fonte/textos.json" "<semana>" --semana 3 --cliente "<Nome>" --ficha "<cliente>/<Nome>.md" --modo rascunho --consultor "${user_config.consultor_nome}" --cargo "${user_config.consultor_cargo}"
  ```
- O que a tela não comporta (autor e método do LIFT, derivação do forecast, fontes, notas da auditoria) vai para `<semana>/detalhe-<slug>.html`, em até 1.500 palavras. Abra o detalhe com `<section class="abertura">` antes do corpo: contexto, meta, decisões vigentes, limites e plano. Use linguagem natural e omita IDs e códigos internos.
- O preparador atualiza `_fonte/telas.md` e o manifesto. O gatilho reconhece a conferência básica pelos hashes; corrija erros e prepare novamente.

**Pronto quando:** o deck gera sem erro.

## 6. Revisão numa rodada
1. Com o deck completo e sem erro, confira como autor **Resultado e destino dos canais** no `textos.json`, na extração e no detalhe que fundamenta o forecast. Depois, na mesma mensagem, chame os dois revisores. Para `ee-trieme:avaliador-marketing`, use Agent sem passar `model`. Passe os caminhos de `_fonte/telas.md`, de `_fonte/textos.json`, do detalhe, da ficha, de `${CLAUDE_PLUGIN_ROOT}/skills/diagnostico-marketing/metodo-marketing.md`, da pasta `_fonte/leituras` e da saída `<cliente>/_ensaios-internos/qualidade-semana-3.md`. Chame também `/ee-trieme:ensaio-cliente <Nome> 3`. O ensaio mantém o papel de leitura pelo cliente, sem assumir essa conferência técnica.
2. Junte numa lista os ajustes dos dois, as objeções do avaliador e os cortes do ensaio. Em conflito, vale o que tem prova e respeita o esqueleto; condensação segue B4, com cobertura no detalhe; aprovação segue com o consultor. Aplique tudo de uma vez (a ficha primeiro, se mexer em número; depois o `textos.json`), reconcilie a revisão corrigida pela mesma regra e prepare a revisão final no próximo passo.
3. Conferência final, uma vez só, com a passada por `padrao/estilo-de-escrita.md`. Sem detalhe, gere o DOCX sem `--detalhe`.
   ```
   python "${CLAUDE_PLUGIN_ROOT}/scripts/preparar_entrega.py" "<semana>/_fonte/textos.json" "<semana>" --semana 3 --cliente "<Nome>" --ficha "<cliente>/<Nome>.md" --modo final --fontes online --detalhe "<semana>/detalhe-<slug>.html" --consultor "${user_config.consultor_nome}" --cargo "${user_config.consultor_cargo}"
   ```
   Sem detalhe, omita `--detalhe`. Em acervo congelado, use `--fontes congeladas --coleta "<semana>/_fonte/coleta"`; não pesquise fora dele. Depois da última correção, prepare novamente a revisão final, inclusive sua extração; avaliação experimental usa os hashes finais. Erro ou etapa obrigatória não realizada impede conclusão técnica. A aprovação do consultor continua separada. Erro se corrige; aviso se lê e se corrige quando é real. Número calculado que o `checar_fontes.py` não acha na página é esperado: a fonte dele é a conta.
4. Rode o estado das leituras sobre a revisão final. Leia ao consultor o veredito e os motivos como aparecem.
   ```
   python "${CLAUDE_PLUGIN_ROOT}/scripts/leituras_semana.py" estado --numero 3 --semana "<semana>" --deck --avaliacao "<cliente>/_ensaios-internos/qualidade-semana-3.md"
   ```
5. No registro interno (`<cliente>/_ensaios-internos/registro.md`), em "Ensaios e mesa", a linha do ensaio, com a decisão do consultor sobre cada corte, e abaixo da tabela a do avaliador (data, média, defeitos marcados e arquivo). Segunda rodada, só a pedido do consultor.

**Pronto quando:** a conferência final passa sem erro, o DOCX existe, o estado das leituras foi lido ao consultor e as duas linhas estão no registro.

## 7. Decisão do consultor
Ele lê o rascunho, põe o peso da mão e decide a trava de marketing e a nota de maturidade.

## 8. Depois da reunião
Siga `${CLAUDE_PLUGIN_ROOT}/skills/estruturacao-estrategica/rotina-pos-encontro.md` com `--semana 3`. Desta semana: a trava, o forecast em Números-fonte, e a mensagem com o achado de uma frente, a validação, o gancho com data e as pendências específicas. O consultor decide o envio do HTML, do DOCX e da mensagem.

Após registrar as decisões, leia Landing page na ficha. Se confirmada no escopo, encaminhe `/ee-trieme:landing-page <Nome>` para produzir a primeira versão entre S3 e S4. Decisão ausente: o guia resolve com o consultor. Sem LP, siga à S4; falta de MCP ou ativo visual não impede o encontro.
