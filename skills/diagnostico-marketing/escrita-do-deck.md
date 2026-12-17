# Escrita e montagem do deck · Semana 3

As seções 1 a 4 são do `redator-deck`. A seção 5 é do `montador-deck`. `<cliente>`, `<Nome>`, `<slug>` e `<semana>` vêm da tarefa; `<semana>` = `<cliente>/3. Diagnóstico de Marketing`; `<slug>` = o nome em minúsculas, sem acento, com hífens. O marcador `${CLAUDE_PLUGIN_ROOT}` é a raiz do plugin, que o seu arquivo de agente informa.

## 1. O que ler

A tarefa traz `<semana>/_fonte/leituras/pacote-redator.json`. Abra-o e, depois, abra numa mensagem só todas as partes que ele lista em `partes`, o molde (`molde`) e `indice.json`. O que o `ausentes` do índice lista não existe na pasta; o que `invalidas` lista não passou na conferência da leitura. Os arquivos de origem só se reabrem para conferir um trecho.

A lista abaixo é o que o pacote traz, com o comando de cada leitura. Ficam fora do pacote a nota de preparo, as transcrições e os padrões lidos por Grep. Sem pacote, leia a lista em uma ou duas mensagens, com as chamadas em paralelo, e use os comandos `ler_ficha.py` e `extrair_telas.py` abaixo.

- `${CLAUDE_PLUGIN_ROOT}/skills/estruturacao-estrategica/base-de-todo-encontro.md`, `${CLAUDE_PLUGIN_ROOT}/skills/estruturacao-estrategica/esqueleto/semana-3-diagnostico-marketing.md`, `${CLAUDE_PLUGIN_ROOT}/skills/diagnostico-marketing/metodo-marketing.md` e `${CLAUDE_PLUGIN_ROOT}/skills/diagnostico-marketing/biblioteca-marketing.md`.
- `<semana>/_fonte/leituras/indice.json`, `decisao.md` e as leituras válidas da mesma pasta.
- Da ficha, só o que a semana usa:
  ```
  python "${CLAUDE_PLUGIN_ROOT}/scripts/ler_ficha.py" "<cliente>/<Nome>.md" --cabecalho --secoes "Status, Contrato, Dados mínimos, Números-fonte, Meta, Direcionamento, Restrição, Pontos, Decisões por encontro, Contexto do consultor, Persona, Glossário" --obrigatorias "Status, Números-fonte"
  ```
- A nota de preparo e as transcrições, das mais recentes às mais antigas, pelo `indice.md` de `<cliente>/0. Inputs e Transcrições/_texto/`. Abra a transcrição no trecho que a leitura ou a decisão citam.
- Da Semana 2, só a capa, Posicionamento (ou PUV, nome anterior), "Próximos passos" e "A trava e o plano". Os números saem de Números-fonte. Em `2. Pesquisa de Mercado`, localize o HTML de entrega, cujo nome não começa com `_` nem contém "detalhe".
  ```
  python "${CLAUDE_PLUGIN_ROOT}/scripts/extrair_telas.py" "<deck-da-semana-2.html>" --tela "Próximos passos" --tela "Concorrentes" --tela "Posicionamento" --tela "PUV" --tela "Proposta Única de Valor" --tela "A trava e o plano" --tela "A trava deste encontro" --tela "Plano de ação" --tela 2
  ```
- Dos padrões, só a seção da semana, por Grep: `${CLAUDE_PLUGIN_ROOT}/padrao/metodo-pse.md`, `${CLAUDE_PLUGIN_ROOT}/padrao/formatos-de-negocio.md` (Semana 3 e maturidade) e `${CLAUDE_PLUGIN_ROOT}/padrao/mapa-de-pessoas.md`. O visual vem pronto no molde.
- `<semana>/_fonte/auditoria/auditoria.md` e os `meta.json` de `<semana>/_fonte/anuncios`, quando existirem.
- O molde: `${CLAUDE_PLUGIN_ROOT}/moldes/semana-3.textos.json`.

## 2. Forecast pela base disponível

Se a decisão for aumentar verba, use `${CLAUDE_PLUGIN_ROOT}/padrao/teto-aquisicao.md`. Concilie evento com CRM, ERP ou PDV antes de projetar o efeito.

A função e a ordem das frentes partem das respostas de M1 e M2 de `decisao.md`, e a conta parte de "A conta" de M4. Confira cada parcela na origem. O resultado sai do `calcular.py`.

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

## 3. Escrever o conteúdo

- Parta de `${CLAUDE_PLUGIN_ROOT}/moldes/semana-3.textos.json`: mesmas chaves e mesma estrutura, com os textos do cliente no lugar dos de exemplo, a partir da decisão, das leituras, da ficha, dos insumos e do esqueleto. Grave `<semana>/_fonte/textos.json` inteiro, numa chamada de Write. O exemplo orienta a forma; preserve verbo, objeto, responsável, condição e conclusão observável. Reduza palavras somente sem perder significado. Nenhum texto de exemplo do molde pode sobrar.
- Frente que o cliente decidiu não usar fica `false` em `opcionais`.
- Para compor Rastreamento e os canais, aplique **Resultado e destino dos canais** do esqueleto; escreva a estratégia por frente antes do forecast. Preserve funções diferentes de busca e contas quando ambas se aplicam. Uma frente não é desativada apenas por faltar histórico próprio se há referência pertinente e teste viável.
- Cada tela que o índice liga a uma pergunta abre com a resposta em uma frase. Parta de "Para o deck" e confira a frase contra as contas e as provas vigentes. O fundamento completo vai para o detalhe. Se você seguir por outro caminho, registre o motivo em `uso.md`.
- Deixe os campos de print e de imagem como o molde traz. O montador põe os caminhos.
- O que a tela não comporta (autor e método do LIFT, derivação do forecast, fontes, notas da auditoria) vai para `<semana>/detalhe-<slug>.html`, em até 1.500 palavras. Abra o detalhe com `<section class="abertura">` antes do corpo: contexto, meta, decisões vigentes, limites e plano. Use linguagem natural e omita IDs e códigos internos.
- Com leituras válidas, grave `<semana>/_fonte/leituras/uso.md` com as colunas `Item | Lente | Destino | Motivo`. Ponha uma linha para cada item `[<lente>-<n>]` de "O que não pode ficar de fora": a tela ("tela 08"), "DOCX" ou "fora", com o motivo. Atualize os destinos junto com as correções.
- Grave sempre, inteiro a cada escrita, `<semana>/_fonte/leituras/novo-para-o-cliente.md`, com ou sem leituras válidas. Tabela `Tela | O que o cliente não sabia | De onde veio`, uma linha por tela de conteúdo da apresentação, sem Ponte, Capa e Próximos passos. "De onde veio": ID do dado ou da conta, ou fonte. Tela sem novidade leva `nada novo`; antes de devolver, traga dado coletado sobre o assunto, condense pela B4 ou mantenha a tela e escreva o motivo na célula (ex.: "tela de validação: confirma a leitura").

## 4. Antes de devolver

- Confira como autor **Resultado e destino dos canais** no `textos.json` e no detalhe que fundamenta o forecast.
- Releia `novo-para-o-cliente.md`: nenhuma linha `nada novo` sem motivo.
- Passe o texto por `${CLAUDE_PLUGIN_ROOT}/padrao/estilo-de-escrita.md`.
- Confira o JSON: ele abre sem erro e tem as mesmas chaves do molde.
- Rode o `preencher_molde.py --validar` (o mesmo da seção Montagem) e conserte o que ele apontar, para o montador não devolver erro de conteúdo:
  ```
  python "${CLAUDE_PLUGIN_ROOT}/scripts/preencher_molde.py" --validar "${CLAUDE_PLUGIN_ROOT}/moldes/semana-3.html" "<semana>/_fonte/textos.json"
  ```
- Não gere o HTML. Isso é do montador.

## 5. Montagem

Esta seção é do `montador-deck`. `<consultor>` e `<cargo>` vêm da tarefa.

**Ajuste localizado**

Na rota editorial, edite os campos afetados de `textos.json` e a mesma frase no detalhe quando houver repetição. Confira a decisão, preserve a prova e rode `preencher_molde.py --validar`. O montador reaproveita os prints, executa o estado das leituras quando a tarefa pedir modo final e prepara com os argumentos `preparacao` do escopo. Devolva o resultado da verificação atual para o aceite.

1. **Prints.** Se existir `<semana>/_fonte/auditoria/auditoria.json`, aplique os caminhos de `molde_s3` (com o prefixo `auditoria/`) aos campos correspondentes do `textos.json`. Os prints dos anúncios ficam em `<semana>/_fonte/anuncios`: `concorrentes/<nome>/<data>/ad-NNN/image-1.jpg` vai para `tela-11.<formato>[i].print`. O print do Instagram é feito à mão em `tela-10.print_atual`: se faltar, devolva como aviso.
2. **Rascunho.** O HTML sai sempre do molde; `--listar` mostra os caminhos que ele espera.
   ```
   python "${CLAUDE_PLUGIN_ROOT}/scripts/preencher_molde.py" --validar "${CLAUDE_PLUGIN_ROOT}/moldes/semana-3.html" "<semana>/_fonte/textos.json"
   python "${CLAUDE_PLUGIN_ROOT}/scripts/preparar_entrega.py" "<semana>/_fonte/textos.json" "<semana>" --semana 3 --cliente "<Nome>" --ficha "<cliente>/<Nome>.md" --modo rascunho --consultor "<consultor>" --cargo "<cargo>"
   ```
   O preparador atualiza `_fonte/telas.md` e o manifesto. O gatilho reconhece a conferência básica pelos hashes; corrija o erro mecânico e prepare novamente.
3. **Estado das leituras**, no modo `final`, antes de gravar o manifesto. A tarefa traz o arquivo da avaliação.
   ```
   python "${CLAUDE_PLUGIN_ROOT}/scripts/leituras_semana.py" estado --numero 3 --semana "<semana>" --deck --avaliacao "<cliente>/_ensaios-internos/qualidade-semana-3.md"
   ```
   Devolva o veredito e os motivos como o script escreveu.
4. **Final**, só quando a tarefa pedir o modo `final`. Uma vez só, depois da última correção:
   ```
   python "${CLAUDE_PLUGIN_ROOT}/scripts/preparar_entrega.py" "<semana>/_fonte/textos.json" "<semana>" --semana 3 --cliente "<Nome>" --ficha "<cliente>/<Nome>.md" --modo final --exigir-decisao --fontes online --detalhe "<semana>/detalhe-<slug>.html" --consultor "<consultor>" --cargo "<cargo>"
   ```
   Sem detalhe, omita `--detalhe`. Em acervo congelado, use `--fontes congeladas --coleta "<semana>/_fonte/coleta"`; não pesquise fora dele. Depois da última correção, prepare novamente a revisão final, inclusive sua extração; avaliação experimental usa os hashes finais. Erro se corrige; aviso se lê e se devolve quando é real. Número calculado que o `checar_fontes.py` não acha na página é esperado: a fonte dele é a conta.
