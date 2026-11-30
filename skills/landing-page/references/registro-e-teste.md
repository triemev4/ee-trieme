# Tarefa do comprador e registro da LP

## Observar o percurso

Parta do ICP e da oferta vigentes. Escreva uma tarefa plausível na linguagem do comprador, sem indicar onde clicar. Para uma oferta de fornecimento, peça à pessoa que descubra se consegue repor 20 caixas a tempo e como solicitaria orçamento. Peça que diga o que está procurando e observe em que ponto ela avança, volta ou para. Em celular, comece pela página e pelo contexto em que a pessoa chegaria nela. Combine até onde a ação pode ir e pare antes de abrir um atendimento ou fazer uma transação real.

Registre a tarefa, o trecho ou passo observado, a fricção, a consequência naquele percurso e a primeira mudança proposta. Se a tarefa for concluída sem fricção material, registre o que a pessoa conseguiu fazer, dentro daquele alcance. Use `teste_com_comprador` quando um comprador elegível participou com escopo e acesso compatíveis. Para percurso feito só pelo consultor ou navegador, use `inspecao_tecnica`. Uma observação pode revelar um problema. Estimar frequência ou efeito nas vendas exige outros dados. [GOV.UK Service Manual](https://www.gov.uk/service-manual/user-research/using-moderated-usability-testing)

## Inspecionar com Playwright em Python

**Página existente.** Use o nome acessível esperado do CTA e o destino combinado com o consultor. A inspeção abre a página em viewport móvel de 390 × 844 px, registra se há CTA visível e se está na primeira dobra, compara o destino declarado e guarda a captura. Ela lê o endereço do link sem clicar ou enviar formulário. Botões cujo destino está em JavaScript, autenticação e recursos bloqueados podem limitar a conferência. Solicite uma captura datada da página ou outra evidência identificada do destino quando necessário. Registre o que pôde ser observado em `alcance` e o restante em `limitacao`.

```text
python "<raiz>/scripts/inspecionar_lp.py" --url "https://example.invalid/oferta" --cta-texto "Solicitar orçamento" --cta-destino "https://example.invalid/orcamento" --saida "<pasta de evidências>"
```

**Protótipo local.** Use o mesmo percurso. O inspetor registra o CTA e a âncora local, validação de envio vazio e de e-mail inválido, confirmação com dados fictícios e eventuais pedidos de rede bloqueados. O HTML e a `copy.json` definem a confirmação esperada no `estado: interacao`. Compare visibilidade, destino e confirmação na revisão atual. Guarde o JSON, as larguras e as capturas junto ao registro editorial, incluindo datagem e versão. [Aceite do protótipo](stitch-e-aceite.md)

```text
python "<raiz>/scripts/inspecionar_lp.py" "<protótipo.html>" --copy "<copy.json>" --saida "<pasta de evidências>"
```

Playwright 1.48 ou superior é opcional e usa Edge ou Chrome instalados. Uma inspeção pendente pode ser substituída por evidência identificada e conferência manual dentro do alcance disponível. Capturas documentam a interface. A compreensão da oferta e do próximo passo vem da observação da tarefa.

## Validar antes do registro de conclusão

Use o [JSON Schema v1](registro-lp.schema.json) para as duas modalidades. O registro aponta para a linha da matriz e usa `tipo: conferencia|briefing|producao`. Quando houver evidência para conclusão, apresente o registro com `status: concluida` para validação e revisão. A matriz registra a conclusão após o aceite do consultor sobre o conteúdo e a revisão.

- `conferencia` concluída identifica a página por `pagina.url` ou `pagina.captura`. Informe `data` no formato `AAAA-MM-DD`, `alcance`, `oferta`, `cta`, `evidencia`, `primeira_correcao` e `observacao` com `origem`, `tarefa`, `friccao`, `consequencia` e `mudanca`. Use `pagina.revisao` quando conhecer a edição observada. Quando faltar acesso, registre `status: pendente` e `limitacao` e peça evidência substituta. Um endereço conhecido pode acompanhar a limitação.
- `briefing` concluído vincula a peça final pelo campo `arquivo` e o item explícito de briefing pelo campo `contrato`.
- `producao` concluída vincula o HTML entregue pelo campo `arquivo` e o item de produção pelo campo `contrato`. Registre a tarefa e a inspeção em `revisao.md` e identifique o hash aprovado do comprovante de revisão. Na Pocket, `comprovante.arquivo` indica o `conferencia.json` relativo à raiz do projeto e `comprovante.sha256` recebe o hash retornado pelo verificador. A validação confere se o comprovante inclui aquele HTML e se os arquivos conferidos continuam iguais. Para retomar uma produção Pocket registrada sem comprovante, confira a peça, registre uma nova revisão com o comprovante e obtenha o aceite do consultor.

Prepare registros de conferência em rascunho com o que foi observado. Para uma peça entregue, preencha e valide todos os campos exigidos antes de atualizar a matriz. Arquivos e capturas usam caminhos relativos à pasta do registro, ou à pasta do projeto quando informada com `--base`.

```text
python "<raiz>/scripts/conferir_landing_page.py" validar-registro "<registro-lp.json>" --base "<pasta do projeto>"
```
