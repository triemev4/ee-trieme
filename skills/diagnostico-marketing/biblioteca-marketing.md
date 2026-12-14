# Biblioteca do Diagnóstico de Marketing · regras com fonte

Use junto com `metodo-marketing.md`: mesma ordem, mesmos 6 passos. Cada número aqui é **referência de mercado**. Ele mostra a régua externa e nunca vira histórico nem meta do cliente. Na tela, escreva "referência", a fonte e o ano.

## 1. A conta da meta decide o papel do marketing

- Traduza a meta em clientes, contas ou pedidos e compare com o universo da Semana 2.
- Acrescente o ciclo de compra. Em compra entre empresas, a maior parte dos compradores não está comprando agora. A fonte fala em 95% (B2B Institute e Ehrenberg-Bass, sem ano na página). O número muda com o ciclo de cada categoria. Se o comprador troca de fornecedor a cada 5 anos, perto de 1 em 5 contas compra no ano (conta nossa, não da fonte). Se a meta pede mais contas do que isso, registre como risco da meta.
- No modo conta, a mídia tem duas funções com indicadores separados: lembrança e prova para quem ainda não compra, e contato para quem está comprando. A lembrança não entra como venda no forecast.
- Querer poucos clientes grandes, sozinho, não decide o modo (B10, B11).

## 2. O caminho do comprador decide o que auditar a fundo

- **Celular primeiro.** No Brasil, 65% dos usuários de internet só a acessam pelo celular (TIC Domicílios 2025, CETIC.br, 2026; 24.535 entrevistas). A nota do celular decide a gravidade.
- **Velocidade do site:** compare com os limites do Google. O maior conteúdo aparece em até 2,5 s. O site responde a um toque em até 200 ms. A tela se mexe sozinha no máximo 0,1 (índice de estabilidade). A régua vale para 75% das visitas reais, com celular e computador separados (web.dev, 2024; https://web.dev/articles/vitals). Teste isolado de laboratório é "indicativo".
- **Perfil da empresa no Google:** a posição local depende de relevância, distância e notoriedade. Confira: perfil verificado, informação completa, horários, resposta às avaliações, fotos. Não existe posição paga no resultado local (Ajuda do Perfil da Empresa, Google; https://support.google.com/business/answer/7091). A distância não se corrige com ação.
- Cada achado traz o ativo, a medida com a referência e a fonte, o efeito no plano e a gravidade.

## 3. Cada frente tem um papel

- Para cada frente, escreva a **conversão** que ela otimiza e o **evento-chave** que só serve para leitura. No Google, o caminho é evento, depois evento-chave, depois conversão. O número da ferramenta de análise do site e o da plataforma de anúncio podem diferir por atribuição, janela e contagem (Ajuda do Analytics, Google, 2026; https://support.google.com/analytics/answer/13965727). Isso é diferença de definição, não contradição (B0).
- **Biblioteca de Anúncios da Meta:** mostra os anúncios ativos. Gasto e alcance aparecem só em anúncio político ou social (Meta, 2023; https://transparency.meta.com/en-us/researchtools/ad-library-tools). Registre a data, a página e os filtros. Escreva "nenhum anúncio ativo nesta data, nesta página". Nunca escreva "o concorrente não investe", e nunca estime o gasto dele.
- Ranking de "canal mais usado" é percepção, não desempenho. A frente vem dos passos 1 e 2.

## 4. A fundação vem antes da verba nova

As três condições do método ganham um teste concreto.

- **Origem até a venda.** O formulário ou o primeiro contato grava a origem e o identificador do clique, e esse dado chega ao registro de clientes onde a venda é marcada. Assim a plataforma recebe a venda feita fora do site (Ajuda do Google Ads, 2026; https://support.google.com/google-ads/answer/15713840. Meta for Developers, sem ano; https://developers.facebook.com/docs/marketing-api/conversions-api). Sem isso, escreva "mede contato, não venda".
- **Otimizar pela qualidade do contato** só com volume. Na Meta: pelo menos 200 contatos por mês, etapa-alvo com taxa entre 1% e 40%, atingida em até 28 dias, envio diário e 2 a 4 semanas de treino (Meta for Developers, sem ano; https://developers.facebook.com/documentation/ads-commerce/conversions-api/conversion-leads-integration). Abaixo disso, a fundação é medir e importar para ler o resultado, sem otimizar por ele.
- **Destino com dono e prazo.** O tempo do primeiro contato precisa estar medido. No Brasil, 38% das empresas não sabem ou não medem esse tempo (Panorama de Marketing e Vendas, RD Station, 2026; 1.445 respondentes). Sem medida: "a medir", com dono e prazo.
- Descreva a capacidade ("guardar a origem do clique no registro de clientes"), não o fornecedor. A ferramenta que o cliente já usa pode ser nomeada como fato (B10).
- Alcance e seguidores não provam que a fundação está pronta.

## 5. O dinheiro responde quando se paga

- **Retorno:** pela conta de `padrao/teto-aquisicao.md`, com a margem do cliente. A régua "recupere o custo de aquisição em até 12 meses" vem de negócio por assinatura e é diretriz, não lei (Skok, For Entrepreneurs, sem ano). Use-a só como contexto, e só com receita recorrente provada. Não use "valor do cliente 3 vezes o custo de aquisição" como meta.
- **Referência de custo de busca:** a faixa de lance do Planejador de Palavras-chave do Google, para as palavras do próprio negócio e no local do cliente. A faixa baixa é o percentil 20 e a alta o percentil 80 do que outros anunciantes pagaram nos últimos 30 dias (Ajuda do Google Ads; https://support.google.com/google-ads/answer/3022575). Rótulo: "referência de custo por clique, data da consulta". Não é custo por contato nem previsão.
- **Teste com limite de gasto:**
  - quanto a verba compra: verba ÷ custo por clique de referência = cliques possíveis (conta pelo `calcular.py`);
  - janela mínima de leitura: o maior entre 2 ciclos de conversão e 2 semanas, depois do aprendizado, que dura até 7 dias (Ajuda do Google Ads; https://support.google.com/google-ads/answer/13020501);
  - não troque a meta de conversão nem a estrutura no meio, porque o aprendizado recomeça;
  - se a verba não gera eventos suficientes, otimize pelo contato medido e leia a venda pela importação;
  - avance só com resultado comparável e capacidade (passo 6). A janela é mínima, não gatilho: o calendário sozinho não libera verba.
- Não use tabela de custo por contato por setor sem amostra nem média global de custo por clique.
- A regra de `padrao/formatos-de-negocio.md` continua valendo: referência externa só entra em meta e em forecast como custo por resultado, com fonte brasileira datada. O custo por clique acima serve para dimensionar o teste, com o rótulo dele, e não vira custo por resultado.

## 6. A corda com o comercial

- Capacidade é quantos contatos por semana a equipe responde **dentro do prazo**, não quantos ela aguenta.
- Por que o prazo importa: a chance de qualificar um contato cai cerca de 21 vezes entre responder em 5 e em 30 minutos (estudo MIT e InsideSales, 2007; seis empresas, mais de 15 mil contatos, por telefone). O estudo mede qualificação, não venda. Cite a direção do efeito e não prometa o tamanho.
- No Brasil, 24% das empresas dizem responder em até 5 minutos e 38% não medem (RD Station, 2026).
- Peça contatos por semana, quem responde, horário e o tempo do primeiro contato pela exportação. Sem número: "a medir", e a Semana 4 fecha a conta.
- Se a verba gera mais contatos do que a equipe responde no prazo, o forecast mostra a fila, e a primeira ação é de atendimento, não de mídia.

## O que não fazer

- Usar referência de mercado como meta ou histórico do cliente.
- Citar "quem responde primeiro leva X%" ou "X% abandonam o site lento": não há estudo de origem conferido.
- Recomendar fornecedor pelo nome.
