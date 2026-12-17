# Escrita e montagem do deck · Semana 2

As seções 1 a 5 são do `redator-deck`. A seção 6 é do `montador-deck`. `<cliente>`, `<Nome>`, `<slug>` e `<semana>` vêm da tarefa; `<semana>` = `<cliente>/2. Pesquisa de Mercado`; `<slug>` = o nome em minúsculas, sem acento, com hífens. O marcador `${CLAUDE_PLUGIN_ROOT}` é a raiz do plugin, que o seu arquivo de agente informa. Onde o texto cita um passo, é o passo do guia da Semana 2 (`${CLAUDE_PLUGIN_ROOT}/skills/pesquisa-mercado/SKILL.md`): os passos 6, 7 e 8 são as seções 2, 3 e 4 deste arquivo; os outros a conversa principal conduz.

## 1. O que ler

Leia tudo numa ou duas mensagens, com as chamadas em paralelo. Os arquivos de origem só se reabrem para conferir um trecho.

- `${CLAUDE_PLUGIN_ROOT}/skills/estruturacao-estrategica/base-de-todo-encontro.md`, `${CLAUDE_PLUGIN_ROOT}/skills/estruturacao-estrategica/esqueleto/semana-2-pesquisa-mercado.md`, `${CLAUDE_PLUGIN_ROOT}/padrao/estilo-de-escrita.md`, `${CLAUDE_PLUGIN_ROOT}/skills/pesquisa-mercado/recorte-do-mercado.md` e `${CLAUDE_PLUGIN_ROOT}/skills/pesquisa-mercado/indice-docx.md`. Sob demanda, da mesma pasta: `fontes.md`, `adaptacao_modelos.md` e `concorrentes.md`.
- Da ficha, só o que a semana usa:
  ```
  python "${CLAUDE_PLUGIN_ROOT}/scripts/ler_ficha.py" "<cliente>/<Nome>.md" --cabecalho --secoes "Status, Dados mínimos, Números-fonte, Meta, Persona, Direcionamento, Restrição, Pontos, Decisões por encontro, Contexto do consultor" --obrigatorias "Status, Dados mínimos, Números-fonte"
  ```
- Do Kickoff, o `indice.md` dos blocos em `<cliente>/0. Inputs e Transcrições/_texto/` e só os blocos de dor, comprador, concorrência, preço e objeção.
- Em `<semana>/_fonte`: `pesquisa-entrada.json`, `provas-cliente.md`, `placar-pesquisa.json`, `recorte-mercado.json` e `recorte-mercado.resultado.json`, `contas.json` e `contas.resultado.json`, quando existirem.
- Em `<semana>/_fonte/leituras`: `indice.json`, as fatias `dados-<id>.md`, as leituras válidas `leitura-<id>.md` e `decisao.md`. Leia os dados pelas fatias. Para um item do placar que ficou fora delas, procure suas linhas por camada e item em `dados-pesquisa.json`. Confira fonte, link e trecho pelo ID na coleta. Sem fatias, consulte os dados consolidados.
- O modelo: `${CLAUDE_PLUGIN_ROOT}/skills/pesquisa-mercado/gerador/modelo-pesquisa.json`, ou o `<semana>/_fonte/conteudo.json` que já existir.

## 2. Contas e escada da estimativa

Comece por “A conta que vale fazer” das leituras e “A conta” de `decisao.md`, quando existirem. Confira as parcelas nas fatias e nas provas. Use a escada para TAM, SAM e SOM em R$ e em compradores, mercado em R$ e participação. Cada “A conta que vale fazer” de uma leitura válida tem destino: a conta é feita pela escada, ou fica registrada por que as parcelas não permitem. Devolva essa lista na resposta.

As contas de mercado são as que o `recorte_mercado.py` gerou no passo 4b: mercado de comparação, participação e recorte por base, o centro de cada premissa da meta e, quando o recorte traz os dados, o crescimento da curva de vários anos, o recorte por parte e os compradores do recorte. Elas já estão em `contas.json`, com `"caminho": "recorte"`; não as refaça nem as edite. Quem discordar do recorte segue `recorte-do-mercado.md`. As outras contas (fatia da meta, SOM, a conta de baixo para cima) usam como entrada os resultados do recorte, pelos ids de Números-fonte, e não as linhas de dados de novo. A fatia da meta é medida dentro do recorte, e não contra o país. Com o total de compradores do recorte, grave também a conta `clientes que a meta pede ÷ compradores do recorte` e mostre na tela 02 como "1 em cada N". Se você regravar `contas.json`, rode o `recorte_mercado.py contas` do passo 4b antes do `calcular.py`: ele repõe as contas do recorte sem duplicar.

1. Use **dado direto** com fonte. Quando a conta responder a um item da camada, liste `camada.item` em `cobre`, no nível da conta. Use uma entrada com fonte, o nome dessa entrada como fórmula e a unidade de origem no resultado.
2. Componha **parcelas com fonte**, em `estimativa.degrau: 2`. Use, por exemplo, compradores vezes gasto, mercado de referência vezes peso do recorte no PIB ou população vezes gasto por pessoa. Mostre receita sobre mercado e parcela igual, que é um dividido pelo número de concorrentes.
3. Componha com **premissa proposta**, em `estimativa.degrau: 3`. Use até duas por conta. Cada entrada tem `fundamento`, `piso`, `teto` e origem `premissa: consultoria (proposta), dd/mm/aaaa`. No bloco `estimativa`, escreva `teste` e `substitui_quando`. O consultor confirma no passo 10.
4. Registre **lacuna** quando as parcelas não sustentarem a estimativa. Mostre as tentativas e o que destrava, uma vez no deck e com detalhe no DOCX.

Para mercado em R$, use dois caminhos quando houver parcelas. Na conta de cima para baixo, aplique ao mercado de comparação a participação do recorte; é a conta do recorte, já gerada. Na de baixo para cima, multiplique compradores por gasto anual por comprador e grave a conta com `"caminho": "baixo_para_cima"`; outra conta de mercado fora do recorte o placar acusa. Grave cada caminho em `contas.json`, com o mesmo item em `cobre`. Se divergirem, mostre os dois, indique o principal e justifique. O principal é o do recorte, pela base principal. Com um caminho só, informe que falta a segunda conta. O SOM usa capacidade da ficha, horizonte explícito e `cobre: []`. Compare o SOM com a fatia do SAM que representa e use a meta como referência.

Toda estimativa lista em `estimativa.cobre` os itens `camada.item` que responde. Na tela, mostre o rótulo "estimativa V4", a faixa e a conta. Nas telas que respondem a perguntas de decisão, apresente a faixa na comparação e leve a conta completa ao DOCX, como no passo 8. A estimativa orienta cenários e decisões condicionais. A prova factual vem das fontes.

Grave `contas.json` inteiro, numa chamada de Write, com as contas do recorte que já estão nele; use Edit só nos ajustes. Depois rode, na ordem:
```
python "${CLAUDE_PLUGIN_ROOT}/scripts/recorte_mercado.py" contas --semana "<semana>" --ficha "<cliente>/<Nome>.md"
python "${CLAUDE_PLUGIN_ROOT}/scripts/calcular.py" "<semana>/_fonte/contas.json" --ficha "<cliente>/<Nome>.md" --dados "<semana>/_fonte/dados-pesquisa.json"
python "${CLAUDE_PLUGIN_ROOT}/scripts/pesquisa_camadas.py" placar --semana "<semana>" --contas "<semana>/_fonte/contas.resultado.json"
```
Cada entrada leva valor, unidade e origem rastreável (ID da ficha, ID do dado, arquivo e página, ou premissa proposta). Fórmula usa ponto decimal, nomes de entradas, `+ - * / ( )`, `min`, `max`, `round` e `soma`. Corrija erros na entrada e copie o valor e a faixa de `contas.resultado.json`.

Leia o placar com as contas. Para cada camada com parcelas e nenhum item respondido, monte uma conta pela escada ou registre por que as parcelas não permitem calculá-la. Depois de acrescentar ou corrigir contas, rode o placar de novo com os resultados atualizados.

**Pronto quando:** o placar rodou com os resultados das contas, cada conta tem fórmula e origem na ficha, os cenários estão rotulados e as lacunas têm tentativas e próxima verificação.

Após calcular, atualize no bloco principal a conclusão e o ID determinante, conforme ${CLAUDE_PLUGIN_ROOT}/padrao/investigacao.md. Antes de escolher os títulos rode a conferência abaixo. Corrija só a pendência indicada. Sem evidência, proponha o teste com responsável, medida e prazo.

    python "${CLAUDE_PLUGIN_ROOT}/scripts/conferir_decisao.py" --semana "<semana>" --numero 2 --ficha "<cliente>/<Nome>.md"

## 3. Ideia central e títulos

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

## 4. Escrever o conteúdo

- Parta de `${CLAUDE_PLUGIN_ROOT}/skills/pesquisa-mercado/gerador/modelo-pesquisa.json` (ou do `<semana>/_fonte/conteudo.json`, se já existir) e troque cada "PREENCHER:" pelo texto do cliente, seguindo a nota do próprio campo. Grave `<semana>/_fonte/conteudo.json` inteiro, numa chamada de Write; use Edit só nos ajustes.
- O modelo padrão usa `esquema_pesquisa:2`, `meta_declarada` booleano e `tipo_comprador` B2B/B2G/B2C. Essa versão exige a nova espinha. JSON antigo sem versão permanece legível; quando um campo novo é introduzido, seu contrato é validado. Migre o fecho antigo `plano` para `proximos_passos`, sem apagar decisões históricas.
- Preencha cenário com fonte/ano/impacto; regulação quando pertinente. TAM/SAM/SOM permanecem três medidas, com dinheiro e compradores comparáveis; contagem segue a escada do passo 6. Com meta, `leitura_meta` e `mercado_limita`; sem meta, pergunta de resultado/prazo, sem número fabricado.
- Em 03, `camadas` tem um ou mais grupos, com recorte, contagem, fonte e papel. Se a escada parar em lacuna, indique a verificação. B2B/B2G exige `comite_compra` em 06 (decide/influencia/usa), inclusive papéis ainda a confirmar. Em 08, `onde_concentrar` compara por critérios comuns e registra papéis e o que fica fora.
- SWOT, posicionamento e TOWS são concluídos após a coleta: SWOT permanece em 05; oportunidade/ameaça sem fonte vira sinal a verificar (onde/quem), e os quatro cruzamentos TOWS ficam no DOCX. Os concorrentes identificados e a matriz de oferta ficam juntos em 04, com até quatro colunas de concorrente (o mais parecido com o cliente sempre entra) e a linha "Disputa o mesmo comprador?"; substituto só quando documentado.
- Aplique **Posicionamento, oferta e alcance da prova** do esqueleto à frase de 04 e a `fundamento_oferta`: comprador, situação de compra, promessa, diferencial, provas, objeções e próximo passo. Hipótese traz fundamento e teste. Esse registro é o fundamento que o time criativo usa numa LP contratada, mesmo sem Manual de Copy; o manual da S5 formaliza o que foi construído.
- Mercado e recorte seguem "Como aparece no deck" de `${CLAUDE_PLUGIN_ROOT}/skills/pesquisa-mercado/recorte-do-mercado.md`: um número principal para o mercado de comparação e um para o recorte, os de `recorte-mercado.resultado.json`, com o rótulo "estimativa V4" quando houver rateio; a faixa aparece uma vez, como prova de que a conclusão aguenta; o teto de oferta entra rotulado como teto ou fica no detalhe; a linha de fonte diz o que entrou no mercado, o ano e a base de rateio.
- Em 01, combine população, dinheiro e preços pertinentes, e selecione até três fatos de macro e referências no cenário. Use a camada de regulação quando aplicável. Em 02, compare a fatia atual, a que a meta pede e a parcela igual. Em 03, use segmentos de comprador e as contagens aplicáveis. Na matriz 04, siga as linhas do esqueleto da Semana 2 (até sete, as que têm dado em duas colunas ou mais) e ligue o cartão de substituto ao custo comparável. A frase da tela diz onde o cliente ganha e onde perde, apontando a linha da matriz que sustenta. Em 05, use movimentos, macro e descoberta para o SWOT. Em 06, use perfil, compra e termos públicos de procura. A tela 08 compara praças por indicador pertinente. A comparação completa vai para o detalhe.
- Quando houver `decisao.md`, cada tela que responde a uma pergunta de decisão abre com a resposta em uma frase. Parta de “Para o deck” e confira a frase contra as contas e provas vigentes. Logo abaixo, ponha lado a lado os dois números comparáveis que sustentam a resposta. Se o dado faltar, declare a lacuna e a verificação na tela. Cite a origem de cada número no rodapé de fonte e resuma as parcelas e premissas que o identificam. Registre fórmula, parcelas, premissas e fontes completas no DOCX.
- Com o placar, pergunte para cada camada com dado de fora se muda a decisão deste cliente. Com sim, use uma **tela de camada de pesquisa** no lugar indicado pelo esqueleto. Na comparação por praça, use 02 · Onde estão os compradores ou, em B2C, 01 · A praça. Mostre a conclusão e o número principal no título, uma tabela curta ou até três células, o link da fonte no rodapé e a estimativa rotulada quando for o caso. Use `e_dai` em até duas frases para ligar o dado à decisão, ao risco ou à prioridade. Mantenha o limite de palavras, até duas telas por seção e seis no deck. O dado que ficar de fora vai para o detalhe.
- Cada ID de “Dado que não pode ficar de fora” de uma leitura válida vai para uma tela, principal ou de camada. “Não coube” não é motivo enquanto houver vaga de tela de camada (seis no deck, duas por seção, uma por camada); com mais candidatas que vagas, entra primeiro a que responde a uma pergunta de decisão. O que cada tela de camada mostra está em Telas de camada, no esqueleto.
- O DOCX abre com tela `so_docx:true, abertura_docx:true`, com achados que mudam a decisão e como ler dado/estimativa/premissa, indicando o dado que substituirá cada estimativa. O gerador a promove após a capa, sem repeti-la no detalhe. Feche o detalhe com PSE traduzido, sem códigos da ficha.
- Preencha as seções aplicáveis do [índice do DOCX](indice-docx.md) com dados das respectivas camadas. Se a camada não trouxe dado, retire a seção do modelo. O montador roda `detalhe` (seção 6) para montar as tabelas, as hipóteses e a comparação por local. Em dado comparável apurado pelo pesquisador, use `localidade` e `indicador` quando o trecho não vier do SIDRA. A tabela completa de macroeconomia fica no detalhe.
- Preencha o Destino de cada prova em `provas-cliente.md`: a tela ("tela 08"), "DOCX" ou "fora: motivo".
- Quando houver leituras válidas, grave `<semana>/_fonte/leituras/uso.md` com as colunas `ID do dado | Especialidade | Destino | Motivo`. Registre cada ID listado em “Dado que não pode ficar de fora” com a especialidade e a tela, o DOCX ou “fora”, com o motivo. Faça o mesmo para cada dado das leituras que sustente um achado usado no deck ou no detalhe, inclusive os que chegaram via `decisao.md`. Quando duas especialidades contribuírem com o mesmo ID, preserve uma linha por especialidade. Atualize os destinos junto com as correções.
- Grave sempre, inteiro a cada escrita, `<semana>/_fonte/leituras/novo-para-o-cliente.md`, com ou sem leituras válidas. Tabela `Tela | O que o cliente não sabia | De onde veio`, uma linha por tela de conteúdo da apresentação, sem Ponte, Capa e Próximos passos nem, na Semana 2, as telas `so_docx`. "De onde veio": ID do dado ou da conta, ou fonte. Tela sem novidade leva `nada novo`; antes de devolver, traga dado coletado sobre o assunto, condense pela B4 ou mantenha a tela e escreva o motivo na célula (ex.: "tela de validação: confirma a leitura").

O fecho usa um bloco `proximos_passos` com `trava`, `acoes`, `pausa` e `gancho`. Há de uma a cinco ações pertinentes, cada uma com `acao`, um `dono`, `prazo` e `comece_aqui` booleano. Exatamente a primeira é prioritária, cabe em sete dias e respeita dependências e responsável proposto/confirmado. O plano por horizontes será consolidado na S5; a S2 termina com compromisso concreto e pergunta real para a S3.

Inclua iniciar o cliente oculto após a Pesquisa, com dono/data: cliente e dois concorrentes identificados, persona coerente com praça/DDD/e-mail e roteiro comum. Em contas que se conhecem, apenas canais públicos. Registre execução válida, parcial, inválida ou ausente; teste contaminado não gera score e não elimina evidência independente. Se algum insumo faltar, a ação explicita a condição e sua resolução, sem inventar realização.

## 5. Antes de devolver

- **Antes de gerar, confira as 6 falhas que mais derrubam a nota** (regra completa no esqueleto):
  1. Cada título diz no máximo o que os rótulos da tela dizem, no mesmo recorte e no mesmo tipo. Ruim: "o preço do setor" para o preço de 2 concorrentes. Bom: "o preço de 2 concorrentes da região".
  2. Diferencie tração observada, cenário condicional e previsão. Premissa proposta segue a regra de estilo: origem, fundamento e teste; fato ausente continua ausente. Quando a escada terminar em lacuna, mostre uma vez na tela o que falta verificar.
  3. Todo fato duro, inclusive no SWOT, tem "Consequência para o cliente" e "Decisão" na mesma tela, e o título traz a saída, não o medo.
  4. Diferença entre relatos segue B0: só chame contradição após conferir a comparabilidade. Preserve as duas origens e o que falta conciliar, sem criar entidades ou universos adicionais.
  5. Cada fraqueza e ameaça do SWOT tem destino: decisão no TOWS do detalhe, próximo passo ou semana que trata.
  6. O "Comece aqui" ataca a trava, cabe em 7 dias e põe o cliente diante do comprador prioritário.
- Rode a prévia do uso. Para cada item de `itens_fora_do_deck`, decida: já está numa tela (diga qual), entra agora, ou fica fora com o motivo em `uso.md`. A prévia grava `_fonte/placar-previa.json` e não muda o veredito, que sai do placar do montador.
  ```
  python "${CLAUDE_PLUGIN_ROOT}/scripts/pesquisa_camadas.py" placar --semana "<semana>" --previa --conteudo "<semana>/_fonte/conteudo.json" --contas "<semana>/_fonte/contas.resultado.json"
  ```
- Releia `novo-para-o-cliente.md`: nenhuma linha `nada novo` sem motivo.
- Passe o texto por `${CLAUDE_PLUGIN_ROOT}/padrao/estilo-de-escrita.md`.
- Valide os dados sem criar saída (o mesmo comando da seção Montagem) e conserte o que ele apontar, para o montador não devolver erro de conteúdo:
  ```
  python "${CLAUDE_PLUGIN_ROOT}/skills/pesquisa-mercado/gerador/gerar_pesquisa.py" "<semana>/_fonte/conteudo.json" --validar
  ```
- Não gere o HTML nem o DOCX. Isso é do montador.

## 6. Montagem

Esta seção é do `montador-deck`. `<consultor>` e `<cargo>` vêm da tarefa.

**Ajuste localizado**

Quando o guia encaminhar a rota editorial, o redator aplica a lista nos campos afetados de `conteudo.json`, inclusive sua versão `so_docx` quando repetir a frase. Confira a mesma decisão na tela, preserve a prova e rode `gerar_pesquisa.py --validar`. Em ajuste de tema ou arte, vá direto ao montador.

Monte com o conteúdo e o detalhe vigentes. Após atualizar `_fonte/telas.md` com a preparação em modo `rascunho`, rode o placar do passo 2 sobre o JSON e a extração novos. Prepare com os argumentos `preparacao` do escopo após o placar, preservando o modo, a semana e o acervo da revisão. O manifesto final da rota deve incluir o placar da mesma revisão. Leve veredito e avisos ao consultor.

1. **Rascunho.** Antes de gravar, valide os dados sem criar saída; depois prepare o rascunho (HTML, DOCX S2, extração e conferência básica). Havendo versão enviada, preserve-a em `EE/_arquivo/`.
   ```
   python "${CLAUDE_PLUGIN_ROOT}/scripts/pesquisa_camadas.py" detalhe --semana "<semana>" --conteudo "<semana>/_fonte/conteudo.json"
   python "${CLAUDE_PLUGIN_ROOT}/skills/pesquisa-mercado/gerador/gerar_pesquisa.py" "<semana>/_fonte/conteudo.json" --validar
   python "${CLAUDE_PLUGIN_ROOT}/scripts/preparar_entrega.py" "<semana>/_fonte/conteudo.json" "<semana>" --semana 2 --cliente "<Nome>" --ficha "<cliente>/<Nome>.md" --modo rascunho --consultor "<consultor>" --cargo "<cargo>"
   ```
   O gatilho reconhece a conferência dessa revisão pelos hashes. Sem comprovante válido executa a básica; não abre navegador nem rede. Corrija erros na ficha e no JSON e prepare novamente.
2. **Placar.** Use `_fonte/telas.md` atualizado pelo preparador e confira no manifesto os hashes da extração, do HTML e do `_fonte/conteudo.json` da mesma preparação. As telas `so_docx` desse JSON são a fonte do conteúdo exclusivo do DOCX; a extração HTML não as contém. Rode o placar sobre esses arquivos antes da revisão.
   ```
   python "${CLAUDE_PLUGIN_ROOT}/scripts/pesquisa_camadas.py" placar --semana "<semana>" --telas "<semana>/_fonte/telas.md" --conteudo "<semana>/_fonte/conteudo.json" --contas "<semana>/_fonte/contas.resultado.json"
   ```
   Devolva o veredito e os motivos como o placar escreveu.

**Pronto quando:** o deck gera sem erro e toda prova decisiva tem destino.
