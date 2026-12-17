# Escrita e montagem do deck · Semana 4

As seções 1 a 4 são do `redator-deck`. A seção 5 é do `montador-deck`. `<cliente>`, `<Nome>`, `<slug>` e `<semana>` vêm da tarefa; `<semana>` = `<cliente>/4. Diagnóstico Comercial`; `<slug>` = o nome em minúsculas, sem acento, com hífens. O marcador `${CLAUDE_PLUGIN_ROOT}` é a raiz do plugin, que o seu arquivo de agente informa.

## 1. O que ler

A tarefa traz `<semana>/_fonte/leituras/pacote-redator.json`. Abra-o e, depois, abra numa mensagem só todas as partes que ele lista em `partes`, o molde (`molde`) e `indice.json`. O que o `ausentes` do índice lista não existe na pasta; o que `invalidas` lista não passou na conferência da leitura. Os arquivos de origem só se reabrem para conferir um trecho.

A lista abaixo é o que o pacote traz, com o comando de cada leitura. Ficam fora do pacote as transcrições, o estado do cliente oculto, a seção 6 de `formatos-de-negocio.md` e as telas de Rastreamento (quando o CRM depender delas). Sem pacote, leia a lista em uma ou duas mensagens, com as chamadas em paralelo, e use os comandos `ler_ficha.py` e `extrair_telas.py` abaixo.

- `${CLAUDE_PLUGIN_ROOT}/skills/estruturacao-estrategica/base-de-todo-encontro.md`, `${CLAUDE_PLUGIN_ROOT}/skills/estruturacao-estrategica/esqueleto/semana-4-diagnostico-comercial.md`, `${CLAUDE_PLUGIN_ROOT}/skills/diagnostico-comercial/fluxo-comercial.md`, `${CLAUDE_PLUGIN_ROOT}/skills/diagnostico-comercial/metodo-comercial.md` e `${CLAUDE_PLUGIN_ROOT}/skills/diagnostico-comercial/biblioteca-comercial.md`.
- `<semana>/_fonte/leituras/indice.json`, `decisao.md` e as leituras válidas da mesma pasta.
- Da ficha, só o que a semana usa:
  ```
  python "${CLAUDE_PLUGIN_ROOT}/scripts/ler_ficha.py" "<cliente>/<Nome>.md" --cabecalho --secoes "Status, Contrato, Dados mínimos, Números-fonte, Meta, Direcionamento, Restrição, Pontos, Decisões por encontro, Contexto do consultor, Persona, Glossário" --obrigatorias "Status, Números-fonte"
  ```
- De `${CLAUDE_PLUGIN_ROOT}/padrao/formatos-de-negocio.md`, só a seção 6, por Grep, pelo formato da triagem.
- As transcrições, das mais recentes às mais antigas, pelo `indice.md` de `<cliente>/0. Inputs e Transcrições/_texto/`. Abra a transcrição no trecho que a leitura ou a decisão citam.
- Das Semanas 2 e 3, só a capa, "Próximos passos" e "A trava e o plano". Da Semana 2 leia também ICP e Posicionamento (PUV em decks anteriores). Na pasta de cada semana, abra o HTML de entrega, cujo nome não começa com `_` nem contém "detalhe". Os números saem de Números-fonte.
  ```
  python "${CLAUDE_PLUGIN_ROOT}/scripts/extrair_telas.py" "<deck.html>" --tela "Próximos passos" --tela "A trava e o plano" --tela "A trava deste encontro" --tela "Plano de ação" --tela "Perfil de Cliente Ideal" --tela "Concorrentes" --tela "Posicionamento" --tela "PUV" --tela "Proposta Única de Valor" --tela 2
  ```
- **Cliente oculto:** a tarefa traz o estado: realizado válido, parcial, inválido ou ausente, com evidência e razão. Mantenha a tela 04 em todos os estados: ausência não esconde o resultado nem vira nota de atendimento. Teste contaminado não recebe score; preserve evidência independente que ainda seja válida.
- Se o desenho do CRM depender de dados definidos na S3, leia também a tela Rastreamento e seu detalhe pertinente, pela extração; confirme o caminho pela regra **Operação dos dados do CRM** do esqueleto S4.
- Os `*.resultado.json` de `<semana>/_fonte`, quando existirem.
- O molde: `${CLAUDE_PLUGIN_ROOT}/moldes/semana-4.textos.json`.

## 2. Contas com fórmula própria

Calcule conversão quando as datas e os IDs mostram passagem na mesma safra e janela. Registre a fonte do denominador e dos negócios que avançaram e use `contas.json`. Com uma foto da carteira, publique contagens e indique que falta o histórico de passagem. A proporção por etapa descreve aquele arquivo.

A conta da distância e a da capacidade partem de "A conta" do bloco C1 de `decisao.md`. Confira cada parcela na origem. Grave `<semana>/_fonte/contas.json` com Write e rode o script:
```json
{"contas": [{"dado": "Conversão de proposta em venda", "formula": "fechados / propostas * 100", "unidade": "%",
  "decisivo": "sim", "entradas": {
    "fechados": {"valor": "12", "unidade": "negócios", "origem": "N21"},
    "propostas": {"valor": "48", "unidade": "propostas", "origem": "crm.txt · página 1"}}}]}
```
```
python "${CLAUDE_PLUGIN_ROOT}/scripts/calcular.py" "<semana>/_fonte/contas.json" --ficha "<cliente>/<Nome>.md"
```
Origens aceitas: id de Números-fonte (`N21`), `dados-pesquisa.json#D07`, `arquivo.txt · página 3` (de `_texto`) e `premissa: consultor, dd/mm/aaaa`. Fórmula: `+ - * / ( )`, ponto decimal, nomes das entradas, `min`, `max`, `round`, `soma`. O texto copia o valor de `*.resultado.json`. Sem arquivo do cliente, a tela mostra o que foi observado, sem percentual.

**Pronto quando:** cada número da semana está em Números-fonte, com fórmula e origem, ou a tela diz "a medir".

## 3. Escrever o conteúdo

- Parta de `${CLAUDE_PLUGIN_ROOT}/moldes/semana-4.textos.json`: mesmas chaves e mesma estrutura, com os textos do cliente no lugar dos de exemplo. Grave `<semana>/_fonte/textos.json` inteiro, numa chamada de Write. O exemplo orienta a forma; preserve verbo, objeto, responsável, condição e conclusão observável. Reduza palavras somente sem perder significado. Nenhum texto de exemplo do molde pode sobrar.
- A distância e a corda partem do bloco C1 de `decisao.md`; o processo e as dores, do bloco C2 e da leitura `processo`; o teste do dobro, do bloco C3; a escada, o funil, a qualificação e o CRM, do bloco C4. Cada tela que o índice liga a uma pergunta abre com a resposta em uma frase, a partir de "Para o deck", conferida contra as contas e as provas vigentes. Se você seguir por outro caminho, registre o motivo em `uso.md`.
- Descreva etapas, filas, decisões, transferências e alçadas que acontecem hoje; separe o retrato atual da Estrutura Ideal. Proponha papéis pela função e pela carga real. Contratação imediata pode ser recomendada quando uma função indispensável falta; não crie uma fase sem contratar por padrão.
- Grave `<semana>/_fonte/processo.json` pelo contrato de `fluxo-comercial.md`. Preserve etapas e fontes no texto e escreva o `alt` descritivo da figura. O montador gera a figura e põe o caminho em `tela-05.imagem`. Figura alta completa é consultada com zoom ou no detalhe, com recorte legível no deck.
- No fecho, aplique o teste do dobro como roteiro: sim, não ou inconclusivo. Se a evidência não fecha a causa, registre hipótese de trabalho, alternativa, evidência que pode mudar a escolha e teste decisivo. A `.corda` registra capacidade/limite atual ou o dado a medir, sem presumir um número. Reavalie por evidência ou mudança de gargalo, não só pelo calendário.
- Na composição de CRM e implantação, aplique **Operação dos dados do CRM**, usando stack, automações, apoio e dependências existentes.
- O que o esqueleto manda para o DOCX vai em `<semana>/detalhe-<slug>.html`, em até 1.500 palavras. Comece por `<section class="abertura">` antes do corpo, com contexto, meta, decisões vigentes, limites e plano. Escreva sem IDs/códigos internos.
- Com leituras válidas, grave `<semana>/_fonte/leituras/uso.md` com as colunas `Item | Lente | Destino | Motivo`. Ponha uma linha para cada item `[<lente>-<n>]` de "O que não pode ficar de fora": a tela ("tela 05"), "DOCX" ou "fora", com o motivo. Atualize os destinos junto com as correções.
- Grave sempre, inteiro a cada escrita, `<semana>/_fonte/leituras/novo-para-o-cliente.md`, com ou sem leituras válidas. Tabela `Tela | O que o cliente não sabia | De onde veio`, uma linha por tela de conteúdo da apresentação, sem Ponte, Capa e Próximos passos. "De onde veio": ID do dado ou da conta, ou fonte. Tela sem novidade leva `nada novo`; antes de devolver, traga dado coletado sobre o assunto, condense pela B4 ou mantenha a tela e escreva o motivo na célula (ex.: "tela de validação: confirma a leitura").

## 4. Antes de devolver

- Confira como autor **Operação dos dados do CRM** no `textos.json` e no detalhe pertinente.
- Releia `novo-para-o-cliente.md`: nenhuma linha `nada novo` sem motivo.
- Passe o texto por `${CLAUDE_PLUGIN_ROOT}/padrao/estilo-de-escrita.md`.
- Confira os dois JSON: abrem sem erro, e o `textos.json` tem as mesmas chaves do molde.
- Rode o `preencher_molde.py --validar` (o mesmo da seção Montagem) e conserte o que ele apontar, para o montador não devolver erro de conteúdo:
  ```
  python "${CLAUDE_PLUGIN_ROOT}/scripts/preencher_molde.py" --validar "${CLAUDE_PLUGIN_ROOT}/moldes/semana-4.html" "<semana>/_fonte/textos.json"
  ```
- Não gere a figura, o HTML nem o DOCX. Isso é do montador.

## 5. Montagem

Esta seção é do `montador-deck`. `<consultor>` e `<cargo>` vêm da tarefa.

**Ajuste localizado**

Na rota editorial, edite os campos afetados de `textos.json` e a mesma frase no detalhe quando houver repetição. Confira a decisão, preserve a prova e rode `preencher_molde.py --validar`. O montador reaproveita a figura do processo, executa o estado das leituras quando a tarefa pedir modo final e prepara com os argumentos `preparacao` do escopo. Devolva o resultado da verificação atual para o aceite.

1. **Figura do processo.** Gere a figura fora do pacote e ponha o PNG em `tela-05.imagem` do `textos.json`. Sem navegador, omita `--png` e mantenha a alternativa textual.
   ```
   python "${CLAUDE_PLUGIN_ROOT}/scripts/desenhar_processo.py" "<semana>/_fonte/processo.json" --svg "<semana>/_fonte/processo.svg" --png "<semana>/_fonte/processo.png"
   ```
2. **Rascunho.** O HTML sai sempre do molde; `--listar` mostra os caminhos que ele espera.
   ```
   python "${CLAUDE_PLUGIN_ROOT}/scripts/preencher_molde.py" --validar "${CLAUDE_PLUGIN_ROOT}/moldes/semana-4.html" "<semana>/_fonte/textos.json"
   python "${CLAUDE_PLUGIN_ROOT}/scripts/preparar_entrega.py" "<semana>/_fonte/textos.json" "<semana>" --semana 4 --cliente "<Nome>" --ficha "<cliente>/<Nome>.md" --modo rascunho --consultor "<consultor>" --cargo "<cargo>"
   ```
   O preparador atualiza `_fonte/telas.md` e o manifesto. O gatilho reconhece a conferência básica pelos hashes; corrija o erro mecânico e prepare novamente.
3. **Estado das leituras**, no modo `final`, antes de gravar o manifesto. A tarefa traz o arquivo da avaliação.
   ```
   python "${CLAUDE_PLUGIN_ROOT}/scripts/leituras_semana.py" estado --numero 4 --semana "<semana>" --deck --avaliacao "<cliente>/_ensaios-internos/qualidade-semana-4.md"
   ```
   Devolva o veredito e os motivos como o script escreveu.
4. **Final**, só quando a tarefa pedir o modo `final`. Uma vez só, depois da última correção:
   ```
   python "${CLAUDE_PLUGIN_ROOT}/scripts/preparar_entrega.py" "<semana>/_fonte/textos.json" "<semana>" --semana 4 --cliente "<Nome>" --ficha "<cliente>/<Nome>.md" --modo final --exigir-decisao --fontes online --detalhe "<semana>/detalhe-<slug>.html" --consultor "<consultor>" --cargo "<cargo>"
   ```
   Sem detalhe, omita `--detalhe`. Em acervo congelado, use `--fontes congeladas --coleta "<semana>/_fonte/coleta"`; não pesquise fora dele. Depois da última correção, prepare novamente a revisão final, inclusive sua extração; avaliação experimental usa os hashes finais. Erro se corrige; aviso se lê e se devolve quando é real. Número calculado que o `checar_fontes.py` não acha na página é esperado: a fonte dele é a conta.
